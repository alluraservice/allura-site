"""
Icons bank (admin sidebar › Catalog). UAT change C-13.

Every icon the site can use, in one place:
- the Allura Icon Set and the new UI / modality icons in assets/icons (groups "Catalog" and "Buttons"),
- SVGs uploaded here (group "Uploaded"): cleaned by utils/icons.clean_svg, stored in the uploaded_icons table
  (Render wipes the project folder on deploy) and served at /icons/<id>.svg (register_icon_routes).
Search (C-01) and a group filter at the top. Uploaded icons can be deleted while nothing uses them.
icon_tiles() draws the grid and is reused as the icon picker for categories and modalities (C-09).
"""
import base64

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html, no_update
from flask import Response, abort

import admin_ui as ui
from database.db_handler import delete_uploaded_icon, get_uploaded_icon_svg, list_uploaded_icons, save_uploaded_icon
from utils.icons import GROUPS, MAX_SVG_BYTES, clean_svg, file_icons, nice_name

dash.register_page(__name__, path='/admin/icons')


def register_icon_routes(server):
    """Uploaded icons at /icons/<id>.svg. Public, because the website's catalog cards show them (C-09)."""
    @server.route('/icons/<int:icon_id>.svg')
    def uploaded_icon(icon_id):
        svg = get_uploaded_icon_svg(icon_id)
        if not svg:
            abort(404)
        resp = Response(svg, mimetype='image/svg+xml')
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        resp.headers['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'"
        resp.headers['Cache-Control'] = 'public, max-age=3600'
        return resp


def all_icons():
    """File icons plus uploads, as [{'key', 'name', 'group', 'src', 'id'?}]."""
    uploads = [{'key': f"upload:{r['id']}", 'name': r['name'], 'group': 'uploaded', 'src': f"/icons/{r['id']}.svg",
                'id': r['id']} for r in (list_uploaded_icons() or [])]
    return file_icons() + uploads


def icon_tiles(icons, picker=None, selected=None, deletable=False):
    """The icon grid. picker = id 'type' for clickable tiles (C-09 picker); deletable = trash button on uploads."""
    group_name = dict(GROUPS)
    tiles = []
    for i in icons:
        glyph = html.Span(html.Span(className="btn-i", style={'--i': f"url('{i['src']}')"}), className="icon-tile bank-tile")
        body = [glyph, html.Div(i['name'], className="bank-name"),
                html.Div(group_name.get(i['group'], ''), className="bank-group")]
        search = f"{i['name']} {i['key']} {group_name.get(i['group'], '')}"
        cls = "bank-card" + (" selected" if selected and i['key'] == selected else "")
        if picker:
            tiles.append(html.Button(body, id={'type': picker, 'key': i['key']}, n_clicks=0, className=cls + " bank-pick",
                                     **ui.named(f"Choose icon {i['name']}"), **ui.filter_item(search)))
            continue
        if deletable and i['group'] == 'uploaded':
            body.append(html.Button(ui.icon("trash"), id={'type': 'icons-del', 'index': i['id']}, n_clicks=0,
                                    className="a-btn a-btn-danger a-btn-sm a-btn-icon bank-del",
                                    **ui.named(f"Delete icon {i['name']}")))
        tiles.append(html.Div(body, className=cls, title=i['key'], **ui.filter_item(search)))
    return html.Div(tiles, className="bank-grid")


def layout(*args, **kwargs):
    upload = html.Div([
        html.Div([html.H6("Add an icon"),
                  html.Span(f"SVG only, up to {MAX_SVG_BYTES // 1024} KB. Scripts, links and styles are removed "
                            "automatically; the icon is shown in Allura green.", className="text-muted",
                            style={'fontSize': '.78rem'})], className="a-card-head"),
        html.Div([
            ui.labeled("Name", dbc.Input(id='icons-name', className="a-input", maxLength=80, placeholder="e.g. Dialysis"),
                       for_id='icons-name', cls="grow"),
            ui.labeled("File", html.Div([
                dcc.Upload(html.Span(ui.ic("Choose SVG", "upload"), className="a-btn a-btn-outline"), id='icons-upload',
                           accept='.svg,image/svg+xml', multiple=False, max_size=-1),
                html.Span("No file chosen", id='icons-file-name', className="text-muted bank-file"),
            ], className="d-flex align-items-center gap-2"), cls="fit"),
            html.Button(ui.ic("Add to bank", "plus", label_id='icons-add-label'), id='icons-add', n_clicks=0,
                        className="a-btn a-btn-primary"),
        ], className="a-card-body a-toolbar"),
    ], className="a-card mb-3")

    return html.Div([
        dcc.Store(id='icons-refresh', data=0),
        dcc.Store(id='icons-file'),
        dcc.Store(id='icons-del-target'),
        ui.page_header("Icons bank", "Icons for categories, modalities and buttons. Add your own as SVG.",
                       crumbs=[ui.ADMIN_HOME, ("Catalog", "/admin/items"), ("Icons bank", None)],
                       guide='manual-3'),   # User guide button on every admin page (D19, D16-06)
        html.Div([
            dbc.Alert(id='icons-toast', is_open=False, duration=5000, dismissable=True, className="a-alert a-alert-ok mb-3"),
            upload,
            html.Div([
                ui.search_box('#icon-grid-wrap', "Icon name, e.g. ultrasound or save…", 'icons-search'),
                ui.labeled("Group", ui.select(id='icons-group', value='all', className="a-input",
                                               options=[{'label': 'All icons', 'value': 'all'}] +
                                                       [{'label': n, 'value': k} for k, n in GROUPS]),
                           for_id='icons-group', cls="fit-160"),
            ], className="list-search"),
            html.Div([html.Div(id='icon-grid'), ui.filter_empty()], id='icon-grid-wrap'),
        ], className="admin-container"),
        ui.delete_modal('icons', "Delete icon?"),
        ui.message_window('icons'),
    ], className="admin-shell")


@callback(Output('icon-grid', 'children'), Input('icons-refresh', 'data'), Input('icons-group', 'value'))
def render_grid(_, group):
    icons = all_icons()
    if group and group != 'all':
        icons = [i for i in icons if i['group'] == group]
    if not icons:
        return html.Div("No uploaded icons yet. Add one above." if group == 'uploaded' else "No icons.",
                        className="a-card a-card-body text-muted")
    return icon_tiles(icons, deletable=True)


# ---------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------
@callback(
    Output('icons-file', 'data'),
    Output('icons-file-name', 'children'),
    Output('icons-name', 'value'),
    Output('icons-upload', 'contents'),
    Input('icons-upload', 'contents'),
    State('icons-upload', 'filename'),
    State('icons-name', 'value'),
    prevent_initial_call=True,
)
def receive_file(contents, filename, name):
    if not contents:
        raise dash.exceptions.PreventUpdate
    suggested = name or nice_name((filename or 'icon').rsplit('.', 1)[0])
    # Clear the Upload's own copy so choosing the same file again still triggers
    return {'contents': contents, 'filename': filename}, filename or "icon.svg", suggested, None


@callback(
    Output('icons-refresh', 'data', allow_duplicate=True),
    Output('icons-toast', 'children', allow_duplicate=True),
    Output('icons-toast', 'is_open', allow_duplicate=True),
    Output('icons-msg-modal', 'is_open', allow_duplicate=True),
    Output('icons-msg-body', 'children', allow_duplicate=True),
    Output('icons-file', 'data', allow_duplicate=True),
    Output('icons-file-name', 'children', allow_duplicate=True),
    Output('icons-name', 'value', allow_duplicate=True),
    Input('icons-add', 'n_clicks'),
    State('icons-name', 'value'),
    State('icons-file', 'data'),
    State('icons-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=[(Output('icons-add', 'disabled'), True, False), (Output('icons-add-label', 'children'), "Adding…", "Add to bank")],
    prevent_initial_call=True,
)
def add_icon(n, name, file, refresh, s_email):
    if not n:
        raise dash.exceptions.PreventUpdate
    keep = (no_update,) * 3
    name = ' '.join((name or '').split())
    problems = []
    if not name:
        problems.append(("Name", "enter a name for the icon.", 'icons-name'))
    if not file:
        problems.append(("File", "choose an SVG file.", 'icons-upload'))
    if problems:
        return (no_update, no_update, no_update, True,
                ui.problem_body("Not added yet", problems, "Fix the following, then press Add to bank again:")) + keep
    try:
        header, b64 = file['contents'].split(',', 1)
        data = base64.b64decode(b64)
        if not (file.get('filename') or '').lower().endswith('.svg') and 'svg' not in header:
            raise ValueError("Only SVG files can be added to the Icons bank.")
        svg = clean_svg(data)
    except ValueError as e:
        return (no_update, no_update, no_update, True,
                ui.problem_body("This file can't be used", [("File", str(e))])) + keep
    except Exception:
        return (no_update, no_update, no_update, True,
                ui.problem_body("This file can't be used", [("File", "it couldn't be read.")])) + keep
    if not save_uploaded_icon(name[:80], svg, s_email):
        return (no_update, no_update, no_update, True,
                ui.problem_body("Not added", intro="The icon couldn't be saved. Please try again.")) + keep
    return (refresh or 0) + 1, f"Icon “{name}” added to the bank.", True, no_update, no_update, None, "No file chosen", ''


# ---------------------------------------------------------------------
# Delete (uploaded icons only)
# ---------------------------------------------------------------------
@callback(
    Output('icons-delete-modal', 'is_open'),
    Output('icons-delete-text', 'children'),
    Output('icons-del-target', 'data'),
    Input({'type': 'icons-del', 'index': ALL}, 'n_clicks'),
    Input('icons-delete-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def ask_delete(_, __):
    if ctx.triggered_id == 'icons-delete-cancel':
        return False, no_update, None
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    icon_id = ctx.triggered_id['index']
    name = next((r['name'] for r in (list_uploaded_icons() or []) if r['id'] == icon_id), 'This icon')
    return True, [html.B(name), " will be removed from the Icons bank. Icons in use by a category or modality "
                  "can't be deleted."], icon_id


@callback(
    Output('icons-delete-modal', 'is_open', allow_duplicate=True),
    Output('icons-refresh', 'data', allow_duplicate=True),
    Output('icons-toast', 'children', allow_duplicate=True),
    Output('icons-toast', 'is_open', allow_duplicate=True),
    Output('icons-msg-modal', 'is_open', allow_duplicate=True),
    Output('icons-msg-body', 'children', allow_duplicate=True),
    Input('icons-delete-confirm', 'n_clicks'),
    State('icons-del-target', 'data'),
    State('icons-refresh', 'data'),
    running=ui.deleting_state('icons'),
    prevent_initial_call=True,
)
def confirm_delete(n, icon_id, refresh):
    if not n or not icon_id:
        raise dash.exceptions.PreventUpdate
    ok, msg = delete_uploaded_icon(icon_id)
    if not ok:
        return False, no_update, no_update, no_update, True, ui.problem_body("Can't delete this icon yet", intro=msg)
    return False, (refresh or 0) + 1, msg, True, no_update, no_update


ui.register_message_close('icons')
