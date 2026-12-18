"""
Add / edit an item.   /admin/items/add          -> new item
                      /admin/items/add?id=12   -> edit item 12
                      /admin/items/add?modality=3 -> new item with the modality pre-selected

Photos are uploaded as files (drag & drop or browse). On save they're resized, stored in the
database and the item's image_url becomes '/media/<id>' (see utils/media.py).
Datasheet (A5, Dec 16): an optional PDF. It is stored as soon as it is chosen (table uploaded_files) and linked to
the item on Save; the public product page then shows "Download datasheet". Unlinked uploads are cleared on app start.
The right-hand column previews the item exactly as visitors will see it on the product list.
"""
from urllib.parse import parse_qs

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, ctx, dcc, html, no_update

import admin_ui as ui
from database.db_handler import (DEFAULT_ITEM_IMAGE, create_item, delete_item, find_item_by_name, get_categories_with_types,
                                 get_file_info, get_item_by_id, save_uploaded_file, save_uploaded_image,
                                 set_item_datasheet, update_item_full)
from utils.media import MAX_UPLOAD_BYTES, decode_upload, process_upload, small_preview, validate_upload

dash.register_page(__name__, path='/admin/items/add')

NONE = '_'   # dbc.Select can't show an option whose value is ''


def _product_categories():
    cats = [c for c in (get_categories_with_types() or []) if 'service' not in str(c.get('name', '')).lower()]
    for c in cats:
        c['types'] = [t for t in (c.get('types') or []) if 'service' not in str(t.get('name', '')).lower()]
    return cats


def _field(label, component, help_text=None, required=False):
    return html.Div([
        html.Label([label, html.Span(" *", style={'color': 'var(--st-urgent)'}) if required else None], className="a-label"),
        component,
        html.Div(help_text, className="a-help") if help_text else None,
    ])


def layout():
    cats = _product_categories()
    modality_map = {str(c['id']): [{'label': t['name'], 'value': str(t['id'])} for t in c['types']] for c in cats}

    details = html.Div([
        html.Div(html.H6("Item details"), className="a-card-head"),
        html.Div([
            _field("Item name", dbc.Input(id='item-f-name', className="a-input", placeholder="e.g. Affiniti 70",
                                          maxLength=150), required=True),
            html.Div([
                _field("Category", ui.select(id='item-f-category', className="a-input", value=NONE,
                                              options=[{'label': 'Choose a category', 'value': NONE}] +
                                                      [{'label': c['name'], 'value': str(c['id'])} for c in cats]),
                       required=True),
                _field("Modality", ui.select(id='item-f-modality', className="a-input", value=NONE,
                                              options=[{'label': 'Choose a category first', 'value': NONE}]),
                       "The product list groups items by modality.", required=True),
            ], className="form-grid mt-3"),
            html.Div(_field("Description", dbc.Textarea(id='item-f-desc', className="a-input", style={'height': '150px'},
                                                        placeholder="What it is, key features, typical use. Shown under the item name on the product page."),
                            html.Span(id='item-f-desc-count')), className="mt-3"),
        ], className="a-card-body"),
    ], className="a-card mb-3")

    photo = html.Div([
        html.Div([html.H6("Photo"), html.Span("JPG, PNG, WEBP or GIF · up to "
                                              f"{MAX_UPLOAD_BYTES // 1048576} MB", className="text-muted", style={'fontSize': '.78rem'})],
                 className="a-card-head"),
        html.Div([
            # No 'accept' filter on purpose: the browser would silently ignore a wrong file;
            # instead every file is checked and the admin gets a clear message.
            dcc.Upload(id='item-f-upload', children=html.Div(id='item-photo-drop-inner'), multiple=False,
                       className="photo-drop", className_active="photo-drop dragging",
                       max_size=-1),
            html.Div([
                html.Button(ui.ic("Remove photo", "trash"), id='item-photo-remove', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
                html.Span("Tip: a product on a plain white or transparent background looks best on the cards.",
                          className="a-help m-0"),
            ], id='item-photo-tools', className="d-flex align-items-center gap-3 mt-2 flex-wrap", style={'display': 'none'}),
            html.Div(id='item-photo-error', className="mt-2"),
        ], className="a-card-body"),
    ], className="a-card mb-3")

    datasheet = html.Div([
        html.Div([html.H6("Datasheet"), html.Span(f"Optional · PDF up to {MAX_DATASHEET_BYTES // 1048576} MB",
                                                  className="text-muted", style={'fontSize': '.78rem'})],
                 className="a-card-head"),
        html.Div([
            html.Div(id='item-ds-view'),
            html.Div([
                dcc.Upload(html.Button(ui.ic("Choose PDF", "upload", label_id='item-ds-label'), className="a-btn a-btn-outline a-btn-sm"),
                           id='item-ds-upload', multiple=False, max_size=-1),   # no 'accept': a wrong file gets a pop-up, not silence
                html.Button(ui.ic("Remove datasheet", "trash"), id='item-ds-remove', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm"),
            ], className="d-flex flex-wrap gap-2 mt-2"),
            html.Div("Visitors see a “Download datasheet” button on the product page. Changes take effect when you "
                     "press Save item.", className="a-help mt-2 mb-0"),
        ], className="a-card-body"),
    ], className="a-card mb-3")

    visibility = html.Div([
        html.Div(html.H6("Visibility"), className="a-card-head"),
        html.Div([
            html.Div([html.Div([html.B("Show on website"), html.Span("When off, the item is hidden from the public product list.")], className="t"),
                      dbc.Switch(id='item-f-active', value=True)], className="switch-row"),
            html.Div([html.Div([html.B("Featured"), html.Span("Mark as a highlighted product.")], className="t"),
                      dbc.Switch(id='item-f-featured', value=False)], className="switch-row"),
        ], className="a-card-body py-1"),
    ], className="a-card mb-3")

    danger = html.Div([
        html.Div(html.H6("Delete item"), className="a-card-head"),
        html.Div([
            html.Span("Permanently removes the item and its uploaded photo. This can't be undone. "
                      "To take it off the website temporarily, turn off “Show on website” instead.",
                      className="text-muted", style={'fontSize': '.84rem'}),
            html.Button(ui.ic("Delete item", "trash"), id='item-f-delete', n_clicks=0, className="a-btn a-btn-danger"),
        ], className="a-card-body d-flex justify-content-between align-items-center gap-3 flex-wrap"),
    ], id='item-danger-zone', className="a-card danger-zone mb-3", style={'display': 'none'})

    preview = html.Div([
        html.Div([
            html.Div([html.H6("Preview"), html.Span("How visitors will see it", className="text-muted", style={'fontSize': '.78rem'})],
                     className="a-card-head"),
            html.Div([
                html.Div("Product list", className="a-section-title"),
                html.Div(id='item-preview-card', className="preview-card-wrap mb-3"),
                html.Div("Product page", className="a-section-title"),
                html.Div(id='item-preview-detail'),
            ], className="a-card-body"),
        ], className="a-card"),
    ], className="preview-col")

    return html.Div([
        dcc.Location(id='item-f-url', refresh=False),
        dcc.Location(id='item-f-redirect', refresh=True),
        dcc.Store(id='item-f-id'),
        dcc.Store(id='item-f-modality-map', data=modality_map),
        dcc.Store(id='item-photo-current'),            # existing image_url when editing
        # {'contents': data-uri, 'filename': ..., 'ready': True, 'w', 'h'}, not yet saved. Since Dec 9 'contents' is the
        # already-processed photo (max 1600 px WEBP, a few hundred KB), not the original file (code optimization).
        dcc.Store(id='item-photo-new'),
        dcc.Store(id='item-ds-id'),                    # uploaded_files id of the datasheet (A5)

        ui.page_header("Add item", "Add a product to the catalog.", crumbs=[ui.ADMIN_HOME, ("Items", "/admin/items"), ("Add item", None)], guide='manual-3#s-3-2',
                       title_id='item-f-title', crumbs_id='item-f-crumbs',
                       actions=[dcc.Link(ui.ic("Back to items", "arrow_left"), id='item-f-back', href='/admin/items', className="a-btn a-btn-light")]),
        html.Div([
            html.Div([
                html.Div([
                    details, photo, datasheet, visibility, danger,
                    html.Div([
                        dcc.Link(ui.ic("Cancel", "close"), id='item-f-cancel', href='/admin/items', className="a-btn a-btn-outline"),
                        html.Button(ui.ic("Save item", "save", label_id='item-f-save-label'), id='item-f-save', n_clicks=0, className="a-btn a-btn-primary"),
                    ], className="editor-actions"),
                ]),
                preview,
            ], className="item-editor"),
        ], className="admin-container"),
        ui.delete_modal('item-f'),
        ui.message_window('item-f'),          # problems with the form, duplicates, photo errors (UAT D-12)
    ], className="admin-shell")


# ---------------------------------------------------------------------
# Load (edit mode) or prefill (new item)
# ---------------------------------------------------------------------
@callback(
    Output('item-f-id', 'data'),
    Output('item-f-title', 'children'),
    Output('item-f-crumbs', 'children'),
    Output('item-f-name', 'value'),
    Output('item-f-category', 'value'),
    Output('item-f-modality', 'value'),
    Output('item-f-desc', 'value'),
    Output('item-photo-current', 'data'),
    Output('item-f-active', 'value'),
    Output('item-f-featured', 'value'),
    Output('item-danger-zone', 'style'),
    Output('item-f-cancel', 'href'),
    Output('item-f-back', 'href'),
    Input('item-f-url', 'search'),
    State('item-f-modality-map', 'data'),
)
def load_item(search, modality_map):
    q = parse_qs((search or '').lstrip('?'))
    item_id = q.get('id', [None])[0]
    if item_id and str(item_id).isdigit():
        it = get_item_by_id(int(item_id))
        if it:
            back = f"/admin/item-details?id={it['id']}"
            current = it.get('image_url')
            if not current or str(current).strip() in ('', 'None', DEFAULT_ITEM_IMAGE):
                current = None
            return (it['id'], "Edit item", ui.crumb_links([ui.ADMIN_HOME, ("Items", "/admin/items"), (it['name'], f"/admin/item-details?id={it['id']}"), ("Edit", None)]), it['name'],
                    str(it['category_id']) if it.get('category_id') else NONE,
                    str(it['modality_id']) if it.get('modality_id') else NONE,
                    it.get('description') or '', current, bool(it.get('is_active', True)), bool(it.get('is_featured')),
                    {}, back, back)

    # New item: optionally pre-select the modality the admin was browsing
    cat_val, mod_val = NONE, NONE
    mod = q.get('modality', [None])[0]
    if mod:
        for cid, mods in (modality_map or {}).items():
            if any(m['value'] == str(mod) for m in mods):
                cat_val, mod_val = cid, str(mod)
    cat = q.get('category', [None])[0]
    if cat and cat_val == NONE and str(cat) in (modality_map or {}):
        cat_val = str(cat)
    return (None, "Add item", ui.crumb_links([ui.ADMIN_HOME, ("Items", "/admin/items"), ("Add item", None)]), '', cat_val, mod_val, '', None, True, False,
            {'display': 'none'}, '/admin/items', '/admin/items')


@callback(
    Output('item-f-modality', 'options'),
    Output('item-f-modality', 'value', allow_duplicate=True),
    Input('item-f-category', 'value'),
    State('item-f-modality', 'value'),
    State('item-f-modality-map', 'data'),
    prevent_initial_call='initial_duplicate',
)
def modality_options(category, current, modality_map):
    mods = (modality_map or {}).get(category or '', [])
    if not mods:
        placeholder = 'Choose a category first' if category in (None, NONE) else 'No modalities in this category'
        return [{'label': placeholder, 'value': NONE}], NONE
    opts = [{'label': 'Choose a modality', 'value': NONE}] + mods
    keep = current if any(m['value'] == current for m in mods) else NONE
    return opts, keep


@callback(Output('item-f-desc-count', 'children'), Input('item-f-desc', 'value'))
def desc_count(text):
    n = len(text or '')
    return f"{n} characters" if n else "Plain text."


# ---------------------------------------------------------------------
# Photo: upload / remove
# ---------------------------------------------------------------------
@callback(
    Output('item-photo-new', 'data'),
    Output('item-photo-error', 'children'),
    Output('item-f-upload', 'contents'),
    Output('item-f-msg-modal', 'is_open', allow_duplicate=True),
    Output('item-f-msg-body', 'children', allow_duplicate=True),
    Input('item-f-upload', 'contents'),
    State('item-f-upload', 'filename'),
    prevent_initial_call=True,
)
def receive_upload(contents, filename):
    if not contents:
        raise dash.exceptions.PreventUpdate
    err = validate_upload(contents, filename or 'This file')
    if err:
        return no_update, None, None, True, ui.problem_body(
            "This photo can't be used", [("Photo", err)],
            "Nothing was changed. Choose another photo: JPG, PNG, WEBP or GIF, up to 8 MB.")
    # Shrink it now, once, and keep only the small result for the preview and Save (code optimization, Dec 9).
    try:
        small, w, h = small_preview(contents)
    except Exception as e:
        print(f"[add_item] photo processing failed: {e}")
        return no_update, None, None, True, ui.problem_body(
            "This photo can't be used", [("Photo", "it could not be processed.")],
            "Nothing was changed. Choose another photo: JPG, PNG, WEBP or GIF, up to 8 MB.")
    # Clear the Upload's own copy (the big original) so picking the same file again still triggers
    return {'contents': small, 'filename': filename, 'ready': True, 'w': w, 'h': h}, None, None, no_update, no_update


@callback(
    Output('item-photo-new', 'data', allow_duplicate=True),
    Output('item-photo-current', 'data', allow_duplicate=True),
    Input('item-photo-remove', 'n_clicks'),
    prevent_initial_call=True,
)
def remove_photo(n):
    if not n:
        raise dash.exceptions.PreventUpdate
    return None, None


# ---------------------------------------------------------------------
# Dropzone content + live preview
# ---------------------------------------------------------------------
@callback(
    Output('item-photo-drop-inner', 'children'),
    Output('item-photo-tools', 'style'),
    Output('item-preview-card', 'children'),
    Output('item-preview-detail', 'children'),
    Input('item-f-name', 'value'),
    Input('item-f-desc', 'value'),
    Input('item-f-category', 'value'),
    Input('item-f-modality', 'value'),
    Input('item-photo-new', 'data'),
    Input('item-photo-current', 'data'),
    State('item-f-category', 'options'),
    State('item-f-modality', 'options'),
)
def render_preview(name, desc, category, modality, new_photo, current, cat_opts, mod_opts):
    if new_photo:
        src, label, sub = new_photo['contents'], new_photo['filename'], "New photo · saved when you click Save item"
    elif current:
        src, label, sub = ui.item_image_src(current), "Current photo", "Drop a new file here to replace it"
    else:
        src = None

    if src:
        drop = html.Div([
            ui.photo_slot(src, cls="thumb"),
            html.Div([html.B(label), html.Span(sub), html.Div("Click or drop another photo to replace", className="a-help")],
                     className="meta"),
        ], className="photo-current")
        tools = {'display': 'flex'}
    else:
        drop = html.Div([
            html.Div("⬆", className="big"),
            html.Div([html.B("Drag a photo here"), " or ", html.Span("browse your files", style={'color': 'var(--green)', 'textDecoration': 'underline'})]),
            html.Div("It's resized automatically, so phone photos are fine.", className="hint mt-1"),
        ])
        tools = {'display': 'none'}

    title = (name or '').strip() or "Item name"
    img = src or DEFAULT_ITEM_IMAGE
    card = html.Div([
        ui.photo_slot(img, alt=title),
        html.P(title, className="item-card-title"),
    ], className="item-card")

    def label_of(opts, v):
        return next((o['label'] for o in (opts or []) if o['value'] == v and v != NONE), '—')
    text = (desc or '').strip() or "No description yet."
    detail = html.Div([
        ui.photo_slot(img, cls="img"),
        html.Div([
            html.H5(title),
            html.P(text if len(text) <= 180 else text[:180].rsplit(' ', 1)[0] + '…'),
            html.Div([html.B("Category: "), label_of(cat_opts, category)], className="meta"),
            html.Div([html.B("Modality: "), label_of(mod_opts, modality)], className="meta"),
        ]),
    ], className="preview-detail")
    return drop, tools, card, detail


# ---------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------
@callback(
    Output('item-f-msg-modal', 'is_open'),
    Output('item-f-msg-body', 'children'),
    Output('item-f-redirect', 'href'),
    Input('item-f-save', 'n_clicks'),
    State('item-f-id', 'data'),
    State('item-f-name', 'value'),
    State('item-f-modality', 'value'),
    State('item-f-desc', 'value'),
    State('item-f-category', 'value'),
    State('item-photo-new', 'data'),
    State('item-photo-current', 'data'),
    State('item-f-active', 'value'),
    State('item-f-featured', 'value'),
    State('item-ds-id', 'data'),
    running=[(Output('item-f-save', 'disabled'), True, False),
             (Output('item-f-save-label', 'children'), "Saving…", "Save item")],
    prevent_initial_call=True,
)
def save_item(n, item_id, name, modality, desc, category, new_photo, current, active, featured, datasheet_id):
    if not n:
        raise dash.exceptions.PreventUpdate
    name = (name or '').strip()
    problems = []
    if not name:
        problems.append(("Item name", "is required.", 'item-f-name'))
    if not modality or modality == NONE:
        problems.append(("Category and modality", "choose a category, then a modality.",
                         'item-f-modality' if category and category != NONE else 'item-f-category'))
    if problems:
        return True, ui.problem_body("Please check the item", problems,
                                     "The item has not been saved yet. Fix the following, then press Save item again:"), no_update

    # One product per name in a modality (UAT D-12: always say so; Save is disabled while saving,
    # so a double click can't add it twice).
    same = find_item_by_name(name, int(modality), exclude_id=item_id)
    if same:
        return True, ui.problem_body(
            "This item already exists",
            intro=[html.Span(["An item named ", html.B(f"“{same['name']}”"),
                              " is already in this modality, so nothing was saved. Use a different name, "
                              "or open the existing item."])],
            extra=[dcc.Link(ui.ic("Open existing item", "eye"), href=f"/admin/item-details?id={same['id']}",
                            className="a-btn a-btn-outline"),
                   ui.field_marks([('item-f-name', "An item with this name is already in this modality.")])]), no_update

    image_url = current or DEFAULT_ITEM_IMAGE
    if new_photo:
        try:
            if new_photo.get('ready'):                 # already processed when it was chosen
                mime, data = decode_upload(new_photo['contents'])
                w, h = new_photo.get('w'), new_photo.get('h')
            else:
                mime, data, w, h = process_upload(new_photo['contents'])
            img_id = save_uploaded_image(new_photo.get('filename'), mime, data, w, h)
        except Exception as e:
            print(f"[add_item] photo processing failed: {e}")
            img_id = None
        if not img_id:
            return True, ui.problem_body("The photo couldn't be saved", [("Photo", "it could not be processed.")],
                                         "Nothing was saved. Please try a different photo."), no_update
        image_url = f"/media/{img_id}"

    desc = (desc or '').strip()
    if item_id:
        ok = update_item_full(item_id, name, int(modality), desc, image_url, bool(active), bool(featured))
        target = item_id if ok else None
    else:
        target = create_item(name, int(modality), desc, image_url, bool(active), bool(featured))
    if not target:
        return True, ui.problem_body("The item couldn't be saved",
                                     intro="Check the internet or database connection and press Save item again."), no_update
    set_item_datasheet(target, datasheet_id or None)
    return no_update, no_update, f"/admin/item-details?id={target}&saved=1"


# ---------------------------------------------------------------------
# Datasheet (A5)
# ---------------------------------------------------------------------
MAX_DATASHEET_BYTES = 10 * 1048576


def _size(n):
    return f"{n / 1048576:.1f} MB" if (n or 0) >= 1048576 else f"{max(1, round((n or 0) / 1024))} KB"


@callback(Output('item-ds-id', 'data'), Input('item-f-url', 'search'))
def load_datasheet(search):
    q = parse_qs((search or '').lstrip('?'))
    item_id = q.get('id', [None])[0]
    if item_id and str(item_id).isdigit():
        it = get_item_by_id(int(item_id)) or {}
        return it.get('datasheet_file_id')
    return None


@callback(
    Output('item-ds-view', 'children'),
    Output('item-ds-remove', 'style'),
    Output('item-ds-label', 'children'),
    Input('item-ds-id', 'data'),
)
def show_datasheet(file_id):
    info = get_file_info(file_id) if file_id else None
    if not info:
        return (html.Div("No datasheet. The product page shows no Download button.", className="text-muted small"),
                {'display': 'none'}, "Choose PDF")
    return (html.Div([ui.icon("file_text"), html.A(info['filename'], href=f"/files/{info['id']}/{info['filename']}",
                                              target="_blank", rel="noopener", title="Open the PDF in a new tab"),
                      html.Span(_size(info['size_bytes']), className="text-muted small")], className="ds-file"),
            {}, "Replace PDF")


@callback(
    Output('item-ds-id', 'data', allow_duplicate=True),
    Output('item-ds-upload', 'contents'),
    Output('item-f-msg-modal', 'is_open', allow_duplicate=True),
    Output('item-f-msg-body', 'children', allow_duplicate=True),
    Input('item-ds-upload', 'contents'),
    Input('item-ds-remove', 'n_clicks'),
    State('item-ds-upload', 'filename'),
    prevent_initial_call=True,
)
def receive_datasheet(contents, _remove, filename):
    if ctx.triggered_id == 'item-ds-remove':
        return None, no_update, no_update, no_update
    if not contents:
        raise dash.exceptions.PreventUpdate
    import base64
    from utils.auth import current_email

    def bad(reason):
        return no_update, None, True, ui.problem_body("Datasheet not added", [("Datasheet", reason)])
    try:
        data = base64.b64decode(contents.split(',', 1)[1])
    except Exception:
        return bad("the file could not be read.")
    if not (filename or '').lower().endswith('.pdf') or not data.startswith(b'%PDF'):
        return bad("choose a PDF file (.pdf).")
    if len(data) > MAX_DATASHEET_BYTES:
        return bad(f"the file is {_size(len(data))}; the limit is {MAX_DATASHEET_BYTES // 1048576} MB.")
    file_id = save_uploaded_file(filename, 'application/pdf', data, current_email())
    del data
    if not file_id:
        return bad("it couldn't be saved. Please try again.")
    return file_id, None, no_update, no_update


# ---------------------------------------------------------------------
# Delete (same confirmation window as the item list, UAT D-13)
# ---------------------------------------------------------------------
@callback(
    Output('item-f-delete-modal', 'is_open'),
    Output('item-f-delete-text', 'children'),
    Input('item-f-delete', 'n_clicks'),
    Input('item-f-delete-cancel', 'n_clicks'),
    State('item-f-id', 'data'),
    prevent_initial_call=True,
)
def ask_delete_from_editor(_open, _cancel, item_id):
    if ctx.triggered_id == 'item-f-delete-cancel':
        return False, no_update
    if not (ctx.triggered and ctx.triggered[0].get('value')) or not item_id:
        raise dash.exceptions.PreventUpdate
    item = get_item_by_id(item_id)
    if not item:
        raise dash.exceptions.PreventUpdate
    return True, ui.delete_item_text(item['name'])


@callback(
    Output('item-f-delete-modal', 'is_open', allow_duplicate=True),
    Output('item-f-redirect', 'href', allow_duplicate=True),
    Output('item-f-msg-modal', 'is_open', allow_duplicate=True),
    Output('item-f-msg-body', 'children', allow_duplicate=True),
    Input('item-f-delete-confirm', 'n_clicks'),
    State('item-f-id', 'data'),
    running=ui.deleting_state('item-f'),
    prevent_initial_call=True,
)
def delete_from_editor(n, item_id):
    if not n or not item_id:
        raise dash.exceptions.PreventUpdate
    ok, message = delete_item(item_id)
    if ok:
        return False, "/admin/items?deleted=1", no_update, no_update
    return False, no_update, True, ui.problem_body("The item couldn't be deleted", intro=message)


ui.register_message_close('item-f')
