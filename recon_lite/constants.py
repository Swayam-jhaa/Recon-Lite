"""
Central configuration for Recon-Lite.

All tunable values live here so that every module draws from a single
source of truth.  This makes the tool easy to extend — adding a new
port to scan or a new header to check is a one-line edit in this file.
"""

# ── Port Lists ───────────────────────────────────────────────────────

DEFAULT_PORTS: list[int] = [21, 22, 80, 443]
"""The minimal set of ports scanned by default."""

EXTENDED_PORTS: list[int] = [8080, 8000, 3000, 8443]
"""Additional ports included when the user passes --extended."""

# ── Port Classification ─────────────────────────────────────────────

WEB_PORTS: set[int] = {80, 443, 8080, 8000, 3000, 8443}
"""Ports that are likely to serve HTTP/HTTPS content."""

HTTPS_PORTS: set[int] = {443, 8443}
"""Ports where we should use https:// instead of http://."""

# ── Service Name Map ─────────────────────────────────────────────────

SERVICE_MAP: dict[int, str] = {
    21:   "FTP",
    22:   "SSH",
    25:   "SMTP",
    53:   "DNS",
    80:   "HTTP",
    110:  "POP3",
    143:  "IMAP",
    443:  "HTTPS",
    993:  "IMAPS",
    995:  "POP3S",
    3000: "HTTP-Alt",
    3306: "MySQL",
    5432: "PostgreSQL",
    6379: "Redis",
    8000: "HTTP-Alt",
    8080: "HTTP-Proxy",
    8443: "HTTPS-Alt",
    27017: "MongoDB",
}
"""Maps well-known port numbers to human-readable service names."""

# ── Timeout Configuration ────────────────────────────────────────────

PORT_TIMEOUT: float = 1.5
"""Seconds to wait for a TCP connection on each port."""

HTTP_TIMEOUT: float = 5.0
"""Seconds to wait for an HTTP response."""

# ── Concurrency ──────────────────────────────────────────────────────

MAX_WORKERS: int = 10
"""Maximum threads used for parallel port scanning."""

# ── HTTP Inspection ──────────────────────────────────────────────────

POST_PAYLOAD: dict = {"test": "recon-lite"}
"""Sample JSON body sent with POST requests."""

USER_AGENT: str = "Recon-Lite/1.0 (Educational Security Scanner)"
"""User-Agent header sent with every HTTP request."""

# ── Security Headers ─────────────────────────────────────────────────

SECURITY_HEADERS: dict[str, dict[str, str]] = {
    "Server": {
        "present": "Server header reveals the web server software and version. "
                   "Attackers use this for targeted exploits.",
        "absent":  "Server header is hidden — the server software is not disclosed.",
    },
    "Content-Type": {
        "present": "Content-Type is set, telling the browser how to interpret the response body.",
        "absent":  "Content-Type is missing — the browser may try to guess the content type, "
                   "which can lead to MIME-sniffing attacks.",
    },
    "Set-Cookie": {
        "present": "Cookies are being set. Check for Secure, HttpOnly, and SameSite flags "
                   "to understand the session security posture.",
        "absent":  "No cookies are set in this response.",
    },
    "X-Frame-Options": {
        "present": "X-Frame-Options is set — this helps prevent clickjacking attacks "
                   "by controlling whether the page can be embedded in iframes.",
        "absent":  "X-Frame-Options is missing — the page may be embeddable in iframes, "
                   "which could enable clickjacking.",
    },
    "Content-Security-Policy": {
        "present": "A Content Security Policy is configured — this restricts which resources "
                   "the browser can load, reducing XSS risk.",
        "absent":  "No Content Security Policy is set — the browser has no restrictions on "
                   "loading external resources.",
    },
    "Strict-Transport-Security": {
        "present": "HSTS is enabled — the server enforces HTTPS connections, preventing "
                   "protocol downgrade attacks.",
        "absent":  "HSTS is not set — connections could potentially be downgraded from "
                   "HTTPS to HTTP by a man-in-the-middle.",
    },
}
"""
Security-relevant HTTP headers to inspect, with educational notes
for both present and absent cases.

These are *observations*, not vulnerability claims.
"""
