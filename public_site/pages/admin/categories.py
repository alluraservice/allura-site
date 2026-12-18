"""
Categories & Modalities (admin sidebar › Catalog). UAT D-20.

Add, rename and remove the product categories (e.g. Imaging & Radiology) and their modalities
(e.g. Ultrasound), and move a modality to another category. Changes show on the public Products pages
and in Admin › Items straight away.

Safety rules (database/db_handler.py):
- a category can only be deleted when it has no modalities, and a modality only when no items use it;
  otherwise a pop-up says what to move or delete first;
- names must be unique (categories overall, modalities within their category).
Icons (C-09): each category and modality can have an icon chosen from the Icons bank ("Choose icon"); without one,
the icon is picked from the name as before (site_ui.entity_icon). The public catalog cards and filters use it.
Only product categories are managed; service categories are left as they are.
"""
import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html, no_update

import admin_ui as ui
from pages.admin.icons_bank import all_icons, icon_tiles
from site_ui import catalog_icon, entity_icon
from commonmodules import clear_menu_cache
from database.db_handler import (create_category, create_modality, delete_category, delete_modality,
                                 get_catalog_tree, update_category, update_modality)

dash.register_page(__name__, path='/admin/categories')


def _problem_field(target, msg):
    """D18-02: the box a save problem is about: the category chosen for a modality, otherwise the name."""
    if (target or {}).get('kind') != 'category' and str(msg or '').startswith("Choose a category"):
        return 'cat-ed-category'
    return 'cat-ed-name'


def _clicked():
    return bool(ctx.triggered and ctx.triggered[0].get('value'))


def _glyph(src, cls="cm-icon"):
    """An icon in brand green (CSS mask, so uploaded SVGs of any colour look the same)."""
    return html.Span(html.Span(className="btn-i", style={'--i': f"url('{src}')"}), className=cls, **{'aria-hidden': 'true'})


def _icon_name(key):
    return next((i['name'] for i in all_icons() if i['key'] == key), None) if key else None


def _editor():
    return dbc.Modal(dbc.ModalBody([
        html.H4(id='cat-ed-title', className="mb-3"),
        html.Div([
            html.Label("Name", className="a-label", htmlFor='cat-ed-name'),
            dbc.Input(id='cat-ed-name', className="a-input", maxLength=100),
        ], className="mb-3"),
        html.Div([
            html.Div("Icon", className="a-label"),
            html.Div([
                html.Div(id='cat-ed-icon-preview', className="cm-icon-preview"),
                html.Button(ui.ic("Choose icon", "icons_bank"), id='cat-ed-choose', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm"),
                html.Button(ui.ic("Use automatic", "restore"), id='cat-ed-auto', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm"),
            ], className="d-flex align-items-center gap-2 flex-wrap"),
            html.Div("Shown on the website's catalog cards and filters. Automatic picks an icon from the name.",
                     className="a-help"),
        ], className="mb-3"),
        html.Div([
            html.Label("Category", className="a-label", htmlFor='cat-ed-category'),
            ui.select(id='cat-ed-category', className="a-input"),
            html.Div("Choose another category to move this modality (its items move with it).", className="a-help"),
        ], id='cat-ed-category-wrap', className="mb-3"),
        html.Div([
            html.Label("Description (optional)", className="a-label", htmlFor='cat-ed-desc'),
            dbc.Textarea(id='cat-ed-desc', className="a-input", style={'height': '90px'}),
            html.Div(id='cat-ed-desc-help', className="a-help"),
        ]),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='cat-ed-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Save", "save", label_id='cat-ed-save-label'), id='cat-ed-save', n_clicks=0, className="a-btn a-btn-primary"),
        ], className="modal-actions"),
    ]), id='cat-ed-modal', centered=True, is_open=False, className="a-modal")


def _picker():
    """The Icons bank grid as a picker (same tiles as Admin › Icons bank)."""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Choose an icon"), close_button=True),
        dbc.ModalBody([
            html.Div(ui.search_box('#cat-picker-list', "Icon name, e.g. ultrasound…", 'cat-picker-search'),
                     className="list-search"),
            html.Div([html.Div(id='cat-picker-grid'), ui.filter_empty()], id='cat-picker-list'),
            html.Div(["Need another icon? Add it in ", dcc.Link("Icons bank", href='/admin/icons', target='_blank'), "."],
                     className="a-help mt-3"),
        ]),
    ], id='cat-picker-modal', size='xl', scrollable=True, centered=True, is_open=False, className="a-modal")


def layout(*args, **kwargs):
    return html.Div([
        dcc.Store(id='cat-refresh', data=0),
        dcc.Store(id='cat-ed-target'),        # {'kind': 'category'|'modality', 'id': int|None}
        dcc.Store(id='cat-del-target'),
        dcc.Store(id='cat-ed-icon'),          # chosen icon key, or None = automatic (from the name)
        ui.page_header("Categories & Modalities", "How the product catalog is organised on the website.",
                       crumbs=[ui.ADMIN_HOME, ("Catalog", "/admin/items"), ("Categories & Modalities", None)], guide='manual-3'),
        html.Div([
            html.P(["Each ", html.B("category"), " (e.g. Imaging & Radiology) holds ", html.B("modalities"),
                    " (e.g. Ultrasound), and every item belongs to one modality. Changes show on the website straight away."],
                   className="text-muted mb-3"),
            dbc.Alert(id='cat-toast', is_open=False, duration=5000, dismissable=True, className="a-alert a-alert-ok mb-3"),
            # C-11: toolbar under the header - search on the left, "Add category" (primary) on the right
            html.Div([
                ui.search_box('#cat-list', "Category or modality name…", 'cat-search'),
                html.Button(ui.ic("Add category", "plus"), id='cat-add', n_clicks=0, className="a-btn a-btn-primary"),
            ], className="list-search"),
            html.Div([html.Div(id='cat-tree'), ui.filter_empty()], id='cat-list'),
        ], className="admin-container", style={'maxWidth': '1000px'}),
        _editor(),
        _picker(),
        ui.delete_modal('cat', "Delete?"),
        ui.message_window('cat'),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# The list
# ---------------------------------------------------------------------
def _mod_row(m, fallback='product_icon.svg'):
    n, visible = int(m['item_count'] or 0), int(m['visible_count'] or 0)
    count = f"{n} item{'s' if n != 1 else ''}" + (f" ({n - visible} hidden)" if n != visible else "")
    return html.Div([
        html.Div([
            _glyph(entity_icon(m.get('icon'), m['name'], fallback)),
            html.Div([
                html.Div(m['name'], className="cm-name"),
                html.Div(m['description'], className="cm-desc") if m['description'] else None,
            ], style={'minWidth': 0}),
        ], className="cm-main cm-with-icon"),
        dcc.Link(count, href=f"/admin/items?type=modality&id={m['id']}", className="chip plain cm-count",
                 title="Open these items"),
        html.Div([
            html.Button(ui.icon("edit"), id={'type': 'cat-edit', 'kind': 'modality', 'index': m['id']}, n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm a-btn-icon", **ui.named(f"Edit modality {m['name']}")),
            html.Button(ui.icon("trash"), id={'type': 'cat-del', 'kind': 'modality', 'index': m['id']}, n_clicks=0,
                        className="a-btn a-btn-danger a-btn-sm a-btn-icon", **ui.named(f"Delete modality {m['name']}")),
        ], className="cm-actions"),
    ], className="cm-row", **ui.filter_item(f"{m['name']} {m['description']}"))


def _category_card(c):
    mods = c['modalities']
    fallback = catalog_icon(c['name']).rsplit('/', 1)[-1]
    return html.Div([
        html.Div([
            html.Div([
                _glyph(entity_icon(c.get('icon'), c['name']), "cm-icon cm-icon-lg"),
                html.Div([
                    html.H6(c['name'], className="mb-0"),
                    html.Div(c['description'], className="cm-desc mt-1") if c['description'] else None,
                ], style={'minWidth': 0}),
            ], className="cm-with-icon", style={'minWidth': 0}),
            html.Div([
                html.Button(ui.icon("edit"), id={'type': 'cat-edit', 'kind': 'category', 'index': c['id']}, n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm a-btn-icon", **ui.named(f"Edit category {c['name']}")),
                html.Button(ui.icon("trash"), id={'type': 'cat-del', 'kind': 'category', 'index': c['id']}, n_clicks=0,
                            className="a-btn a-btn-danger a-btn-sm a-btn-icon", **ui.named(f"Delete category {c['name']}")),
            ], className="cm-actions"),
        ], className="a-card-head cm-head"),
        html.Div([
            *[_mod_row(m, fallback) for m in mods],
            html.Div("No modalities yet.", className="text-muted py-2") if not mods else None,
            html.Button(ui.ic("Add modality", "plus"), id={'type': 'cat-add-mod', 'index': c['id']}, n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm mt-2"),
        ], className="a-card-body"),
    ], className="a-card mb-3", **ui.filter_group(f"{c['name']} {c['description']}"))


@callback(Output('cat-tree', 'children'), Input('cat-refresh', 'data'))
def render_tree(_):
    cats = get_catalog_tree()
    if not cats:
        return html.Div("No product categories yet. Use “Add category” to create the first one.",
                        className="a-card a-card-body text-muted")
    return [_category_card(c) for c in cats]


# ---------------------------------------------------------------------
# Add / edit window
# ---------------------------------------------------------------------
@callback(
    Output('cat-ed-modal', 'is_open'),
    Output('cat-ed-title', 'children'),
    Output('cat-ed-name', 'value'),
    Output('cat-ed-desc', 'value'),
    Output('cat-ed-desc-help', 'children'),
    Output('cat-ed-category', 'options'),
    Output('cat-ed-category', 'value'),
    Output('cat-ed-category-wrap', 'style'),
    Output('cat-ed-target', 'data'),
    Output('cat-ed-icon', 'data'),
    Input('cat-add', 'n_clicks'),
    Input({'type': 'cat-edit', 'kind': ALL, 'index': ALL}, 'n_clicks'),
    Input({'type': 'cat-add-mod', 'index': ALL}, 'n_clicks'),
    Input('cat-ed-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def open_editor(*_):
    trig = ctx.triggered_id
    if trig == 'cat-ed-cancel':
        return (False,) + (no_update,) * 9
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    cats = get_catalog_tree()
    options = [{'label': c['name'], 'value': str(c['id'])} for c in cats]
    hide, show = {'display': 'none'}, {}
    cat_help = "Shown on the Products page under the category name."
    mod_help = "For the team's reference (not shown on the website at the moment)."

    if trig == 'cat-add':
        return True, "Add a category", '', '', cat_help, options, None, hide, {'kind': 'category', 'id': None}, None
    if trig.get('type') == 'cat-add-mod':
        cat = next((c for c in cats if c['id'] == trig['index']), None)
        return (True, f"Add a modality to {cat['name'] if cat else 'this category'}", '', '', mod_help,
                options, str(trig['index']), show, {'kind': 'modality', 'id': None}, None)
    if trig['kind'] == 'category':
        cat = next((c for c in cats if c['id'] == trig['index']), None)
        if not cat:
            raise dash.exceptions.PreventUpdate
        return (True, "Edit category", cat['name'], cat['description'], cat_help, options, None, hide,
                {'kind': 'category', 'id': cat['id']}, cat.get('icon'))
    mod = next((m for c in cats for m in c['modalities'] if m['id'] == trig['index']), None)
    if not mod:
        raise dash.exceptions.PreventUpdate
    return (True, "Edit modality", mod['name'], mod['description'], mod_help, options, str(mod['category_id']), show,
            {'kind': 'modality', 'id': mod['id']}, mod.get('icon'))


@callback(
    Output('cat-ed-icon-preview', 'children'),
    Input('cat-ed-icon', 'data'),
    Input('cat-ed-name', 'value'),
)
def icon_preview(key, name):
    """The icon the website will show: the chosen one, or the automatic one from the name."""
    label = _icon_name(key) if key else "Automatic (from the name)"
    return [_glyph(entity_icon(key, name or ''), "cm-icon cm-icon-lg"), html.Span(label, className="cm-icon-label")]


@callback(
    Output('cat-picker-modal', 'is_open'),
    Output('cat-picker-grid', 'children'),
    Input('cat-ed-choose', 'n_clicks'),
    State('cat-ed-icon', 'data'),
    prevent_initial_call=True,
)
def open_picker(n, key):
    if not n:
        raise dash.exceptions.PreventUpdate
    return True, icon_tiles(all_icons(), picker='cat-pick', selected=key)


@callback(
    Output('cat-ed-icon', 'data', allow_duplicate=True),
    Output('cat-picker-modal', 'is_open', allow_duplicate=True),
    Input({'type': 'cat-pick', 'key': ALL}, 'n_clicks'),
    Input('cat-ed-auto', 'n_clicks'),
    prevent_initial_call=True,
)
def pick_icon(_, __):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'cat-ed-auto':
        return None, no_update
    return ctx.triggered_id['key'], False


@callback(
    Output('cat-ed-modal', 'is_open', allow_duplicate=True),
    Output('cat-msg-modal', 'is_open', allow_duplicate=True),
    Output('cat-msg-body', 'children', allow_duplicate=True),
    Output('cat-refresh', 'data', allow_duplicate=True),
    Output('cat-toast', 'children', allow_duplicate=True),
    Output('cat-toast', 'is_open', allow_duplicate=True),
    Input('cat-ed-save', 'n_clicks'),
    State('cat-ed-target', 'data'),
    State('cat-ed-name', 'value'),
    State('cat-ed-desc', 'value'),
    State('cat-ed-category', 'value'),
    State('cat-refresh', 'data'),
    State('cat-ed-icon', 'data'),
    running=[(Output('cat-ed-save', 'disabled'), True, False), (Output('cat-ed-save-label', 'children'), "Saving…", "Save")],
    prevent_initial_call=True,
)
def save_editor(n, target, name, desc, category, refresh, icon):
    if not n or not target:
        raise dash.exceptions.PreventUpdate
    cat_id = int(category) if category and str(category).isdigit() else None
    if target['kind'] == 'category':
        ok, msg = (update_category(target['id'], name, desc, icon) if target['id'] else create_category(name, desc, icon))
    else:
        ok, msg = (update_modality(target['id'], name, desc, cat_id, icon) if target['id']
                   else create_modality(cat_id, name, desc, icon))
    if not ok:   # window stays open so the typed text is kept
        return no_update, True, ui.problem_body("Not saved yet", [("Problem", msg, _problem_field(target, msg))], "Fix this, then press Save again."), \
            no_update, no_update, no_update
    clear_menu_cache()          # R4-03: the Products menu shows the change on the next page load
    return False, no_update, no_update, (refresh or 0) + 1, msg, True


# ---------------------------------------------------------------------
# Delete (confirmation window; refused with a reason when still in use)
# ---------------------------------------------------------------------
@callback(
    Output('cat-delete-modal', 'is_open'),
    Output('cat-delete-title', 'children'),
    Output('cat-delete-text', 'children'),
    Output('cat-del-target', 'data'),
    Input({'type': 'cat-del', 'kind': ALL, 'index': ALL}, 'n_clicks'),
    Input('cat-delete-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def ask_delete(*_):
    trig = ctx.triggered_id
    if trig == 'cat-delete-cancel':
        return False, no_update, no_update, None
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    cats = get_catalog_tree()
    if trig['kind'] == 'category':
        c = next((c for c in cats if c['id'] == trig['index']), None)
        if not c:
            raise dash.exceptions.PreventUpdate
        return True, "Delete category?", [html.B(c['name']), " will be removed from the website. "
                                          "A category can only be deleted once it has no modalities."], trig
    m = next((m for c in cats for m in c['modalities'] if m['id'] == trig['index']), None)
    if not m:
        raise dash.exceptions.PreventUpdate
    return True, "Delete modality?", [html.B(m['name']), " will be removed from the website. "
                                      "A modality can only be deleted once no items use it."], trig


@callback(
    Output('cat-delete-modal', 'is_open', allow_duplicate=True),
    Output('cat-msg-modal', 'is_open', allow_duplicate=True),
    Output('cat-msg-body', 'children', allow_duplicate=True),
    Output('cat-refresh', 'data', allow_duplicate=True),
    Output('cat-toast', 'children', allow_duplicate=True),
    Output('cat-toast', 'is_open', allow_duplicate=True),
    Input('cat-delete-confirm', 'n_clicks'),
    State('cat-del-target', 'data'),
    State('cat-refresh', 'data'),
    running=ui.deleting_state('cat'),
    prevent_initial_call=True,
)
def confirm_delete(n, target, refresh):
    if not n or not target:
        raise dash.exceptions.PreventUpdate
    ok, msg = (delete_category if target['kind'] == 'category' else delete_modality)(target['index'])
    if not ok:
        return False, True, ui.problem_body("Can't delete this yet", intro=msg), no_update, no_update, no_update
    clear_menu_cache()
    return False, no_update, no_update, (refresh or 0) + 1, msg, True


ui.register_message_close('cat')
