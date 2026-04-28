"""
Tests for recon_lite.http_inspector
"""

from __future__ import annotations

from unittest.mock import patch, MagicMock
from datetime import timedelta

import pytest
import requests

from recon_lite.http_inspector import inspect_http, _build_url, _send_request
from recon_lite.models import Target, PortResult


# ── Fixtures ─────────────────────────────────────────────────────────

def _make_target(hostname="example.com", ip="93.184.216.34"):
    return Target(
        raw_input=hostname,
        ip_address=ip,
        hostname=hostname,
        is_domain=True,
    )


def _make_port(port, state="open"):
    return PortResult(port=port, state=state, service_name="HTTP", is_web=True)


# ── URL Construction ─────────────────────────────────────────────────

class TestBuildUrl:
    def test_http_default_port(self):
        assert _build_url(_make_target(), 80) == "http://example.com/"

    def test_https_default_port(self):
        assert _build_url(_make_target(), 443) == "https://example.com/"

    def test_http_alt_port(self):
        assert _build_url(_make_target(), 8080) == "http://example.com:8080/"

    def test_https_alt_port(self):
        assert _build_url(_make_target(), 8443) == "https://example.com:8443/"

    def test_ip_target(self):
        t = Target(raw_input="1.2.3.4", ip_address="1.2.3.4", is_domain=False)
        assert _build_url(t, 80) == "http://1.2.3.4/"


# ── Request Sending ─────────────────────────────────────────────────

class TestSendRequest:
    @patch("recon_lite.http_inspector.requests.get")
    def test_successful_get(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"Content-Type": "text/html", "Server": "nginx"}
        mock_resp.elapsed = timedelta(milliseconds=42)
        mock_get.return_value = mock_resp

        result = _send_request("http://example.com/", "GET", 80, 5.0)

        assert result.status_code == 200
        assert result.method == "GET"
        assert result.error is None
        assert result.response_time_ms == pytest.approx(42.0, abs=1.0)

    @patch("recon_lite.http_inspector.requests.post")
    def test_successful_post(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.status_code = 405
        mock_resp.headers = {"Content-Type": "text/html"}
        mock_resp.elapsed = timedelta(milliseconds=100)
        mock_post.return_value = mock_resp

        result = _send_request("http://example.com/", "POST", 80, 5.0)

        assert result.status_code == 405
        assert result.method == "POST"
        assert result.error is None

    @patch("recon_lite.http_inspector.requests.get")
    def test_timeout_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectTimeout("timed out")

        result = _send_request("http://example.com/", "GET", 80, 5.0)

        assert result.error is not None
        assert "timed out" in result.error
        assert result.status_code is None

    @patch("recon_lite.http_inspector.requests.get")
    def test_connection_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError("refused")

        result = _send_request("http://example.com/", "GET", 80, 5.0)

        assert result.error is not None
        assert "Connection failed" in result.error

    @patch("recon_lite.http_inspector.requests.get")
    def test_ssl_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.SSLError("cert verify failed")

        result = _send_request("https://example.com/", "GET", 443, 5.0)

        assert result.error is not None
        assert "TLS/SSL" in result.error


# ── Pipeline Integration ────────────────────────────────────────────

class TestInspectHttp:
    @patch("recon_lite.http_inspector._send_request")
    def test_skips_closed_ports(self, mock_send):
        target = _make_target()
        ports = [_make_port(80, state="closed")]

        results = inspect_http(target, ports)

        assert len(results) == 0
        mock_send.assert_not_called()

    @patch("recon_lite.http_inspector._send_request")
    def test_sends_get_and_post_per_port(self, mock_send):
        from recon_lite.models import HttpResult

        mock_send.return_value = HttpResult(
            port=80, url="http://example.com/", method="GET"
        )
        target = _make_target()
        ports = [_make_port(80)]

        results = inspect_http(target, ports)

        assert len(results) == 2  # One GET, one POST
        assert mock_send.call_count == 2
