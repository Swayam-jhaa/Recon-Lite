"""
HTTP request inspector.

Third stage of the pipeline.  For every port that the scanner flagged
as ``is_web=True``, this module sends an HTTP GET and POST request and
captures the response metadata.

Why ``requests`` instead of ``urllib``?
    The ``requests`` library provides a dramatically cleaner API for
    setting timeouts, reading headers, handling redirects, and
    capturing timing — all things we need here.  ``urllib`` can do it,
    but the code would be 3× longer and harder to follow.
"""

from __future__ import annotations

import requests

from .constants import HTTP_TIMEOUT, HTTPS_PORTS, POST_PAYLOAD, USER_AGENT
from .models import HttpResult, PortResult, Target


def inspect_http(
    target: Target,
    web_ports: list[PortResult],
    timeout: float = HTTP_TIMEOUT,
) -> list[HttpResult]:
    """
    Send GET and POST requests to every open web port.

    Parameters
    ----------
    target : Target
        The validated scan target.
    web_ports : list[PortResult]
        Port results where ``is_web`` is True and ``state`` is 'open'.
    timeout : float
        Seconds to wait for each HTTP response.

    Returns
    -------
    list[HttpResult]
        Two results per port (one GET, one POST), sorted by port then
        method.
    """
    results: list[HttpResult] = []

    for port_result in web_ports:
        if port_result.state != "open":
            continue

        url = _build_url(target, port_result.port)

        results.append(_send_request(url, "GET", port_result.port, timeout))
        results.append(_send_request(url, "POST", port_result.port, timeout))

    return results


def _build_url(target: Target, port: int) -> str:
    """
    Construct the base URL for a given port.

    Uses ``https://`` for ports in ``HTTPS_PORTS``, ``http://`` otherwise.
    The host is the domain name when available (so TLS SNI works),
    falling back to the raw IP.
    """
    scheme = "https" if port in HTTPS_PORTS else "http"
    host = target.hostname or target.ip_address

    # Omit the port from the URL when it's the default for the scheme.
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        return f"{scheme}://{host}/"
    return f"{scheme}://{host}:{port}/"


def _send_request(
    url: str,
    method: str,
    port: int,
    timeout: float,
) -> HttpResult:
    """
    Send a single HTTP request and capture the response.

    This function is designed to **never raise**.  Network errors,
    timeouts, and TLS failures are all captured in ``HttpResult.error``
    so the pipeline keeps running.
    """
    headers_to_send = {"User-Agent": USER_AGENT}

    try:
        if method == "GET":
            resp = requests.get(
                url,
                headers=headers_to_send,
                timeout=timeout,
                verify=False,  # Accept self-signed certs for recon
                allow_redirects=True,
            )
        else:
            resp = requests.post(
                url,
                json=POST_PAYLOAD,
                headers=headers_to_send,
                timeout=timeout,
                verify=False,
                allow_redirects=True,
            )

        return HttpResult(
            port=port,
            url=url,
            method=method,
            status_code=resp.status_code,
            headers=dict(resp.headers),
            content_type=resp.headers.get("Content-Type"),
            response_time_ms=resp.elapsed.total_seconds() * 1000,
            error=None,
        )

    except requests.exceptions.ConnectTimeout:
        error_msg = f"Connection timed out after {timeout}s"
    except requests.exceptions.SSLError as exc:
        error_msg = f"TLS/SSL error: {exc}"
    except requests.exceptions.ConnectionError as exc:
        error_msg = f"Connection failed: {exc}"
    except requests.exceptions.RequestException as exc:
        error_msg = f"Request failed: {exc}"

    return HttpResult(
        port=port,
        url=url,
        method=method,
        error=error_msg,
    )
