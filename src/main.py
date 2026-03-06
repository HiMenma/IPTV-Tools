import asyncio
import typer
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from src.scraper.github import GitHubScraper
from src.scraper.iptv_org import IPTVOrgScraper
from src.scraper.web_search import WebSearchScraper
from src.core.parser import M3UParser
from src.validator.checker import StreamValidator
from src.storage.database import Database
from src.api.exporter import Exporter
import os
from src.core.models import IPTVPlaylist

app = typer.Typer()
console = Console()
db = Database()

async def run_search(keyword: str, github_token: Optional[str] = None) -> IPTVPlaylist:
    scrapers = [
        GitHubScraper(token=github_token),
        IPTVOrgScraper(),
        WebSearchScraper()
    ]
    
    all_channels = []
    
    # Run all scrapers in parallel
    tasks = [scraper.search(keyword) for scraper in scrapers]
    results = await asyncio.gather(*tasks)
    
    for playlist in results:
        all_channels.extend(playlist.channels)
        
    # Deduplicate by URL
    unique_channels = {}
    for channel in all_channels:
        if channel.url not in unique_channels:
            unique_channels[channel.url] = channel
            
    return IPTVPlaylist(channels=list(unique_channels.values()))

@app.command()
def search(
    keyword: str,
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output M3U file path"),
    github_token: Optional[str] = typer.Option(None, "--token", "-t", help="GitHub Personal Access Token"),
    check: bool = typer.Option(False, "--check", "-c", help="Check stream availability"),
    local: bool = typer.Option(False, "--local", "-l", help="Search only local database")
):
    """
    Search for IPTV sources by keyword.
    """
    asyncio.run(db.init_db())
    
    if local:
        console.print(f"Searching for [bold blue]{keyword}[/bold blue] in local database...")
        playlist = asyncio.run(db.search_local(keyword))
    else:
        console.print(f"Searching for [bold blue]{keyword}[/bold blue] across multiple sources...")
        # Run async search
        playlist = asyncio.run(run_search(keyword, github_token))
    
    if not playlist.channels:
        console.print("[red]No channels found.[/red]")
        return

    if check:
        console.print(f"Validating [bold]{len(playlist.channels)}[/bold] streams...")
        validator = StreamValidator()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task("Checking streams", total=len(playlist.channels))
            
            def update_progress(channel, is_valid, latency, error):
                progress.update(task, advance=1)
                
            playlist = asyncio.run(validator.validate_playlist(playlist, on_progress=update_progress))

    # Save to database if not from local
    if not local:
        console.print(f"Saving [bold]{len(playlist.channels)}[/bold] results to database...")
        asyncio.run(db.save_channels(playlist))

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
            row.append(f"{channel.extra_metadata.get('latency_ms', 'N/A')}ms")
        table.add_row(*row)

    console.print(table)
    
    if len(playlist.channels) > 20:
        console.print(f"... and [bold]{len(playlist.channels) - 20}[/bold] more.")

    if output:
        Exporter.to_m3u(playlist, output)
        console.print(f"\n[green]Saved {len(playlist.channels)} channels to {output}[/green]")

@app.command()
def parse(
    file: str = typer.Argument(..., help="Path to M3U file"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output JSON file path"),
    check: bool = typer.Option(False, "--check", "-c", help="Check stream availability")
):
    """
    Parse a local M3U file and display channel summary.
    """
    if not os.path.exists(file):
        console.print(f"[red]File not found: {file}[/red]")
        return

    playlist = M3UParser.parse_file(file)
    
    if check:
        console.print(f"Validating [bold]{len(playlist.channels)}[/bold] streams...")
        validator = StreamValidator()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task("Checking streams", total=len(playlist.channels))
            
            def update_progress(channel, is_valid, latency, error):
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
            row.append(f"{channel.extra_metadata.get('latency_ms', 'N/A')}ms")
        table.add_row(*row)

    console.print(table)
    console.print(f"\nTotal valid channels: [bold]{len(playlist.channels)}[/bold]")

    if output:
        Exporter.to_json(playlist, output)
        console.print(f"[green]Saved structured data to {output}[/green]")

if __name__ == "__main__":
    app()
