"""
🍛 Biryani Hunter AI Agent
============================
An intelligent agent that scrapes Google Maps for nearby biryani restaurants,
extracts their timings, biryani menu options, and delivery availability.

Usage:
    python agent.py --location "Hyderabad, Pakistan" --radius 5000
    python agent.py --lat 25.3960 --lng 68.3578 --radius 3000
"""

import os
import json
import time
import argparse
import csv
from datetime import datetime
from typing import Optional
from scraper import GoogleMapsScraper
from extractor import BiryaniDataExtractor
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich import print as rprint
from rich.text import Text

console = Console()


def print_banner():
    banner = """
╔══════════════════════════════════════════════════════════╗
║          🍛  BIRYANI HUNTER AI AGENT  🍛                ║
║   Scraping Google Maps for the Best Biryani Near You    ║
╚══════════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold yellow"))


def save_results(restaurants: list, output_format: str = "both"):
    """Save scraped data to JSON and/or CSV."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if output_format in ("json", "both"):
        json_file = f"biryani_results_{timestamp}.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(restaurants, f, indent=2, ensure_ascii=False)
        console.print(f"[green]✅ JSON saved → {json_file}[/green]")

    if output_format in ("csv", "both"):
        csv_file = f"biryani_results_{timestamp}.csv"
        if restaurants:
            flat_rows = []
            for r in restaurants:
                row = {
                    "name": r.get("name", ""),
                    "rating": r.get("rating", ""),
                    "total_reviews": r.get("total_reviews", ""),
                    "address": r.get("address", ""),
                    "phone": r.get("phone", ""),
                    "website": r.get("website", ""),
                    "opening_hours": " | ".join(r.get("opening_hours", [])),
                    "is_open_now": r.get("is_open_now", ""),
                    "delivery_available": r.get("delivery_available", ""),
                    "dine_in": r.get("dine_in", ""),
                    "takeout": r.get("takeout", ""),
                    "biryani_types": ", ".join(r.get("biryani_types", [])),
                    "price_range": r.get("price_range", ""),
                    "maps_url": r.get("maps_url", ""),
                }
                flat_rows.append(row)

            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=flat_rows[0].keys())
                writer.writeheader()
                writer.writerows(flat_rows)
            console.print(f"[green]✅ CSV saved  → {csv_file}[/green]")


def display_results_table(restaurants: list):
    """Render a rich table of all scraped restaurants."""
    table = Table(
        title="🍛 Biryani Restaurants Found",
        style="bold",
        header_style="bold magenta",
        border_style="yellow",
        show_lines=True,
    )

    table.add_column("No.", style="cyan", width=4)
    table.add_column("Restaurant", style="bold white", width=28)
    table.add_column("Rating", justify="center", width=8)
    table.add_column("Open Now", justify="center", width=10)
    table.add_column("Delivery", justify="center", width=10)
    table.add_column("Dine-In", justify="center", width=10)
    table.add_column("Biryani Types", style="green", width=30)
    table.add_column("Price Range", justify="center", width=12)

    for i, r in enumerate(restaurants, 1):
        biryani_types = r.get("biryani_types", [])
        biryani_str = ", ".join(biryani_types[:3])
        if len(biryani_types) > 3:
            biryani_str += f" +{len(biryani_types)-3} more"

        open_now = r.get("is_open_now")
        open_str = "[green]✓ Open[/green]" if open_now is True else "[red]✗ Closed[/red]" if open_now is False else "[yellow]?[/yellow]"

        delivery = r.get("delivery_available")
        delivery_str = "[green]✓ Yes[/green]" if delivery is True else "[red]✗ No[/red]" if delivery is False else "[yellow]?[/yellow]"

        dine_in = r.get("dine_in")
        dine_str = "[green]✓ Yes[/green]" if dine_in is True else "[red]✗ No[/red]" if dine_in is False else "[yellow]?[/yellow]"

        rating = r.get("rating", "N/A")
        rating_str = f"⭐ {rating}" if rating != "N/A" else "N/A"

        table.add_row(
            str(i),
            r.get("name", "Unknown"),
            rating_str,
            open_str,
            delivery_str,
            dine_str,
            biryani_str or "[dim]Not specified[/dim]",
            r.get("price_range", "N/A"),
        )

    console.print(table)


def display_detailed_view(restaurant: dict, index: int):
    """Show full details for a single restaurant."""
    name = restaurant.get("name", "Unknown Restaurant")
    hours = restaurant.get("opening_hours", [])
    biryani_types = restaurant.get("biryani_types", [])
    ai_summary = restaurant.get("ai_summary", "")

    content = []
    content.append(f"[bold yellow]📍 Address:[/bold yellow] {restaurant.get('address', 'N/A')}")
    content.append(f"[bold yellow]📞 Phone:[/bold yellow]   {restaurant.get('phone', 'N/A')}")
    content.append(f"[bold yellow]⭐ Rating:[/bold yellow]  {restaurant.get('rating', 'N/A')} ({restaurant.get('total_reviews', '0')} reviews)")
    content.append(f"[bold yellow]💰 Price:[/bold yellow]   {restaurant.get('price_range', 'N/A')}")
    content.append("")

    content.append("[bold cyan]⏰ Opening Hours:[/bold cyan]")
    if hours:
        for h in hours:
            content.append(f"   {h}")
    else:
        content.append("   Not available")

    content.append("")
    content.append("[bold cyan]🍛 Biryani Types Available:[/bold cyan]")
    if biryani_types:
        for bt in biryani_types:
            content.append(f"   • {bt}")
    else:
        content.append("   Not specified")

    content.append("")
    content.append("[bold cyan]🚀 Service Options:[/bold cyan]")
    content.append(f"   Delivery:  {'✅ Yes' if restaurant.get('delivery_available') else '❌ No'}")
    content.append(f"   Dine-In:   {'✅ Yes' if restaurant.get('dine_in') else '❌ No'}")
    content.append(f"   Takeout:   {'✅ Yes' if restaurant.get('takeout') else '❌ No'}")

    if ai_summary:
        content.append("")
        content.append(f"[bold cyan]🤖 AI Summary:[/bold cyan]")
        content.append(f"   {ai_summary}")

    if restaurant.get("maps_url"):
        content.append("")
        content.append(f"[bold cyan]🗺️  Maps URL:[/bold cyan] {restaurant.get('maps_url')}")

    console.print(Panel("\n".join(content), title=f"[bold magenta]#{index} {name}[/bold magenta]", border_style="yellow"))


def run_agent(
    location: str = None,
    lat: float = None,
    lng: float = None,
    radius: int = 5000,
    max_results: int = 20,
    output_format: str = "both",
    use_ai_extraction: bool = True,
    headless: bool = True,
):
    print_banner()

    console.print(f"\n[bold]📍 Target Location:[/bold] {location or f'{lat}, {lng}'}")
    console.print(f"[bold]📏 Search Radius:[/bold]  {radius}m")
    console.print(f"[bold]🔢 Max Results:[/bold]    {max_results}")
    console.print(f"[bold]🤖 AI Extraction:[/bold]  {'Enabled' if use_ai_extraction else 'Disabled'}")
    console.print()

    # ── Step 1: Scrape Google Maps ──────────────────────────────────────────
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("🗺️  Searching Google Maps for biryani restaurants...", total=None)

        scraper = GoogleMapsScraper(headless=headless)
        raw_data = scraper.search_biryani_restaurants(
            location=location, lat=lat, lng=lng, radius=radius, max_results=max_results
        )
        progress.update(task, description=f"[green]✅ Found {len(raw_data)} restaurants![/green]", completed=True, total=1)

    if not raw_data:
        console.print("[red]❌ No restaurants found. Try a different location or increase radius.[/red]")
        return []

    # ── Step 2: AI Extraction ───────────────────────────────────────────────
    if use_ai_extraction:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("🤖 Running AI extraction on each restaurant...", total=len(raw_data))
            extractor = BiryaniDataExtractor()
            enriched = []
            for restaurant in raw_data:
                enriched_r = extractor.extract(restaurant)
                enriched.append(enriched_r)
                progress.advance(task)
            restaurants = enriched
    else:
        restaurants = raw_data

    # ── Step 3: Display Results ─────────────────────────────────────────────
    console.print()
    display_results_table(restaurants)

    console.print("\n[bold yellow]📋 Detailed View:[/bold yellow]")
    for i, r in enumerate(restaurants, 1):
        display_detailed_view(r, i)

    # ── Step 4: Save Results ────────────────────────────────────────────────
    console.print("\n[bold yellow]💾 Saving Results...[/bold yellow]")
    save_results(restaurants, output_format)

    console.print(f"\n[bold green]🎉 Done! Scraped {len(restaurants)} biryani restaurants.[/bold green]")
    return restaurants


def main():
    parser = argparse.ArgumentParser(
        description="🍛 Biryani Hunter AI Agent — Scrape Google Maps for biryani restaurants",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python agent.py --location "Hyderabad, Sindh, Pakistan"
  python agent.py --location "Karachi, Pakistan" --radius 3000 --max 15
  python agent.py --lat 25.3960 --lng 68.3578 --radius 5000
  python agent.py --location "Lahore" --no-ai --output csv
        """,
    )
    parser.add_argument("--location", "-l", type=str, help="City or address to search near (e.g. 'Hyderabad, Pakistan')")
    parser.add_argument("--lat", type=float, help="Latitude coordinate")
    parser.add_argument("--lng", type=float, help="Longitude coordinate")
    parser.add_argument("--radius", "-r", type=int, default=5000, help="Search radius in meters (default: 5000)")
    parser.add_argument("--max", "-m", type=int, default=20, dest="max_results", help="Max restaurants to scrape (default: 20)")
    parser.add_argument("--output", "-o", choices=["json", "csv", "both"], default="both", help="Output format (default: both)")
    parser.add_argument("--no-ai", action="store_true", help="Disable AI extraction (faster, less accurate)")
    parser.add_argument("--visible", action="store_true", help="Show browser window (non-headless mode)")

    args = parser.parse_args()

    if not args.location and not (args.lat and args.lng):
        console.print("[yellow]⚠  No location specified. Defaulting to Hyderabad, Sindh, Pakistan[/yellow]")
        args.location = "Hyderabad, Sindh, Pakistan"

    run_agent(
        location=args.location,
        lat=args.lat,
        lng=args.lng,
        radius=args.radius,
        max_results=args.max_results,
        output_format=args.output,
        use_ai_extraction=not args.no_ai,
        headless=not args.visible,
    )


if __name__ == "__main__":
    main()