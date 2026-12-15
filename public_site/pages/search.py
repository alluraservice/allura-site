"""
Search results (A1, Dec 16): /search?q=... opened from the search box in the top bar (or the phone menu).
The results come from utils/site_search.py, grouped into Products, Services, Site pages and News, with the number
found. With no results it suggests other words and links to Products and Contact Us.
The page is a plain form (GET /search?q=...), so it works without any callback and the address can be shared.
"""
import re
from urllib.parse import parse_qs

import dash
from dash import dcc, html

import site_ui as ui
from utils.site_search import search

dash.register_page(__name__, path='/search')

GROUP_ICON = {"Products": "grid", "Services": "service_icon", "Site pages": "file_text", "News": "megaphone"}


def _highlight(text, words):
    """Text with the searched words marked."""
    if not text or not words:
        return text
    pattern = re.compile('(' + '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + ')', re.I)
    parts = pattern.split(text)
    return [html.Mark(p) if i % 2 else p for i, p in enumerate(parts) if p]


def search_form(q='', autofocus=False, input_id='search-page-q'):
    return html.Form([
        html.Label("Search the website", htmlFor=input_id, className="visually-hidden"),
        dcc.Input(id=input_id, name="q", type="search", value=q, placeholder="Search products, services, pages…",
                  className="search-box search-page-box", autoComplete="off", autoFocus=autofocus, maxLength=100),
        html.Button(ui.ic("Search", "search"), type="submit", className="a-btn a-btn-primary"),
    ], action="/search", method="get", role="search", className="search-page-form")


def layout(search_str=None, *args, **kwargs):
    q = ' '.join(((parse_qs((search_str or '').lstrip('?')).get('q') or [''])[0]).split())[:100]
    words = [w for w in q.lower().split() if w]
    groups = search(q) if q else {}
    total = sum(len(v) for v in groups.values())

    if not q:
        summary = html.P("Type what you're looking for, such as a product name, a service or an office.",
                         className="search-count")
        body = None
    elif not total:
        summary = html.P(["No results for ", html.B(f"“{q}”"), "."], className="search-count", role="status")
        body = html.Div([
            html.Div(ui.icon("search"), className="search-empty-ico"),
            html.H2("Nothing matched your search", className="search-empty-title"),
            html.Ul([html.Li("Check the spelling, or try fewer or shorter words (e.g. “ultra” instead of “ultrasound machine”)."),
                     html.Li("Search by the kind of equipment (CT, MRI, X-ray) or by a service (installation, UPS)."),
                     html.Li("Can't find a model? Our sales team can tell you what's available.")],
                    className="search-empty-tips"),
            html.Div([
                dcc.Link(ui.ic("Browse all products", "grid"), href="/products/all", className="a-btn a-btn-primary"),
                dcc.Link(ui.ic("Contact Us", "contact_us"), href="/contact_us", className="a-btn a-btn-outline"),
            ], className="search-empty-actions"),
        ], className="a-card search-empty")
    else:
        summary = html.P([f"{total} result{'s' if total != 1 else ''} for ", html.B(f"“{q}”"),
                          " · " + ", ".join(f"{len(v)} in {k.lower()}" for k, v in groups.items())],
                         className="search-count", role="status")
        body = html.Div([
            html.Section([
                html.H2([ui.icon(GROUP_ICON.get(name, "search")), html.Span(name),
                         html.Span(str(len(items)), className="search-group-n")], className="search-group-title"),
                html.Div([
                    dcc.Link([
                        html.Div(item['where'], className="search-where") if item.get('where') else None,
                        html.H3(_highlight(item['title'], words), className="search-title"),
                        html.P(_highlight(item['text'], words), className="search-text") if item.get('text') else None,
                    ], href=item['href'], className="search-hit")
                    for item in items
                ], className="search-hits"),
            ], className="a-card search-group")
            for name, items in groups.items()
        ], className="search-groups")

    return html.Div([
        ui.page_header("Search", "Find products, services and information across the Allura website.",
                       crumbs=[("Home", "/home"), ("Search", None)]),
        html.Div([search_form(q, autofocus=not q), summary, body], className="site-container narrow"),
    ], className="site-shell")
