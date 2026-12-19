"""
Admin home. Same admin branding as the other pages, keeping the dashboard's neutral grey header.
Shows what needs attention (unread / urgent / unassigned inquiries), the latest inquiries on the left (each opens
straight into the inbox) and, on the right, your notifications (D19-07: quotations to sign or send, customer replies,
notes on your inquiries). Quick access cards were removed on Dec 19 (the sidebar lists every page).
Signed-out visitors are sent back to /home, as before.
"""
from utils.ph_time import now_ph

import dash
from dash import Input, Output, State, callback, dcc, html

import admin_ui as ui
from database.db_handler import (get_account_by_email, get_all_accounts, get_inquiry_folder_counts,
                                 get_item_counts, search_inquiries)

dash.register_page(__name__, path='/admin/dashboard')

layout = html.Div([
    # Location component to handle forced redirects if unauthorized
    dcc.Location(id='admin-auth-redirect', refresh=True),
    # Dynamic container that will hold the protected page content
    html.Div(id='admin-page-protected-content'),
])


def _greeting():
    h = now_ph().hour
    return "Good morning" if h < 12 else ("Good afternoon" if h < 18 else "Good evening")


def _stat(href, k, v, s=None, cls='', icon=None):
    """Stat card: the label across the top; below it the icon tile beside the number and caption,
    so the numbers line up across the row of cards."""
    if icon:
        body = [html.Div(k, className="k"), html.Span(ui.icon(icon), className="stat-tile"),
                html.Div(v, className="v"), html.Div(s, className="s") if s else None]
    else:
        body = [html.Div(k, className="k"), html.Div(v, className="v"), html.Div(s, className="s") if s else None]
    return dcc.Link(html.Div(body, className=f"stat {'stat-with-icon ' if icon else ''}{cls}"),
                    href=href, className="stat-link")


def _today_card(n, latest):
    """The big "New today" card at the top of the Dashboard (UAT D-08: the small counter was hard to find)."""
    rows = [html.Li([html.B(iq.get('customer_name') or '(no name)'),
                     html.Span(ui.short_when(iq.get('created_at')), className="when")])
            for iq in latest]
    return html.Div([
        html.Span(ui.icon("inquiries"), className="icon-tile today-tile"),
        html.Div([
            html.Div("New today", className="today-k"),
            html.Div(str(n), className="today-num"),
            html.Div("inquiry received today" if n == 1 else "inquiries received today", className="today-s"),
        ], className="today-count"),
        html.Div([
            html.Div("Latest today", className="today-k") if rows else None,
            html.Ul(rows, className="today-list") if rows else
            html.Div("No new inquiries yet today.", className="today-none"),
        ], className="today-latest"),
        dcc.Link(ui.ic("View today's inquiries", "eye"), href='/admin/inquiries?period=today',
                 className="a-btn a-btn-primary today-btn"),
    ], className="today-card mb-3" + (" has-new" if n else ""))


def _notifications(me):
    """D19-07: what is waiting for you: quotations to sign or send (D19-02), customer replies by email (D19-05) and
    colleagues' internal notes on inquiries you are involved in (last 7 days), newest first."""
    from database.db_handler import _run
    from utils import notify
    from utils import quotations as Q
    out = []
    for q in Q.waiting_for((me or {}).get('id')):
        out.append((q['saved_at'], "sign", q['todo'],
                    f"Quotation {q['quotation_no']} · {q.get('customer_name') or q.get('reference_no')}", q['inquiry_id']))
    rows = _run("""SELECT m.inquiry_id, m.kind, m.author, m.author_email, m.body, m.created_at, i.customer_name, i.reference_no
                     FROM inquiry_messages m JOIN inquiries i ON i.id = m.inquiry_id
                    WHERE m.kind IN ('customer', 'note') AND m.created_at > NOW() - INTERVAL '7 days'
                      AND LOWER(COALESCE(m.author_email, '')) <> LOWER(%s)
                    ORDER BY m.created_at DESC LIMIT 30;""", [(me or {}).get('email') or '']) or []
    mine = {}
    for r in rows:
        if r['kind'] == 'note':
            if r['inquiry_id'] not in mine:
                mine[r['inquiry_id']] = (me or {}).get('id') in notify.involved(r['inquiry_id'])
            if not mine[r['inquiry_id']]:
                continue
        first = (r.get('body') or '').strip().split('\n')[0][:90]
        what = "Customer replied" if r['kind'] == 'customer' else f"Note from {r.get('author') or 'a colleague'}"
        out.append((r['created_at'], r['kind'], what, f"{r.get('customer_name') or r.get('reference_no')}: {first}",
                    r['inquiry_id']))
    out.sort(key=lambda x: x[0], reverse=True)
    return out[:12]


@callback(
    [
        Output('admin-page-protected-content', 'children'),
        Output('admin-auth-redirect', 'href')
    ],
    Input('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
)
def protect_and_render_dashboard(first_name, session_email):
    # If no session data exists, force redirect to home/login
    if not first_name:
        return dash.no_update, '/home'

    me = get_account_by_email(session_email) if session_email else None
    counts = get_inquiry_folder_counts(me['id'] if me else None)
    items = get_item_counts()
    accounts = get_all_accounts()
    active_accounts = sum(1 for a in accounts if (a.get('status') or 'Active') == 'Active')
    pending = sum(1 for a in accounts if a.get('must_change_password'))
    open_count = counts.get('New', 0) + counts.get('Urgent', 0) + counts.get('In Progress', 0)
    recent = search_inquiries('inbox', sort='newest', limit=10)

    header = ui.page_header(
        f"{_greeting()}, {first_name}!",
        "Here's what's happening with inquiries, the catalog and your team today.",
        crumbs=now_ph().strftime('%A, %B %d, %Y').replace(' 0', ' '),
        variant='grey', guide='manual-1#s-1-3',
        actions=[html.A(ui.ic("View website", "external_link"), href='/home', target='_blank', className="a-btn a-btn-light")],
    )

    today = _today_card(counts.get('today', 0), search_inquiries('inbox', period='today', sort='newest', limit=3))

    stats = html.Div([
        _stat('/admin/inquiries', "Unread inquiries", counts.get('unread', 0), "Waiting in the inbox",
              'amber' if counts.get('unread') else '', icon='bell'),
        _stat('/admin/inquiries', "Urgent", counts.get('Urgent', 0), "Marked urgent, not resolved",
              'warn' if counts.get('Urgent') else '', icon='info'),
        _stat('/admin/inquiries', "Open inquiries", open_count,
              f"{counts.get('mine', 0)} assigned to you" if me else "New, urgent or in progress", icon='inquiries'),
        _stat('/admin/items', "Items on website", int(items.get('visible') or 0),
              f"{int(items['hidden'])} hidden" if items.get('hidden') else f"{int(items.get('total') or 0)} in the catalog",
              icon='items'),
        _stat('/admin/accounts', "Active accounts", active_accounts,
              f"{pending} awaiting first login" if pending else "Admin users", icon='accounts'),
    ], className="stat-row mb-3")

    # D19-07: Quick access was removed (the sidebar has every page); the right column is for notifications
    icons = {'sign': 'edit', 'customer': 'email', 'note': 'file_text'}
    notes = _notifications(me)
    notif_card = html.Div([
        html.Div([html.H6("Notifications"), html.Span(f"{len(notes)}", className="notif-count") if notes else None],
                 className="a-card-head"),
        html.Div([dcc.Link([
            html.Span(ui.icon(icons.get(kind, 'bell')), className=f"notif-ico notif-{kind}"),
            html.Div([html.Div(what, className="n"), html.Div(text, className="s")], style={'minWidth': 0}),
            html.Div(ui.short_when(when), className="w"),
        ], href=f"/admin/inquiries?open={iid}", className="notif-row") for when, kind, what, text, iid in notes]
            or [html.Div("Nothing waiting for you: no quotations to sign or send, and no new customer replies or "
                         "notes on your inquiries this week.", className="a-card-body text-muted")],
            className="notif-list"),
    ], className="a-card mb-3")

    attention = []
    if counts.get('Urgent'):
        attention.append(html.Li([html.B(f"{counts['Urgent']} urgent"), " inquir", "y" if counts['Urgent'] == 1 else "ies", " still open."]))
    if counts.get('unread'):
        attention.append(html.Li([html.B(f"{counts['unread']} unread"), " in the inbox."]))
    if items.get('hidden'):
        attention.append(html.Li([html.B(f"{int(items['hidden'])} item{'s' if items['hidden'] != 1 else ''}"), " hidden from the website."]))
    if pending:
        attention.append(html.Li([html.B(f"{pending} account{'s' if pending != 1 else ''}"),
                                  " haven't" if pending != 1 else " hasn't", " signed in to set a password yet."]))
    if me and me.get('must_change_password'):
        attention.insert(0, html.Li([html.B("You're on a temporary password. "), dcc.Link("Set your own", href='/admin/my-account')]))

    attention_card = html.Div([
        html.Div(html.H6("Needs attention"), className="a-card-head"),
        html.Div(html.Ul(attention, className="highlights") if attention else
                 html.Div("All caught up.", className="text-muted"), className="a-card-body"),
    ], className="a-card")

    rows = []
    for iq in recent:
        rows.append(dcc.Link([
            html.Span(className="unread-dot" + ("" if not iq['is_read'] else " read")),
            html.Div([html.Div(iq.get('customer_name') or '(no name)', className="n"),
                      html.Div((iq.get('machine_inquiry') or '').split('\n')[0], className="s")], style={'minWidth': 0}),
            html.Div([ui.status_chip(iq['status']), html.Div(ui.short_when(iq.get('created_at')), className="mt-1")], className="w"),
        ], href=f"/admin/inquiries?open={iq['id']}", className="recent-row"))
    recent_card = html.Div([
        html.Div([html.H6("Latest inquiries"), dcc.Link(ui.ic("Open inbox", "inquiries"), href='/admin/inquiries', className="a-btn a-btn-outline a-btn-sm")],
                 className="a-card-head"),
        html.Div(rows or [html.Div("No inquiries yet.", className="a-card-body text-muted")], className="recent-list"),
    ], className="a-card mb-3")

    content = html.Div([
        header,
        html.Div([
            today,
            stats,
            html.Div([
                html.Div([recent_card]),                            # D19-07: latest inquiries on the left
                html.Div([notif_card, attention_card]),
            ], className="dash-grid"),
        ], className="admin-container"),
    ], className="admin-shell")
    return content, dash.no_update
