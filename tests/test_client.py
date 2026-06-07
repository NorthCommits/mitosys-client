import os

import pytest

from mitosys.client import MitosysClient
from mitosys.config import DEFAULT_BACKEND_URL


def test_default_url():
    c = MitosysClient()
    assert c.url == DEFAULT_BACKEND_URL


def test_explicit_url():
    c = MitosysClient(url="http://localhost:8000/")
    assert c.url == "http://localhost:8000"  # trailing slash stripped


def test_env_url(monkeypatch):
    monkeypatch.setenv("MITOSYS_URL", "http://env-host:9000")
    c = MitosysClient()
    assert c.url == "http://env-host:9000"


def test_explicit_overrides_env(monkeypatch):
    monkeypatch.setenv("MITOSYS_URL", "http://env-host:9000")
    c = MitosysClient(url="http://explicit:8000")
    assert c.url == "http://explicit:8000"


def test_timeout_default():
    c = MitosysClient()
    assert c.timeout == 120.0


def test_timeout_custom():
    c = MitosysClient(timeout=30)
    assert c.timeout == 30.0
