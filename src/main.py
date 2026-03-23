"""IPTV-Tools CLI - Main entry point."""
import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

from src.api.exporter import Exporter
from src.config import get_settings
from src.core.models import IPTVPlaylist
from src.core.parser import M3UParser
from src.logging_config import setup_logging, get_logger
from src.scraper.github import GitHubScraper
from src.scraper.iptv_org import IPTVOrgScraper
from src.scraper.web_search import WebSearchScraper
from src.services.channel_service import ChannelService
from src.storage.database import Database
from src.validator.checker import StreamValidator

app = typer.Typer()
console = Console()
logger = get_logger(__name__)


@app.command()
def search(
    keyword: str,
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output M3U file path"),
    github_token: Optional[str] = typer.Option(None, "--token", "-t", help="GitHub Personal Access Token"),
    check: bool = typer.Option(False, "--check", "-c", help="Check stream availability"),
    local: bool = typer.Option(False, "--local", "-l", help="Search only local database"),
) -> None:
    """
    Search for IPTV sources by keyword.

    Searches across multiple sources (GitHub, IPTV-org, Web) and optionally
    validates stream availability.
    """
    # Initialize logging
    settings = get_settings()
    setup_logging(log_file=settings.log_file, level=settings.log_level)

    logger.info(f"Search command: keyword={keyword}, local={local}, check={check}")

    # Override GitHub token if provided
    if github_token:
        settings.github_token = github_token

    db = Database()
    asyncio.run(db.init_db())

    if local:
        logger.info(f"Searching local database for '{keyword}'")
        console.print(f"Searching for [bold blue]{keyword}[/bold blue] in local database...")
        playlist = asyncio.run(db.search_local(keyword))
    else:
        logger.info(f"Searching multiple sources for '{keyword}'")
        console.print(f"Searching for [bold blue]{keyword}[/bold blue] across multiple sources...")

        scrapers = [
            GitHubScraper(token=settings.github_token),
            IPTVOrgScraper(),
            WebSearchScraper(),
        ]
        validator = StreamValidator(
            timeout=settings.validation_timeout,
            max_concurrent=settings.validation_max_concurrent,
        )
        service = ChannelService(database=db, scrapers=scrapers, validator=validator)

        playlist = asyncio.run(service.search(keyword, validate=check))

    if not playlist.channels:
        console.print("[red]No channels found.[/red]")
        logger.warning(f"No channels found for '{keyword}'")
        return

    logger.info(f"Found {len(playlist.channels)} channels")

    # Display results
    table = Table(title=f"Search Results for '{keyword}'", show_lines=True)
    table.add_column("Name", style="cyan", ratio=2)
    table.add_column("Group", style="magenta", ratio=1)
    table.add_column("URL", style="green", ratio=4, overflow="fold")
    if check:
        table.add_column("Latency", style="yellow", ratio=1)

    for channel in playlist.channels[:20]:
        row = [channel.name, channel.group_title or "N/A", channel.url]
        if check:
            latency = channel.extra_metadata.get("latency_ms", "N/A")
            row.append(f"{latency}ms")
        table.add_row(*row)

    console.print(table)

    if len(playlist.channels) > 20:
        console.print(f"... and [bold]{len(playlist.channels) - 20}[/bold] more.")

    if output:
        Exporter.to_m3u(playlist, output)
        console.print(f"\n[green]Saved {len(playlist.channels)} channels to {output}[/green]")
        logger.info(f"Exported {len(playlist.channels)} channels to {output}")


@app.command()
def parse(
    file: str = typer.Argument(..., help="Path to M3U file"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output JSON file path"),
    check: bool = typer.Option(False, "--check", "-c", help="Check stream availability"),
) -> None:
    """
    Parse a local M3U file and display channel summary.

    Optionally validates stream availability before displaying results.
    """
    import os

    settings = get_settings()
    setup_logging(log_file=settings.log_file, level=settings.log_level)

    if not os.path.exists(file):
        console.print(f"[red]File not found: {file}[/red]")
        logger.error(f"File not found: {file}")
        return

    logger.info(f"Parsing M3U file: {file}")
    playlist = M3UParser.parse_file(file)

    if not playlist.channels:
        console.print("[yellow]No channels found in file.[/yellow]")
        return

    if check:
        console.print(f"Validating [bold]{len(playlist.channels)}[/bold] streams...")
        logger.info(f"Validating {len(playlist.channels)} streams")

        validator = StreamValidator(
            timeout=settings.validation_timeout,
            max_concurrent=settings.validation_max_concurrent,
        )

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
        ) as progress:
            task = progress.add_task("Checking streams", total=len(playlist.channels))

            def update_progress(channel, is_valid, latency, error):  # type: ignore
                progress.update(task, advance=1)

            playlist = asyncio.run(validator.validate_playlist(playlist, on_progress=update_progress))

    table = Table(title=f"Channels in {file}")
    table.add_column("Name", style="cyan")
    table.add_column("Group", style="magenta")
    table.add_column("URL", style="green", no_wrap=True)
    if check:
        table.add_column("Latency", style="yellow")

    for channel in playlist.channels[:20]:
        row = [channel.name, channel.group_title or "N/A", channel.url]
        if check:
            latency = channel.extra_metadata.get("latency_ms", "N/A")
            row.append(f"{latency}ms")
        table.add_row(*row)

    console.print(table)
    console.print(f"\nTotal valid channels: [bold]{len(playlist.channels)}[/bold]")

    if output:
        Exporter.to_json(playlist, output)
        console.print(f"[green]Saved structured data to {output}[/green]")


@app.command()
def stats() -> None:
    """Show database statistics."""
    import asyncio
    from sqlalchemy import select, func
    from src.storage.database import DBChannel

    settings = get_settings()
    setup_logging(log_file=settings.log_file, level=settings.log_level)

    db = Database()
    asyncio.run(db.init_db())

    async def get_stats() -> None:
        async with db.async_session() as session:
            total_result = await session.execute(select(func.count(DBChannel.id)))
            total = total_result.scalar() or 0

            valid_result = await session.execute(
                select(func.count(DBChannel.id)).where(DBChannel.latency_ms.isnot(None))
            )
            valid = valid_result.scalar() or 0

            last_result = await session.execute(select(func.max(DBChannel.last_checked)))
            last_update = last_result.scalar()

        console.print("\n[bold]Database Statistics[/bold]\n")
        console.print(f"Total channels: [bold]{total:,}[/bold]")
        console.print(f"Validated channels: [bold]{valid:,}[/bold]")
        if last_update:
            console.print(f"Last update: {last_update.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            console.print("Last update: [yellow]Never[/yellow]")

    asyncio.run(get_stats())


@app.command()
def batch_validate(
    input_file: str = typer.Argument(..., help="Input M3U file"),
    output_file: str = typer.Option(..., "--output", "-o", help="Output M3U file for valid streams"),
    max_concurrent: int = typer.Option(50, "--concurrent", "-c", help="Maximum concurrent validations"),
) -> None:
    """
    Validate all streams in an M3U file.

    Reads an M3U file, validates each stream, and saves valid ones to output file.
    """
    import asyncio
    from pathlib import Path

    settings = get_settings()
    setup_logging(log_file=settings.log_file, level=settings.log_level)

    input_path = Path(input_file)
    if not input_path.exists():
        console.print(f"[red]File not found: {input_file}[/red]")
        logger.error(f"File not found: {input_file}")
        return

    logger.info(f"Validating streams in: {input_file}")
    console.print(f"Validating streams in [bold]{input_file}[/bold]...")

    playlist = M3UParser.parse_file(input_file)
    console.print(f"Found [bold]{len(playlist.channels)}[/bold] channels to validate")

    validator = StreamValidator(
        timeout=settings.validation_timeout,
        max_concurrent=max_concurrent,
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn("[progress.completed]{task.completed}/{task.total}"),
        console=console,
    ) as progress:
        task = progress.add_task("Validating streams", total=len(playlist.channels))

        def update_progress(channel, is_valid, latency, error):  # type: ignore
            progress.update(task, advance=1)

        valid_playlist = asyncio.run(validator.validate_playlist(playlist, on_progress=update_progress))

    console.print(f"\n[green]Valid: {len(valid_playlist.channels)}[/green] / [red]Invalid: {len(playlist.channels) - len(valid_playlist.channels)}[/red]")

    if output_file:
        Exporter.to_m3u(valid_playlist, output_file)
        console.print(f"[green]Saved {len(valid_playlist.channels)} valid streams to {output_file}[/green]")
        logger.info(f"Saved {len(valid_playlist.channels)} valid streams to {output_file}")


@app.command()
def batch_search(
    keywords_file: str = typer.Argument(..., help="File with one keyword per line"),
    output_dir: str = typer.Option(..., "--output", "-d", help="Output directory for M3U files"),
    validate: bool = typer.Option(False, "--check", "-c", help="Validate streams"),
) -> None:
    """
    Search for multiple keywords and save results separately.

    Reads keywords from a file (one per line) and creates separate M3U files for each.
    """
    import asyncio
    from pathlib import Path

    settings = get_settings()
    setup_logging(log_file=settings.log_file, level=settings.log_level)

    keywords_path = Path(keywords_file)
    if not keywords_path.exists():
        console.print(f"[red]File not found: {keywords_file}[/red]")
        logger.error(f"File not found: {keywords_file}")
        return

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    with open(keywords_path) as f:
        keywords = [line.strip() for line in f if line.strip()]

    console.print(f"Searching for [bold]{len(keywords)}[/bold] keywords...")
    logger.info(f"Batch search for {len(keywords)} keywords")

    db = Database()
    asyncio.run(db.init_db())

    scrapers = [
        GitHubScraper(token=settings.github_token),
        IPTVOrgScraper(),
        WebSearchScraper(),
    ]
    validator = StreamValidator(
        timeout=settings.validation_timeout,
        max_concurrent=settings.validation_max_concurrent,
    )
    service = ChannelService(database=db, scrapers=scrapers, validator=validator)

    for i, keyword in enumerate(keywords, 1):
        console.print(f"\n[{i}/{len(keywords)}] Searching for [bold]{keyword}[/bold]...")
        logger.info(f"Searching for: {keyword} ({i}/{len(keywords)})")

        try:
            playlist = asyncio.run(service.search(keyword, validate=validate))

            if playlist.channels:
                output_file = output_path / f"{keyword.replace(' ', '_')}.m3u"
                Exporter.to_m3u(playlist, str(output_file))
                console.print(f"  [green]Saved {len(playlist.channels)} channels to {output_file}[/green]")
                logger.info(f"Saved {len(playlist.channels)} channels to {output_file}")
            else:
                console.print(f"  [yellow]No channels found[/yellow]")
                logger.warning(f"No channels found for: {keyword}")

        except Exception as e:
            console.print(f"  [red]Error: {e}[/red]")
            logger.error(f"Error searching for {keyword}: {e}")

    console.print(f"\n[bold]Batch search complete![/bold]")
    logger.info("Batch search complete")


if __name__ == "__main__":
    app()
