import logging
import os

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    assets_folder='../assets'
)

# Expose underlying Flask server for Gunicorn
server = app.server

app.config.suppress_callback_exceptions = True
app.css.config.serve_locally = True
app.scripts.config.serve_locally = True
app.title = "Allura Enterprise"

# Site icon and link previews (A4, Dec 16). {%favicon%} is assets/favicon.ico (16/32/48 px, the heartbeat mark from
# the logo); the PNGs are for phones and bookmarks. The preview tags (Facebook, LinkedIn, Messenger, X) need full
# addresses, so they use SITE_URL (set on Render) or the live address.
_SITE = (os.environ.get('SITE_URL') or 'https://alluraenterpriseph.com').rstrip('/')
_DESC = ("Medical equipment, installation and lifecycle support for Philippine hospitals, "
         "from one accountable team. Head office in BGC, Taguig City; main office in Legazpi City.")
app.index_string = """<!DOCTYPE html>
<html lang="en">
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        <link rel="icon" type="image/png" sizes="48x48" href="/assets/logos/favicon-48.png">
        <link rel="icon" type="image/png" sizes="96x96" href="/assets/logos/favicon-96.png">
        <link rel="icon" type="image/png" sizes="144x144" href="/assets/logos/favicon-144.png">
        <link rel="apple-touch-icon" sizes="180x180" href="/assets/logos/apple-touch-icon.png">
        <meta name="theme-color" content="#006400">
        <meta name="description" content="__DESC__">
        <meta property="og:type" content="website">
        <meta property="og:site_name" content="Allura Enterprise">
        <meta property="og:title" content="Allura Enterprise | Medical equipment and services">
        <meta property="og:description" content="__DESC__">
        <meta property="og:url" content="__SITE__/">
        <meta property="og:image" content="__SITE__/assets/logos/og_image.jpg">
        <meta property="og:image:width" content="1200">
        <meta property="og:image:height" content="630">
        <meta property="og:image:alt" content="Allura Enterprise logo">
        <meta name="twitter:card" content="summary_large_image">
        <meta name="twitter:title" content="Allura Enterprise | Medical equipment and services">
        <meta name="twitter:description" content="__DESC__">
        <meta name="twitter:image" content="__SITE__/assets/logos/og_image.jpg">
        {%css%}
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>""".replace('__SITE__', _SITE).replace('__DESC__', _DESC)

log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)