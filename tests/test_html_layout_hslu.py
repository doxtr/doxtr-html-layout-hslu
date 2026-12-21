"""Tests for ``doxtr_html_layout_hslu`` theme registration, builds, logos, profiles, search, and fonts."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image
from sphinx.application import Sphinx

import doxtr_html_layout_hslu  # noqa: F401
from doxtr_theme_core import (
    collect_theme_fonts,
    find_unbundled_css_fonts,
    get_layout,
)


def test_html_layout_hslu_registered() -> None:
    reg = get_layout("html", "hslu")
    assert reg is not None
    assert reg.extension_name == "doxtr_html_layout_hslu"
    assert reg.html_theme_name == "doxtr_hslu"


def _build_html_sample(
    tmp_path: Path,
    department: str = "wirtschaft",
    show_logo: bool = True,
    show_badge: bool = True,
) -> Path:
    src = tmp_path / f"src_{department}_{show_logo}_{show_badge}"
    out = tmp_path / f"out_{department}_{show_logo}_{show_badge}"
    src.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (100, 50), (0, 80, 140)).save(src / "fig.png")

    (src / "conf.py").write_text(
        f"""
project = "Wissenschaftliches Schreiben"
author = "Max Muster"
language = "de"
extensions = ["doxtr_theme_hslu"]
doxtr_theme_hslu_department = "{department}"
doxtr_theme_hslu_show_logo = {show_logo}
doxtr_theme_hslu_enforce_hierarchy = "off"
doxtr_theme_hslu_document_meta = {{
    "work_type": "Master-Thesis",
    "date": "2026-12-21",
}}
html_theme_options = {{
    "doxtr_theme_hslu_show_badge": {show_badge},
}}
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        """
.. hslu-titlepage::

Wissenschaftliches Schreiben
============================

.. toctree::
   :maxdepth: 2

   kapitel1
""",
        encoding="utf-8",
    )
    (src / "kapitel1.rst").write_text(
        """
Einleitung
==========

Verweis auf :numref:`fig-ex`.

.. _fig-ex:

.. figure:: fig.png

   Grafikbeispiel

.. hslu-source:: BFS (2025)
""",
        encoding="utf-8",
    )
    Sphinx(src, src, out, tmp_path / f"dt_{department}_{show_logo}", buildername="html").build(force_all=True)
    return out


def test_html_layout_standalone_sphinx_build(tmp_path: Path) -> None:
    src = tmp_path / "src_standalone"
    out = tmp_path / "out_standalone"
    src.mkdir(parents=True, exist_ok=True)
    (src / "conf.py").write_text(
        """
project = "Standalone HTML Test"
author = "Test Author"
language = "de"
extensions = ["doxtr_html_layout_hslu"]
html_theme = "doxtr_hslu"
""",
        encoding="utf-8",
    )
    (src / "index.rst").write_text(
        "Standalone HTML Test\n====================\n\nMinimal content.\n",
        encoding="utf-8",
    )
    Sphinx(src, src, out, tmp_path / "dt_standalone", buildername="html").build(force_all=True)
    assert (out / "index.html").is_file()
    assert (out / "_static" / "doxtr-hslu.css").is_file()
    assert (out / "_static" / "doxtr-search-index.js").is_file()


def test_html_build_profiles_and_logo_switch(tmp_path: Path) -> None:
    hslu_pkg = pytest.importorskip("doxtr_theme_hslu")
    out_w = _build_html_sample(tmp_path, department="wirtschaft", show_logo=True)
    index_w = (out_w / "index.html").read_text(encoding="utf-8")
    kap_w = (out_w / "kapitel1.html").read_text(encoding="utf-8")

    assert 'data-hslu-department="wirtschaft"' in index_w
    assert 'data-hslu-caption-pos="top"' in index_w
    assert "Wirtschaft · Eulenskript 2023" in index_w
    assert "hslu_logo_light.png" in index_w
    assert "hslu-deckblatt" in index_w
    assert "hslu-titelblatt" in index_w
    assert (out_w / "_static" / "doxtr-search-index.js").is_file()
    assert (out_w / "_static" / "doxtr-hslu.css").is_file()
    # Wirtschaft: figcaption before img
    assert kap_w.index("<figcaption") < kap_w.index('fig.png"')

    out_ta = _build_html_sample(tmp_path, department="technik-architektur", show_logo=False, show_badge=False)
    index_ta = (out_ta / "index.html").read_text(encoding="utf-8")
    kap_ta = (out_ta / "kapitel1.html").read_text(encoding="utf-8")

    assert 'data-hslu-department="technik-architektur"' in index_ta
    assert 'data-hslu-caption-pos="bottom"' in index_ta
    assert "hslu_logo_light.png" not in index_ta
    assert "hslu-dept-badge" not in index_ta
    # T&A: img before figcaption
    assert kap_ta.index('fig.png"') < kap_ta.index("<figcaption")

    # Fonts bundled check
    reg = collect_theme_fonts(SimpleNamespace(), spec=hslu_pkg.HSLU_THEME_SPEC)
    assert find_unbundled_css_fonts(hslu_pkg.HSLU_THEME_SPEC, reg) == []


def test_html_css_tokens_and_clean_search_modal() -> None:
    pkg_dir = Path(doxtr_html_layout_hslu.__file__).resolve().parent
    css = (pkg_dir / "static" / "doxtr-hslu.css").read_text(encoding="utf-8")
    assert "--dd-font-sans" in css
    assert "--dd-font-body" not in css
    assert "background-color: var(--dd-hslu-accent, var(--dd-primary));" in css
    assert ".doxtr-search-trigger" in css
    assert ".doxtr-top-nav-more-btn" in css
    assert "dialog.doxtr-search-modal" in css
    assert "color: var(--dd-text);" in css

    modal = (pkg_dir / "partials" / "search_modal.html").read_text(encoding="utf-8")
    assert "SYS // SMART SEARCH" not in modal
    assert "doxtr-grid-hud" not in modal
    assert "Dokumentation durchsuchen" in modal
