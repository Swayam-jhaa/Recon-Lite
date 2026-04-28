"""
Data models for Recon-Lite.

Every module in the pipeline communicates through these dataclasses.
Using typed dataclasses instead of raw dicts gives us:

  1. Auto-generated __init__, __repr__, and __eq__
  2. IDE auto-complete and type checking
  3. Self-documenting field names
  4. Easy serialisation via dataclasses.asdict()
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Target:
    """Represents a validated scan target."""

    raw_input: str
    """What the user originally typed (e.g. 'example.com' or '93.184.216.34')."""

    ip_address: str
    """The resolved IPv4 address."""

    hostname: str | None = None
    """The original domain name, if the input was a domain."""

    is_domain: bool = False
    """True when the user supplied a domain rather than a raw IP."""


@dataclass
class PortResult:
    """Result of scanning a single port."""

    port: int
    """The TCP port number that was probed."""

    state: str
    """One of: 'open', 'closed', 'timeout', 'error'."""

    service_name: str = "unknown"
    """Human-readable service guess (e.g. 'HTTP', 'SSH')."""

    is_web: bool = False
    """True if this port is likely serving HTTP/HTTPS."""


@dataclass
class HttpResult:
    """Result of sending a single HTTP request."""

    port: int
    """The port the request was sent to."""

    url: str
    """The full URL that was requested."""

    method: str
    """HTTP method used — 'GET' or 'POST'."""

    status_code: int | None = None
    """HTTP status code, or None if the request failed."""

    headers: dict = field(default_factory=dict)
    """Response headers as a flat dictionary."""

    content_type: str | None = None
    """Value of the Content-Type header, if present."""

    response_time_ms: float = 0.0
    """Round-trip time in milliseconds."""

    error: str | None = None
    """Error message if the request failed, otherwise None."""


@dataclass
class HeaderObservation:
    """An educational observation about one HTTP response header."""

    header: str
    """The header name (e.g. 'X-Frame-Options')."""

    present: bool
    """Whether the header was found in the response."""

    value: str | None = None
    """The header's value, if present."""

    note: str = ""
    """A beginner-friendly explanation of what this means."""


@dataclass
class ScanReport:
    """
    Aggregated results of an entire Recon-Lite scan.

    This is the final data structure that gets printed to the CLI
    and optionally exported to JSON.
    """

    target: Target
    """The validated target that was scanned."""

    port_results: list[PortResult] = field(default_factory=list)
    """Results from the port scanning phase."""

    http_results: list[HttpResult] = field(default_factory=list)
    """Results from the HTTP inspection phase."""

    header_observations: list[HeaderObservation] = field(default_factory=list)
    """Educational header analysis observations."""

    scan_duration: float = 0.0
    """Total wall-clock time for the scan, in seconds."""

    timestamp: str = ""
    """ISO-8601 timestamp of when the scan started."""
