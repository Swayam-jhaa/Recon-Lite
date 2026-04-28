"""
Rich CLI output and JSON export.

Fifth stage of the pipeline.  Takes the completed ``ScanReport`` and
renders it as a polished terminal display using the ``rich`` library,
or exports it as structured JSON.

Why ``rich``?
    ``rich`` turns a few function calls into professional-grade terminal
    output: coloured tables, panels, progress spinners, and text
    styling.  For a portfolio project, this is the difference between
    "student homework" and "this person ships quality tools."
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

# On Windows, the legacy console often uses cp1252 which can't handle 
# the box-drawing characters and emojis in the banner.
if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, IOError):
        pass

from . import __version__
from .models import (
    HeaderObservation,
    HttpResult,
    PortResult,
    ScanReport,
    Target,
)

console = Console()

# ── Colour Constants ─────────────────────────────────────────────────

_STATE_COLOURS = {
    "open":    "bold green",
    "closed":  "dim red",
    "timeout": "yellow",
    "error":   "bold red",
}

_STATUS_COLOURS = {
    2: "green",   # 2xx
    3: "cyan",    # 3xx
    4: "yellow",  # 4xx
    5: "red",     # 5xx
}


# ── Banner ───────────────────────────────────────────────────────────

def print_banner() -> None:
    """Print the Recon-Lite branded banner."""
    banner_text = Text()
    banner_text.append("╔══════════════════════════════════════════╗\n", style="bold cyan")
    banner_text.append("║", style="bold cyan")
    banner_text.append("          ⚡ RECON-LITE ⚡               ", style="bold white")
    banner_text.append("║\n", style="bold cyan")
    banner_text.append("║", style="bold cyan")
    banner_text.append(f"     Port Scanner + HTTP Inspector       ", style="dim white")
    banner_text.append("║\n", style="bold cyan")
    banner_text.append("║", style="bold cyan")
    banner_text.append(f"              v{__version__}                      ", style="dim cyan")
    banner_text.append("║\n", style="bold cyan")
    banner_text.append("╚══════════════════════════════════════════╝", style="bold cyan")

    console.print()
    console.print(banner_text)
    console.print()


# ── Target Info ──────────────────────────────────────────────────────

def print_target_info(target: Target) -> None:
    """Display the resolved target in a panel."""
    lines = [f"[bold]Input:[/]   {target.raw_input}"]
    if target.is_domain:
        lines.append(f"[bold]Host:[/]    {target.hostname}")
    lines.append(f"[bold]IP:[/]      {target.ip_address}")

    panel = Panel(
        "\n".join(lines),
        title="[bold cyan]🎯 Target[/]",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(0, 2),
    )
    console.print(panel)
    console.print()


# ── Port Results ─────────────────────────────────────────────────────

def print_port_results(results: list[PortResult]) -> None:
    """Render port scan results as a colour-coded table."""
    table = Table(
        title="[bold cyan]🔍 Port Scan Results[/]",
        box=box.ROUNDED,
        show_lines=False,
        padding=(0, 1),
    )
    table.add_column("Port", style="bold", justify="right", width=7)
    table.add_column("State", justify="center", width=10)
    table.add_column("Service", width=12)
    table.add_column("Web", justify="center", width=5)

    for r in results:
        state_style = _STATE_COLOURS.get(r.state, "white")
        web_icon = "🌐" if r.is_web and r.state == "open" else "—"

        table.add_row(
            str(r.port),
            Text(r.state.upper(), style=state_style),
            r.service_name,
            web_icon,
        )

    console.print(table)
    console.print()


# ── HTTP Results ─────────────────────────────────────────────────────

def print_http_results(results: list[HttpResult]) -> None:
    """Render HTTP inspection results as panels."""
    if not results:
        console.print("[dim]No web services detected — HTTP inspection skipped.[/]\n")
        return

    console.print("[bold cyan]🌐 HTTP Inspection Results[/]\n")

    for r in results:
        if r.error:
            content = f"[bold red]Error:[/] {r.error}"
        else:
            # Colour the status code by category.
            status_cat = (r.status_code or 0) // 100
            status_style = _STATUS_COLOURS.get(status_cat, "white")
            status_text = f"[{status_style}]{r.status_code}[/{status_style}]"

            lines = [
                f"[bold]Status:[/]        {status_text}",
                f"[bold]Content-Type:[/]  {r.content_type or 'N/A'}",
                f"[bold]Response Time:[/] {r.response_time_ms:.0f} ms",
            ]
            content = "\n".join(lines)

        method_colour = "green" if r.method == "GET" else "magenta"
        title = f"[bold {method_colour}]{r.method}[/] {r.url}"

        console.print(Panel(
            content,
            title=title,
            border_style="blue",
            box=box.ROUNDED,
            padding=(0, 2),
        ))

    console.print()


# ── Header Observations ─────────────────────────────────────────────

def print_header_observations(observations: list[HeaderObservation]) -> None:
    """Render security header observations as a table with notes."""
    if not observations:
        return

    table = Table(
        title="[bold cyan]🛡️  Security Header Observations[/]",
        box=box.ROUNDED,
        show_lines=True,
        padding=(0, 1),
    )
    table.add_column("Header", style="bold", width=28)
    table.add_column("Status", justify="center", width=10)
    table.add_column("Value", width=24, overflow="fold")
    table.add_column("Observation", width=50, overflow="fold")

    for obs in observations:
        if obs.present:
            status = Text("✅ SET", style="green")
        else:
            status = Text("❌ MISSING", style="yellow")

        table.add_row(
            obs.header,
            status,
            obs.value or "—",
            Text(obs.note, style="dim"),
        )

    console.print(table)
    console.print()


# ── Summary ──────────────────────────────────────────────────────────

def print_summary(report: ScanReport) -> None:
    """Print a final summary panel with scan statistics."""
    open_ports = sum(1 for r in report.port_results if r.state == "open")
    total_ports = len(report.port_results)
    web_services = sum(
        1 for r in report.port_results if r.is_web and r.state == "open"
    )
    http_ok = sum(
        1 for r in report.http_results if r.error is None
    )
    http_total = len(report.http_results)

    lines = [
        f"[bold]Scan completed in:[/]  {report.scan_duration:.2f}s",
        f"[bold]Ports scanned:[/]      {total_ports}",
        f"[bold]Open ports:[/]         [green]{open_ports}[/]",
        f"[bold]Web services:[/]       {web_services}",
        f"[bold]HTTP requests:[/]      {http_ok}/{http_total} successful",
        f"[bold]Timestamp:[/]          {report.timestamp}",
    ]

    console.print(Panel(
        "\n".join(lines),
        title="[bold cyan]📊 Scan Summary[/]",
        border_style="cyan",
        box=box.DOUBLE,
        padding=(0, 2),
    ))
    console.print()


# ── JSON Export ──────────────────────────────────────────────────────

def export_json(report: ScanReport, filepath: str) -> None:
    """
    Export the scan report to a JSON file.

    Uses ``dataclasses.asdict()`` for clean serialisation.
    """
    path = Path(filepath)
    data = asdict(report)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    console.print(
        f"[bold green]✅ Report saved to:[/] {path.resolve()}\n"
    )
