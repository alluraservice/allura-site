"""
Accounts — manage the admin users of the website.

Adding an account sends an INVITE to the email that was typed in: the email itself is their login,
and the invite contains a temporary password. They must choose their own password on first sign-in.

Account powers (stored per account):
    can_manage_accounts  - may add, edit, reset passwords for and delete accounts
    can_grant_access     - may give or remove these powers for any account
    can_edit_admin_content - may edit the SOPs, User Manual and other guides (Guides › Edit). Dec 8 item 09.
                           Given or removed only by someone who can grant access.
    can_manage_news        - may add, edit, hide and delete News posts (Admin › News). Dec 16 A3. Same rule.
    can_edit_drive_links   - may edit the Brand Library links, Social media files and Google Drive folder links
                           (Social Media & Drive › Edit links, Website Content › Admin links). Dec 17. Same rule.
    gets_inquiry_alerts    - not a power: this account's email gets the "New inquiry" notice (E-05,
                           utils/mailer.inquiry_notice_recipients). Dec 17. Switched like the powers.
Everyone else can only view the list. The checks are enforced in the callbacks, not just hidden in
the page. There must always be at least one active account that can grant access, and nobody can
delete or deactivate their own account.
"""
import re

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
import email_window as mail
from database.db_handler import (ACCOUNT_ROLES, ROLE_HELP, allura_email_exists, count_access_granters, create_account,
                                 delete_account, get_account_by_email, get_account_by_id, get_all_accounts,
                                 set_account_password, set_account_permissions, update_account_admin_fields)
from database.db_handler import email_history
from commonmodules import sent_at_text            # D18-08: "Recovery email sent at 7:58 PM"
from utils.mailer import send_account_credentials, send_admin_invite
from utils.security import generate_temp_password, hash_password

dash.register_page(__name__, path='/admin/accounts')

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HIDE = {'display': 'none'}


def _field(label, component, help_text=None, full=False):
    return html.Div([html.Label(label, className="a-label"), component,
                     html.Div(help_text, className="a-help") if help_text else None],
                    className="full" if full else None)


def _role_select(id_, value=None):
    return ui.select(id=id_, options=[{'label': r, 'value': r} for r in ACCOUNT_ROLES],
                      value=value or ACCOUNT_ROLES[1], className="a-input")


def _role_help():
    """D19-03: what each Admin role means, for people choosing one for the first time."""
    return html.Ul([html.Li([html.B(r + ": "), ROLE_HELP[r]]) for r in ACCOUNT_ROLES], className="role-help")


def _status_select(id_, value='Active'):
    return ui.select(id=id_, options=[{'label': s, 'value': s} for s in ('Active', 'Inactive')],
                      value=value, className="a-input")


def _perm_switches(prefix):
    return html.Div([
        html.Div([html.Div([html.B("Can manage accounts"),
                            html.Span("Add, edit, reset passwords for and delete admin accounts.")], className="t"),
                  dbc.Switch(id=f'{prefix}-manage', value=False)], className="switch-row"),
        html.Div([html.Div([html.B("Can grant access"),
                            html.Span("Give or remove these powers for other accounts.")], className="t"),
                  dbc.Switch(id=f'{prefix}-grant', value=False)], className="switch-row"),
        html.Div([html.Div([html.B("Can edit SOPs and manuals"),
                            html.Span("Edit the SOPs, User Manual and other guides on the admin site.")], className="t"),
                  dbc.Switch(id=f'{prefix}-content', value=False)], className="switch-row"),
        html.Div([html.Div([html.B("Can edit Drive and Brand Library links"),
                            html.Span("Add, change and remove the Brand Library links, social media files and Google "
                                      "Drive folder links on Social Media & Drive.")], className="t"),
                  dbc.Switch(id=f'{prefix}-links', value=False)], className="switch-row"),
        html.Div([html.Div([html.B("Can manage news"),
                            html.Span("Add, edit, hide and delete News posts on the website.")], className="t"),
                  dbc.Switch(id=f'{prefix}-news', value=False)], className="switch-row"),
        html.Div([html.Div([html.B("Gets new-inquiry emails"),
                            html.Span("An email to this account's address each time a new inquiry comes in from the "
                                      "website forms.")], className="t"),
                  dbc.Switch(id=f'{prefix}-alerts', value=False)], className="switch-row"),
    ], className="perm-box")


def _me(session_email):
    me = get_account_by_email(session_email) if session_email else None
    if not me or (me.get('status') or 'Active') != 'Active':
        return None
    return me


def layout():
    add_modal = dbc.Modal(dbc.ModalBody([
        html.Div([
            html.Div([html.H4("Invite a new admin"),
                      html.Button(id='acc-add-x', n_clicks=0, className="btn-close", **{'aria-label': 'Close'})],
                     className="d-flex justify-content-between align-items-center"),
            html.P("We'll email an invite to this address with their login (the same email) and a temporary password.",
                   className="modal-sub"),
            html.Div([
                _field("Full name", dbc.Input(id='acc-name', className="a-input", placeholder="e.g. Juan Dela Cruz"), full=True),
                _field("Email", dbc.Input(id='acc-email', type='email', className="a-input", placeholder="name@gmail.com"),
                       "The invite is sent here, and this is the email they'll sign in with.", full=True),
                _field("Contact number (optional)", dbc.Input(id='acc-contact', className="a-input", placeholder="+63 9XX XXX XXXX")),
                # R4-04: free-text job title; account powers below are unchanged by it
                _field("Job title (optional)", dbc.Input(id='acc-job', className="a-input", placeholder="e.g. Sales Officer",
                                                         maxLength=80), "Shown with their name, e.g. Sales Officer. A label only: it gives no access."),
                _field("Admin role", _role_select('acc-role'), _role_help()),
                _field("Status", _status_select('acc-status')),
            ], className="form-grid"),
            html.Div([
                html.Div("Account powers", className="a-section-title mt-4"),
                _perm_switches('acc-add'),
            ], id='acc-add-perms', style=HIDE),
            html.Div(id='acc-add-feedback', className="mt-3"),
            html.Div([
                html.Button(ui.ic("Cancel", "close"), id='acc-add-cancel', n_clicks=0, className="a-btn a-btn-outline"),
                html.Button(ui.ic("Send invite", "send"), id='acc-add-save', n_clicks=0, className="a-btn a-btn-primary"),
            ], className="modal-actions"),
        ], id='acc-add-form'),
        html.Div([
            html.Div(id='acc-add-result'),
            html.Div([html.Button(ui.ic("Try again", "redo"), id='acc-invite-retry', n_clicks=0,
                                  className="a-btn a-btn-outline", style=HIDE),
                      html.Button(ui.ic("Done", "check"), id='acc-add-done', n_clicks=0, className="a-btn a-btn-primary")],
                     className="modal-actions"),
        ], id='acc-add-done-view', style=HIDE),
    ]), id='acc-add-modal', size='lg', centered=True, is_open=False, className="a-modal", backdrop='static')

    manage_modal = dbc.Modal(dbc.ModalBody([
        dcc.Store(id='acc-manage-id'),
        html.Div([html.Div(id='acc-manage-head'),
                  html.Button(id='acc-manage-x', n_clicks=0, className="btn-close", **{'aria-label': 'Close'})],
                 className="d-flex justify-content-between align-items-start mb-3"),
        html.Div([
            _field("Admin role", _role_select('acc-m-role'), _role_help()),
            _field("Status", _status_select('acc-m-status')),
            _field("Backup email (optional)", dbc.Input(id='acc-m-personal-email', type='email', className="a-input"),
                   "Where password notices are sent."),
            _field("Contact number", dbc.Input(id='acc-m-contact', className="a-input")),
            _field("Job title", dbc.Input(id='acc-m-job', className="a-input", placeholder="e.g. Sales Officer", maxLength=80),
                   "Shown with their name, e.g. Sales Officer. A label only: it gives no access."),
        ], className="form-grid"),
        html.Div([
            html.Div("Account powers", className="a-section-title mt-4"),
            _perm_switches('acc-m'),
            html.Div(id='acc-m-perm-note', className="perm-note"),
        ]),
        html.Div([
            html.Div("Password", className="a-section-title mt-4"),
            html.Div([
                html.Div(id='acc-m-pw-info', className="text-muted", style={'fontSize': '.84rem'}),
                html.Div([
                    html.Button(ui.ic("Reset password", "key", label_id='acc-m-reset-label'), id='acc-m-reset', n_clicks=0,
                                className="a-btn a-btn-outline a-btn-sm"),
                    html.Div(id='acc-m-reset-sent', className="sent-note"),          # D18-08
                ], className="text-end"),
            ], className="d-flex justify-content-between align-items-center gap-3 flex-wrap"),
            html.Div("Delete account", className="a-section-title mt-4"),
            html.Div([
                html.Div("Removes their access to the admin site. Inquiries assigned to them become unassigned.",
                         className="text-muted", style={'fontSize': '.84rem'}),
                html.Button(ui.ic("Delete account", "trash"), id='acc-m-delete', n_clicks=0, className="a-btn a-btn-danger a-btn-sm"),
            ], className="d-flex justify-content-between align-items-center gap-3 flex-wrap"),
        ], id='acc-m-manage-tools'),
        html.Div([html.Div("Emails sent to this account", className="a-section-title mt-4"),
                  html.Div(id='acc-m-emails')]),                       # D15-02
        html.Div(id='acc-manage-feedback', className="mt-3"),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='acc-manage-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Save changes", "save"), id='acc-manage-save', n_clicks=0, className="a-btn a-btn-primary"),
        ], className="modal-actions"),
    ]), id='acc-manage-modal', size='lg', centered=True, is_open=False, className="a-modal")

    return html.Div([
        # Confirmation pop-ups for the Manage window (docs/BRAND_RULES.md 3: confirm in a pop-up, not the browser)
        ui.delete_modal('acc-reset', "Reset password?", confirm="Reset password", danger=False, confirm_icon="key"),
        ui.delete_modal('acc-del', "Delete account?", confirm="Delete account"),
        mail.sending_window('acc'),
        mail.result_window('acc'),
        dcc.Store(id='acc-mail-target'),          # account whose email failed, for Try again (D15-02)
        dcc.Store(id='acc-refresh', data=0),
        dcc.Store(id='acc-me', data={}),
        ui.page_header("Accounts", "Admin users, their roles, and who can manage access to this site.",
                       crumbs=[ui.ADMIN_HOME, ("Accounts", None)], guide='manual-6',
                       actions=[html.Button(ui.ic("Invite admin", "user_plus"), id='acc-add-open', n_clicks=0,
                                            className="a-btn a-btn-light", style=HIDE)]),
        html.Div([
            dbc.Alert(id='acc-toast', is_open=False, duration=5000, dismissable=True, className="a-alert a-alert-ok mb-3"),
            html.Div(id='acc-perm-banner'),
            html.Div(id='acc-stats', className="stat-row mb-3"),
            html.Div([
                html.Div([
                    ui.labeled("Search", html.Div(dbc.Input(id='acc-search', type='search', className="a-input", debounce=True,
                                       placeholder="Name or email…"), className="a-search"), for_id='acc-search', cls="grow"),
                    ui.labeled("Admin role", ui.select(id='acc-f-role', className="a-input", value='all',
                                        options=[{'label': 'All admin roles', 'value': 'all'}] + [{'label': r, 'value': r} for r in ACCOUNT_ROLES]),
                             for_id='acc-f-role', cls="fit"),
                    ui.labeled("Status", ui.select(id='acc-f-status', className="a-input", value='all',
                                        options=[{'label': 'Any status', 'value': 'all'}, {'label': 'Active', 'value': 'Active'},
                                                 {'label': 'Inactive', 'value': 'Inactive'},
                                                 {'label': 'Awaiting first login', 'value': 'pending'},
                                                 {'label': 'Can manage accounts', 'value': 'managers'}]),
                             for_id='acc-f-status', cls="fit"),
                ], className="a-toolbar a-card-head"),
                html.Div(id='acc-table', className="a-table-wrap"),
            ], className="a-card"),
        ], className="admin-container"),
        add_modal,
        manage_modal,
    ], className="admin-shell")


# ---------------------------------------------------------------------
# What can the signed-in user do here?
# ---------------------------------------------------------------------
@callback(
    Output('acc-me', 'data'),
    Output('acc-add-open', 'style'),
    Output('acc-add-perms', 'style'),
    Output('acc-perm-banner', 'children'),
    Input('session-admin-email', 'data'),
    Input('acc-refresh', 'data'),
)
def load_me(session_email, _):
    me = _me(session_email)
    if not me:
        return {}, HIDE, HIDE, ui.alert("Sign in again to manage accounts.", 'warn')
    data = {'id': me['id'], 'manage': bool(me.get('can_manage_accounts')), 'grant': bool(me.get('can_grant_access'))}
    banner = None
    if not data['manage'] and not data['grant']:
        banner = html.Div([html.B("View only. "), "Ask an admin who can manage accounts if someone needs to be added, "
                           "changed or removed."], className="a-alert a-alert-info mb-3")
    return data, ({} if data['manage'] else HIDE), ({} if data['grant'] else HIDE), banner


# ---------------------------------------------------------------------
# Table + stats
# ---------------------------------------------------------------------
@callback(
    Output('acc-table', 'children'),
    Output('acc-stats', 'children'),
    Input('acc-refresh', 'data'),
    Input('acc-search', 'value'),
    Input('acc-f-role', 'value'),
    Input('acc-f-status', 'value'),
    Input('acc-me', 'data'),
)
def render_accounts(_, search, role, status, me):
    me = me or {}
    accounts = get_all_accounts()

    def stat(k, v, s=None, cls=''):
        return html.Div([html.Div(k, className="k"), html.Div(v, className="v"),
                         html.Div(s, className="s") if s else None], className=f"stat {cls}")
    active = sum(1 for a in accounts if (a.get('status') or 'Active') == 'Active')
    pending = sum(1 for a in accounts if a.get('must_change_password'))
    managers = sum(1 for a in accounts if a.get('can_manage_accounts'))
    stats = [stat("Total accounts", len(accounts)),
             stat("Active", active, "Can sign in"),
             stat("Inactive", len(accounts) - active, "Sign-in blocked", 'warn' if len(accounts) - active else ''),
             stat("Awaiting first login", pending, "Still on a temporary password", 'amber' if pending else ''),
             stat("Can manage accounts", managers, f"{sum(1 for a in accounts if a.get('can_grant_access'))} can grant access")]

    rows = accounts
    if search and search.strip():
        q = search.strip().lower()
        rows = [a for a in rows if q in (a.get('name') or '').lower() or q in (a.get('email') or '').lower()
                or q in (a.get('personal_email') or '').lower()]
    if role and role != 'all':
        rows = [a for a in rows if a.get('role') == role]
    if status == 'pending':
        rows = [a for a in rows if a.get('must_change_password')]
    elif status == 'managers':
        rows = [a for a in rows if a.get('can_manage_accounts') or a.get('can_grant_access')]
    elif status and status != 'all':
        rows = [a for a in rows if (a.get('status') or 'Active') == status]

    if not rows:
        return html.Div("No accounts match these filters.", className="inq-empty"), stats

    can_open = me.get('manage') or me.get('grant')
    body = []
    for a in rows:
        st = a.get('status') or 'Active'
        chips = [html.Span(st, className=f"chip chip-{st.lower()}")]
        if a.get('must_change_password'):
            chips.append(html.Span("Temp password", className="chip chip-pending", title="Hasn't set their own password yet"))
        powers = []
        if a.get('can_manage_accounts'):
            powers.append(html.Span("Manages accounts", className="chip plain chip-power"))
        if a.get('can_grant_access'):
            powers.append(html.Span("Grants access", className="chip plain chip-power"))
        if a.get('can_edit_admin_content'):
            powers.append(html.Span("Edits guides", className="chip plain chip-power"))
        if a.get('can_edit_drive_links'):
            powers.append(html.Span("Edits Drive links", className="chip plain chip-power"))
        if a.get('can_manage_news'):
            powers.append(html.Span("Manages news", className="chip plain chip-power"))
        if a.get('gets_inquiry_alerts'):
            powers.append(html.Span("Inquiry emails", className="chip plain chip-power"))
        is_me = a['id'] == me.get('id')
        last = f"Last login {ui.time_ago(a.get('last_login'))}" if a.get('last_login') else "Never signed in"
        # C-18: no Contact column (shown under the name when there is one), Last login under the name,
        # Account powers as pills under the role, so the table fits without scrolling sideways.
        body.append(html.Tr([
            html.Td(html.Div([ui.avatar(a.get('name')),
                              html.Div([html.B([a.get('name'), html.Span("  (you)", className="you text-muted") if is_me else None]),
                                        html.Span(a['job_title'], className="acc-job") if a.get('job_title') else None,
                                        html.Span(a.get('email')),
                                        html.Span(a['contact_number'], className="acc-meta") if a.get('contact_number') else None,
                                        html.Span(last, className="acc-meta")], className="who")], className="person"),
                    **{'data-label': "Name"}),
            html.Td([html.Div(a.get('role') or '—'),
                     html.Div(powers or html.Span("View only", className="acc-meta"), className="acc-pills")],
                    **{'data-label': "Admin role"}),
            html.Td(html.Div(chips, className="acc-pills"), **{'data-label': "Status"}),
            html.Td(html.Button(ui.ic("Manage", "settings"), id={'type': 'acc-manage-open', 'index': a['id']}, n_clicks=0,
                                className="a-btn a-btn-outline a-btn-sm",
                                title=f"Manage {a.get('name')}") if can_open else None, className="num acc-action"),
        ]))
    table = html.Table([
        html.Thead(html.Tr([html.Th("Name"), html.Th("Admin role and account powers"), html.Th("Status"),
                            html.Th(html.Span("Actions", className="visually-hidden"), className="num")])),
        html.Tbody(body),
    ], className="a-table acc-table")
    return table, stats


# ---------------------------------------------------------------------
# Invite (add) an account
# ---------------------------------------------------------------------
@callback(
    Output('acc-add-modal', 'is_open'),
    Output('acc-add-form', 'style'),
    Output('acc-add-done-view', 'style'),
    Output('acc-add-feedback', 'children'),
    Output('acc-name', 'value'),
    Output('acc-email', 'value'),
    Output('acc-contact', 'value'),
    Output('acc-job', 'value'),
    Output('acc-add-manage', 'value'),
    Output('acc-add-grant', 'value'),
    Output('acc-add-content', 'value'),
    Output('acc-add-news', 'value'),
    Output('acc-add-links', 'value'),
    Output('acc-add-alerts', 'value'),
    Input('acc-add-open', 'n_clicks'),
    Input('acc-add-cancel', 'n_clicks'),
    Input('acc-add-x', 'n_clicks'),
    Input('acc-add-done', 'n_clicks'),
    State('acc-me', 'data'),
    prevent_initial_call=True,
)
def toggle_add_modal(_o, _c, _x, _d, me):
    opening = ctx.triggered_id == 'acc-add-open' and (me or {}).get('manage')
    return bool(opening), {}, HIDE, None, '', '', '', '', False, False, False, False, False, False


@callback(
    Output('acc-add-feedback', 'children', allow_duplicate=True),
    Output('acc-add-form', 'style', allow_duplicate=True),
    Output('acc-add-done-view', 'style', allow_duplicate=True),
    Output('acc-add-result', 'children'),
    Output('acc-refresh', 'data', allow_duplicate=True),
    Output('acc-invite-retry', 'style'),
    Output('acc-mail-target', 'data', allow_duplicate=True),
    Input('acc-add-save', 'n_clicks'),
    State('acc-name', 'value'),
    State('acc-email', 'value'),
    State('acc-contact', 'value'),
    State('acc-job', 'value'),
    State('acc-role', 'value'),
    State('acc-status', 'value'),
    State('acc-add-manage', 'value'),
    State('acc-add-grant', 'value'),
    State('acc-add-content', 'value'),
    State('acc-add-news', 'value'),
    State('acc-add-links', 'value'),
    State('acc-add-alerts', 'value'),
    State('acc-refresh', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def create_new_account(n, name, email, contact, job, role, status, can_manage, can_grant, can_content, can_news,
                       can_links, gets_alerts, refresh, session_email):
    if not n:
        raise dash.exceptions.PreventUpdate
    nope = (no_update,) * 6
    me = _me(session_email)
    if not me or not me.get('can_manage_accounts'):
        return (ui.alert("You don't have permission to add accounts.", 'err'),) + nope

    name, email = (name or '').strip(), (email or '').strip().lower()
    problems = []
    if not name:
        problems.append("enter the full name")
    if not EMAIL_RE.match(email):
        problems.append("enter a valid email address")
    elif allura_email_exists(email):
        problems.append(f"{email} already has an account")
    if problems:
        return (ui.alert("Please " + "; ".join(problems) + ".", 'warn'),) + nope

    # Only someone who can grant access may hand out account powers
    give_manage = bool(can_manage) and bool(me.get('can_grant_access'))
    give_grant = bool(can_grant) and bool(me.get('can_grant_access'))
    give_content = bool(can_content) and bool(me.get('can_grant_access'))
    give_news = bool(can_news) and bool(me.get('can_grant_access'))
    give_links = bool(can_links) and bool(me.get('can_grant_access'))
    give_alerts = bool(gets_alerts) and bool(me.get('can_grant_access'))

    temp_pw = generate_temp_password()
    new_id = create_account(name, email, email, (contact or '').strip() or None, role, status or 'Active',
                            hash_password(temp_pw), give_manage, give_grant, give_content, give_news, job_title=job,
                            can_edit_drive_links=give_links, gets_inquiry_alerts=give_alerts)
    if not new_id:
        return (ui.alert("The account couldn't be saved. Check the database connection and try again.", 'err'),) + nope

    sent, info = send_admin_invite(email, name, temp_pw, role, invited_by=me.get('name'),
                                   log={'kind': 'account_invite', 'account_id': new_id, 'sent_by': me.get('name')})
    return None, HIDE, {}, _invite_result(sent, info, name, email, temp_pw), (refresh or 0) + 1, \
        (HIDE if sent else {}), (None if sent else {'account_id': new_id, 'kind': 'invite'})


def _invite_result(sent, info, name, email, temp_pw):
    if sent:
        result = html.Div([
            html.H4("Invite sent"),
            html.P(["An invite for ", html.B(name), " was emailed to ", html.B(email), "."], className="modal-sub"),
            html.Div([html.Div(["They sign in with: ", html.Code(email)]),
                      html.Div("The email contains their temporary password. They'll choose their own the first time "
                               "they sign in.", className="mt-2 text-muted")], className="cred-box"),
        ])
    else:
        result = html.Div([
            html.H4("Account created, but the invite wasn't sent"),
            html.P(info, className="modal-sub"),
            html.Div([html.Div(["Email: ", html.Code(email)]),
                      html.Div(["Temporary password: ", html.Code(temp_pw)], className="mt-2"),
                      html.Div("Share these with them securely. This password is shown only once. Or choose "
                               "Try again to email them a new temporary password (this one then stops working).",
                               className="mt-2 text-muted")], className="cred-box"),
        ])
    return result


def _send_new_credentials(account_id, me, kind):
    """Try again (D15-02): a new temporary password is set and emailed. Returns (sent, info, account, to, temp_pw).
    A new one, because the old password is never kept anywhere it could be read back."""
    a = get_account_by_id(account_id)
    if not a:
        return False, "The account no longer exists.", None, None, None
    temp_pw = generate_temp_password()
    set_account_password(account_id, hash_password(temp_pw), must_change=True)
    if kind == 'invite':
        to = a['email']
        sent, info = send_admin_invite(to, a['name'], temp_pw, a.get('role'), invited_by=me.get('name'),
                                       log={'kind': 'account_invite', 'account_id': account_id, 'sent_by': me.get('name')})
    else:
        to = a.get('personal_email') or a['email']
        sent, info = send_account_credentials(to, a['name'], a['email'], temp_pw, a.get('role'), is_reset=True,
                                              log={'kind': 'account_credentials', 'account_id': account_id,
                                                   'sent_by': me.get('name')})
    return sent, info, a, to, temp_pw


@callback(
    Output('acc-add-result', 'children', allow_duplicate=True),
    Output('acc-invite-retry', 'style', allow_duplicate=True),
    Output('acc-mail-target', 'data', allow_duplicate=True),
    Output('acc-refresh', 'data', allow_duplicate=True),
    Input('acc-invite-retry', 'n_clicks'),
    State('acc-mail-target', 'data'),
    State('acc-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=mail.sending_state('acc', 'acc-invite-retry', 'acc-add-done'),
    prevent_initial_call=True,
)
def retry_invite(n, target, refresh, session_email):
    if not n or not target or target.get('kind') != 'invite':
        raise dash.exceptions.PreventUpdate
    me = _me(session_email)
    if not me or not me.get('can_manage_accounts'):
        raise dash.exceptions.PreventUpdate
    sent, info, a, to, temp_pw = _send_new_credentials(target['account_id'], me, 'invite')
    if not a:
        return ui.alert(info, 'err'), HIDE, None, no_update
    return (_invite_result(sent, info, a['name'], to, temp_pw), HIDE if sent else {}, None if sent else target,
            (refresh or 0) + 1)


# ---------------------------------------------------------------------
# Manage an account
# ---------------------------------------------------------------------
@callback(
    Output('acc-manage-modal', 'is_open'),
    Output('acc-manage-id', 'data'),
    Output('acc-manage-head', 'children'),
    Output('acc-m-role', 'value'),
    Output('acc-m-role', 'options'),
    Output('acc-m-status', 'value'),
    Output('acc-m-personal-email', 'value'),
    Output('acc-m-contact', 'value'),
    Output('acc-m-job', 'value'),
    Output('acc-m-manage', 'value'),
    Output('acc-m-grant', 'value'),
    Output('acc-m-content', 'value'),
    Output('acc-m-news', 'value'),
    Output('acc-m-links', 'value'),
    Output('acc-m-alerts', 'value'),
    Output('acc-m-pw-info', 'children'),
    Output('acc-manage-feedback', 'children'),
    # what this admin is allowed to change
    Output('acc-m-role', 'disabled'),
    Output('acc-m-status', 'disabled'),
    Output('acc-m-personal-email', 'disabled'),
    Output('acc-m-contact', 'disabled'),
    Output('acc-m-job', 'disabled'),
    Output('acc-m-manage', 'disabled'),
    Output('acc-m-grant', 'disabled'),
    Output('acc-m-content', 'disabled'),
    Output('acc-m-news', 'disabled'),
    Output('acc-m-links', 'disabled'),
    Output('acc-m-alerts', 'disabled'),
    Output('acc-m-manage-tools', 'style'),
    Output('acc-m-perm-note', 'children'),
    Input({'type': 'acc-manage-open', 'index': ALL}, 'n_clicks'),
    Input('acc-manage-x', 'n_clicks'),
    Input('acc-manage-cancel', 'n_clicks'),
    State('acc-me', 'data'),
    prevent_initial_call=True,
)
def open_manage(_o, _x, _c, me):
    me = me or {}
    t = ctx.triggered_id
    if isinstance(t, dict):
        if not (ctx.triggered and ctx.triggered[0].get('value')):
            raise dash.exceptions.PreventUpdate
        a = get_account_by_id(t['index'])
        if not a or not (me.get('manage') or me.get('grant')):
            raise dash.exceptions.PreventUpdate
        head = html.Div([ui.avatar(a['name']),
                         html.Div([html.B(a['name'], style={'fontSize': '1.05rem'}), html.Span(a['email'])], className="who")],
                        className="person")
        if a.get('must_change_password'):
            pw = "Using a temporary password (hasn't signed in and changed it yet)."
        elif a.get('password_changed_at'):
            pw = f"Password last changed {ui.time_ago(a['password_changed_at'])}."
        elif a.get('password_hash'):
            pw = "Password set."
        else:
            pw = "No password yet: this account can't sign in until you reset it."
        no_manage = not me.get('manage')
        no_grant = not me.get('grant')
        note = ("Only an admin who can grant access can change these." if no_grant
                else "There must always be at least one active account that can grant access.")
        # An older role that isn't in ACCOUNT_ROLES (e.g. "System Administrator / Developer") is added to the list,
        # so the dropdown shows it and keeps it unless someone picks another role (Dec 8 item 07)
        role = a.get('role') or ACCOUNT_ROLES[0]
        roles = ACCOUNT_ROLES + ([role] if role not in ACCOUNT_ROLES else [])
        return (True, a['id'], head, role, [{'label': r, 'value': r} for r in roles], a.get('status') or 'Active',
                a.get('personal_email') or '', a.get('contact_number') or '', a.get('job_title') or '',
                bool(a.get('can_manage_accounts')), bool(a.get('can_grant_access')),
                bool(a.get('can_edit_admin_content')), bool(a.get('can_manage_news')),
                bool(a.get('can_edit_drive_links')), bool(a.get('gets_inquiry_alerts')), pw, None,
                no_manage, no_manage, no_manage, no_manage, no_manage, no_grant, no_grant, no_grant, no_grant, no_grant,
                no_grant, HIDE if no_manage else {}, note)
    return (False,) + (no_update,) * 15 + (None,) + (no_update,) * 13


@callback(
    Output('acc-manage-modal', 'is_open', allow_duplicate=True),
    Output('acc-manage-feedback', 'children', allow_duplicate=True),
    Output('acc-refresh', 'data', allow_duplicate=True),
    Output('acc-toast', 'children'),
    Output('acc-toast', 'is_open'),
    Input('acc-manage-save', 'n_clicks'),
    State('acc-manage-id', 'data'),
    State('acc-m-role', 'value'),
    State('acc-m-status', 'value'),
    State('acc-m-personal-email', 'value'),
    State('acc-m-contact', 'value'),
    State('acc-m-job', 'value'),
    State('acc-m-manage', 'value'),
    State('acc-m-grant', 'value'),
    State('acc-m-content', 'value'),
    State('acc-m-news', 'value'),
    State('acc-m-links', 'value'),
    State('acc-m-alerts', 'value'),
    State('acc-refresh', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def save_manage(n, account_id, role, status, personal_email, contact, job, can_manage, can_grant, can_content, can_news,
                can_links, gets_alerts, refresh, session_email):
    if not n or not account_id:
        raise dash.exceptions.PreventUpdate

    def stop(msg, kind='warn'):
        return no_update, ui.alert(msg, kind), no_update, no_update, no_update

    me = _me(session_email)
    a = get_account_by_id(account_id)
    if not me or not a:
        return stop("Sign in again to continue.", 'err')
    may_manage, may_grant = bool(me.get('can_manage_accounts')), bool(me.get('can_grant_access'))
    if not (may_manage or may_grant):
        return stop("You don't have permission to change accounts.", 'err')
    is_self = a['id'] == me['id']

    changes = []
    if may_manage:
        if is_self and status != 'Active':
            return stop("You can't deactivate your own account.")
        if personal_email and not EMAIL_RE.match(personal_email.strip()):
            return stop("That backup email doesn't look right.")
        if a.get('can_grant_access') and status != 'Active' and count_access_granters(exclude_id=a['id']) == 0:
            return stop("This is the only active account that can grant access, so it can't be deactivated.")
        update_account_admin_fields(account_id, role, status, (personal_email or '').strip() or None,
                                    (contact or '').strip() or None, job_title=job)
        changes.append("details")

    if may_grant:
        new_manage, new_grant, new_content, new_news, new_links, new_alerts = (
            bool(can_manage), bool(can_grant), bool(can_content), bool(can_news), bool(can_links), bool(gets_alerts))
        if (new_manage, new_grant, new_content, new_news, new_links, new_alerts) != (
                bool(a.get('can_manage_accounts')), bool(a.get('can_grant_access')),
                bool(a.get('can_edit_admin_content')), bool(a.get('can_manage_news')),
                bool(a.get('can_edit_drive_links')), bool(a.get('gets_inquiry_alerts'))):
            if a.get('can_grant_access') and not new_grant and count_access_granters(exclude_id=a['id']) == 0:
                return stop("At least one active account must be able to grant access. Give this power to someone "
                            "else first, then remove it here.")
            set_account_permissions(account_id, new_manage, new_grant, new_content, new_news, new_links, new_alerts)
            changes.append("account powers")

    if not changes:
        return False, None, no_update, no_update, no_update
    return False, None, (refresh or 0) + 1, f"Saved {' and '.join(changes)} for {a['name']}.", True


@callback(
    Output('acc-reset-delete-modal', 'is_open'),
    Output('acc-reset-delete-text', 'children'),
    Input('acc-m-reset', 'n_clicks'),
    Input('acc-reset-delete-cancel', 'n_clicks'),
    State('acc-manage-id', 'data'),
    prevent_initial_call=True,
)
def ask_reset(_open, _cancel, account_id):
    if ctx.triggered_id == 'acc-reset-delete-cancel':
        return False, no_update
    a = get_account_by_id(account_id) if account_id else None
    if not (ctx.triggered and ctx.triggered[0].get('value')) or not a:
        raise dash.exceptions.PreventUpdate
    return True, ["A new temporary password will be made for ", html.B(a['name']), " and emailed to them. "
                  "Their current password stops working."]


@callback(
    Output('acc-del-delete-modal', 'is_open'),
    Output('acc-del-delete-text', 'children'),
    Input('acc-m-delete', 'n_clicks'),
    Input('acc-del-delete-cancel', 'n_clicks'),
    State('acc-manage-id', 'data'),
    prevent_initial_call=True,
)
def ask_delete_account(_open, _cancel, account_id):
    if ctx.triggered_id == 'acc-del-delete-cancel':
        return False, no_update
    a = get_account_by_id(account_id) if account_id else None
    if not (ctx.triggered and ctx.triggered[0].get('value')) or not a:
        raise dash.exceptions.PreventUpdate
    return True, [html.B(a['name']), " will no longer be able to sign in. Inquiries assigned to them become "
                  "unassigned. This can't be undone."]


@callback(
    Output('acc-reset-delete-modal', 'is_open', allow_duplicate=True),
    Output('acc-manage-feedback', 'children', allow_duplicate=True),
    Output('acc-refresh', 'data', allow_duplicate=True),
    *mail.result_outputs('acc'),
    Output('acc-mail-target', 'data', allow_duplicate=True),
    Output('acc-m-reset-label', 'children', allow_duplicate=True),
    Output('acc-m-reset-sent', 'children', allow_duplicate=True),
    Input('acc-reset-delete-confirm', 'n_clicks'),
    Input('acc-mail-retry', 'n_clicks'),
    State('acc-manage-id', 'data'),
    State('acc-mail-target', 'data'),
    State('acc-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=ui.deleting_state('acc-reset', "Resetting…", "Reset password") + mail.sending_state('acc'),
    prevent_initial_call=True,
)
def reset_password(n, retry, account_id, target, refresh, session_email):
    """Reset password, and Try again in the result window (D15-02). Both set a new temporary password and email it."""
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'acc-mail-retry':
        if not target or target.get('kind') != 'reset':
            raise dash.exceptions.PreventUpdate
        account_id = target['account_id']
    if not account_id:
        raise dash.exceptions.PreventUpdate
    me = _me(session_email)
    if not me or not me.get('can_manage_accounts'):
        return (False, ui.alert("You don't have permission to reset passwords.", 'err')) + (no_update,) * 7
    sent, info, a, to, temp_pw = _send_new_credentials(account_id, me, 'reset')
    if not a:
        raise dash.exceptions.PreventUpdate
    if sent:
        return (False, ui.alert(f"Password reset. A temporary password was emailed to {to}.", 'ok'), (refresh or 0) + 1) \
            + mail.result(True, to, extra="They choose their own password the first time they sign in.") + (None,) \
            + ("Send another recovery email", sent_at_text())     # D18-08
    shown = html.Div([html.Div(["Temporary password: ", html.Code(temp_pw)]),
                      html.Div("Share it with them securely; it is shown only once. Try again sets a new one and "
                               "emails it.", className="mt-1 text-muted small")], className="cred-box")
    return (False, ui.alert([f"Password reset, but the email failed. Temporary password: ", html.Code(temp_pw),
                             " (shown once)."], 'err'), (refresh or 0) + 1) \
        + mail.result(False, to, info, saved="The password was reset.", extra=shown) \
        + ({'account_id': account_id, 'kind': 'reset'},) + (no_update, no_update)


# D18-08: the Reset password button reads "Send another recovery email" after a send, with the time under it; it goes
# back to "Reset password" whenever the Manage window opens or closes.
clientside_callback(
    "function(open) { return ['Reset password', '']; }",
    Output('acc-m-reset-label', 'children', allow_duplicate=True),
    Output('acc-m-reset-sent', 'children', allow_duplicate=True),
    Input('acc-manage-modal', 'is_open'),
    prevent_initial_call=True,
)


mail.register_close('acc')


@callback(Output('acc-m-emails', 'children'), Input('acc-manage-id', 'data'), Input('acc-refresh', 'data'))
def show_account_emails(account_id, _refresh):
    """Invites, temporary passwords and reset links sent to this account, newest first (D15-02)."""
    from pages.admin.inquiries import email_list
    return email_list(email_history(account_id=account_id, limit=10) if account_id else [],
                      "No emails recorded for this account yet.")


@callback(
    Output('acc-del-delete-modal', 'is_open', allow_duplicate=True),
    Output('acc-manage-modal', 'is_open', allow_duplicate=True),
    Output('acc-manage-feedback', 'children', allow_duplicate=True),
    Output('acc-refresh', 'data', allow_duplicate=True),
    Output('acc-toast', 'children', allow_duplicate=True),
    Output('acc-toast', 'is_open', allow_duplicate=True),
    Input('acc-del-delete-confirm', 'n_clicks'),
    State('acc-manage-id', 'data'),
    State('acc-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=ui.deleting_state('acc-del', "Deleting…", "Delete account"),
    prevent_initial_call=True,
)
def remove_account(n, account_id, refresh, session_email):
    if not n or not account_id:
        raise dash.exceptions.PreventUpdate
    keep = (no_update, no_update, no_update)          # refresh, toast text, toast open
    me = _me(session_email)
    a = get_account_by_id(account_id)
    if not me or not me.get('can_manage_accounts'):
        return (False, no_update, ui.alert("You don't have permission to delete accounts.", 'err')) + keep
    if not a:
        raise dash.exceptions.PreventUpdate
    if a['id'] == me['id']:
        return (False, no_update, ui.alert("You can't delete your own account.", 'warn')) + keep
    if a.get('can_grant_access') and count_access_granters(exclude_id=a['id']) == 0:
        return (False, no_update, ui.alert("This is the only account that can grant access, so it can't be deleted.", 'warn')) + keep
    if not delete_account(account_id):
        return (False, no_update, ui.alert("The account couldn't be deleted. Check the database connection.", 'err')) + keep
    return False, False, None, (refresh or 0) + 1, f"Deleted the account for {a['name']}.", True
