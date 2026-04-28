"""
Threaded TCP port scanner.

This is the second stage of the pipeline.  It takes a ``Target`` and a
list of port numbers, probes each one in parallel using a thread pool,
and returns a list of ``PortResult`` objects.

How scanning works at the OS level
-----------------------------------
We call ``socket.connect_ex()``, which attempts a full TCP three-way
handshake (SYN → SYN-ACK → ACK).  If the handshake completes, the
port is **open**.  If the remote side sends RST or the connection
times out, the port is **closed** or **filtered**.

Why threads (not async)?
    At this scale (≤ 12 ports) a ``ThreadPoolExecutor`` is simpler to
    read and debug.  ``asyncio`` would add complexity with no real
    performance gain for such a small workload.
"""

from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor, as_completed

from .constants import MAX_WORKERS, PORT_TIMEOUT, SERVICE_MAP, WEB_PORTS
from .models import PortResult


def scan_ports(
    ip_address: str,
    ports: list[int],
    timeout: float = PORT_TIMEOUT,
    max_workers: int = MAX_WORKERS,
) -> list[PortResult]:
    """
    Scan a list of TCP ports on the given IP address.

    Parameters
    ----------
    ip_address : str
        The resolved IPv4 address to scan.
    ports : list[int]
        Port numbers to probe.
    timeout : float
        Seconds to wait per connection attempt.
    max_workers : int
        Thread pool size.

    Returns
    -------
    list[PortResult]
        One result per port, sorted by port number.
    """
    results: list[PortResult] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_scan_single_port, ip_address, port, timeout): port
            for port in ports
        }
        for future in as_completed(futures):
            results.append(future.result())

    # Return in port-number order for predictable output.
    results.sort(key=lambda r: r.port)
    return results


def _scan_single_port(
    ip_address: str,
    port: int,
    timeout: float,
) -> PortResult:
    """
    Probe a single TCP port and return a ``PortResult``.

    This function is designed to never raise — all errors are captured
    inside the result so the scan continues even if one port fails.
    """
    service_name = SERVICE_MAP.get(port, "unknown")
    is_web = port in WEB_PORTS

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            errno = sock.connect_ex((ip_address, port))

            if errno == 0:
                state = "open"
            else:
                state = "closed"

    except socket.timeout:
        state = "timeout"
    except OSError:
        state = "error"

    return PortResult(
        port=port,
        state=state,
        service_name=service_name,
        is_web=is_web,
    )
