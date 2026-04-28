"""
Tests for recon_lite.reporter
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from recon_lite.models import (
    HeaderObservation,
    HttpResult,
    PortResult,
    ScanReport,
    Target,
)
from recon_lite.reporter import export_json


# ── Helpers ──────────────────────────────────────────────────────────

def _make_report() -> ScanReport:
    """Create a minimal but complete ScanReport for testing."""
    return ScanReport(
        target=Target(
            raw_input="example.com",
            ip_address="93.184.216.34",
            hostname="example.com",
            is_domain=True,
        ),
        port_results=[
            PortResult(port=80, state="open", service_name="HTTP", is_web=True),
            PortResult(port=443, state="open", service_name="HTTPS", is_web=True),
            PortResult(port=22, state="closed", service_name="SSH", is_web=False),
        ],
        http_results=[
            HttpResult(
                port=80,
                url="http://example.com/",
                method="GET",
                status_code=200,
                headers={"Server": "nginx", "Content-Type": "text/html"},
                content_type="text/html",
                response_time_ms=42.0,
            ),
        ],
        header_observations=[
            HeaderObservation(
                header="Server",
                present=True,
                value="nginx",
                note="Server header reveals the web server software.",
            ),
        ],
        scan_duration=1.23,
        timestamp="2026-04-28T17:00:00+00:00",
    )


# ── JSON Export Tests ────────────────────────────────────────────────

class TestExportJson:
    def test_creates_valid_json_file(self, tmp_path):
        """The exported file should contain valid JSON."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        assert filepath.exists()
        with open(filepath) as f:
            data = json.load(f)  # Should not raise

    def test_contains_target_info(self, tmp_path):
        """The JSON should include target details."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        with open(filepath) as f:
            data = json.load(f)

        assert data["target"]["raw_input"] == "example.com"
        assert data["target"]["ip_address"] == "93.184.216.34"
        assert data["target"]["is_domain"] is True

    def test_contains_port_results(self, tmp_path):
        """The JSON should include port scan results."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        with open(filepath) as f:
            data = json.load(f)

        assert len(data["port_results"]) == 3
        ports = [r["port"] for r in data["port_results"]]
        assert 80 in ports
        assert 443 in ports

    def test_contains_http_results(self, tmp_path):
        """The JSON should include HTTP inspection results."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        with open(filepath) as f:
            data = json.load(f)

        assert len(data["http_results"]) == 1
        assert data["http_results"][0]["status_code"] == 200

    def test_contains_metadata(self, tmp_path):
        """The JSON should include scan duration and timestamp."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        with open(filepath) as f:
            data = json.load(f)

        assert data["scan_duration"] == pytest.approx(1.23)
        assert "2026" in data["timestamp"]

    def test_pretty_printed(self, tmp_path):
        """The JSON should be indented for readability."""
        filepath = tmp_path / "test_report.json"
        report = _make_report()

        export_json(report, str(filepath))

        raw = filepath.read_text()
        # Indented JSON should have newlines and spaces.
        assert "\n" in raw
        assert "  " in raw
