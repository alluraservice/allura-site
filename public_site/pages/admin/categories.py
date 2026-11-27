"""
Categories & Modalities (admin sidebar › Catalog). UAT D-20.
For now: a read-only list of the product categories and their modalities, so staff can see how the
catalog is organised. Adding, renaming and removing them here is the next step (D-20).
"""
import dash
from dash import dcc, html

import admin_ui as ui
from database.db_handler import get_categories_with_types

dash.register_page(__name__, path='/admin/categories')


def layout(*args, **kwargs):
    try:
        cats = get_categories_with_types() or []
    except Exception as e:
        print(f"[categories] could not load categories: {e}")
        cats = None

    if cats is None:
        body = ui.alert("The categories couldn't be loaded. Check the database connection and refresh.", 'err')
    elif not cats:
        body = html.Div("No categories yet.", className="text-muted")
    else:
        body = html.Div([
            html.Div([
                html.Div([html.B(c['name']),
                          html.Span(f"{len(c['types'])} modalit{'y' if len(c['types']) == 1 else 'ies'}",
                                    className="text-muted ms-2", style={'fontSize': '.82rem'})]),
                html.Div([dcc.Link(t['name'], href=f"/admin/items?type=modality&id={t['id']}", className="chip plain")
                          for t in c['types']] or [html.Span("No modalities", className="text-muted")],
                         className="d-flex flex-wrap gap-2 mt-2"),
            ], className="py-3 border-bottom")
            for c in cats
        ])

    return html.Div([
        ui.page_header("Categories & Modalities", "How the product catalog is organised.",
                       crumbs="Admin  /  Catalog  /  Categories & Modalities"),
        html.Div([
            ui.coming_soon("Soon you'll be able to add, rename and remove categories (e.g. Radiology) and "
                           "modalities (e.g. Ultrasound) here. Until then, ask the developer for these changes."),
            html.Div([
                html.Div(html.H6("Product categories"), className="a-card-head"),
                html.Div(body, className="a-card-body pt-0"),
            ], className="a-card"),
        ], className="admin-container", style={'maxWidth': '900px'}),
    ], className="admin-shell")
