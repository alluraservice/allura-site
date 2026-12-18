"""Shared building blocks for the admin pages (styles: assets/css/*.css, mainly 50_admin.css)."""
import json
from datetime import datetime, date

from utils.ph_time import now_ph, to_ph
from site_ui import ic, ic_after, icon, named   # shared button icons (C-19; ic_after: Dec 8 item 03)
from site_ui import password_field   # password box with a show/hide eye button (Dec 14)
from site_ui import select   # Allura-styled dropdown (Dec 8 item 07)
from site_ui import photo_slot   # square product photo slot (Dec 8 items 01-02)

import dash_bootstrap_components as dbc
from dash import Input, Output, clientside_callback, dcc, html

AVATAR_COLORS = ['#006400', '#084008', '#2f7d32', '#1d5f8f', '#7a5c00', '#5b3f8c', '#8a3b12']

# Inquiry channel -> chip colour class (see .chip-src-* in 10_components.css)
SOURCE_CHIP = {'Product Page': 'chip-src-product', 'Service Page': 'chip-src-service', 'Contact Us': 'chip-src-contact',
               'Phone': 'chip-src-phone', 'Email': 'chip-src-email', 'Walk-in': 'chip-src-walkin'}   # R4-08


ADMIN_HOME = ("Admin", "/admin/dashboard")


def crumb_links(crumbs):
    """[(label, href), ...] -> links separated by " / "; an item with href None (the current page) is plain text."""
    if not isinstance(crumbs, (list, tuple)):
        return crumbs
    bits = []
    for i, (label, href) in enumerate(crumbs):
        if i:
            bits.append(html.Span("/", className="crumb-sep", **{'aria-hidden': 'true'}))
        bits.append(dcc.Link(label, href=href) if href else html.Span(label, **{'aria-current': 'page'}))
    return html.Nav(bits, **{'aria-label': 'Breadcrumb'})


def page_header(title, subtitle=None, crumbs="Admin", actions=None, variant=None, title_id=None, crumbs_id=None,
                guide=None):
    """Green page hero, identical spacing to the public pages. variant='grey' = dashboard header.
    crumbs: list of (label, href) like the public site_ui.page_header (C-06: every part but the current page is a
    link), or plain text (e.g. the Dashboard's date).
    guide='manual-4#s-4-3' adds a "User guide" button to that Guides page (opens in a new tab, UAT D-19)."""
    if guide:
        actions = list(actions or []) + [html.A(ic("User guide", "book"), href=f"/admin/guides/{guide}", target='_blank',
                                                rel='noopener', className="a-btn a-btn-light",
                                                title="Open the User Manual section for this page")]
    return html.Div(
        html.Div(
            html.Div([
                html.Div([
                    html.Div(crumb_links(crumbs), className="crumbs", **({'id': crumbs_id} if crumbs_id else {})),
                    html.H1(title, **({'id': title_id} if title_id else {})),
                    html.P(subtitle) if subtitle else None,
                ]),
                html.Div(actions or [], className="header-actions"),
            ], className="d-flex justify-content-between align-items-end flex-wrap gap-3"),
            className="page-hero-inner",
        ),
        className="page-hero no-print" + (f" hero-{variant}" if variant else ""),
    )


def item_image_src(image_url):
    """Same rule the public pages use, plus a fallback icon when there's no photo."""
    if not image_url or not str(image_url).strip() or str(image_url).strip().lower() == 'none':
        return '/assets/icons/product_icon.svg'
    return f"/{str(image_url).lstrip('/')}"


def status_chip(status):
    status = status or 'New'
    return html.Span(status, className=f"chip chip-{status.lower().replace(' ', '-')}")


def source_chip(source, detail=None):
    source = source or 'Contact Us'
    label = f"{source}: {detail}" if detail else source
    return html.Span(label, className=f"chip plain chip-src {SOURCE_CHIP.get(source, 'chip-src-contact')}",
                     title=(f"Received by {source.lower()}, logged by staff" if source in ('Phone', 'Email', 'Walk-in')
                            else f"Sent from the {source}") + (f" ({detail})" if detail else ""))


def ref_chip(reference_no):
    return html.Span(reference_no, className="chip plain chip-ref", title="Reference number") if reference_no else None


def initials(name):
    parts = [p for p in (name or '').split() if p[:1].isalpha()]
    if not parts:
        return '?'
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else '')).upper()


def avatar(name, size_class=''):
    color = AVATAR_COLORS[sum(map(ord, name or '')) % len(AVATAR_COLORS)]
    return html.Span(initials(name), className=f"avatar {size_class}", style={'background': color})


def fmt_date(value, with_time=False):
    """Stored times (UTC) are shown in Philippine time (UAT D-15)."""
    if not value:
        return '—'
    value = to_ph(value)
    if isinstance(value, datetime):
        return value.strftime('%b %d, %Y %I:%M %p' if with_time else '%b %d, %Y')
    if isinstance(value, date):
        return value.strftime('%b %d, %Y')
    return str(value)


def short_when(value):
    """Gmail-style: time today, 'Oct 3' this year, '10/03/25' otherwise."""
    if not value:
        return ''
    value = to_ph(value)
    if not isinstance(value, datetime):
        return str(value)
    now = now_ph()
    if value.date() == now.date():
        return value.strftime('%I:%M %p').lstrip('0')
    if value.year == now.year:
        return value.strftime('%b %d').replace(' 0', ' ')
    return value.strftime('%m/%d/%y')


def time_ago(value):
    if not value:
        return 'never'
    value = to_ph(value)
    if not isinstance(value, datetime):
        return fmt_date(value)
    secs = (now_ph() - value).total_seconds()
    if secs < 60:
        return 'just now'
    for unit, n in (('day', 86400), ('hour', 3600), ('minute', 60)):
        if secs >= n:
            k = int(secs // n)
            if unit == 'day' and k > 30:
                return fmt_date(value)
            return f"{k} {unit}{'s' if k != 1 else ''} ago"
    return 'just now'


def alert(message, kind='ok'):
    if not message:
        return None
    return html.Div(message, className=f"a-alert a-alert-{kind}")


# ---------------------------------------------------------------- delete confirmation window
# One window for every "Delete item" button (item list, item details, Edit Item) so they look and
# behave the same (UAT D-13). Component ids: <prefix>-delete-modal / -text / -cancel / -confirm.
def delete_item_text(name):
    return [html.B(name or "This item"), " and its uploaded photo will be removed permanently. "
            "To take it off the website for now, hide it instead."]


def delete_modal(prefix, title="Delete item?", confirm="Delete permanently", danger=True, confirm_icon="trash"):
    """Confirmation pop-up. danger=False gives a green (primary) confirm button, e.g. "Reset password"."""
    return dbc.Modal(dbc.ModalBody([
        html.H4(title, id=f'{prefix}-delete-title'),
        html.P(id=f'{prefix}-delete-text', className="modal-sub"),
        html.Div([
            html.Button(ic("Cancel", "close"), id=f'{prefix}-delete-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ic(confirm, confirm_icon, label_id=f'{prefix}-delete-confirm-label'), id=f'{prefix}-delete-confirm', n_clicks=0,
                        className="a-btn " + ("a-btn-danger" if danger else "a-btn-primary")),
        ], className="modal-actions"),
    ]), id=f'{prefix}-delete-modal', centered=True, is_open=False, className="a-modal")


def deleting_state(prefix, busy="Deleting…", label="Delete permanently"):
    """While the action runs, the confirm button is disabled and reads busy (no double click)."""
    return [(Output(f'{prefix}-delete-confirm', 'disabled'), True, False),
            (Output(f'{prefix}-delete-confirm-label', 'children'), busy, label)]


# ---------------------------------------------------------------- Google Drive buttons
def drive_button(url, label="Open in Google Drive"):
    """Opens a Drive folder in a new tab, or explains where to add the link if it isn't set yet."""
    if (url or '').strip().startswith('https://'):
        return html.A(ic(label.replace("↗", "").strip(), "external_link"), href=url.strip(), target='_blank', rel='noopener',
                      className="a-btn a-btn-primary")
    return html.Div([
        html.Button(ic("Link not set yet", "link"), disabled=True, className="a-btn a-btn-outline"),
        html.Div(["Add it in ", dcc.Link("Website Content › Admin links", href='/admin/website?tab=admin_links'),
                  "."], className="a-help mt-1"),
    ])


# ---------------------------------------------------------------- message window (UAT D-12)
# The same pop-up the public inquiry forms use (styles: .inquiry-done in 04_site.css): a round "!" and a
# list of what to fix, or a short message. Component ids: <prefix>-msg-modal / -body / -ok.
def message_window(prefix):
    return dbc.Modal(dbc.ModalBody([
        html.Div(id=f'{prefix}-msg-body'),
        html.Div(html.Button(ic("Close", "close"), id=f'{prefix}-msg-ok', n_clicks=0, className="a-btn a-btn-primary a-btn-lg"),
                 className="modal-actions justify-content-center"),
    ]), id=f'{prefix}-msg-modal', is_open=False, centered=True, className="a-modal inquiry-done-modal")


def field_marks(fields):
    """D18-02: hidden marker read by assets/js/field_marks.js. fields: [(element id or pattern-matching id dict,
    message, group or None)]. The script highlights those fields, puts the message under each, and after the window
    closes scrolls to the first one and focuses it."""
    marks = []
    for f in fields or []:
        fid, msg, group = (list(f) + [None, None])[:3]
        if fid is None:
            continue
        if isinstance(fid, dict):     # Dash writes a pattern-matching id as JSON with sorted keys
            fid = json.dumps(fid, sort_keys=True, separators=(',', ':'))
        marks.append({'id': fid, 'msg': msg or '', 'group': group})
    return html.Div(className="field-marks", hidden=True, **{'data-fields': json.dumps(marks)}) if marks else None


def problem_body(title, problems=None, intro=None, extra=None):
    """problems: [(field, reason), ...] shown as a list; extra: anything under it (e.g. a link).
    D18-02: a problem may also name its box, (field, reason, element id[, group]); those boxes are highlighted in red
    with the reason under them (field_marks)."""
    problems = problems or []
    return html.Div([
        html.Div("!", className="done-tick done-tick-warn"),
        html.H4(title, className="fw-bold mb-2"),
        html.P(intro, className="mb-3") if intro else None,
        html.Ul([html.Li([html.B(p[0] + ": "), p[1]]) for p in problems],
                className="problem-list text-start") if problems else None,
        html.Div(extra, className="mt-3") if extra else None,
        field_marks([(p[2], _sentence(p[1]), p[3] if len(p) > 3 else None) for p in problems if len(p) > 2]),
    ], className="inquiry-done text-center")


def _sentence(reason):
    """"is required." → "Required.", "fill it in." → "Fill it in." (the reason as a message under the box)."""
    r = str(reason or '').strip()
    r = r[3:] if r.startswith('is ') else r
    return (r[:1].upper() + r[1:]) if r else r


def register_message_close(prefix):
    """Close shuts the window (in the browser)."""
    clientside_callback(
        "function(n) { if (!n) { return window.dash_clientside.no_update; } return false; }",
        Output(f'{prefix}-msg-modal', 'is_open', allow_duplicate=True),
        Input(f'{prefix}-msg-ok', 'n_clicks'),
        prevent_initial_call=True,
    )


# ---------------------------------------------------------------- labelled filters (C-16)
def labeled(label, component, for_id=None, cls=None, on_green=False):
    """A dropdown, filter or search box with a small label above it saying what it is for.
    on_green=True for controls in the green page header (white label)."""
    return html.Div([
        html.Label(label, htmlFor=for_id, className="a-filter-label" + (" on-green" if on_green else "")),
        component,
    ], className="labeled" + (f" {cls}" if cls else ""))


# ---------------------------------------------------------------- live search for lists (C-01)
# The filtering runs in the browser (assets/js/list_filter.js). Mark rows with **ITEM (or filter_item(text))
# and blocks of rows with **group(text); put filter_empty() inside the list for "No results for …".
ITEM = {'data-filter-item': ''}


def filter_item(text=None):
    """Keyword args for one searchable row; text replaces the row's visible text for matching (e.g. to add keywords)."""
    return {'data-filter-item': '', **({'data-search': text} if text else {})}


def filter_group(text=None):
    """Keyword args for a block of rows; hidden while none of its rows match. If text matches, the whole block shows."""
    return {'data-filter-group': '', **({'data-search': text} if text else {})}


def filter_empty():
    return html.Div(className="filter-empty", hidden=True, **{'data-filter-empty': ''})


def search_box(target, placeholder="Search…", box_id=None, label="Search", cls="grow"):
    """Search box at the top of a list page; filters the list at CSS selector target as you type."""
    # dbc.Input (a plain <input>, like the Inquiries search) so the magnifier icon in .a-search shows
    box = html.Div(dbc.Input(type='search', placeholder=placeholder, className="a-input", debounce=False,
                             autocomplete='off', **({'id': box_id} if box_id else {})),
                   className="a-search", **{'data-filter-target': target})
    return labeled(label, box, for_id=box_id, cls=cls)
