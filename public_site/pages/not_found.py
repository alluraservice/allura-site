"""
Page not found (A4, Dec 16): shown for any address the site doesn't have, instead of the old plain "error404".
On the public site it offers a search box and the main pages; under /admin it points back to the Dashboard.
"""
from dash import dcc, html

import site_ui as ui


def layout(path=None, what=None):
    path = str(path or '')
    if path.startswith('/admin'):
        return html.Div([
            html.Div(html.Div([
                html.Div("404", className="nf-code"),
                html.H1("This admin page doesn't exist"),
                html.P(f"There is no page at {path}. It may have moved, or the address may have a typing mistake."),
                html.Div([
                    dcc.Link(ui.ic("Go to the Dashboard", "home"), href="/admin/dashboard", className="a-btn a-btn-primary"),
                    dcc.Link(ui.ic("Guides", "book"), href="/admin/guides", className="a-btn a-btn-outline"),
                ], className="nf-actions"),
            ], className="a-card nf-card"), className="admin-container"),
        ], className="admin-shell")
    return html.Div([
        html.Div(html.Div([
            html.Img(src="/assets/icons/allubot2.svg", alt="", className="nf-bot"),
            html.Div([
                html.Div("404", className="nf-code"),
                html.H1(f"{what} isn't available" if what else "We couldn't find that page"),
                html.P("It may have moved or been taken down, or the address may have a typing mistake. "
                       "Try a search, or pick one of the pages below."),
                html.Form([
                    html.Label("Search the website", htmlFor="nf-q", className="visually-hidden"),
                    dcc.Input(id="nf-q", name="q", type="search", placeholder="Search products, services, pages…",
                              className="search-box nf-search", autoComplete="off"),
                    html.Button(ui.ic("Search", "search"), type="submit", className="a-btn a-btn-primary"),
                ], action="/search", method="get", className="nf-form", role="search"),
                html.Div([
                    dcc.Link(ui.ic("Home", "home"), href="/home", className="a-btn a-btn-outline"),
                    dcc.Link(ui.ic("Products", "grid"), href="/products", className="a-btn a-btn-outline"),
                    dcc.Link(ui.ic("Services", "service_icon"), href="/services", className="a-btn a-btn-outline"),
                    dcc.Link(ui.ic("Contact Us", "contact_us"), href="/contact_us", className="a-btn a-btn-outline"),
                ], className="nf-actions"),
            ], className="nf-text"),
        ], className="a-card nf-card nf-public"), className="site-container narrow"),
    ], className="site-shell")
