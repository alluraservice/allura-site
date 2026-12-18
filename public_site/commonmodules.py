"""Public navbar (with the Login / Forgot password pop-up) and the site footer."""
from utils.ph_time import now_ph
from urllib.parse import quote

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

from app import app
from database.db_handler import authenticate, create_password_reset, find_account_for_recovery
from utils.mailer import send_password_reset_link, site_url
from utils.security import new_reset_token
from utils.site_content import settings as site_settings
from utils.auth import safe_admin_next, start_session
from site_ui import ic, icon, password_field   # button icons (C-19); eye button on password boxes

RESET_MINUTES = 60
NAV_LINKS = [('Home', '/home'), ('About Us', '/about_us'), ('Products', '/products'),
             ('Services', '/services'), ('Contact Us', '/contact_us')]


# "Sending email…" on the Send button itself (D15-02): the form is already inside a pop-up, so the button shows a
# spinner and is disabled while the email goes out (no double sends); a failure offers Try again under the form.
# D18-08: the label and the "Sending email…" text are two spans, so that after a send the label can stay
# "Send another recovery email" (a callback sets it; "running" only swaps which span is shown).
SEND_LABEL, SEND_AGAIN = "Send recovery email", "Send another recovery email"


def send_button_content(button_id, label=SEND_LABEL):
    return [html.Span(className="spinner-border spinner-border-sm me-2", id=f'{button_id}-spin',
                      style={'display': 'none'}, **{'aria-hidden': 'true'}),
            html.Span(icon("send"), id=f'{button_id}-icon'),
            html.Span("Sending email…", id=f'{button_id}-busy', className="btn-t", style={'display': 'none'}),
            html.Span(label, id=f'{button_id}-label', className="btn-t")]


def sent_note(button_id):
    """D18-08: "Recovery email sent at 7:58 PM" under the button, after a send."""
    return html.Div(id=f'{button_id}-sent', className="sent-note")


def retry_button(button_id):
    """Try again under the form, shown only after a failed send (D15-02)."""
    return html.Button(ic("Try again", "redo"), id=button_id, n_clicks=0, type='button',
                       className="a-btn a-btn-outline a-btn-sm mb-2", style={'display': 'none'})


def sending_running(button_id):
    return [(Output(button_id, 'disabled'), True, False),
            (Output(f'{button_id}-busy', 'style'), {}, {'display': 'none'}),
            (Output(f'{button_id}-label', 'style'), {'display': 'none'}, {}),
            (Output(f'{button_id}-spin', 'style'), {'display': 'inline-block'}, {'display': 'none'}),
            (Output(f'{button_id}-icon', 'style'), {'display': 'none'}, {})]



def _label(text):
    return html.Label(text, className="a-label")


# --- NAVBAR COMPONENT ---
# The top green bar shows the contact details saved in Admin › Website Content › Site settings,
# so the navbar is built per page view (get_navbar) instead of once at start-up.
def _top_bar():
    """One line at every width (D15-01): details drop off as the window narrows instead of wrapping.
    Wide: full address + phone + email; medium: short address + phone + email; tablet: phone + email;
    phone: phone only (tap to call). The breakpoints are in assets/css/02_layouts.css (.tb-*)."""
    s = site_settings()
    phone, email = s['phone'], s['email']
    tel = 'tel:' + ''.join(ch for ch in phone if ch.isdigit() or ch == '+')

    def item(icon_name, children, href, cls, title=None):
        return html.A([html.Img(src=app.get_asset_url(f'icons/{icon_name}.svg'), className='top-bar-icon', alt=''),
                       html.Span(children)], href=href, title=title, className=f'top-bar-item {cls}')
    return html.Div(
        dbc.Container(
            html.Div([
                item('office', s['location_short'], '/contact_us', 'tb-addr-full', "Our offices"),
                item('office', s.get('head_office_label') or s['location_short'], '/contact_us', 'tb-addr-short',
                     "Our offices"),
                item('call', phone, tel, 'tb-phone', f"Call {phone}"),
                item('email', email, f'mailto:{email}', 'tb-email', f"Email {email}"),
            ], className='top-bar-row'),
            fluid=True, className='px-5'
        ),
        className='top-green-bar py-1'
    )


# --- MAIN NAVIGATION (A1 search, A2 Products menu, A3 News link; Dec 16) ---
# Built per page view, like the top bar: the Products menu lists the categories and sub-groups from the database,
# and "News" appears only while at least one news post is on the website.
# The menus open and close in assets/js/site_helpers.js (hover or click on desktop; Esc closes; no callbacks).
_MENU_CACHE = {}
MENU_CACHE_SECONDS = 60


def clear_menu_cache():
    """R4-03: called after a category or modality is saved or deleted, so the Products menu shows it on the next
    page load instead of up to a minute later."""
    _MENU_CACHE.clear()


def _catalog_menu():
    """[{'id', 'name', 'icon', 'modalities': [{'id', 'name', 'icon'}]}] for the Products menu (cached briefly)."""
    import time
    hit = _MENU_CACHE.get('menu')
    if hit and time.time() - hit[0] < MENU_CACHE_SECONDS:
        return hit[1]
    from database.db_handler import _run
    cats = _run("""SELECT c.id, c.name, c.icon FROM categories c JOIN types t ON t.id = c.type_id
                    WHERE LOWER(t.name) NOT LIKE %s ORDER BY c.id;""", ['%service%']) or []
    mods = _run("SELECT id, name, icon, category_id FROM modalities ORDER BY id;") or []
    for c in cats:
        c['modalities'] = [m for m in mods if m['category_id'] == c['id']]
    _MENU_CACHE['menu'] = (time.time(), cats)
    return cats


def _nav_links():
    try:
        from utils.news import has_published
        show_news = has_published()
    except Exception:
        show_news = False
    links = list(NAV_LINKS)
    if show_news:
        links.insert(4, ('News', '/news'))       # before Contact Us
    return links


def _products_dropdown():
    import site_ui
    cats = _catalog_menu()
    cols = []
    for c in cats:
        cat_fallback = site_ui.catalog_icon(c['name']).rsplit('/', 1)[-1]
        cols.append(html.Div([
            dcc.Link([site_ui.icon_img(site_ui.entity_icon(c.get('icon'), c['name']), class_name="nav-dd-ico"),
                      html.Span(c['name'])], href=site_ui.catalog_href('category', c['id']), className="nav-dd-cat"),
            html.Ul([html.Li(dcc.Link([site_ui.icon_img(site_ui.entity_icon(m.get('icon'), m['name'], cat_fallback),
                                                        class_name="nav-dd-ico sm"), html.Span(m['name'])],
                                      href=site_ui.catalog_href('modality', m['id']), className="nav-dd-mod"))
                     for m in c['modalities']], className="nav-dd-list"),
        ], className="nav-dd-col"))
    return html.Div([
        html.Button([html.Span("Products"), html.Span(className="nav-dd-caret", **{'aria-hidden': 'true'})],
                    type="button", className="btn-nav nav-dd-toggle", id="nav-products-toggle",
                    **{'aria-expanded': 'false', 'aria-controls': 'nav-products-panel', 'aria-haspopup': 'true',
                       'data-nav-toggle': 'nav-products-panel'}),
        html.Div([
            html.Div(cols or html.P("The catalog is being updated.", className="small text-muted m-0"),
                     className="nav-dd-cols"),
            html.Div([
                dcc.Link(ic("View all products", "grid"), href="/products/all", className="a-btn a-btn-primary a-btn-sm"),
                dcc.Link(ic("Browse by category", "items"), href="/products", className="a-btn a-btn-outline a-btn-sm"),
            ], className="nav-dd-foot"),
        ], id="nav-products-panel", className="nav-dd-panel", role="region", **{'aria-label': "Products"}),
    ], className="nav-dd")


def _search_popover():
    return html.Div([
        html.Button(html.Img(src=app.get_asset_url('icons/search.svg'), alt=''), type="button", id="nav-search-toggle",
                    className="btn-nav-icon", title="Search",
                    **{'aria-label': "Search the website", 'aria-expanded': 'false', 'aria-controls': 'nav-search-panel',
                       'data-nav-toggle': 'nav-search-panel'}),
        html.Div(html.Form([
            html.Label("Search the website", htmlFor="nav-search-q", className="visually-hidden"),
            dcc.Input(id="nav-search-q", name="q", type="search", placeholder="Search products, services, pages…",
                      className="search-box nav-search-input", autoComplete="off", maxLength=100),
            html.Button(ic("Search", "search"), type="submit", className="a-btn a-btn-primary a-btn-sm"),
        ], action="/search", method="get", role="search", className="nav-search-form"),
            id="nav-search-panel", className="nav-pop nav-search-panel"),
    ], className="nav-search d-none d-md-block")


def _phone_menu(links):
    """Below 768 px: a menu button with a search box, the page links and Products expanded per category."""
    import site_ui
    cats = _catalog_menu()
    items = []
    for label, href in links:
        if href == '/products':
            items.append(html.Details([
                html.Summary([html.Span("Products"), html.Span(className="nav-dd-caret", **{'aria-hidden': 'true'})],
                             className="pm-link pm-summary"),
                html.Div([dcc.Link("View all products", href="/products/all", className="pm-sub pm-strong"),
                          dcc.Link("Browse by category", href="/products", className="pm-sub pm-strong")] + [
                    html.Div([dcc.Link(c['name'], href=site_ui.catalog_href('category', c['id']), className="pm-sub pm-cat")]
                             + [dcc.Link(m['name'], href=site_ui.catalog_href('modality', m['id']), className="pm-sub pm-mod")
                                for m in c['modalities']], className="pm-group")
                    for c in cats], className="pm-subs"),
            ], className="pm-details"))
        else:
            items.append(dcc.Link(label, href=href, className="pm-link"))
    return html.Div([
        html.Button(html.Img(src=app.get_asset_url('icons/menu.svg'), alt=''), type="button", id="nav-phone-toggle",
                    className="btn-nav-icon", title="Menu",
                    **{'aria-label': "Menu", 'aria-expanded': 'false', 'aria-controls': 'nav-phone-panel',
                       'data-nav-toggle': 'nav-phone-panel'}),
        html.Nav([
            html.Form([
                html.Label("Search the website", htmlFor="pm-search-q", className="visually-hidden"),
                dcc.Input(id="pm-search-q", name="q", type="search", placeholder="Search the website…",
                          className="search-box", autoComplete="off", maxLength=100),
                html.Button(html.Img(src=app.get_asset_url('icons/search.svg'), alt=''), type="submit",
                            className="btn-nav-icon pm-search-btn", title="Search", **{'aria-label': "Search"}),
            ], action="/search", method="get", role="search", className="pm-search"),
            html.Div(items, className="pm-links"),
        ], id="nav-phone-panel", className="nav-pop nav-phone-panel", **{'aria-label': "Menu"}),
    ], className="nav-phone d-md-none")


def _header():
    links = _nav_links()
    desktop = []
    for label, href in links:
        desktop.append(_products_dropdown() if href == '/products' else dbc.NavLink(label, href=href, className='btn-nav'))
    return html.Header(
        dbc.Navbar(
            dbc.Container([
                html.A(html.Img(src=app.get_asset_url('logos/alluralogo1.png'), height='45px', alt='Allura Enterprise'),
                       href='/home', className='navbar-brand d-flex align-items-center me-0 gap-3'),

                html.Nav(desktop, className='nav-container d-none d-md-flex align-items-center justify-content-center gap-3',
                         **{'aria-label': "Main"}),

                html.Div([
                    _search_popover(),
                    _phone_menu(links),
                    html.A(html.Img(src=app.get_asset_url('icons/my_account.svg'), alt='Login'),
                           href='#', id='btn-open-login-modal', title='Login', className='btn-nav-icon'),
                    html.A(html.Img(src=app.get_asset_url('icons/allubot1.svg'), alt='Allura Bot'),
                           href='#', id='open_allubot_btn', title='Allura Bot', className='btn-nav-icon'),
                ], className='nav-actions'),
            ], fluid=True, className='d-flex align-items-center justify-content-between w-100 px-4 gap-3'),
            color='white', className='main-nav-bar shadow-sm py-2'
        ),
        className='site-header',
        style={'position': 'sticky', 'top': '0', 'zIndex': '1030', 'backgroundColor': 'white'}
    )


navbar = [
    # 1. TOP GREEN BAR and 2. MAIN NAVIGATION BAR: filled in per page view by get_navbar()
    html.Div(id='top-bar-slot'),
    html.Div(id='main-nav-slot'),

    # 3. LOGIN / FORGOT PASSWORD POP-UP
    dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Account Login", id='login-modal-title', className="fw-bold px-2",
                                       style={'color': 'var(--dark-green)'}),
                        close_button=True, id='btn-close-login-modal', className="border-0 pb-0"),
        dbc.ModalBody([
            # ---- Login view ----
            html.Div([
                html.Div([_label("Email"),
                          dbc.Input(type="email", placeholder="Enter your email here", id="login-email-input",
                                    className="input-box", autoComplete="username")], className="mb-3"),
                html.Div([_label("Password"),
                          password_field(dbc.Input(type="password", placeholder="Enter your password here",
                                                   id="login-password-input", className="input-box",
                                                   autoComplete="current-password", n_submit=0))], className="mb-3"),
                html.Div([
                    dbc.Checkbox(label="Remember me", id="login-remember-me", className="small text-muted"),
                    html.Button(ic("Forgot password?", "key"), id="login-forgot-password", n_clicks=0, type="button", className="a-link small"),
                ], className="d-flex justify-content-between align-items-center mb-3 px-1"),
                html.Div(id='login-feedback'),
                html.Div(dbc.Button(ic("Sign in", "key"), id="btn-submit-login", n_clicks=0,
                                    className="a-btn a-btn-primary a-btn-lg px-5"),
                         className="d-flex justify-content-center mt-4"),
            ], id='login-view', className="px-3 py-2"),

            # ---- Forgot password view ----
            html.Div([
                html.P("Enter the email address of your admin account. We'll send a link to that address so you can "
                       "choose a new password.", className="text-muted small mb-3"),
                html.Div([_label("Email"),
                          dbc.Input(type="email", placeholder="name@example.com", id="forgot-email-input",
                                    className="input-box", n_submit=0)], className="mb-3"),
                html.Div(id='forgot-feedback'),
                retry_button('btn-send-recovery-retry'),
                html.Div([
                    html.Button(ic("Back to sign-in", "arrow_left"), id="forgot-back", n_clicks=0, type="button", className="a-link small"),
                    dbc.Button(send_button_content('btn-send-recovery'), id="btn-send-recovery", n_clicks=0,
                               className="a-btn a-btn-primary a-btn-lg"),
                ], className="d-flex justify-content-between align-items-center mt-4"),
                html.Div(sent_note('btn-send-recovery'), className="text-end"),
            ], id='forgot-view', className="px-3 py-2", style={'display': 'none'}),
        ]),
    ], id='login-modal', is_open=False, centered=True, backdrop=True, className="a-modal"),

    dcc.Location(id='login-redirect', refresh=True),
]


def get_navbar():
    """The public navbar with the current contact details in the top green bar."""
    return [_top_bar(), _header()] + navbar[2:]


# ==========================================
# Open / close the pop-up and switch between Login and Forgot password
# ==========================================
@callback(
    Output('login-modal', 'is_open'),
    Output('login-view', 'style'),
    Output('forgot-view', 'style'),
    Output('login-modal-title', 'children'),
    Output('login-feedback', 'children'),
    Output('forgot-feedback', 'children'),
    Input('btn-open-login-modal', 'n_clicks'),
    Input('btn-close-login-modal', 'n_clicks'),
    Input('login-forgot-password', 'n_clicks'),
    Input('forgot-back', 'n_clicks'),
    prevent_initial_call=True,
)
def switch_login_views(_open, _close, _forgot, _back):
    if not ctx.triggered or not ctx.triggered[0].get('value'):
        raise dash.exceptions.PreventUpdate
    t = ctx.triggered_id
    show, hide = {}, {'display': 'none'}
    if t == 'btn-close-login-modal':
        return False, show, hide, "Account Login", None, None
    if t == 'login-forgot-password':
        return True, hide, show, "Forgot password", None, None
    return True, show, hide, "Account Login", None, None


# D18-08: whenever the window opens or closes (X, Esc or a click outside), the button goes back to
# "Send recovery email" and the "sent at" line is cleared
clientside_callback(
    "function(open) { return ['%s', '']; }" % SEND_LABEL,
    Output('btn-send-recovery-label', 'children', allow_duplicate=True),
    Output('btn-send-recovery-sent', 'children', allow_duplicate=True),
    Input('login-modal', 'is_open'),
    prevent_initial_call=True,
)


# ==========================================
# Sign in (button or Enter in the password box)
# ==========================================
@callback(
    Output('login-modal', 'is_open', allow_duplicate=True),
    Output('login-redirect', 'href'),
    Output('session-admin-name', 'data'),
    Output('session-admin-email', 'data'),
    Output('login-feedback', 'children', allow_duplicate=True),
    Input('btn-submit-login', 'n_clicks'),
    Input('login-password-input', 'n_submit'),
    State('login-email-input', 'value'),
    State('login-password-input', 'value'),
    prevent_initial_call=True,
)
def sign_in(_clicks, _enter, email, password):
    if not ctx.triggered or not ctx.triggered[0].get('value'):
        raise dash.exceptions.PreventUpdate
    ok, result = attempt_sign_in(email, password)
    if not ok:
        return no_update, no_update, no_update, no_update, result
    return False, result['target'], result['first_name'], result['email'], None


def attempt_sign_in(email, password, next_path=None):
    """
    Checks an email and password (used by the Login pop-up and the /admin/login page).
    Returns (True, {'target', 'first_name', 'email'}) or (False, message component).
    """
    if not (email or '').strip() or not password:
        return False, html.Div("Please enter your email and password.", className="a-alert a-alert-warn")

    account, error = authenticate(email.strip(), password)
    if not account:
        return False, html.Div(error or "Incorrect email or password.", className="a-alert a-alert-err")

    start_session(account)   # signed server-side session (utils/auth.py)
    first_name = (account.get('name') or email.split('@')[0]).split(' ')[0]
    # Store BOTH name and login email: every admin page (My Account, Inquiries, Accounts…) reads the email
    nxt = safe_admin_next(next_path)
    if account.get('must_change_password'):
        # Temporary password: set a new one first. My Account then continues to the page they asked for,
        # or the Dashboard (UAT D-14).
        target = '/admin/my-account' + (f"?next={quote(nxt, safe='')}" if nxt else '')
    else:
        target = nxt or '/admin/dashboard'       # back to the admin page they bookmarked or opened
    return True, {'target': target, 'first_name': first_name, 'email': account['email']}


# ==========================================
# Forgot password: email a one-time reset link
# ==========================================
@callback(
    Output('forgot-feedback', 'children', allow_duplicate=True),
    Output('btn-send-recovery-retry', 'style'),
    Output('btn-send-recovery-label', 'children'),
    Output('btn-send-recovery-sent', 'children'),
    Input('btn-send-recovery', 'n_clicks'),
    Input('forgot-email-input', 'n_submit'),
    Input('btn-send-recovery-retry', 'n_clicks'),
    State('forgot-email-input', 'value'),
    running=sending_running('btn-send-recovery'),
    prevent_initial_call=True,
)
def send_recovery(_clicks, _enter, _retry, email):
    if not ctx.triggered or not ctx.triggered[0].get('value'):
        raise dash.exceptions.PreventUpdate
    return recovery_message(email)


_RECENT_RECOVERY = {}         # email -> time of the last reset email, so a double click / Enter sends only one


def recovery_message(email):
    """Emails a one-time reset link if the address belongs to an admin account (pop-up and /admin/login).
    Returns (message, style of the Try again button, button label, "sent at" note) (D18-08: after a send the button
    reads "Send another recovery email"; shown the same whether or not the address has an account)."""
    import time
    email = (email or '').strip()
    if '@' not in email or '.' not in email.split('@')[-1]:
        return (html.Div("Please enter a valid email address.", className="a-alert a-alert-warn"), {'display': 'none'},
                no_update, no_update)

    account = find_account_for_recovery(email)
    recent = time.time() - _RECENT_RECOVERY.get(email.lower(), 0) < 20
    if account and not recent:
        token, token_hash = new_reset_token()
        create_password_reset(account['id'], token_hash, email, RESET_MINUTES)
        link = f"{site_url()}/reset-password?token={token}"
        sent, info = send_password_reset_link(email, account.get('name'), link, RESET_MINUTES,
                                              log={'kind': 'password_reset', 'account_id': account['id'],
                                                   'sent_by': 'Forgot password form'})
        if not sent:
            print(f"[recovery] {info}")
            return html.Div([html.B("Email not sent. "), "We couldn't send the recovery email right now. Try again, "
                              "or contact your administrator."], className="a-alert a-alert-err"), {}, no_update, no_update
        _RECENT_RECOVERY[email.lower()] = time.time()
    # Same answer whether or not the email exists, so the form can't be used to discover accounts
    return html.Div([html.B("Check your inbox. "),
                     f"If {email} belongs to an admin account, a password reset link is on its way. "
                     f"The link works once and expires in {RESET_MINUTES} minutes."],
                    className="a-alert a-alert-ok"), {'display': 'none'}, SEND_AGAIN, sent_at_text()


def sent_at_text():
    """"Recovery email sent at 7:58 PM" (Philippine time, D-15)."""
    from utils.ph_time import now_ph
    return f"Recovery email sent at {now_ph().strftime('%I:%M %p').lstrip('0')}"


# --- FOOTER COMPONENT ---
def get_footer():
    s = site_settings()
    return html.Footer(
        html.Div([
            html.Div([
                html.Div([
                    html.Img(src=app.get_asset_url('logos/alluralogo1.png'), alt='Allura Enterprise Logo', className='footer-logo mb-3'),
                    html.P(s['footer_text'],
                           className='small text-muted pe-lg-4', style={'lineHeight': '1.6', 'maxWidth': '300px'}),
                ], className='col-lg-4 col-md-12 mb-4 mb-lg-0'),
                html.Div([
                    html.H6("Company", className="fw-bold mb-3"),
                    html.Ul([html.Li(html.A(label, href=href)) for label, href in _nav_links()],   # News only when there is any
                            className="footer-links-list small"),
                ], className='col-lg-3 col-md-6 mb-4 mb-lg-0'),
                html.Div([
                    html.H6("Get in Touch", className="fw-bold mb-3"),
                    html.Div([
                        html.Div([html.Img(src=app.get_asset_url('icons/call.svg'), className='me-2 footer-icon', style={'width': '16px'}),
                                  html.Span(s['phone'], className="small")], className="footer-contact-item"),
                        html.Div([html.Img(src=app.get_asset_url('icons/email.svg'), className='me-2 footer-icon', style={'width': '16px'}),
                                  html.A(s['email'], href=f"mailto:{s['email']}",
                                         className="small text-decoration-none text-reset")], className="footer-contact-item"),
                        html.Div([html.Img(src=app.get_asset_url('icons/office.svg'), className='me-2 footer-icon', style={'width': '16px'}),
                                  html.Span(s['location_short'], className="small")], className="footer-contact-item"),
                    ]),
                ], className='col-lg-4 col-md-6'),
            ], className='row justify-content-between'),
            html.Div(html.P(f"© {now_ph().year} {s['company_name']}. All Rights Reserved.", className="text-center small mb-0 opacity-75"),
                     className="footer-bottom"),
        ], className="container"),
        className="site-footer"
    )
