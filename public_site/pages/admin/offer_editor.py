"""
Offer details editor (D19-10, Dec 19), used in Admin › Inquiries › Print / PDF › Quotation, below the lines.

Allura's equipment quotation continues after the signatories with the Offer Overview (Pos. | Qty. | Description |
Included, then Free Items) and the Offer Descriptions (Pos. | Qty. | Descriptions). This is where staff type those
components. It is optional: with no components, nothing new is printed (utils/quotations.offer_items,
utils/quotation_pdf._offer_pages).

Each component is one card (Allura, Dec 19): Qty, Free item, Included, and side by side the Offer overview text
(printed in the Overview table) and the Offer description (printed in the Descriptions table), both free text,
usually copied from the supplier's quotation. In the PDF they are two separate tables.
  - Pos. numbers are given when printed: paid components first (1, 2, 3 …), then the free items continue.
  - Add, delete, move up / down. Qty takes numbers only, with the same message as the lines (R4-15).
  - "Paste rows": rows copied from Excel or Word (Qty, Name, Art. Nr separated by tabs) become components.
  - "Copy from another quotation": the components of an earlier saved quotation are copied in (a copy, not a link).

The rows live in the page (pattern-matching ids {'type': 'qoi', 'col': ..., 'row': ...}); the server reads them
only when they are added, moved or saved. This module is under pages.admin, so its callbacks are protected by the
sign-in check like every admin page (utils/auth.py).
"""
import json

import dash
import dash_bootstrap_components as dbc
from dash import ALL, MATCH, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
from utils import quotations as Q

COLS = ('qty', 'name', 'desc', 'free', 'included')
DESC_HELP = ("Offer overview is printed in the Offer Overview table, and in bold at the top of the component's cell in "
             "the Offer Descriptions table. Offer description: paste it as it is; a first line starting with Art.Nr "
             "is printed bold. A blank line starts a new paragraph, a line starting with “- ” is a bullet, and "
             "**two stars** around words make them bold (e.g. **Abdomen Clinical Option:** as a subheading).")


def new_row(key, qty='1', name='', desc='', free=False, included=True):
    return {'key': key, 'qty': qty, 'name': name, 'desc': desc, 'free': bool(free),
            'included': included is not False}


def _for(bid):
    return json.dumps(bid, sort_keys=True, separators=(',', ':'))


def _row(r, n, last):
    """One component: Qty, Free item, Included and the buttons on top; the Offer overview text and the Offer
    description side by side (both free text, usually copied from the supplier's quotation)."""
    k = r['key']
    qty_id, name_id, desc_id = ({'type': 'qoi', 'col': c, 'row': k} for c in ('qty', 'name', 'desc'))
    btn = "a-btn a-btn-outline a-btn-sm a-btn-icon"
    return html.Div([
        html.Div([
            html.Span(f"Component {n}", className="qli-n"),
            html.Div([
                html.Label("Qty", className="qli-lbl mb-0", htmlFor=_for(qty_id)),
                dcc.Input(id=qty_id, value=r.get('qty') or '', type='text', placeholder="1", autoComplete='off',
                          inputMode='decimal', className="a-input qli qoi-qty"),
            ], className="qli-cell qoi-qtycell d-flex align-items-center gap-2"),
            dbc.Checkbox(id={'type': 'qoi', 'col': 'free', 'row': k}, value=bool(r.get('free')), label="Free item",
                         className="qoi-tick"),
            dbc.Checkbox(id={'type': 'qoi', 'col': 'included', 'row': k}, value=r.get('included', True) is not False,
                         label="Included (●)", className="qoi-tick"),
            html.Div([
                html.Button(ui.icon("chevron_down"), id={'type': 'qoi-mv', 'row': k, 'dir': 'up'}, n_clicks=0,
                            tabIndex='-1', disabled=n == 1, className=btn + " mv-up",
                            **ui.named(f"Move component {n} up")),
                html.Button(ui.icon("chevron_down"), id={'type': 'qoi-mv', 'row': k, 'dir': 'down'}, n_clicks=0,
                            tabIndex='-1', disabled=last, className=btn, **ui.named(f"Move component {n} down")),
                html.Button(ui.icon("trash"), id={'type': 'qoi-del', 'row': k}, n_clicks=0, tabIndex='-1',
                            className=btn + " qli-del", **ui.named(f"Remove component {n}")),
            ], className="ms-auto d-flex gap-1"),
        ], className="qli-top flex-wrap"),
        html.Div(id={'type': 'qoi-err', 'col': 'qty', 'row': k}, className="qli-err mb-1"),
        html.Div([
            html.Div([
                html.Label("Offer overview", className="qli-lbl", htmlFor=_for(name_id)),
                dcc.Textarea(id=name_id, value=r.get('name') or '', rows=4, className="a-input qli-area",
                             placeholder="The part as listed by the supplier, e.g. Sample Console"),
                html.Div(id={'type': 'qoi-err', 'col': 'name', 'row': k}, className="qli-err"),
            ], className="qli-cell"),
            html.Div([
                html.Label("Offer description", className="qli-lbl", htmlFor=_for(desc_id)),
                dcc.Textarea(id=desc_id, value=r.get('desc') or '', rows=4, className="a-input qli-area",
                             placeholder="Paste the supplier's description, e.g. Art.Nr: TEST001 and the text"),
            ], className="qli-cell"),
        ], className="qoi-pair"),
    ], className="qli-line", **{'data-row': str(k)})


def editor():
    """The Offer details block: components, Add, Paste rows and Copy from another quotation."""
    return html.Div([
        dcc.Store(id='inq-pr-offer', data=[]),
        html.Div("Optional. For an equipment quotation: the components printed after the signatories, on the Offer "
                 "Overview and Offer Descriptions pages. Pos. numbers are given when printed: paid components first, "
                 "then free items. Leave empty for a service quotation.", className="pr-hint mb-2"),
        html.Div(DESC_HELP, className="pr-hint mb-2"),
        html.Div(id='inq-pr-offer-rows', className="qli-body"),
        html.Div(html.Button(ui.ic("Add component", "plus"), id='inq-pr-offer-add', n_clicks=0,
                             className="a-btn a-btn-outline a-btn-sm"), className="mt-2"),
        html.Div([
            html.Div([
                html.Label("Paste rows from Excel or Word", className="a-label", htmlFor='inq-pr-offer-paste'),
                dcc.Textarea(id='inq-pr-offer-paste', value='', rows=3, className="a-input qli-area",
                             placeholder="1⇥Sample Component⇥TEST001"),
                html.Div("Copy the rows of the supplier's parts list (Qty, Name, Art. Nr) and paste them here; each "
                         "row becomes a component.",
                         className="pr-hint"),
                html.Button(ui.ic("Add pasted rows", "plus"), id='inq-pr-offer-paste-go', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm mt-1"),
            ]),
            html.Div([
                html.Label("Copy offer details from another quotation", className="a-label",
                           htmlFor='inq-pr-offer-src'),
                dcc.Dropdown(id='inq-pr-offer-src', options=[], searchable=True, clearable=True,
                             placeholder="Search by Quotation No., hospital or product…"),
                html.Div("Copies its components and descriptions into this quotation (later changes don't affect the "
                         "other one).", className="pr-hint"),
                html.Button(ui.ic("Copy components", "copy"), id='inq-pr-offer-copy', n_clicks=0,
                            className="a-btn a-btn-outline a-btn-sm mt-1"),
            ]),
        ], className="pr-grid mt-3"),
        html.Div(id='inq-pr-offer-msg', className="mt-1", role="status"),
    ], className="qli-editor")


def rows_from_states(rows, values):
    """values: the State lists in COLS order (as passed to a callback)."""
    by_col = dict(zip(COLS, values))
    out = []
    for i, r in enumerate(rows or []):
        row = {'key': r['key']}
        for c in COLS:
            vals = by_col.get(c) or []
            row[c] = vals[i] if i < len(vals) else r.get(c)
        row['free'], row['included'] = bool(row.get('free')), row.get('included') is not False
        out.append(row)
    return out


def to_doc(rows):
    """The rows as stored in the quotation (doc['offer']), or None when every row is empty."""
    items = [{c: (r.get(c) if c in ('free', 'included') else str(r.get(c) or '').strip()) for c in COLS}
             for r in rows or []]
    items = [x for x in items if x['name'] or x['desc']]
    for x in items:
        x['qty'] = x['qty'] or '1'
    return {'items': items} if items else None


def from_doc(doc):
    items = ((doc or {}).get('offer') or {}).get('items') or []
    return [new_row(i, **{c: x.get(c) for c in COLS if c in x}) for i, x in enumerate(items, 1)]


def sources(exclude_id=None):
    """Saved quotations that have Offer details, for "Copy offer details from another quotation"."""
    from database.db_handler import _run
    rows = _run("""SELECT q.id, q.quotation_no, i.reference_no,
                          q.doc->'recipient'->>'institution' AS inst, q.doc->'recipient'->>'name' AS rname,
                          q.doc->>'product' AS product, jsonb_array_length(q.doc->'offer'->'items') AS n
                     FROM inquiry_quotations q JOIN inquiries i ON i.id = q.inquiry_id
                    WHERE jsonb_typeof(q.doc->'offer'->'items') = 'array'
                      AND jsonb_array_length(q.doc->'offer'->'items') > 0
                    ORDER BY COALESCE(q.updated_at, q.created_at) DESC LIMIT 300;""") or []
    return [{'label': " · ".join(x for x in (r['quotation_no'], r.get('inst') or r.get('rname'), r.get('product'),
                                              f"{r['n']} components") if x),
             'value': r['id']} for r in rows if r['id'] != exclude_id]


STATES = [State({'type': 'qoi', 'col': c, 'row': ALL}, 'value') for c in COLS]


# ---------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------
@callback(Output('inq-pr-offer-rows', 'children'), Input('inq-pr-offer', 'data'))
def draw_rows(rows):
    """Draws the components when one is added, removed or moved (never while typing, so the cursor stays)."""
    rows = rows or []
    if not rows:
        return html.Div("No components yet.", className="text-muted small")
    return [_row(r, n, n == len(rows)) for n, r in enumerate(rows, 1)]


@callback(
    Output('inq-pr-offer', 'data', allow_duplicate=True),
    Output('inq-pr-offer-msg', 'children'),
    Output('inq-pr-offer-paste', 'value'),
    Input('inq-pr-offer-add', 'n_clicks'),
    Input({'type': 'qoi-del', 'row': ALL}, 'n_clicks'),
    Input({'type': 'qoi-mv', 'row': ALL, 'dir': ALL}, 'n_clicks'),
    Input('inq-pr-offer-paste-go', 'n_clicks'),
    Input('inq-pr-offer-copy', 'n_clicks'),
    State('inq-pr-offer', 'data'),
    State('inq-pr-offer-paste', 'value'),
    State('inq-pr-offer-src', 'value'),
    *STATES,
    prevent_initial_call=True,
)
def change_rows(_add, _del, _mv, _paste, _copy, rows, pasted, src, *values):
    t = ctx.triggered_id
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    now = rows_from_states(rows, values)
    nxt = max([r['key'] for r in now] or [0]) + 1
    if t == 'inq-pr-offer-add':
        return now + [new_row(nxt)], "", no_update
    if isinstance(t, dict) and t.get('type') == 'qoi-del':
        return [r for r in now if r['key'] != t['row']], "", no_update
    if isinstance(t, dict) and t.get('type') == 'qoi-mv':
        i = next((n for n, r in enumerate(now) if r['key'] == t['row']), None)
        j = None if i is None else (i - 1 if t['dir'] == 'up' else i + 1)
        if i is None or j < 0 or j >= len(now):
            raise dash.exceptions.PreventUpdate
        now[i], now[j] = now[j], now[i]
        return now, "", no_update
    keep = [r for r in now if str(r.get('name') or '').strip() or str(r.get('desc') or '').strip()]
    if t == 'inq-pr-offer-paste-go':
        got = Q.paste_rows(pasted)
        if not got:
            return no_update, ui.alert("Nothing to add: paste rows with Qty, Name and Art. Nr separated by tabs "
                                       "(as copied from Excel or a Word table).", 'warn'), no_update
        add = [new_row(nxt + i, qty=g['qty'], name=g['name'], desc=f"Art.Nr: {g['art']}" if g['art'] else '')
               for i, g in enumerate(got)]
        n = len(add)
        return keep + add, ui.alert(f"{n} row{'s' if n != 1 else ''} added.", 'ok'), ""
    if t == 'inq-pr-offer-copy':
        if not src:
            return no_update, ui.alert("Choose a quotation to copy from.", 'warn'), no_update
        row = Q.get(int(src))
        items = from_doc((row or {}).get('doc'))
        if not items:
            return no_update, ui.alert("That quotation has no offer details.", 'warn'), no_update
        add = [{**x, 'key': nxt + i} for i, x in enumerate(items)]
        n = len(add)
        return keep + add, ui.alert(f"{n} component{'s' if n != 1 else ''} copied from quotation "
                                    f"{row['quotation_no']}.", 'ok'), no_update
    raise dash.exceptions.PreventUpdate


# Qty: numbers only, the message at once in the browser (same rule and wording as the lines, R4-15)
clientside_callback(
    """
    function(value) {
        var s = (value === null || value === undefined) ? '' : String(value).trim();
        if (s === '') { return ''; }
        var ok = /^(PHP|Php|P|₱)?\\s*(\\d{1,3}(,\\d{3})+|\\d+)(\\.\\d+)?$/.test(s);
        return ok ? '' : 'Numbers only, e.g. 1250000 or 1,250,000.50';
    }
    """,
    Output({'type': 'qoi-err', 'col': 'qty', 'row': MATCH}, 'children'),
    Input({'type': 'qoi', 'col': 'qty', 'row': MATCH}, 'value'),
)
