import typer

import mitosys
from mitosys.cli.main import app


def test_version():
    assert mitosys.__version__ == "0.3.0"


def test_public_api_exists():
    assert hasattr(mitosys, "MitosysClient")
    assert hasattr(mitosys, "run")
    assert hasattr(mitosys, "arun")
    assert hasattr(mitosys, "astream")


def test_app_is_typer():
    assert isinstance(app, typer.Typer)
