"""Pytest configuration and marker registration for conformance tests."""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Register the conformance marker for CI conformance tests."""
    config.addinivalue_line(
        "markers",
        "conformance: CI conformance suite requiring external tools or archives.",
    )
