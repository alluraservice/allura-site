"""
Quotation lines editor, used in Admin › Inquiries › Print / PDF › Quotation.

R4-13 to R4-15 (Dec 16 Round 4 UAT): every line is made of ordinary text boxes, not a spreadsheet-style table.
  - Enter goes to the next box (Title → Qty → Unit → Unit price → next line); Enter in the last box of the last line
    adds a line (assets/js/quote_editor.js). The two bigger boxes (More title lines, Details) keep Enter for new lines.
  - Backspace deletes one character, as in any text box (R4-14).
  - Qty, Unit price and the prices after "|" accept numbers only ("1250000", "1,250,000.50"); anything else shows a
    message at once and blocks the quotation with a list of what to fix. Nothing is dropped silently (R4-15).

Part E (R4-10, R4-11, Dec 17): the lines follow Allura's quotation format (utils/quotations.py):
  - Item: numbered. Title (bold), More title lines (bold, e.g. "Mindray SV-300 S/N: …", "Location: …"), Details
    (headings, "- bullets", "- part | price"), Qty + Unit, Unit price, and an optional photo: a product photo from
    Items or a picture uploaded here (R4-10).
  - Cost line: not numbered, a title and a price only, e.g. "Travel, transportation, accommodation and other costs".
  - Part of the item above (one price) (Dec 19): a second machine sold together with the item above it. Its own title,
    details and Offer details, but in the Price Summary it shares one row and one price with that item, so its Unit
    price may stay empty (no more "Php 0.00" rows).

The rows live in the page (pattern-matching ids {'type': 'qli', 'col': ..., 'row': ...}); the server reads them only
when the total is shown and when the quotation is saved. This module is under pages.admin, so its callbacks are
protected by the sign-in check like every admin page (utils/auth.py).
"""
import json

import dash
from dash import ALL, MATCH, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
from utils import quotations as Q

COLS = ('kind', 'title', 'sub', 'details', 'qty', 'unit', 'price', 'photo')
UNITS = Q.UNITS
NUMBER_HELP = Q.NUMBER_HELP
DETAILS_HELP = ("One per line. A line on its own is a bold heading (e.g. Scope of Work). Start a line with - for a "
                "bullet. Add | and a price for a part with its own price, e.g. - Flow Sensor | 59,670.00. "
                "If Unit price is empty, the parts' prices are added up.")
HIDE = {'display': 'none'}


def new_row(key, title='', kind='item', qty='1', unit='lot', price='', sub='', details='', photo=None):
    return {'key': key, 'kind': kind, 'title': title, 'sub': sub, 'details': details, 'qty': qty, 'unit': unit,
            'price': price, 'photo': photo}


def _photo_options():
    """Product photos from Items (active and hidden), for the photo box of an item line."""
    from database.db_handler import get_all_items
    try:
        items = get_all_items(include_hidden=True)
    except Exception as e:
        print(f"[quote_editor] items not loaded: {e}")
        items = []
    return [{'label': i['name'], 'value': i['image_url']} for i in items if (i.get('image_url') or '').strip()]


def _for(bid):
    # Dash writes a pattern-matching id as JSON with sorted keys, which is what htmlFor must match
    return json.dumps(bid, sort_keys=True, separators=(',', ':'))


def _row(r, n, photos):
    k = r['key']
    cost = r.get('kind') == 'cost'

    def box(col, placeholder, cls, label, **kw):
        bid = {'type': 'qli', 'col': col, 'row': k}
        # dcc.Input takes no aria-label, so the label above the box names it (htmlFor)
        return html.Div([
            html.Label(label, className="qli-lbl", htmlFor=_for(bid)),
            dcc.Input(id=bid, value=r.get(col) or '', type='text', debounce=False,
                      placeholder=placeholder, className=f"a-input qli qli-{col}", autoComplete='off', **kw),
            html.Div(id={'type': 'qli-err', 'col': col, 'row': k}, className="qli-err"),
        ], className=f"qli-cell qli-nav {cls}")

    def area(col, label, help_text, rows):
        bid = {'type': 'qli', 'col': col, 'row': k}
        return html.Div([
            html.Label(label, className="qli-lbl", htmlFor=_for(bid)),
            dcc.Textarea(id=bid, value=r.get(col) or '', rows=rows, className="a-input qli-area"),
            html.Div(help_text, className="a-help") if help_text else None,
            html.Div(id={'type': 'qli-err', 'col': col, 'row': k}, className="qli-err") if col == 'details' else None,
        ], className="qli-cell")

    options = list(photos)
    if r.get('photo') and not any(o['value'] == r['photo'] for o in options):
        options.insert(0, {'label': "Uploaded picture", 'value': r['photo']})
    photo_id = {'type': 'qli', 'col': 'photo', 'row': k}
    more = html.Div([
        html.Div([
            area('sub', "More title lines (bold)", "e.g. the model and serial no., the machine, the location.", 3),
            html.Div([
                html.Label("Photo (optional)", className="qli-lbl", htmlFor=_for(photo_id)),
                html.Div([
                    dcc.Dropdown(id=photo_id, options=options, value=r.get('photo'), clearable=True, searchable=True,
                                 placeholder="Choose a product photo…", className="qli-photo"),
                    dcc.Upload(html.Button(ui.ic("Upload", "upload"), type="button", className="a-btn a-btn-outline a-btn-sm"),
                               id={'type': 'qli-up', 'row': k}, accept="image/*", multiple=False),
                ], className="qli-photo-row"),
                html.Div(id={'type': 'qli-up-msg', 'row': k}, className="qli-err"),
            ], className="qli-cell"),
        ], className="qli-col"),
        area('details', "Details", DETAILS_HELP, 7),
    ], id={'type': 'qli-more', 'row': k}, className="qli-more", style=HIDE if cost else None)

    return html.Div([
        html.Div([
            html.Span(f"Line {n}", className="qli-n"),
            dcc.RadioItems(id={'type': 'qli', 'col': 'kind', 'row': k}, value=r.get('kind') or 'item', inline=True,
                           className="qli-kind", inputClassName="me-1", labelClassName="me-3",
                           options=[{'label': "Item (numbered)", 'value': 'item'},
                                    {'label': "Part of the item above (one price)", 'value': 'bundle'},
                                    {'label': "Cost line (e.g. travel)", 'value': 'cost'}]),
            html.Button(ui.icon("trash"), id={'type': 'qli-del', 'row': k}, n_clicks=0, tabIndex='-1',
                        className="a-btn a-btn-outline a-btn-sm a-btn-icon qli-del ms-auto", **ui.named(f"Remove line {n}")),
        ], className="qli-top"),
        html.Div([
            box('title', "e.g. REPAIR & PARTS REPLACEMENT —", "c-item", "Title"),
            html.Div([box('qty', "1", "c-qty", "Qty", inputMode='decimal'),
                      box('unit', "lot", "c-unit", "Unit", list='qli-units')],
                     id={'type': 'qli-qtybox', 'row': k}, className="qli-qtybox", style=HIDE if cost else None),
            box('price', "auto", "c-price", "Unit price (PHP)", inputMode='decimal'),
            html.Div([html.Div("Total (PHP)", className="qli-lbl"),
                      html.Div(id={'type': 'qli-amount', 'row': k}, className="qli-amount")], className="c-amount"),
        ], className="qli-main"),
        more,
    ], className="qli-line", **{'data-row': str(k)})


def editor():
    """The editor block (rows, Add line). The rows are drawn by draw_rows from the 'inq-pr-rows' store."""
    return html.Div([
        dcc.Store(id='inq-pr-rows', data=[new_row(1)]),
        html.Datalist([html.Option(value=u) for u in UNITS], id='qli-units'),
        html.Div(id='inq-pr-lines', className="qli-body"),
        html.Div([
            html.Button(ui.ic("Add line", "plus"), id='inq-pr-add-row', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            html.Span("Enter moves to the next box; Enter in the last box adds a line.", className="handle-hint"),
        ], className="d-flex align-items-center gap-3 mt-2"),
    ], className="qli-editor")


def current_rows(keys, values_by_col):
    """Rows as typed now, from the State lists of each column (same order as the keys)."""
    return [{'key': k, **{c: ((values_by_col.get(c) or [])[i] if i < len(values_by_col.get(c) or []) else None)
                          for c in COLS}} for i, k in enumerate(keys)]


def rows_from_states(rows, values):
    """values: the State lists in COLS order (as passed to a callback)."""
    return current_rows([r['key'] for r in rows or []], dict(zip(COLS, values)))


def check_rows(rows, with_fields=False):
    """Returns (computed lines, problems): see quotations.compute. Nothing is dropped silently (R4-15).
    with_fields=True: problems are (where, what, element id of the box) for the D18-02 highlight."""
    computed, problems = Q.compute(rows, with_fields=with_fields)
    if with_fields:
        problems = [(w, why, {'type': 'qli', 'col': col, 'row': key}) for w, why, col, key in problems]
    return computed, problems


STATES = [State({'type': 'qli', 'col': c, 'row': ALL}, 'value') for c in COLS]
INPUTS = [Input({'type': 'qli', 'col': c, 'row': ALL}, 'value') for c in COLS]


# ---------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------
@callback(Output('inq-pr-lines', 'children'), Input('inq-pr-rows', 'data'))
def draw_rows(rows):
    """Draws the rows. Runs only when a line is added or removed (or the window is opened), never while typing,
    so the cursor is never lost."""
    photos = _photo_options()
    return [_row(r, n, photos) for n, r in enumerate(rows or [], 1)]


@callback(
    Output('inq-pr-rows', 'data', allow_duplicate=True),
    Input('inq-pr-add-row', 'n_clicks'),
    Input({'type': 'qli-del', 'row': ALL}, 'n_clicks'),
    State('inq-pr-rows', 'data'),
    *STATES,
    prevent_initial_call=True,
)
def add_or_remove(_add, _del, rows, *values):
    t = ctx.triggered_id
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    keys = [r['key'] for r in rows or []]
    now = rows_from_states(rows, values)
    if t == 'inq-pr-add-row':
        return now + [new_row(max(keys or [0]) + 1)]
    if isinstance(t, dict) and t.get('type') == 'qli-del':
        left = [r for r in now if r['key'] != t['row']]
        return left or [new_row(max(keys or [0]) + 1)]
    raise dash.exceptions.PreventUpdate


@callback(
    Output({'type': 'qli', 'col': 'photo', 'row': MATCH}, 'options'),
    Output({'type': 'qli', 'col': 'photo', 'row': MATCH}, 'value'),
    Output({'type': 'qli-up-msg', 'row': MATCH}, 'children'),
    Output({'type': 'qli-up', 'row': MATCH}, 'contents'),
    Input({'type': 'qli-up', 'row': MATCH}, 'contents'),
    State({'type': 'qli-up', 'row': MATCH}, 'filename'),
    State({'type': 'qli', 'col': 'photo', 'row': MATCH}, 'options'),
    prevent_initial_call=True,
)
def upload_photo(contents, filename, options):
    """R4-10: a picture for one line (e.g. the client's machine). Made smaller like item photos and kept in the
    database (uploaded_images), so it is still there when the quotation is opened again."""
    if not contents:
        raise dash.exceptions.PreventUpdate
    from database.db_handler import save_uploaded_image
    from utils.media import process_upload, release_memory, validate_upload
    problem = validate_upload(contents, filename or 'picture')
    if problem:
        return no_update, no_update, problem, None
    mime, data, w, h = process_upload(contents)
    image_id = save_uploaded_image(filename or 'quotation-photo', mime, data, w, h)
    del data
    release_memory()
    if not image_id:
        return no_update, no_update, "The picture couldn't be saved. Please try again.", None
    value = f"media/{image_id}"
    return ([{'label': f"Uploaded: {filename or 'picture'}", 'value': value}] + (options or []), value, "", None)


# The message under a Qty or Unit price box, at once in the browser (no trip to the server)
_CHECK_JS = """
    function(value) {
        var s = (value === null || value === undefined) ? '' : String(value).trim();
        if (s === '') { return ''; }
        var ok = /^(PHP|Php|P|₱)?\\s*(\\d{1,3}(,\\d{3})+|\\d+)(\\.\\d+)?$/.test(s);
        return ok ? '' : 'Numbers only, e.g. 1250000 or 1,250,000.50';
    }
"""
for _col in ('qty', 'price'):
    clientside_callback(
        _CHECK_JS,
        Output({'type': 'qli-err', 'col': _col, 'row': MATCH}, 'children'),
        Input({'type': 'qli', 'col': _col, 'row': MATCH}, 'value'),
    )

# Shows or hides the item-only boxes when the line type changes
clientside_callback(
    """
    function(kind) {
        var hide = {display: 'none'};
        return kind === 'cost' ? [hide, hide] : [{}, {}];
    }
    """,
    Output({'type': 'qli-more', 'row': MATCH}, 'style'),
    Output({'type': 'qli-qtybox', 'row': MATCH}, 'style'),
    Input({'type': 'qli', 'col': 'kind', 'row': MATCH}, 'value'),
)

# The line's total and any price after "|" that isn't a number, worked out in the browser as staff type
clientside_callback(
    """
    function(kind, qty, price, details) {
        function num(v) {
            var s = (v === null || v === undefined) ? '' : String(v).trim();
            if (s === '') { return null; }
            if (!/^(PHP|Php|P|₱)?\\s*(\\d{1,3}(,\\d{3})+|\\d+)(\\.\\d+)?$/.test(s)) { return NaN; }
            return parseFloat(s.replace(/[^\\d.]/g, ''));
        }
        var parts = 0, anyPart = false, bad = [];
        if (kind !== 'cost') {
            String(details || '').split('\\n').forEach(function (line) {
                if (!/^\\s*[-•*●▪–]/.test(line) || line.indexOf('|') < 0) { return; }
                var p = num(line.slice(line.lastIndexOf('|') + 1));
                if (p === null) { return; }
                if (isNaN(p)) { bad.push(line.slice(line.lastIndexOf('|') + 1).trim()); return; }
                parts += p; anyPart = true;
            });
        }
        var msg = bad.length ? 'Price after | must be a number: ' + bad.join(', ') : '';
        var q = kind === 'cost' ? 1 : num(qty), p = num(price);
        if (q === null) { q = 1; }
        if (p === null) { p = anyPart ? parts : null; }
        if (p === null) { return ['', msg]; }
        if (isNaN(q) || isNaN(p)) { return ['—', msg]; }
        return [(q * p).toLocaleString('en-PH', {minimumFractionDigits: 2, maximumFractionDigits: 2}), msg];
    }
    """,
    Output({'type': 'qli-amount', 'row': MATCH}, 'children'),
    Output({'type': 'qli-err', 'col': 'details', 'row': MATCH}, 'children'),
    Input({'type': 'qli', 'col': 'kind', 'row': MATCH}, 'value'),
    Input({'type': 'qli', 'col': 'qty', 'row': MATCH}, 'value'),
    Input({'type': 'qli', 'col': 'price', 'row': MATCH}, 'value'),
    Input({'type': 'qli', 'col': 'details', 'row': MATCH}, 'value'),
)
