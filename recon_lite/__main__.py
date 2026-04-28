"""
Recon-Lite — CLI entry point and pipeline orchestrator.

This module wires every stage together:

    1. Parse CLI arguments
    2. Validate the target
    3. Scan ports
    4. Inspect HTTP on web ports
    5. Analyse security headers
    6. Print results and optionally export JSON

Usage
-----
    python -m recon_lite example.com
    python -m recon_lite 192.168.1.1 --extended --output report.json --verbose
"""

from __future__ import annotations

import argparse
import sys
import time
import warnings
from datetime import datetime, timezone

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import __version__
from .constants import DEFAULT_PORTS, EXTENDED_PORTS
from .header_analyzer import analyze_headers
from .http_inspector import inspect_http
from .models import ScanReport
from .reporter import (
    console,
    export_json,
    print_banner,
    print_header_observations,
    print_http_results,
    print_port_results,
    print_summary,
    print_target_info,
)
from .scanner import scan_ports
from .validator import validate_target


def _build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for Recon-Lite."""
    parser = argparse.ArgumentParser(
        prog="recon-lite",
        description=(
            "Recon-Lite — A beginner-friendly CLI tool combining "
            "port scanning with HTTP request inspection."
        ),
        epilog="Example: python -m recon_lite example.com --extended -o report.json",
    )

    parser.add_argument(
        "target",
        help="Target domain name (example.com) or IP address (93.184.216.34)",
    )
    parser.add_argument(
        "--ports", "-p",
        type=str,
        default=None,
        help="Comma-separated list of ports to scan (e.g. 80,443,8080)",
    )
    parser.add_argument(
        "--extended", "-e",
        action="store_true",
        help="Include extended ports: 8080, 8000, 3000, 8443",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Save results to a JSON file (e.g. report.json)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show additional details during the scan",
    )
    parser.add_argument(
        "--version", "-V",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    return parser


def _parse_ports(ports_str: str) -> list[int]:
    """Parse a comma-separated port string into a list of integers."""
    ports = []
    for part in ports_str.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            port = int(part)
            if not (1 <= port <= 65535):
                console.print(
                    f"[yellow]⚠ Skipping invalid port {port} "
                    f"(must be 1-65535)[/]"
                )
                continue
            ports.append(port)
        except ValueError:
            console.print(
                f"[yellow]⚠ Skipping non-numeric port '{part}'[/]"
            )
    return ports


def main() -> None:
    """Run the Recon-Lite pipeline."""
    # Suppress the urllib3 InsecureRequestWarning that fires when
    # we use verify=False for HTTPS recon.
    warnings.filterwarnings(
        "ignore", message="Unverified HTTPS request"
    )

    parser = _build_parser()
    args = parser.parse_args()

    # ── Banner ───────────────────────────────────────────────────────
    print_banner()

    # ── Determine port list ──────────────────────────────────────────
    if args.ports:
        ports = _parse_ports(args.ports)
        if not ports:
            console.print("[bold red]Error:[/] No valid ports provided.")
            sys.exit(1)
    else:
        ports = list(DEFAULT_PORTS)
        if args.extended:
            ports.extend(EXTENDED_PORTS)

    # ── Validate target ──────────────────────────────────────────────
    try:
        target = validate_target(args.target)
    except ValueError as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        sys.exit(1)

    print_target_info(target)

    # ── Start timing ─────────────────────────────────────────────────
    scan_start = time.monotonic()
    timestamp = datetime.now(timezone.utc).isoformat()

    # ── Port scan ────────────────────────────────────────────────────
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]Scanning {task.description}...[/]"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task(
            f"{len(ports)} ports on {target.ip_address}", total=None
        )
        port_results = scan_ports(target.ip_address, ports)
        progress.update(task, completed=True)

    print_port_results(port_results)

    # ── HTTP inspection ──────────────────────────────────────────────
    web_ports = [r for r in port_results if r.is_web and r.state == "open"]

    if web_ports:
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold cyan]Inspecting HTTP services...[/]"),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task("HTTP", total=None)
            http_results = inspect_http(target, web_ports)
            progress.update(task, completed=True)
    else:
        http_results = []
        if args.verbose:
            console.print(
                "[dim]No open web ports found — skipping HTTP inspection.[/]\n"
            )

    print_http_results(http_results)

    # ── Header analysis ──────────────────────────────────────────────
    header_observations = analyze_headers(http_results)
    print_header_observations(header_observations)

    # ── Build report ─────────────────────────────────────────────────
    scan_duration = time.monotonic() - scan_start

    report = ScanReport(
        target=target,
        port_results=port_results,
        http_results=http_results,
        header_observations=header_observations,
        scan_duration=scan_duration,
        timestamp=timestamp,
    )

    # ── Summary ──────────────────────────────────────────────────────
    print_summary(report)

    # ── JSON export ──────────────────────────────────────────────────
    if args.output:
        export_json(report, args.output)


if __name__ == "__main__":
    main()
