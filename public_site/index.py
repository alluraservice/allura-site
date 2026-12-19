import sys
import os
import webbrowser
from urllib.parse import quote

# Fix sys.path before importing local modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate

# Explicitly import BOTH app and server from app.py
from app import app, server

# Add the columns/tables the admin pages need (safe to run every start)
from database.admin_schema import ensure_admin_schema
ensure_admin_schema()

# Serve uploaded item photos at /media/<id> (stored in the database, see utils/media.py)
from utils.media import register_media_routes
register_media_routes(server)

# Guide screenshots at /guides-img/... (signed-in admins only, see pages/admin/guides.py)
from pages.admin.guides import register_guides_routes
register_guides_routes(server)

# Icons uploaded in Admin › Icons bank at /icons/<id>.svg (public: the catalog shows them, see pages/admin/icons_bank.py)
from pages.admin.icons_bank import register_icon_routes
register_icon_routes(server)

# Importing commonmodules and pages
import commonmodules as cm
import admin_commonmodules as admin_cm
import allubot
from pages import home
from pages import about_us
from pages import contact_us
from pages import reset_password
from pages import sign_in
from pages.products import products
from pages.products import product_list
from pages.products import product_details
from pages.services import services
from pages.services import service_list
from pages.services import service_details
from pages import news as news_page        # A3, Dec 16
from pages import search as search_page    # A1, Dec 16
from pages import not_found               # A4, Dec 16
from pages.admin import dashboard
from pages.admin import analytics
from pages.admin import inquiries
from pages.admin.items import items
from pages.admin.items import item_details
from pages.admin.items import add_item
from pages.admin import accounts
from pages.admin import my_account
from pages.admin import website_content
from pages.admin import social_media
from pages.admin import guides
from pages.admin import categories
from pages.admin import icons_bank
from pages.admin import news as admin_news    # A3, Dec 16

# Sign-in security: signed sessions, admin callback guard, default-password check (C-01)
from utils.auth import configure as configure_auth, current_email, flag_default_password, session_matches

app.layout = html.Div(
    [
        dcc.Location(id='url', refresh=False),
        # Signed-in admin session (kept here, not in the navbars, so it always exists before any page reads it)
        dcc.Store(id='session-admin-name', storage_type='session'),
        dcc.Store(id='session-admin-email', storage_type='session'),
        # R4-03: changed by assets/js/site_helpers.js when an open page should show the latest catalog (tab shown
        # again, Back button, or a link to the page you are already on); the product pages re-read the database then
        dcc.Store(id='page-wake', data=0),
        html.Div(id='navbar-container'),
        html.Div(id='page_content'),
        # Footer: public pages only (index.update_navbar fills it)
        html.Div(id='footer-container'),
        # Floating Allura Bot chat (public pages only; hidden on admin pages by 70_allubot.css)
        allubot.widget(),
    ],
    id='app-root',      # gets class "admin-layout" on admin pages (room for the sidebar), see update_navbar
)


SIGN_IN_PATHS = ('/admin/login', '/login', '/admin/sign-in')


def _render(module, *args):
    lay = getattr(module, 'layout', None)
    return lay(*args) if callable(lay) else lay


def _signed_out(pathname):
    """Admin pages need a signed-in account: send visitors to the sign-in page, then back to this page."""
    return html.Div([
        dcc.Location(id='admin-guard-redirect', href='/admin/login?next=' + quote(pathname or '/admin/dashboard'),
                     refresh=True),
        html.Div("Please sign in to continue…", className="site-container text-center text-muted"),
    ])


def _active_account(email):
    """The signed-in account, if it still exists and may sign in (not set to Inactive)."""
    from database.db_handler import get_account_by_email
    acc = get_account_by_email(email) if email else None
    return acc if acc and (acc.get('status') or 'Active') != 'Inactive' else None


def _tab_signed_in(store_email):
    """This tab is signed in: its copy of the email matches the signed sign-in cookie, or it is a NEW tab of a
    signed-in browser (e.g. opened by a "User guide" button). A new tab has an empty copy, because the copy lives in
    the tab's own storage; the cookie is shared by every tab. restore_tab_session then fills the copy in."""
    if session_matches(store_email):
        return True
    return not store_email and _active_account(current_email()) is not None


@app.callback(
    Output('session-admin-name', 'data', allow_duplicate=True),
    Output('session-admin-email', 'data', allow_duplicate=True),
    Input('url', 'pathname'),
    State('session-admin-email', 'data'),
    prevent_initial_call='initial_duplicate',
)
def restore_tab_session(_pathname, store_email):
    """A new tab of a signed-in browser gets the same name and email as the tab that signed in."""
    if store_email:
        raise PreventUpdate
    acc = _active_account(current_email())
    if not acc:
        raise PreventUpdate
    first_name = (acc.get('name') or acc['email'].split('@')[0]).split(' ')[0]
    return first_name, acc['email']


@app.callback(
    [Output('page_content', 'children')],
    [Input('url', 'pathname')],
    [State('session-admin-email', 'data'), State('url', 'search')]
)
def displaypage(pathname, session_email, search):
    ctx = dash.callback_context
    if not ctx.triggered or not pathname:
        raise PreventUpdate

    # Admin sign-in page (bookmarkable): open to everyone; already signed in → straight to the dashboard
    if pathname in SIGN_IN_PATHS:
        if _tab_signed_in(session_email):
            return [dcc.Location(id='signin-skip', href='/admin/dashboard', refresh=True)]
        return [sign_in.layout(search)]

    # Admin pages need the signed server-side session to match this tab's sign-in (utils/auth.py)
    if pathname.startswith('/admin') and not _tab_signed_in(session_email):
        return [_signed_out(pathname)]

    # Dec 16 (B3, S-04): an account that must change its password (temporary password, or the old shared default
    # password) can open only My Account until it has; the page it wanted is kept, and opened after the change.
    if pathname.startswith('/admin') and pathname.rstrip('/') not in ('/admin/my-account', '/admin/my_account'):
        acc = _active_account(current_email())
        if acc and acc.get('must_change_password'):
            from urllib.parse import quote
            return [dcc.Location(id='must-change-go', refresh=True,
                                 href='/admin/my-account?next=' + quote(pathname + (search or ''), safe=''))]

    if pathname in ('/', '/home'):
        returnlayout = _render(home)
    elif pathname in ('/about_us', '/about-us'):
        returnlayout = _render(about_us)
    elif pathname == '/contact_us':
        returnlayout = _render(contact_us)
    elif pathname == '/reset-password':
        returnlayout = _render(reset_password)

    elif pathname == '/products':
        returnlayout = _render(products)
    elif pathname in ['/product-details', '/products/details', '/products/detail']:
        returnlayout = _render(product_details)
    elif pathname.startswith('/products/'):
        parts = pathname.strip('/').split('/')
        returnlayout = product_list.layout(parts[1] if len(parts) > 1 else None)

    elif pathname == '/services':
        returnlayout = _render(services)
    # /services/<anything>: service_list.py and service_details.py are empty files (there are no service sub-pages),
    # so these addresses now show Page not found instead of failing (found during the Dec 16 checks).

    elif pathname == '/search':
        returnlayout = search_page.layout(search)
    elif pathname == '/news':
        returnlayout = news_page.layout(search)
    elif pathname.startswith('/news/'):
        returnlayout = news_page.article_layout(pathname[len('/news/'):].strip('/'))

    # Admin Routes
    elif pathname in ['/admin/dashboard', '/admin', '/dashboard']:
        returnlayout = _render(dashboard)
    elif pathname == '/admin/analytics':
        returnlayout = _render(analytics)
    elif pathname == '/admin/inquiries':
        returnlayout = _render(inquiries)
    elif pathname == '/admin/items':
        returnlayout = _render(items)
    elif pathname == '/admin/accounts':
        returnlayout = _render(accounts)
    elif pathname in ['/admin/website', '/admin/website-content']:
        returnlayout = _render(website_content)
    elif pathname in ['/admin/my-account', '/admin/my_account']:
        returnlayout = _render(my_account)
    elif pathname == '/admin/items/add':
        returnlayout = _render(add_item)
    elif pathname in ['/admin/item-details', '/admin/items/details']:
        returnlayout = _render(item_details)
    elif pathname == '/admin/categories':
        returnlayout = _render(categories)
    elif pathname in ('/admin/icons', '/admin/icons-bank'):
        returnlayout = _render(icons_bank)
    elif pathname == '/admin/social-media':
        returnlayout = _render(social_media)
    elif pathname in ('/admin/news', '/admin/news/'):
        returnlayout = _render(admin_news)
    elif pathname == '/admin/news/new':
        returnlayout = admin_news.editor_layout(None, search)
    elif pathname.startswith('/admin/news/') and pathname.rstrip('/').endswith('/edit'):
        try:
            returnlayout = admin_news.editor_layout(int(pathname.strip('/').split('/')[2]), search)
        except (ValueError, IndexError):
            returnlayout = not_found.layout(pathname)
    elif pathname in ('/admin/guides', '/admin/guides/'):
        returnlayout = _render(guides)
    elif pathname.startswith('/admin/guides/'):
        returnlayout = guides.page_layout(pathname[len('/admin/guides/'):].strip('/'))
    else:
        returnlayout = not_found.layout(pathname)

    return [returnlayout]


@app.callback(
    Output('navbar-container', 'children'),
    Output('footer-container', 'children'),
    Output('app-root', 'className'),
    Input('url', 'pathname')
)
def update_navbar(pathname):
    if pathname in SIGN_IN_PATHS:
        return None, None, None                     # the sign-in page stands on its own
    if pathname and pathname.startswith('/admin'):
        return admin_cm.admin_navbar, None, 'admin-layout'   # sidebar; no footer on the admin pages
    return cm.get_navbar(), cm.get_footer(), None


# Must run after every page (and its callbacks) is imported
configure_auth(app)

# D19-05: reads customer replies from the website's mailbox (only when IMAP_HOST is set on Render)
from utils import inbound_mail
inbound_mail.start()
flag_default_password()


if __name__ == '__main__':
    webbrowser.open('http://127.0.0.1:8050/', new=0, autoraise=True)
    app.run(debug=False)
