"""
Public product list — same layout as the admin Items page (admin/items/items.py): page header,
sidebar card, search toolbar with a count, and item cards, without the admin controls.
Links like /products/all?type=category&id=3 or ?type=modality&id=7 open the list pre-filtered.
Hidden items (is_active = False) never show here.
"""
from urllib.parse import parse_qs

import dash
from dash import html, dcc, callback, Input, Output, State, ALL, ctx
import dash_bootstrap_components as dbc

import site_ui as ui
from database.db_handler import (
    get_all_items,
    get_items_by_category,
    get_items_by_modality,
    get_categories_with_types
)

dash.register_page(__name__, path='/products')


def _product_categories():
    cats = [c for c in (get_categories_with_types() or []) if 'service' not in str(c.get('name', '')).lower()]
    for c in cats:
        c['types'] = [t for t in (c.get('types') or []) if 'service' not in str(t.get('name', '')).lower()]
    return cats


# ==========================================
# PAGE LAYOUT
# ==========================================
def layout(*args, **kwargs):
    try:
        categories = _product_categories()
    except Exception as e:
        print(f"Error loading categories: {e}")
        categories = []

    sidebar_children = [
        html.Button("All products", id={'type': 'filter-btn', 'filter_type': 'all', 'target_id': 'none'},
                    className="sidebar-row sidebar-all-products btn bg-transparent text-start w-100 active")
    ]
    mobile_options = [{'label': 'All products', 'value': 'all|none'}]
    for cat in categories:
        cat_icon = ui.entity_icon(cat.get("icon"), cat["name"])
        cat_fallback = ui.catalog_icon(cat["name"]).rsplit('/', 1)[-1]     # for modalities without their own icon
        sidebar_children.append(html.Button(
            [ui.icon_img(cat_icon, class_name="side-ico"), cat["name"]],
            id={'type': 'filter-btn', 'filter_type': 'category', 'target_id': str(cat['id'])},
            className="sidebar-row sidebar-category-title btn bg-transparent text-start w-100"))
        mobile_options.append({'label': cat["name"], 'value': f"category|{cat['id']}"})
        for t in cat['types']:
            sidebar_children.append(html.Button(
                [ui.icon_img(ui.entity_icon(t.get("icon"), t["name"], cat_fallback), class_name="side-ico"), t["name"]],
                id={'type': 'filter-btn', 'filter_type': 'modality', 'target_id': str(t['id'])},
                className="sidebar-row sidebar-modality-link btn bg-transparent text-start w-100"))
            mobile_options.append({'label': f"\u00a0\u00a0\u00a0\u00a0{t['name']}", 'value': f"modality|{t['id']}"})

    toolbar = html.Div([
        dbc.Input(type='text', placeholder='Search product', id='product_search_input', className='search-box', debounce=False),
        html.Span(id='product-list-count', className="count"),
    ], className="item-toolbar")

    # Small screens hide the sidebar, so offer the same filters as a dropdown
    mobile_filter = html.Div(
        ui.select(id='product-list-mobile-filter', options=mobile_options, value='all|none', className="a-input"),
        className="catalog-mobile-filter")

    return html.Div([
        dcc.Location(id='product-list-url', refresh=False),
        dcc.Store(id='active-filter-store', data={'type': 'all', 'id': 'none'}),

        ui.page_header("Products", "Browse our full catalog by category, or search by product name.",
                       crumbs=[("Home", "/home"), ("Products", "/products"), ("All products", None)]),
        html.Div([
            html.Div([
                html.Div(sidebar_children, className="col-lg-3 d-none d-lg-block sidebar-container"),
                html.Div([mobile_filter, toolbar, html.Div(id='items-grid-container', className="row")],
                         className="col-lg-9 col-md-12"),
            ], className="row g-4"),
        ], className="site-container catalog"),
    ], className="site-shell")


# ==========================================
# FILTERS: URL (?type=&id=), sidebar clicks, mobile dropdown
# ==========================================
@callback(
    Output('active-filter-store', 'data', allow_duplicate=True),
    Input('product-list-url', 'search'),
    prevent_initial_call='initial_duplicate'
)
def filter_from_url(search):
    q = parse_qs((search or '').lstrip('?'))
    if 'type' not in q:
        raise dash.exceptions.PreventUpdate
    return {'type': q.get('type', ['all'])[0], 'id': q.get('id', ['none'])[0]}


@callback(
    Output('active-filter-store', 'data'),
    Input({'type': 'filter-btn', 'filter_type': ALL, 'target_id': ALL}, 'n_clicks'),
    prevent_initial_call=True
)
def update_active_filter_store(n_clicks_list):
    if not ctx.triggered_id or not any(n_clicks_list or []):
        raise dash.exceptions.PreventUpdate
    return {'type': ctx.triggered_id['filter_type'], 'id': ctx.triggered_id['target_id']}


@callback(
    Output('active-filter-store', 'data', allow_duplicate=True),
    Input('product-list-mobile-filter', 'value'),
    State('active-filter-store', 'data'),
    prevent_initial_call=True
)
def filter_from_dropdown(value, current):
    if not value or '|' not in value:
        raise dash.exceptions.PreventUpdate
    kind, target = value.split('|', 1)
    current = current or {}
    # The grid callback writes this dropdown back to match the filter; don't loop on that echo
    if current.get('type') == kind and str(current.get('id')) == target:
        raise dash.exceptions.PreventUpdate
    return {'type': kind, 'id': target}


# ==========================================
# GRID
# ==========================================
def _tile(item):
    badges = [html.Span("Featured", className="chip chip-pending plain")] if item.get('is_featured') else []
    return html.Div(html.Div([
        dcc.Link([
            ui.photo_slot(ui.item_image_src(item.get('image_url')), alt=item["name"]),
            html.P(item["name"], className="item-card-title"),
        ], href=f"/product-details?id={item['id']}", className="item-card"),
        html.Div(badges, className="tile-badges"),
    ], className="item-tile"), className="col-lg-4 col-md-6 mb-4 item-col")


def _grouped_tiles(items):
    """R4-16 (Dec 16 Round 4 UAT): "All products" is grouped in sections, one per category with a heading, in the same
    order as the Products menu (categories, and the modalities inside them, in the order they were created). Inside a
    section, products follow their modality's order, then A–Z. Products whose modality isn't in a product category
    come last under "Other products"."""
    try:
        cats = _product_categories()
    except Exception as e:
        print(f"Error loading categories: {e}")
        cats = []
    where = {}                                   # modality id -> (category position, modality position)
    for ci, c in enumerate(cats):
        for mi, t in enumerate(sorted(c.get('types') or [], key=lambda t: t['id'])):
            where[t['id']] = (ci, mi)
    groups = {}
    for it in items:
        ci, mi = where.get(it.get('modality_id'), (len(cats), 0))
        groups.setdefault(ci, []).append((mi, str(it.get('name') or '').lower(), it))
    out = []
    for ci in sorted(groups):
        rows = [r[2] for r in sorted(groups[ci], key=lambda r: (r[0], r[1]))]
        if ci < len(cats):
            name, icon = cats[ci]['name'], ui.entity_icon(cats[ci].get('icon'), cats[ci]['name'])
        else:
            name, icon = "Other products", None
        out.append(html.Div(html.H2([ui.icon_img(icon, class_name="side-ico") if icon else None, html.Span(name),
                                     html.Span(f"{len(rows)} product{'s' if len(rows) != 1 else ''}", className="count")],
                                    className="catalog-section-title"),
                            className="col-12 catalog-section"))
        out += [_tile(i) for i in rows]
    return out


@callback(
    Output('items-grid-container', 'children'),
    Output({'type': 'filter-btn', 'filter_type': ALL, 'target_id': ALL}, 'className'),
    Output('product-list-count', 'children'),
    Output('product-list-mobile-filter', 'value'),
    Input('active-filter-store', 'data'),
    Input('product_search_input', 'value'),
    Input('page-wake', 'data'),          # R4-03: re-read the items when the open page is shown again
    State({'type': 'filter-btn', 'filter_type': ALL, 'target_id': ALL}, 'id'),
)
def render_filtered_grid(filter_data, search_term, _wake, button_ids):
    filter_type = (filter_data or {}).get('type', 'all')
    target_id = (filter_data or {}).get('id', 'none')

    try:
        if filter_type == 'category' and target_id != 'none':
            items = list(get_items_by_category(int(target_id)) or [])
        elif filter_type == 'modality' and target_id != 'none':
            items = list(get_items_by_modality(int(target_id)) or [])
        else:
            items = list(get_all_items() or [])
    except Exception as e:
        print(f"Error fetching filtered items: {e}")
        items = []

    # Visible items only, no duplicates
    seen, visible = set(), []
    for i in items:
        if ui.is_visible(i) and i['id'] not in seen:
            seen.add(i['id'])
            visible.append(i)
    total_in_view = len(visible)

    if search_term and str(search_term).strip():
        term = str(search_term).strip().lower()
        visible = [i for i in visible if term in str(i.get('name', '')).lower()]

    if visible and filter_type == 'all':
        tiles = _grouped_tiles(visible)        # R4-16: sections by category
    elif visible:
        tiles = [_tile(i) for i in visible]
    else:
        tiles = [html.Div(html.Div([
            html.P("No products match this selection.", className="mb-2 fs-5"),
            html.P(["Can't find what you need? ", dcc.Link("Contact our sales team", href="/contact_us"), "."],
                   className="mb-0 small"),
        ], className="a-card catalog-empty"), className="col-12")]

    classes = []
    for b in button_ids:
        cls = "sidebar-row btn bg-transparent text-start w-100 " + {
            'all': 'sidebar-all-products', 'category': 'sidebar-category-title', 'modality': 'sidebar-modality-link'}[b['filter_type']]
        if b['filter_type'] == filter_type and str(b['target_id']) == str(target_id):
            cls += " active"
        classes.append(cls)

    if search_term and str(search_term).strip():
        count = f"{len(visible)} of {total_in_view} products"
    else:
        count = f"{total_in_view} product{'s' if total_in_view != 1 else ''}"

    return tiles, classes, count, f"{filter_type}|{target_id}"
