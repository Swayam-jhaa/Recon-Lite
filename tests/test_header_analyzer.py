"""
Tests for recon_lite.header_analyzer
"""

from __future__ import annotations

import pytest

from recon_lite.header_analyzer import analyze_headers
from recon_lite.models import HttpResult


# ── Helpers ──────────────────────────────────────────────────────────

def _make_http_result(
    headers: dict,
    method: str = "GET",
    url: str = "http://example.com/",
) -> HttpResult:
    return HttpResult(
        port=80,
        url=url,
        method=method,
        status_code=200,
        headers=headers,
        content_type=headers.get("Content-Type"),
        response_time_ms=42.0,
        error=None,
    )


# ── Tests ────────────────────────────────────────────────────────────

class TestAnalyzeHeaders:
    def test_all_headers_present(self):
        headers = {
            "Server": "nginx/1.24",
            "Content-Type": "text/html",
            "Set-Cookie": "session=abc123",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'",
            "Strict-Transport-Security": "max-age=31536000",
        }
        result = _make_http_result(headers)
        observations = analyze_headers([result])

        assert len(observations) == 6
        assert all(obs.present for obs in observations)
        assert all(obs.value is not None for obs in observations)

    def test_all_headers_absent(self):
        result = _make_http_result({})
        observations = analyze_headers([result])

        assert len(observations) == 6
        assert all(not obs.present for obs in observations)
        assert all(obs.value is None for obs in observations)

    def test_partial_headers(self):
        headers = {"Server": "Apache", "Strict-Transport-Security": "max-age=300"}
        result = _make_http_result(headers)
        observations = analyze_headers([result])

        present = [obs for obs in observations if obs.present]
        absent = [obs for obs in observations if not obs.present]

        assert len(present) == 2
        assert len(absent) == 4

    def test_skips_post_results(self):
        """POST responses should not generate observations."""
        result = _make_http_result({"Server": "nginx"}, method="POST")
        observations = analyze_headers([result])

        assert len(observations) == 0

    def test_skips_failed_requests(self):
        """Results with errors should not generate observations."""
        result = HttpResult(
            port=80,
            url="http://example.com/",
            method="GET",
            error="Connection refused",
        )
        observations = analyze_headers([result])

        assert len(observations) == 0

    def test_deduplicates_by_url(self):
        """Same URL appearing twice should only produce one set of observations."""
        result1 = _make_http_result({"Server": "nginx"}, url="http://example.com/")
        result2 = _make_http_result({"Server": "apache"}, url="http://example.com/")
        observations = analyze_headers([result1, result2])

        # Should only analyze the first occurrence
        assert len(observations) == 6

    def test_educational_notes_present(self):
        """Every observation should have a non-empty educational note."""
        result = _make_http_result({"Server": "nginx"})
        observations = analyze_headers([result])

        assert all(obs.note != "" for obs in observations)
        assert all(len(obs.note) > 10 for obs in observations)  # Not just filler

    def test_case_insensitive_header_lookup(self):
        """Headers with non-standard casing should still be detected."""
        headers = {"server": "nginx", "content-type": "text/html"}
        result = _make_http_result(headers)
        observations = analyze_headers([result])

        server_obs = next(obs for obs in observations if obs.header == "Server")
        assert server_obs.present is True
        assert server_obs.value == "nginx"
