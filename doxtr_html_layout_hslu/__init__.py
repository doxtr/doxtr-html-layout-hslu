"""HSLU (Hochschule Luzern) Swiss academic HTML5 layout for Sphinx and Doxtr."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from docutils.utils import unescape
from sphinx.util import logging

from doxtr_theme_core import (
    add_config_value_if_missing,
    register_layout,
)

from .navigation import (
    extract_active_chapter_toc,
    extract_top_nav_items,
    get_top_nav_kind,
    resolve_navigation_expand,
    resolve_navigation_layout,
)
from .search_index import SearchIndexBuilder, extract_article_html

__version__ = "0.2.0"

logger = logging.getLogger(__name__)

THEME_DIR = Path(__file__).resolve().parent
HTML_BUILDERS = frozenset({"html", "dirhtml", "singlehtml", "readthedocs"})
_SKIP_SEARCH_STEMS = frozenset({"search", "genindex", "modindex", "py-modindex"})

register_layout(
    "html",
    "hslu",
    "doxtr_html_layout_hslu",
    html_theme_name="doxtr_hslu",
    priority=100,
)


def _is_hslu_theme_active(app: Any) -> bool:
    builder = getattr(app, "builder", None)
    if builder is None:
        return False
    name = str(getattr(builder, "name", "") or "").lower()
    if name.startswith("epub"):
        return False
    if getattr(builder, "format", None) != "html" and name not in HTML_BUILDERS:
        return False
    theme = getattr(builder, "theme", None)
    if theme is not None and hasattr(theme, "get_theme_dirs"):
        dirs = {Path(str(d)).resolve() for d in theme.get_theme_dirs()}
        return THEME_DIR.resolve() in dirs
    return True


def _has_sphinx_needs(app: Any) -> bool:
    exts = set((getattr(app, "extensions", None) or {}).keys())
    cfg_exts = getattr(getattr(app, "config", None), "extensions", None) or ()
    exts.update(str(e) for e in cfg_exts)
    return bool({"sphinx_needs", "sphinxcontrib.needs"} & exts)


def _get_collector(app: Any) -> SearchIndexBuilder:
    collector = getattr(app, "_doxtr_hslu_search_collector", None)
    if collector is None:
        collector = SearchIndexBuilder()
        app._doxtr_hslu_search_collector = collector
    return collector


def _resolve_profile_safe(config: Any) -> Any:
    cached = getattr(config, "_hslu_resolved_profile", None)
    if cached is not None:
        return cached
    try:
        from doxtr_theme_hslu.profiles import resolve_hslu_profile

        return resolve_hslu_profile(config)
    except Exception:
        return None


def _on_builder_inited(app: Any) -> None:
    if not _is_hslu_theme_active(app):
        return
    if _has_sphinx_needs(app):
        app.add_css_file("doxtr-hslu-needs.css", priority=875)
    if not getattr(app, "_doxtr_nav_js_added", False):
        app.add_js_file("doxtr-nav.js", priority=610)
        app._doxtr_nav_js_added = True
    if not getattr(app, "_doxtr_lightbox_js_added", False):
        app.add_js_file("doxtr-lightbox.js", priority=640)
        app._doxtr_lightbox_js_added = True
    app.add_js_file("doxtr-search-index.js", priority=650)
    app.add_js_file("doxtr-search.js", priority=660)


def _inject_page_context(
    app: Any,
    pagename: str,
    templatename: str,
    context: dict[str, Any],
    doctree: Any,
) -> None:
    if not _is_hslu_theme_active(app):
        return

    user_option_keys = getattr(app, "_doxtr_user_html_theme_option_keys", None)
    if "doxtr_navigation_expand" not in context:
        context["doxtr_navigation_expand"] = resolve_navigation_expand(
            app.config,
            context,
            user_option_keys=user_option_keys,
        )
    if "doxtr_navigation_layout" not in context:
        nav_layout = resolve_navigation_layout(
            app.config,
            context,
            user_option_keys=user_option_keys,
        )
        context["doxtr_navigation_layout"] = nav_layout
        if nav_layout == "split":
            try:
                nav_depth = int(context.get("theme_navigation_depth", 4) or 4)
            except (TypeError, ValueError):
                nav_depth = 4
            split_info = extract_active_chapter_toc(app, pagename, context, maxdepth=nav_depth)
            context["doxtr_split_toc_html"] = split_info["html"]
            context["doxtr_split_toc_title"] = split_info["title"]
            context["doxtr_split_toc_href"] = split_info["href"]
            context["doxtr_split_toc_is_root_current"] = split_info["is_root_current"]
            context["doxtr_has_right_sidebar"] = bool(split_info["has_items"]) or bool(
                context.get("display_toc")
            )
        else:
            context.setdefault("doxtr_split_toc_html", "")
            context.setdefault("doxtr_split_toc_title", "")
            context.setdefault("doxtr_split_toc_href", "")
            context.setdefault("doxtr_split_toc_is_root_current", False)
            context["doxtr_has_right_sidebar"] = bool(context.get("display_toc"))

    context["doxtr_top_nav_items"] = extract_top_nav_items(app, pagename, context)
    context["doxtr_top_nav_kind"] = get_top_nav_kind(app.config)

    profile = _resolve_profile_safe(app.config)
    if profile is not None:
        context["hslu_profile"] = profile.to_dict()
        context["hslu_department"] = profile.key
        context["hslu_short_label"] = profile.short_label
        context["hslu_figure_caption_position"] = profile.figure_caption_position
        context["hslu_show_logo"] = profile.show_logo
        context["hslu_accent_light"] = profile.dept_accent_light
        context["hslu_accent_dark"] = profile.dept_accent_dark
        context["hslu_document_meta"] = profile.document_meta
    else:
        context.setdefault("hslu_department", "wirtschaft")
        context.setdefault("hslu_short_label", "")
        context.setdefault("hslu_figure_caption_position", "top")
        context.setdefault("hslu_show_logo", bool(getattr(app.config, "doxtr_theme_hslu_show_logo", True)))

    body = context.get("body") or ""
    raw_title = context.get("title") or pagename
    clean_title = unescape(str(raw_title))
    if "<" in clean_title:
        clean_title = re.sub(r"<[^>]+>", "", clean_title)
    _get_collector(app).add_html_page(pagename, clean_title, body)


def _on_build_finished(app: Any, exception: Exception | None) -> None:
    if exception is not None or not _is_hslu_theme_active(app):
        return
    outdir = Path(str(getattr(app, "outdir", "") or ""))
    if not outdir.is_dir():
        return
    builder_name = str(getattr(getattr(app, "builder", None), "name", "") or "").lower()
    if builder_name == "singlehtml":
        return

    try:
        collector = _get_collector(app)
        found_docs = set(getattr(getattr(app, "env", None), "found_docs", ()) or ())
        for cached_name in list(collector.pages):
            if found_docs and cached_name not in found_docs:
                del collector.pages[cached_name]

        for docname in sorted(found_docs):
            if docname in collector.pages or docname in _SKIP_SEARCH_STEMS:
                continue
            html_file = (
                outdir / docname / "index.html"
                if builder_name == "dirhtml" and docname != "index"
                else outdir / f"{docname}.html"
            )
            if html_file.is_file():
                page_title, article_html = extract_article_html(
                    html_file.read_text(encoding="utf-8", errors="replace")
                )
                collector.add_html_page(
                    docname, unescape(page_title or docname), article_html
                )

        collector.write_outputs(outdir / "_static")
    except Exception as exc:  # pragma: no cover
        logger.warning("[Doxtr HTML HSLU] Failed writing search index: %s", exc)


def setup(app: Any) -> dict[str, Any]:
    """Sphinx extension entry point for ``doxtr_html_layout_hslu``."""
    app.setup_extension("doxtr_html_layout_core")
    register_layout(
        "html",
        "hslu",
        "doxtr_html_layout_hslu",
        html_theme_name="doxtr_hslu",
        priority=100,
    )
    add_config_value_if_missing(app, "doxtr_navigation_expand", None, "html")
    add_config_value_if_missing(app, "doxtr_navigation_layout", None, "html")

    app.add_html_theme("doxtr_hslu", str(THEME_DIR))
    app.add_html_theme("doxtr_html_layout_hslu", str(THEME_DIR))
    app.add_html_theme("hslu", str(THEME_DIR))

    app.connect("builder-inited", _on_builder_inited)
    app.connect("html-page-context", _inject_page_context, priority=650)
    app.connect("build-finished", _on_build_finished, priority=700)

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
