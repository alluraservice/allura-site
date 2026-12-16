"""
Quotation line items editor (R4-13, R4-14, R4-15 · Dec 16 Round 4 UAT), used in Admin › Inquiries › Print / PDF.

Before, the lines were a spreadsheet-style table (dash DataTable). In the Round 4 session it:
  - moved DOWN on Enter instead of to the next cell (R4-13),
  - cleared the WHOLE cell on Backspace when a cell was selected but not being edited (R4-14),
  - silently dropped a price that wasn't a plain number, e.g. "1,250,000.00" typed with a "P" (R4-15).

Now every line is a row of ordinary text boxes:
    Description | Qty | Unit | Unit price (PHP) | Amount | remove
  - Enter goes to the next box; Enter in the last box of the last line adds a new line (assets/js/quote_editor.js).
  - Backspace deletes one character, as in any text box.
  - Qty is a number plus a unit ("1" + "lot", "unit", "pc", ...; the unit list is a suggestion, any word is fine).
  - Qty and Unit price accept numbers only ("1250000", "1,250,000.50"). Anything else shows a message under that box
    at once, and Print is blocked with a list of what to fix. A value is never dropped or changed silently.

The rows live in the page (pattern-matching ids {'type': 'qli', 'col': ..., 'row': ...}); the server reads them
only when the total is shown and when the quotation is printed. This module is under pages.admin, so its callbacks
are protected by the sign-in check like every admin page (utils/auth.py).
"""
import json
import re

import dash
from dash import ALL, MATCH, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui

COLS = ('item', 'qty', 'unit', 'price')
UNITS = ['lot', 'unit', 'pc', 'pcs', 'set', 'box', 'pack', 'roll', 'bottle', 'year', 'month', 'visit', 'service']
NUMBER_RE = re.compile(r"^\s*(?:PHP|Php|P|₱)?\s*\d{1,3}(?:,\d{3})*(?:\.\d+)?\s*$|^\s*(?:PHP|Php|P|₱)?\s*\d+(?:\.\d+)?\s*$")
NUMBER_HELP = "Numbers only, e.g. 1250000 or 1,250,000.50"


def parse_number(text):
    """'1,250,000.50' -> 1250000.5; '' -> None; anything that isn't a number -> raises ValueError."""
    if text is None or str(text).strip() == '':
        return None
    if isinstance(text, (int, float)):
        return float(text)
    s = str(text)
    if not NUMBER_RE.match(s):
        raise ValueError(s)
    return float(re.sub(r"[^\d.]", "", s))


def new_row(key, item='', qty='1', unit='unit', price=''):
    return {'key': key, 'item': item, 'qty': qty, 'unit': unit, 'price': price}


def _row(r, n):
    k = r['key']

    def box(col, placeholder, cls, **kw):
        bid = {'type': 'qli', 'col': col, 'row': k}
        # dcc.Input takes no aria-label, so a hidden label names the box for screen readers (Dash writes a
        # pattern-matching id as JSON with sorted keys, which is what htmlFor must match)
        return html.Div([
            html.Label(f"Line {n} {placeholder}", className="visually-hidden",
                       htmlFor=json.dumps(bid, sort_keys=True, separators=(',', ':'))),
            dcc.Input(id=bid, value=r.get(col) or '', type='text', debounce=False,
                      placeholder=placeholder, className=f"a-input qli qli-{col}", autoComplete='off', **kw),
            html.Div(id={'type': 'qli-err', 'col': col, 'row': k}, className="qli-err"),
        ], className=f"qli-cell {cls}")

    return html.Div([
        html.Div(str(n), className="qli-n"),
        box('item', "Description", "c-item"),
        box('qty', "Qty", "c-qty", inputMode='decimal'),
        box('unit', "Unit", "c-unit", list='qli-units'),
        box('price', "Unit price", "c-price", inputMode='decimal'),
        html.Div(id={'type': 'qli-amount', 'row': k}, className="qli-amount"),
        html.Button(ui.icon("trash"), id={'type': 'qli-del', 'row': k}, n_clicks=0, tabIndex='-1',
                    className="a-btn a-btn-outline a-btn-sm a-btn-icon qli-del", **ui.named(f"Remove line {n}")),
    ], className="qli-row", **{'data-row': str(k)})


def editor():
    """The editor block (header, rows, Add line). The rows are drawn by draw_rows from the 'inq-pr-rows' store."""
    return html.Div([
        dcc.Store(id='inq-pr-rows', data=[new_row(1)]),
        html.Datalist([html.Option(value=u) for u in UNITS], id='qli-units'),
        html.Div([html.Div("No.", className="qli-n"), html.Div("Description", className="c-item"),
                  html.Div("Qty", className="c-qty"), html.Div("Unit", className="c-unit"),
                  html.Div("Unit price (PHP) *", className="c-price"), html.Div("Amount (PHP)", className="qli-amount"),
                  html.Div("", className="qli-del")], className="qli-head"),
        html.Div(id='inq-pr-lines', className="qli-body"),
        html.Div([
            html.Button(ui.ic("Add line", "plus"), id='inq-pr-add-row', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            html.Span("Enter moves to the next box; Enter in the last box adds a line.", className="handle-hint"),
        ], className="d-flex align-items-center gap-3 mt-2"),
    ], className="qli-editor")


def current_rows(keys, values_by_col):
    """Rows as typed now, from the State lists of each column (same order as the keys)."""
    rows = []
    for i, k in enumerate(keys):
        rows.append({'key': k, **{c: (values_by_col[c][i] if i < len(values_by_col[c]) else '') for c in COLS}})
    return rows


def check_rows(rows):
    """Returns (lines, problems). lines: [{'item', 'qty', 'unit', 'price', 'amount'}] for rows with anything typed;
    problems: [(where, what)] for every box that isn't right. Nothing is dropped: a row with a description and no
    price is a problem, not skipped."""
    lines, problems = [], []
    for n, r in enumerate(rows, 1):
        item = (r.get('item') or '').strip()
        raw_q, raw_p, unit = r.get('qty'), r.get('price'), (r.get('unit') or '').strip()
        if not item and str(raw_p or '').strip() == '':
            continue                                    # an empty line is left out
        label = f"Line {n}" + (f" ({item[:40]})" if item else "")
        try:
            qty = parse_number(raw_q)
        except ValueError:
            problems.append((label, f"Qty “{raw_q}” is not a number. {NUMBER_HELP}."))
            qty = None
        try:
            price = parse_number(raw_p)
        except ValueError:
            problems.append((label, f"Unit price “{raw_p}” is not a number. {NUMBER_HELP}."))
            price = None
        if not item:
            problems.append((label, "Description is empty."))
        if str(raw_p or '').strip() == '':
            problems.append((label, "Unit price is empty. Type 0 for an item included free of charge."))
        if qty is not None and qty <= 0:
            problems.append((label, "Qty must be more than 0."))
        qty = 1 if qty is None and str(raw_q or '').strip() == '' else qty
        lines.append({'item': item, 'qty': qty, 'unit': unit, 'price': price,
                      'amount': qty * price if qty is not None and price is not None else None})
    return lines, problems


# ---------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------
@callback(Output('inq-pr-lines', 'children'), Input('inq-pr-rows', 'data'))
def draw_rows(rows):
    """Draws the rows. Runs only when a line is added or removed (or the window is opened), never while typing,
    so the cursor is never lost."""
    return [_row(r, n) for n, r in enumerate(rows or [], 1)]


_STATES = [State({'type': 'qli', 'col': c, 'row': ALL}, 'value') for c in COLS]


@callback(
    Output('inq-pr-rows', 'data', allow_duplicate=True),
    Input('inq-pr-add-row', 'n_clicks'),
    Input({'type': 'qli-del', 'row': ALL}, 'n_clicks'),
    State('inq-pr-rows', 'data'),
    *_STATES,
    prevent_initial_call=True,
)
def add_or_remove(_add, _del, rows, items, qtys, units, prices):
    t = ctx.triggered_id
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    keys = [r['key'] for r in rows or []]
    now = current_rows(keys, {'item': items, 'qty': qtys, 'unit': units, 'price': prices})
    if t == 'inq-pr-add-row':
        return now + [new_row(max(keys or [0]) + 1)]
    if isinstance(t, dict) and t.get('type') == 'qli-del':
        left = [r for r in now if r['key'] != t['row']]
        return left or [new_row(max(keys or [0]) + 1)]
    raise dash.exceptions.PreventUpdate


# The message under a Qty or Unit price box and the line's Amount, at once in the browser (no trip to the server)
_CHECK_JS = """
    function(value) {
        var s = (value === null || value === undefined) ? '' : String(value).trim();
        if (s === '') { return ''; }
        var ok = /^(PHP|Php|P|₱)?\\s*(\\d{1,3}(,\\d{3})*|\\d+)(\\.\\d+)?$/.test(s);
        return ok ? '' : 'Numbers only, e.g. 1250000 or 1,250,000.50';
    }
"""
for _col in ('qty', 'price'):
    clientside_callback(
        _CHECK_JS,
        Output({'type': 'qli-err', 'col': _col, 'row': MATCH}, 'children'),
        Input({'type': 'qli', 'col': _col, 'row': MATCH}, 'value'),
    )

clientside_callback(
    """
    function(qty, price) {
        function num(v) {
            var s = (v === null || v === undefined) ? '' : String(v).trim();
            if (s === '') { return null; }
            if (!/^(PHP|Php|P|₱)?\\s*(\\d{1,3}(,\\d{3})*|\\d+)(\\.\\d+)?$/.test(s)) { return NaN; }
            return parseFloat(s.replace(/[^\\d.]/g, ''));
        }
        var q = num(qty), p = num(price);
        if (q === null) { q = 1; }
        if (p === null) { return ''; }
        if (isNaN(q) || isNaN(p)) { return '—'; }
        return (q * p).toLocaleString('en-PH', {minimumFractionDigits: 2, maximumFractionDigits: 2});
    }
    """,
    Output({'type': 'qli-amount', 'row': MATCH}, 'children'),
    Input({'type': 'qli', 'col': 'qty', 'row': MATCH}, 'value'),
    Input({'type': 'qli', 'col': 'price', 'row': MATCH}, 'value'),
)
