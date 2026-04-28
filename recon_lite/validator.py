"""
Target validation and DNS resolution.

This is the first stage of the Recon-Lite pipeline.  It takes the raw
string the user typed on the command line and turns it into a validated
``Target`` dataclass that every downstream module can rely on.

Why a separate module?
    Validation logic is tricky (IPv4 regex, DNS errors, edge cases).
    Isolating it means we can unit-test every weird input without
    touching networking code.
"""

from __future__ import annotations

import re
import socket

from .models import Target

# Matches a valid IPv4 address (four octets, 0-255 each).
_IPV4_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}"
    r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$"
)

# Matches a plausible domain name (letters, digits, hyphens, dots).
# This is intentionally permissive — DNS resolution is the real check.
_DOMAIN_PATTERN = re.compile(
    r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,}$"
)


def validate_target(raw: str) -> Target:
    """
    Validate and resolve a user-supplied target string.

    Parameters
    ----------
    raw : str
        A domain name (e.g. ``"example.com"``) or IPv4 address
        (e.g. ``"93.184.216.34"``).

    Returns
    -------
    Target
        A fully resolved target ready for scanning.

    Raises
    ------
    ValueError
        If the input is empty, malformed, or cannot be resolved.
    """
    raw = raw.strip()

    if not raw:
        raise ValueError(
            "Target cannot be empty.  "
            "Provide a domain name (example.com) or IP address (93.184.216.34)."
        )

    # ── Direct IP address ────────────────────────────────────────────
    if _IPV4_PATTERN.match(raw):
        return Target(
            raw_input=raw,
            ip_address=raw,
            hostname=None,
            is_domain=False,
        )

    # ── Domain name ──────────────────────────────────────────────────
    if _DOMAIN_PATTERN.match(raw):
        try:
            ip = socket.gethostbyname(raw)
        except socket.gaierror:
            raise ValueError(
                f"Could not resolve domain '{raw}'.  "
                "Check the spelling or your internet connection."
            )
        return Target(
            raw_input=raw,
            ip_address=ip,
            hostname=raw,
            is_domain=True,
        )

    # ── Neither ──────────────────────────────────────────────────────
    raise ValueError(
        f"'{raw}' does not look like a valid domain or IP address.  "
        "Examples: example.com, 192.168.1.10"
    )
