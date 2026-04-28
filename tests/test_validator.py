"""
Tests for recon_lite.validator
"""

from __future__ import annotations

import socket
from unittest.mock import patch

import pytest

from recon_lite.validator import validate_target


class TestValidateTarget:
    """Tests for the validate_target function."""

    # ── Valid IP addresses ───────────────────────────────────────────

    def test_valid_ipv4(self):
        target = validate_target("93.184.216.34")
        assert target.ip_address == "93.184.216.34"
        assert target.hostname is None
        assert target.is_domain is False
        assert target.raw_input == "93.184.216.34"

    def test_ipv4_with_whitespace(self):
        target = validate_target("  192.168.1.1  ")
        assert target.ip_address == "192.168.1.1"

    def test_localhost_ip(self):
        target = validate_target("127.0.0.1")
        assert target.ip_address == "127.0.0.1"
        assert target.is_domain is False

    # ── Valid domains ────────────────────────────────────────────────

    @patch("recon_lite.validator.socket.gethostbyname", return_value="93.184.216.34")
    def test_valid_domain(self, mock_dns):
        target = validate_target("example.com")
        assert target.ip_address == "93.184.216.34"
        assert target.hostname == "example.com"
        assert target.is_domain is True
        mock_dns.assert_called_once_with("example.com")

    @patch("recon_lite.validator.socket.gethostbyname", return_value="1.2.3.4")
    def test_subdomain(self, mock_dns):
        target = validate_target("sub.example.com")
        assert target.hostname == "sub.example.com"
        assert target.is_domain is True

    # ── Invalid inputs ───────────────────────────────────────────────

    def test_empty_string(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_target("")

    def test_whitespace_only(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_target("   ")

    def test_malformed_input(self):
        with pytest.raises(ValueError, match="does not look like"):
            validate_target("not_valid!!!")

    def test_incomplete_ip(self):
        with pytest.raises(ValueError, match="does not look like"):
            validate_target("192.168.1")

    def test_ip_octet_too_large(self):
        with pytest.raises(ValueError, match="does not look like"):
            validate_target("999.999.999.999")

    # ── DNS resolution failure ───────────────────────────────────────

    @patch(
        "recon_lite.validator.socket.gethostbyname",
        side_effect=socket.gaierror("DNS lookup failed"),
    )
    def test_unresolvable_domain(self, mock_dns):
        with pytest.raises(ValueError, match="Could not resolve"):
            validate_target("nonexistent.invalid")
