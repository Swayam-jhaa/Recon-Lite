"""
Tests for recon_lite.scanner
"""

from __future__ import annotations

import socket
from unittest.mock import patch, MagicMock

import pytest

from recon_lite.scanner import scan_ports, _scan_single_port


class TestScanSinglePort:
    """Tests for the internal _scan_single_port function."""

    @patch("recon_lite.scanner.socket.socket")
    def test_open_port(self, mock_socket_cls):
        """connect_ex returning 0 means the port is open."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_socket_cls.return_value = mock_sock

        result = _scan_single_port("127.0.0.1", 80, timeout=1.0)

        assert result.port == 80
        assert result.state == "open"
        assert result.service_name == "HTTP"
        assert result.is_web is True

    @patch("recon_lite.scanner.socket.socket")
    def test_closed_port(self, mock_socket_cls):
        """connect_ex returning non-zero means the port is closed."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 111  # Connection refused
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_socket_cls.return_value = mock_sock

        result = _scan_single_port("127.0.0.1", 22, timeout=1.0)

        assert result.state == "closed"
        assert result.service_name == "SSH"
        assert result.is_web is False

    @patch("recon_lite.scanner.socket.socket")
    def test_timeout(self, mock_socket_cls):
        """socket.timeout should result in 'timeout' state."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = socket.timeout("timed out")
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_socket_cls.return_value = mock_sock

        result = _scan_single_port("10.0.0.1", 443, timeout=1.0)

        assert result.state == "timeout"

    @patch("recon_lite.scanner.socket.socket")
    def test_os_error(self, mock_socket_cls):
        """OSError should result in 'error' state."""
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = OSError("network unreachable")
        mock_sock.__enter__ = lambda s: s
        mock_sock.__exit__ = MagicMock(return_value=False)
        mock_socket_cls.return_value = mock_sock

        result = _scan_single_port("10.0.0.1", 21, timeout=1.0)

        assert result.state == "error"

    def test_unknown_service(self):
        """Ports not in SERVICE_MAP should get 'unknown' service name."""
        with patch("recon_lite.scanner.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_sock.connect_ex.return_value = 0
            mock_sock.__enter__ = lambda s: s
            mock_sock.__exit__ = MagicMock(return_value=False)
            mock_cls.return_value = mock_sock

            result = _scan_single_port("127.0.0.1", 9999, timeout=1.0)

            assert result.service_name == "unknown"
            assert result.is_web is False


class TestScanPorts:
    """Tests for the public scan_ports function."""

    @patch("recon_lite.scanner._scan_single_port")
    def test_returns_sorted_results(self, mock_scan):
        """Results should always be sorted by port number."""
        from recon_lite.models import PortResult

        mock_scan.side_effect = [
            PortResult(port=443, state="open", service_name="HTTPS", is_web=True),
            PortResult(port=22, state="closed", service_name="SSH", is_web=False),
            PortResult(port=80, state="open", service_name="HTTP", is_web=True),
        ]

        results = scan_ports("127.0.0.1", [443, 22, 80], timeout=1.0, max_workers=2)

        ports = [r.port for r in results]
        assert ports == [22, 80, 443]

    @patch("recon_lite.scanner._scan_single_port")
    def test_scans_all_ports(self, mock_scan):
        """Every requested port should produce exactly one result."""
        from recon_lite.models import PortResult

        mock_scan.side_effect = lambda ip, port, timeout: PortResult(
            port=port, state="closed", service_name="unknown", is_web=False
        )

        ports = [21, 22, 80, 443]
        results = scan_ports("127.0.0.1", ports, timeout=1.0, max_workers=4)

        assert len(results) == 4
        assert mock_scan.call_count == 4
