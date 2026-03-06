import asyncio
import typer
from typing import Optional
from rich.console import Console
from rich.table import Table
from src.scraper.github import GitHubScraper
from src.scraper.iptv_org import IPTVOrgScraper
from src.scraper.web_search import WebSearchScraper
from src.core.parser import M3UParser
from src.api.exporter import Exporter
import os
from src.core.models import IPTVPlaylist

app = typer.Typer()
console = Console()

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
    github_token: Optional[str] = typer.Option(None, "--token", "-t", help="GitHub Personal Access Token")
):
    """
    Search for IPTV sources by keyword across multiple sources (GitHub, IPTV-org, Web).
    """
    console.print(f"Searching for [bold blue]{keyword}[/bold blue] across multiple sources...")
    
    # Run async search
    playlist = asyncio.run(run_search(keyword, github_token))
    
    if not playlist.channels:
        console.print("[red]No channels found.[/red]")
        return

    # Display results
    table = Table(title=f"Search Results for '{keyword}'")
    table.add_column("Name", style="cyan")
    table.add_column("Group", style="magenta")
    table.add_column("URL", style="green", no_wrap=True)

    for channel in playlist.channels[:20]:  # Limit display to 20
        table.add_row(channel.name, channel.group_title or "N/A", channel.url)

    console.print(table)
    
    if len(playlist.channels) > 20:
        console.print(f"... and [bold]{len(playlist.channels) - 20}[/bold] more.")

    if output:
        Exporter.to_m3u(playlist, output)
        console.print(f"\n[green]Saved {len(playlist.channels)} channels to {output}[/green]")

@app.command()
def parse(
    file: str = typer.Argument(..., help="Path to M3U file"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output JSON file path")
):
    """
    Parse a local M3U file and display channel summary.
    """
    if not os.path.exists(file):
        console.print(f"[red]File not found: {file}[/red]")
        return

    playlist = M3UParser.parse_file(file)
    
    table = Table(title=f"Channels in {file}")
    table.add_column("Name", style="cyan")
    table.add_column("Group", style="magenta")
    table.add_column("URL", style="green", no_wrap=True)

    for channel in playlist.channels[:20]:
        table.add_row(channel.name, channel.group_title or "N/A", channel.url)

    console.print(table)
    console.print(f"\nTotal channels: [bold]{len(playlist.channels)}[/bold]")

    if output:
        Exporter.to_json(playlist, output)
        console.print(f"[green]Saved structured data to {output}[/green]")

if __name__ == "__main__":
    app()
