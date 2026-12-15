"""
Admin navigation: a sidebar on the left (UAT D-21: the admin site has more pages than the public top bar can hold).

- Wide screens (992px and up): the sidebar is always shown; index.py gives the page root the class
  "admin-layout" so the page content starts to the right of it.
- Smaller screens: a slim top bar with a Menu button opens the sidebar over the page; picking a page,
  or tapping outside, closes it.
- The current page's link is highlighted (in the browser, no server call).
Styles: assets/css/05_admin.css, section "Admin sidebar".

To add a page: add (label, href, icon, soon) to the right group in ADMIN_NAV, and route it in index.py.
soon=True shows a small "Soon" tag (page exists but its full feature is not built yet).
"""
import json

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, clientside_callback, dcc, html

from app import app
from site_ui import ic   # button icons (C-19)

ADMIN_NAV = [
    ("Overview", [("Dashboard", '/admin/dashboard', 'office.svg', False),
                  ("Reports & Analytics", '/admin/analytics', 'analytics.svg', False)]),
    ("Work", [("Inquiries", '/admin/inquiries', 'inquiries.svg', False)]),
    ("Catalog", [("Items", '/admin/items', 'items.svg', False),
                 ("Categories & Modalities", '/admin/categories', 'product_icon.svg', False),           # D-20
                 ("Icons bank", '/admin/icons', 'icons_bank.svg', False)]),                             # C-13
    ("Website", [("Website Content", '/admin/website', 'website_globe.svg', False),
                 ("News", '/admin/news', 'megaphone.svg', False),                                        # A3, Dec 16
                 ("Social Media & Drive", '/admin/social-media', 'facebook.svg', False)]),               # D-19
    ("Help", [("Guides", '/admin/guides', 'quote.svg', False)]),                   # D-19
    ("Admin", [("Accounts", '/admin/accounts', 'accounts.svg', False)]),
]

# Other addresses that belong to a sidebar entry (so the entry stays highlighted there)
ALSO_ACTIVE = {
    '/admin/dashboard': ['/admin', '/dashboard'],
    '/admin/items': ['/admin/item-details'],
    '/admin/website': ['/admin/website-content'],
    '/admin/my-account': ['/admin/my_account'],
}


def _link(label, href, icon, soon=False):
    return dcc.Link([
        html.Img(src=app.get_asset_url(f'icons/{icon}'), alt='', className='side-ico'),
        html.Span(label, className='side-label'),
        html.Span("Soon", className='side-soon') if soon else None,
    ], href=href, id={'type': 'adm-side-link', 'index': href}, className='side-link')


admin_navbar = [
    # Session stores live in app.layout (index.py)

    # 1. Top bar for small screens only: Menu button + logo
    html.Div([
        html.Button(html.Img(src=app.get_asset_url('icons/menu.svg'), alt=''), id='adm-side-open', n_clicks=0, **{'aria-label': 'Menu'},
                    className='admin-topbar-menu', title='Menu'),
        dcc.Link(html.Img(src=app.get_asset_url('logos/alluralogo1.png'), alt='Allura Enterprise Admin', height='36px'),
                 href='/admin/dashboard', className='admin-topbar-brand'),
    ], className='admin-topbar'),

    # 2. The sidebar
    html.Aside([
        dcc.Link([html.Img(src=app.get_asset_url('logos/alluralogo1.png'), alt='Allura Enterprise', height='40px'),
                  html.Span("Admin", className='side-brand-tag')],
                 href='/admin/dashboard', className='side-brand'),
        html.Nav([
            html.Div([html.Div(group, className='side-group-title'),
                      *[_link(*entry) for entry in entries]], className='side-group')
            for group, entries in ADMIN_NAV
        ], className='side-nav', **{'aria-label': 'Admin pages'}),
        html.Div([
            _link("My Account", '/admin/my-account', 'my_account.svg'),
            html.A([html.Img(src=app.get_asset_url('icons/website_globe.svg'), alt='', className='side-ico'),
                    html.Span("View website ↗", className='side-label')],
                   href='/home', target='_blank', className='side-link'),
            html.Button(ic("Log out", "logout"), id='btn-open-logout-modal', n_clicks=0, className='a-btn a-btn-primary side-logout'),
        ], className='side-foot'),
    ], id='adm-sidebar', className='admin-sidebar'),
    html.Div(id='adm-side-backdrop', n_clicks=0, className='admin-side-backdrop'),

    # 3. CONFIRM LOGOUT POP-UP MODAL
    dbc.Modal(
        [
            dbc.ModalHeader(
                dbc.ModalTitle("Log out?", className="fw-bold px-2", style={'color': 'var(--dark-green)'}),
                close_button=True, id='btn-close-logout-modal', className="border-0 pb-0"
            ),
            dbc.ModalBody(
                html.Div([
                    html.P("You'll need to sign in again to use the admin site.", className="text-muted mb-0 px-2 fs-6"),
                    html.Div([
                        html.Button(ic("Cancel", "close"), id='btn-logout-no', n_clicks=0, className="a-btn a-btn-outline"),
                        html.Button(ic("Log out", "logout"), id='btn-logout-yes', n_clicks=0, className="a-btn a-btn-primary"),
                    ], className="modal-actions"),
                ], className="px-3 py-2")
            ),
        ],
        id='logout-confirm-modal', is_open=False, centered=True, backdrop=True, className="a-modal"
    ),

    # Location component to handle redirection upon logout
    dcc.Location(id='admin-logout-redirect', refresh=True)
]


# ==========================================
# Sidebar: highlight the current page, open/close on small screens (browser-side, no server call)
# ==========================================
clientside_callback(
    """
    function(pathname, hrefs) {
        const also = %s;
        const p = (pathname || '').replace(/\\/+$/, '') || '/';
        return hrefs.map(function(h) {
            const extra = also[h] || [];
            const on = p === h || p.indexOf(h + '/') === 0 || extra.indexOf(p) !== -1;
            return on ? 'side-link active' : 'side-link';
        });
    }
    """ % json.dumps(ALSO_ACTIVE),
    Output({'type': 'adm-side-link', 'index': ALL}, 'className'),
    Input('url', 'pathname'),
    State({'type': 'adm-side-link', 'index': ALL}, 'href'),
)

clientside_callback(
    """
    function(_open, _backdrop, _path) {
        const t = (window.dash_clientside.callback_context.triggered[0] || {}).prop_id || '';
        const open = t.indexOf('adm-side-open') === 0;
        return [open ? 'admin-sidebar open' : 'admin-sidebar',
                open ? 'admin-side-backdrop show' : 'admin-side-backdrop'];
    }
    """,
    Output('adm-sidebar', 'className'),
    Output('adm-side-backdrop', 'className'),
    Input('adm-side-open', 'n_clicks'),
    Input('adm-side-backdrop', 'n_clicks'),
    Input('url', 'pathname'),
    prevent_initial_call=True,
)


# ==========================================
# CALLBACK: LOGOUT MODAL TOGGLE & REDIRECT
# (YES also clears the session so the admin pages can't be reopened with Back)
# ==========================================
@callback(
    [
        Output('logout-confirm-modal', 'is_open'),
        Output('admin-logout-redirect', 'href'),
        Output('session-admin-name', 'data', allow_duplicate=True),
        Output('session-admin-email', 'data', allow_duplicate=True),
    ],
    [
        Input('btn-open-logout-modal', 'n_clicks'),
        Input('btn-close-logout-modal', 'n_clicks'),
        Input('btn-logout-no', 'n_clicks'),
        Input('btn-logout-yes', 'n_clicks')
    ],
    [State('logout-confirm-modal', 'is_open')],
    prevent_initial_call=True
)
def handle_logout_modal(open_clicks, close_clicks, no_clicks, yes_clicks, is_open):
    ctx = dash.callback_context
    keep = (dash.no_update, dash.no_update, dash.no_update)
    if not ctx.triggered:
        return (is_open,) + keep

    trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if trigger_id == 'btn-open-logout-modal' and (open_clicks or 0) > 0:
        return (True,) + keep
    if trigger_id in ['btn-close-logout-modal', 'btn-logout-no']:
        return (False,) + keep
    if trigger_id == 'btn-logout-yes':
        from utils.auth import end_session
        end_session()
        return False, '/home', None, None
    return (is_open,) + keep
