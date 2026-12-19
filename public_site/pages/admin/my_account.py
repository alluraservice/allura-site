"""
My Account — the signed-in user's own profile and password.

Profile: name, personal email, contact number and job title (R4-04) are editable; login email, role and status are
managed by an administrator on the Accounts page.
Password: change it by confirming the current one (standard practice), with a live strength meter
and rule checklist. People signing in with a temporary password are sent here first: a banner at the
top says why, and once the new password is saved they continue to the Dashboard, or to the admin page
they originally opened (?next=...). UAT D-14.
Signature (D18-06): an optional picture of your signature, saved once; in a quotation, "Use my saved signature" puts
a copy above your Prepared by line. Stored in the database (utils/signatures.py), seen only by signed-in staff.
"""
import re
from urllib.parse import parse_qs

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, ctx, dcc, html, no_update

import admin_ui as ui
from utils.auth import safe_admin_next
from database.db_handler import get_account_by_email, set_account_password, update_account_profile
from utils.mailer import send_password_changed_notice
from utils.media import release_memory
from utils.security import check_password, hash_password, password_rules, password_strength
from utils import signatures as SIGNATURES

dash.register_page(__name__, path='/admin/my-account')

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
METER_COLORS = ['#b42318', '#b42318', '#c99700', '#5a9a2f', '#006400']


def _field(label, component, help_text=None, full=False):
    return html.Div([html.Label(label, className="a-label"), component,
                     html.Div(help_text, className="a-help") if help_text else None],
                    className="full" if full else None)


def layout():
    profile_form = html.Div([
        html.Div(html.H6("Personal information"), className="a-card-head"),
        html.Div([
            html.Div([
                _field("Full name", dbc.Input(id='me-name', className="a-input"), full=True),
                _field("Login email", dbc.Input(id='me-allura-email', className="a-input", disabled=True),
                       "Ask an administrator if this needs to change."),
                _field("Personal email", dbc.Input(id='me-personal-email', type='email', className="a-input"),
                       "Used for password resets and security notices."),
                _field("Contact number", dbc.Input(id='me-contact', className="a-input", placeholder="+63 9XX XXX XXXX")),
                # R4-04: free-text job title, shown with your name; it gives no access (Admin role and powers decide that)
                _field("Job title", dbc.Input(id='me-job', className="a-input", placeholder="e.g. Sales Officer", maxLength=80),
                       "Shown with your name, e.g. Sales Officer."),
                _field("Admin role", dbc.Input(id='me-role', className="a-input", disabled=True)),
            ], className="form-grid"),
            html.Div(id='me-profile-feedback', className="mt-3"),
            html.Div(html.Button(ui.ic("Save changes", "save"), id='me-save-profile', n_clicks=0, className="a-btn a-btn-primary"),
                     className="d-flex justify-content-end mt-3"),
        ], className="a-card-body"),
    ], className="a-card mb-3")

    signature_card = html.Div([
        html.Div(html.H6("Signature for quotations (optional)"), className="a-card-head"),
        html.Div([
            html.P(["Save a picture of your signature once. In a quotation, ", html.B("Use my saved signature"),
                    " prints it above your Prepared by line. PNG or JPG, up to 1 MB; a dark signature on a white or "
                    "see-through background prints best. Only signed-in staff can see it."], className="a-help mb-2"),
            html.Div([
                html.Div(html.Img(id='me-sig-img', alt="Your saved signature", className="sig-thumb"),
                         id='me-sig-show', className="sig-thumb-box", style={'display': 'none'}),
                html.Span("No signature saved.", id='me-sig-none', className="text-muted small"),
            ], className="sig-row mb-2"),
            html.Div(id='me-sig-feedback', className="mb-2"),
            html.Div([
                dcc.Upload(html.Button(ui.ic("Upload signature", "upload", label_id='me-sig-up-label'), type="button",
                                       className="a-btn a-btn-primary"), id='me-sig-up'),
                html.Button(ui.ic("Remove", "trash"), id='me-sig-rm', n_clicks=0, type="button",
                            className="a-btn a-btn-outline", style={'display': 'none'}),
            ], className="d-flex justify-content-end gap-2"),
        ], className="a-card-body"),
        ui.delete_modal('me-sig', title="Remove your saved signature?", confirm="Remove signature"),
    ], className="a-card mb-3")

    password_form = html.Div([
        html.Div([html.H6("Password"), html.Span(id='me-pw-last', className="text-muted", style={'fontSize': '.8rem'})],
                 className="a-card-head"),
        html.Div([
            # Hidden username field so browsers/password managers save the new password against the right login
            dcc.Input(id='me-pw-username', type='email', autoComplete='username', style={'display': 'none'}),
            html.Div([
                _field("Current password", ui.password_field(
                    dbc.Input(id='me-pw-current', type='password', className="a-input", autoComplete='current-password')),
                    full=True),
                _field("New password", ui.password_field(
                    dbc.Input(id='me-pw-new', type='password', className="a-input", autoComplete='new-password'))),
                _field("Confirm new password", ui.password_field(
                    dbc.Input(id='me-pw-confirm', type='password', className="a-input", autoComplete='new-password'))),
            ], className="form-grid"),
            html.Div([
                html.Div(html.Div(id='me-pw-meter-bar', style={'width': '0%'}), className="pw-meter", style={'flex': 1}),
                html.Span(id='me-pw-meter-label', style={'fontSize': '.78rem', 'minWidth': '70px', 'textAlign': 'right'}),
            ], className="d-flex align-items-center gap-2 mt-2"),
            html.Ul(id='me-pw-rules', className="pw-rules"),
            dbc.Checkbox(id='me-pw-show', label="Show passwords", value=False, className="mt-2", style={'fontSize': '.82rem'}),
            html.Div(id='me-pw-feedback', className="mt-3"),
            html.Div(html.Button(ui.ic("Update password", "key", label_id='me-pw-save-label'), id='me-pw-save', n_clicks=0, className="a-btn a-btn-primary", disabled=True),
                     className="d-flex justify-content-end mt-3"),
        ], className="a-card-body"),
    ], className="a-card")

    return html.Div([
        dcc.Store(id='me-refresh', data=0),
        dcc.Location(id='me-redirect', refresh=True),
        ui.page_header("My Account", "Your profile and sign-in security.", crumbs=[ui.ADMIN_HOME, ("My Account", None)], guide='manual-2'),
        html.Div([
            html.Div(id='me-pw-banner'),           # temporary-password notice, above everything else
            html.Div([
                html.H5("You're not signed in"),
                html.P("Sign in from the Login icon on the website to manage your account.", className="text-muted mb-3"),
                dcc.Link(ui.ic("Go to the website", "home"), href='/home', className="a-btn a-btn-primary"),
            ], id='me-signed-out', className="a-card a-card-body text-center", style={'display': 'none'}),
            html.Div([
                html.Div(id='me-profile', className="a-card profile-card"),
                html.Div([profile_form, signature_card, password_form]),
            ], id='me-content', className="acc-grid", style={'display': 'none'}),
        ], className="admin-container"),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# Load the signed-in account
# ---------------------------------------------------------------------
@callback(
    Output('me-signed-out', 'style'),
    Output('me-content', 'style'),
    Output('me-profile', 'children'),
    Output('me-name', 'value'),
    Output('me-allura-email', 'value'),
    Output('me-personal-email', 'value'),
    Output('me-contact', 'value'),
    Output('me-job', 'value'),
    Output('me-role', 'value'),
    Output('me-pw-banner', 'children'),
    Output('me-pw-last', 'children'),
    Output('me-pw-username', 'value'),
    Input('session-admin-email', 'data'),
    Input('me-refresh', 'data'),
    State('url', 'search'),
)
def load_account(session_email, _, search):
    a = get_account_by_email(session_email) if session_email else None
    if not a:
        return ({}, {'display': 'none'}) + (no_update,) * 10

    status = a.get('status') or 'Active'
    profile = [
        ui.avatar(a['name'], 'lg'),
        html.H4(a['name']),
        html.Div(a['job_title'], className="job") if a.get('job_title') else None,
        html.Div(a.get('role') or '—', className="role"),
        html.Div(html.Span(status, className=f"chip chip-{status.lower()}"), className="mt-2"),
        html.Div([
            html.Div([html.Div("Login email", className="k"), html.Div(a['email'], className="v")]),
            html.Div([html.Div("Member since", className="k"), html.Div(ui.fmt_date(a.get('created_at')), className="v")]),
            html.Div([html.Div("Last sign-in", className="k"), html.Div(ui.fmt_date(a.get('last_login'), True), className="v")]),
        ], className="profile-facts"),
    ]
    banner = None
    if a.get('must_change_password'):
        then = "the page you opened" if _next_page(search) else "the Dashboard"
        banner = html.Div([
            html.B("Why am I on My Account? "),
            "You signed in with a temporary password, so for security you need to choose your own password "
            "once. Under Password, enter the temporary password you were given as the current password, then "
            f"your new password twice and press Update password. You'll then go straight to {then}, and from "
            "now on signing in opens the Dashboard.",
        ], className="a-alert a-alert-warn mb-3")
    last = (f"Last changed {ui.time_ago(a['password_changed_at'])}" if a.get('password_changed_at') else "")
    if ctx.triggered_id == 'me-refresh':
        # A save elsewhere on the page: refresh the card/banner but don't overwrite unsaved form edits
        return ({'display': 'none'}, {}, profile, no_update, no_update, no_update, no_update, no_update, no_update,
                banner, last, no_update)
    return ({'display': 'none'}, {}, profile, a['name'], a['email'], a.get('personal_email') or '',
            a.get('contact_number') or '', a.get('job_title') or '', a.get('role') or '', banner, last, a['email'])


def _next_page(search):
    """Where to continue after the temporary password is replaced (never back to My Account itself)."""
    return safe_admin_next((parse_qs((search or '').lstrip('?')).get('next') or [''])[0],
                           exclude=('/admin/my-account', '/admin/my_account'))


# ---------------------------------------------------------------------
# Save profile
# ---------------------------------------------------------------------
@callback(
    Output('me-profile-feedback', 'children'),
    Output('me-refresh', 'data', allow_duplicate=True),
    Output('session-admin-name', 'data', allow_duplicate=True),
    Input('me-save-profile', 'n_clicks'),
    State('me-name', 'value'),
    State('me-personal-email', 'value'),
    State('me-contact', 'value'),
    State('me-job', 'value'),
    State('session-admin-email', 'data'),
    State('me-refresh', 'data'),
    prevent_initial_call=True,
)
def save_profile(n, name, personal_email, contact, job, session_email, refresh):
    if not n:
        raise dash.exceptions.PreventUpdate
    a = get_account_by_email(session_email)
    if not a:
        raise dash.exceptions.PreventUpdate
    name = (name or '').strip()
    personal_email = (personal_email or '').strip()
    if not name:
        return ui.alert("Your name can't be empty.", 'warn'), no_update, no_update
    if personal_email and not EMAIL_RE.match(personal_email):
        return ui.alert("That personal email doesn't look right.", 'warn'), no_update, no_update
    update_account_profile(a['id'], name, personal_email or None, (contact or '').strip() or None, job_title=job)
    return ui.alert("Profile saved.", 'ok'), (refresh or 0) + 1, name.split(' ')[0]


# ---------------------------------------------------------------------
# Signature (D18-06)
# ---------------------------------------------------------------------
@callback(
    Output('me-sig-img', 'src'),
    Output('me-sig-show', 'style'),
    Output('me-sig-none', 'style'),
    Output('me-sig-rm', 'style'),
    Output('me-sig-feedback', 'children'),
    Output('me-sig-up', 'contents'),
    Output('me-sig-delete-modal', 'is_open'),
    Output('me-sig-delete-text', 'children'),
    Input('session-admin-email', 'data'),
    Input('me-sig-up', 'contents'),
    Input('me-sig-rm', 'n_clicks'),
    Input('me-sig-delete-confirm', 'n_clicks'),
    Input('me-sig-delete-cancel', 'n_clicks'),
    State('me-sig-up', 'filename'),
)
def my_signature(session_email, contents, _rm, _ok, _cancel, filename):
    a = get_account_by_email(session_email) if session_email else None
    if not a:
        raise dash.exceptions.PreventUpdate
    trig, feedback, ask = ctx.triggered_id, None, False
    if trig == 'me-sig-rm':
        return (no_update,) * 6 + (True, "Quotations already saved with it keep it. New quotations print a blank "
                                         "line until you upload a signature again.")
    if trig == 'me-sig-delete-cancel':
        return (no_update,) * 6 + (False, no_update)
    if trig == 'me-sig-delete-confirm':
        SIGNATURES.remove_saved(a['id'])
        feedback = ui.alert("Signature removed.", 'ok')
    elif trig == 'me-sig-up':
        if not contents:
            raise dash.exceptions.PreventUpdate
        data, w, h, problem = SIGNATURES.check(contents, filename)
        if problem:
            feedback = ui.alert(problem, 'warn')
        elif SIGNATURES.save(data, w, h, session_email, account_id=a['id']):
            feedback = ui.alert("Signature saved. Use it in a quotation with “Use my saved signature”.", 'ok')
        else:
            feedback = ui.alert("The signature couldn't be saved. Check the database connection and try again.", 'warn')
        data = None
        release_memory()
    sid = SIGNATURES.saved_id(a['id'])
    shown, hidden = {}, {'display': 'none'}
    # ?v= makes the browser load a replaced picture (the route is never cached anyway)
    return (f"{SIGNATURES.url(sid)}?v={sid}" if sid else "", shown if sid else hidden, hidden if sid else shown,
            shown if sid else hidden, feedback, None, False, no_update)


# ---------------------------------------------------------------------
# Password: live checks, show/hide, save
# ---------------------------------------------------------------------
@callback(
    Output('me-pw-meter-bar', 'style'),
    Output('me-pw-meter-label', 'children'),
    Output('me-pw-rules', 'children'),
    Output('me-pw-save', 'disabled'),
    Input('me-pw-current', 'value'),
    Input('me-pw-new', 'value'),
    Input('me-pw-confirm', 'value'),
)
def live_password_checks(current, new, confirm):
    rules = password_rules(new)
    match = bool(new) and new == confirm
    items = [html.Li(label, className="ok" if ok else "") for label, ok in rules]
    items.append(html.Li("Both new passwords match", className="ok" if match else ""))
    score, label = password_strength(new)
    bar = {'width': f"{(score + 1) * 20 if new else 0}%", 'background': METER_COLORS[score]}
    ready = bool(current) and all(ok for _, ok in rules) and match
    return bar, html.Span(label, style={'color': METER_COLORS[score], 'fontWeight': 700}), items, not ready


@callback(
    Output('me-pw-current', 'type'),
    Output('me-pw-new', 'type'),
    Output('me-pw-confirm', 'type'),
    Input('me-pw-show', 'value'),
)
def toggle_show(show):
    t = 'text' if show else 'password'
    return t, t, t


@callback(
    Output('me-pw-feedback', 'children'),
    Output('me-pw-current', 'value'),
    Output('me-pw-new', 'value'),
    Output('me-pw-confirm', 'value'),
    Output('me-refresh', 'data', allow_duplicate=True),
    Output('me-redirect', 'href'),
    Input('me-pw-save', 'n_clicks'),
    State('me-pw-current', 'value'),
    State('me-pw-new', 'value'),
    State('me-pw-confirm', 'value'),
    State('session-admin-email', 'data'),
    State('me-refresh', 'data'),
    State('url', 'search'),
    running=[(Output('me-pw-save-label', 'children'), "Updating…", "Update password")],
    prevent_initial_call=True,
)
def change_password(n, current, new, confirm, session_email, refresh, search):
    if not n:
        raise dash.exceptions.PreventUpdate
    keep = (no_update,) * 5
    a = get_account_by_email(session_email)
    if not a:
        return (ui.alert("You're not signed in.", 'err'),) + keep
    if not check_password(current, a.get('password_hash')):
        return (ui.alert("Your current password is incorrect.", 'err'), '', no_update, no_update, no_update, no_update)
    if not all(ok for _, ok in password_rules(new)):
        return (ui.alert("The new password doesn't meet all the requirements.", 'warn'),) + keep
    if new != confirm:
        return (ui.alert("The new passwords don't match.", 'warn'),) + keep
    if new == current:
        return (ui.alert("Choose a password different from your current one.", 'warn'),) + keep

    was_temporary = bool(a.get('must_change_password'))
    set_account_password(a['id'], hash_password(new), must_change=False)
    note = ""
    if a.get('personal_email'):
        sent, _ = send_password_changed_notice(a['personal_email'], a['name'],
                                               log={'kind': 'password_changed', 'account_id': a['id'], 'sent_by': a['name']})
        note = f" A confirmation was sent to {a['personal_email']}." if sent else ""
    # First password after a temporary one: continue to where they were going (UAT D-14)
    go_to = (_next_page(search) or '/admin/dashboard') if was_temporary else no_update
    return ui.alert("Password updated." + note, 'ok'), '', '', '', (refresh or 0) + 1, go_to
