"""
Security header analysis.

Fourth stage of the pipeline.  Examines the response headers collected
by ``http_inspector`` and produces educational observations about the
presence or absence of security-relevant headers.

Important design note
---------------------
This module **never claims vulnerabilities**.  It only reports
*observations* — "this header is present/absent, and here is what that
generally means."  The PRD explicitly forbids vulnerability claims.
"""

from __future__ import annotations

from .constants import SECURITY_HEADERS
from .models import HeaderObservation, HttpResult


def analyze_headers(
    http_results: list[HttpResult],
) -> list[HeaderObservation]:
    """
    Inspect HTTP response headers and generate educational observations.

    Only GET responses are analyzed (POST responses typically mirror the
    same header configuration, and duplicating observations would add
    noise without value).

    Parameters
    ----------
    http_results : list[HttpResult]
        The HTTP inspection results from the previous pipeline stage.

    Returns
    -------
    list[HeaderObservation]
        One observation per security header per unique URL.
    """
    observations: list[HeaderObservation] = []
    seen_urls: set[str] = set()

    for result in http_results:
        # Only analyze GET responses to avoid duplicate observations.
        if result.method != "GET":
            continue

        # Skip failed requests — there are no headers to inspect.
        if result.error is not None:
            continue

        # Skip URLs we have already analyzed (e.g. if redirects
        # converge to the same endpoint).
        if result.url in seen_urls:
            continue
        seen_urls.add(result.url)

        for header_name, notes in SECURITY_HEADERS.items():
            value = result.headers.get(header_name)

            # Header names are case-insensitive in HTTP.  The
            # ``requests`` library normalises them, but let's be safe.
            if value is None:
                # Try a case-insensitive lookup.
                for key, val in result.headers.items():
                    if key.lower() == header_name.lower():
                        value = val
                        break

            present = value is not None
            note = notes["present"] if present else notes["absent"]

            observations.append(
                HeaderObservation(
                    header=header_name,
                    present=present,
                    value=value,
                    note=note,
                )
            )

    return observations
