"""Shared test setup."""
import pytest


@pytest.fixture(autouse=True)
def _no_user_section_tables(tmp_path_factory, monkeypatch):
    """The tests must not depend on the section files in the home folder of whoever runs them."""
    monkeypatch.setenv("RAFISTRUCT_SECTIONS", str(tmp_path_factory.getbasetemp() / "no_sections"))
