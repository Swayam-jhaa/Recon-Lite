# Extending Recon-Lite

This guide shows you how to modify and extend Recon-Lite. Every extension follows the same pattern: update `constants.py`, modify the relevant module, and (optionally) add tests.

---

## Adding New Ports to Scan

**File:** `recon_lite/constants.py`

To add port 3306 (MySQL) and 5432 (PostgreSQL) to the default scan:

```python
# Before
DEFAULT_PORTS: list[int] = [21, 22, 80, 443]

# After
DEFAULT_PORTS: list[int] = [21, 22, 80, 443, 3306, 5432]
```

To add them as extended ports instead:

```python
EXTENDED_PORTS: list[int] = [8080, 8000, 3000, 8443, 3306, 5432]
```

Make sure to add service name mappings too:

```python
SERVICE_MAP: dict[int, str] = {
    ...
    3306: "MySQL",
    5432: "PostgreSQL",
}
```

---

## Adding New Security Headers to Check

**Files:** `recon_lite/constants.py`

Add a new entry to `SECURITY_HEADERS`:

```python
SECURITY_HEADERS: dict[str, dict[str, str]] = {
    ...
    "X-Content-Type-Options": {
        "present": "X-Content-Type-Options is set — this prevents the browser from "
                   "MIME-sniffing the Content-Type, reducing the risk of drive-by downloads.",
        "absent":  "X-Content-Type-Options is missing — the browser may attempt to "
                   "guess the content type, which could lead to security issues.",
    },
    "Referrer-Policy": {
        "present": "Referrer-Policy is configured — this controls how much referrer "
                   "information is sent with outgoing requests.",
        "absent":  "Referrer-Policy is not set — the browser will use its default "
                   "referrer behaviour, which may leak URL information.",
    },
}
```

That's it. The `header_analyzer.py` module iterates over `SECURITY_HEADERS` dynamically, so new headers are automatically checked without changing any code in the analyzer.

---

## Adding a New Output Format (e.g. CSV)

**File:** `recon_lite/reporter.py`

Add a new export function:

```python
import csv

def export_csv(report: ScanReport, filepath: str) -> None:
    """Export port scan results to a CSV file."""
    path = Path(filepath)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Port", "State", "Service", "Is Web"])

        for r in report.port_results:
            writer.writerow([r.port, r.state, r.service_name, r.is_web])

    console.print(f"[bold green]✅ CSV saved to:[/] {path.resolve()}\n")
```

Then wire it into `__main__.py`:

```python
# In _build_parser(), add:
parser.add_argument(
    "--csv",
    type=str,
    default=None,
    help="Save port results to a CSV file",
)

# In main(), after the JSON export:
if args.csv:
    export_csv(report, args.csv)
```

---

## Adding New HTTP Methods (e.g. HEAD, PUT)

**File:** `recon_lite/http_inspector.py`

In the `inspect_http()` function, add calls for the new method:

```python
for port_result in web_ports:
    if port_result.state != "open":
        continue

    url = _build_url(target, port_result.port)

    results.append(_send_request(url, "GET", port_result.port, timeout))
    results.append(_send_request(url, "POST", port_result.port, timeout))
    results.append(_send_request(url, "HEAD", port_result.port, timeout))  # New
```

Then update `_send_request()` to handle the new method:

```python
def _send_request(url, method, port, timeout):
    ...
    if method == "GET":
        resp = requests.get(url, ...)
    elif method == "POST":
        resp = requests.post(url, json=POST_PAYLOAD, ...)
    elif method == "HEAD":
        resp = requests.head(url, ...)
    ...
```

---

## Adding Banner Grabbing

Banner grabbing reads the initial data a service sends when you connect — often revealing software versions.

**New file:** `recon_lite/banner_grabber.py`

```python
"""
Banner grabbing for non-web services.

Connects to open ports and reads the initial bytes the service sends,
which often contain version information (e.g. "SSH-2.0-OpenSSH_8.9").
"""

from __future__ import annotations

import socket
from dataclasses import dataclass

from .constants import PORT_TIMEOUT


@dataclass
class BannerResult:
    port: int
    banner: str | None
    error: str | None = None


def grab_banners(
    ip_address: str,
    ports: list[int],
    timeout: float = PORT_TIMEOUT,
) -> list[BannerResult]:
    """Grab banners from a list of open ports."""
    results = []
    for port in ports:
        results.append(_grab_single_banner(ip_address, port, timeout))
    return results


def _grab_single_banner(
    ip_address: str, port: int, timeout: float
) -> BannerResult:
    """Connect to a port and read whatever the service sends first."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            sock.connect((ip_address, port))
            banner = sock.recv(1024).decode("utf-8", errors="replace").strip()
            return BannerResult(port=port, banner=banner or None)
    except Exception as exc:
        return BannerResult(port=port, banner=None, error=str(exc))
```

Then insert it into the pipeline in `__main__.py`, between port scanning and HTTP inspection.

---

## Adding Subdomain Discovery

This is a larger feature that adds a new pipeline stage.

**New file:** `recon_lite/subdomain_finder.py`

The simplest approach is DNS brute-force with a wordlist:

```python
"""Subdomain discovery via DNS brute-force."""

import socket
from concurrent.futures import ThreadPoolExecutor

COMMON_SUBDOMAINS = [
    "www", "mail", "ftp", "admin", "api", "dev", "staging",
    "blog", "shop", "app", "cdn", "test", "beta",
]


def find_subdomains(domain: str) -> list[str]:
    """Try common subdomains and return those that resolve."""
    found = []

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {
            pool.submit(_try_subdomain, f"{sub}.{domain}"): sub
            for sub in COMMON_SUBDOMAINS
        }
        for future in futures:
            result = future.result()
            if result:
                found.append(result)

    return sorted(found)


def _try_subdomain(full_domain: str) -> str | None:
    try:
        socket.gethostbyname(full_domain)
        return full_domain
    except socket.gaierror:
        return None
```

This could run before port scanning, feeding discovered subdomains into the scan pipeline.

---

## General Extension Pattern

For any new feature:

1. **Define the data model** in `models.py` (new dataclass)
2. **Add constants** in `constants.py` (config values, default lists)
3. **Create the module** (new `.py` file with a single public function)
4. **Wire it into the pipeline** in `__main__.py`
5. **Add display logic** in `reporter.py`
6. **Write tests** in `tests/`
7. **Update documentation** in `docs/`
