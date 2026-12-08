"""
Guides: SOPs, User Manual, Start Here and the Social Media Plan (admin sidebar › Help). UAT D-19.

    /admin/guides            index of every guide
    /admin/guides/<slug>     one SOP or manual chapter (e.g. sop-03, manual-4), with Print / PDF

The pages come from public_site/guides/, built from the Google Drive export by
scripts/build_guides.py (re-run it when Drive has a new version; Drive stays the master copy).
Screenshots are served by /guides-img/..., only to signed-in admins (register_guides_routes).
Print / PDF prints just the document, on A4 by default (Letter or Legal can be chosen).
"""
import json
from urllib.parse import parse_qs
import os
import re

import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, clientside_callback, dcc, html
from flask import abort, send_from_directory

import admin_ui as ui
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/guides')

GUIDES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'guides'))
IMG_DIR = os.path.join(GUIDES_DIR, 'images')
# The Guides page has two tabs (C-02). The 'other' guides (Start Here, Social Media Plan) are listed on the
# Social Media & Drive page instead.
GROUPS = [('sop', "SOPs", "Standard operating procedures: what to do, who does it and when."),
          ('manual', "User Manual", "Screen-by-screen how-to, with annotated screenshots.")]
TAB_OF = {'sop': 'sops', 'manual': 'manual'}
SOCIAL_PAGE = ("Social Media & Drive", "/admin/social-media")
_cache = {}


def _pages():
    path = os.path.join(GUIDES_DIR, 'pages.json')
    mtime = os.path.getmtime(path) if os.path.exists(path) else 0
    if _cache.get('mtime') != mtime:
        _cache['mtime'] = mtime
        _cache['pages'] = json.load(open(path, encoding='utf-8')) if mtime else []
    return _cache['pages']


def _content(slug):
    path = os.path.join(GUIDES_DIR, 'content', f'{slug}.md')
    return open(path, encoding='utf-8').read() if os.path.isfile(path) else None


def register_guides_routes(server):
    """Screenshots for the guides: signed-in admins only (the /assets folder is public)."""
    @server.route('/guides-img/<path:filename>')
    def guides_image(filename):
        from utils.auth import current_email
        if not current_email():
            abort(403)
        resp = send_from_directory(IMG_DIR, filename, max_age=3600)
        resp.headers['Cache-Control'] = 'private, max-age=3600'
        return resp


def _label(p):
    return f"{p['number']}: {p['title']}" if p.get('number') else p['title']


# ---------------------------------------------------------------------
# Index
# ---------------------------------------------------------------------
def _plain(md, limit=6000):
    """Page text for the search box: Markdown marks, links and images removed."""
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', md or '')
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'[#*_|>`\\]+|:?-{3,}:?', ' ', t)
    return ' '.join(t.split())[:limit]


def _row(p):
    meta = " · ".join(x for x in (p.get('owner'), p.get('often')) if x) or p.get('summary', '')
    search = " ".join(x for x in (p.get('number'), p['title'], meta, _plain(_content(p['slug']))) if x)
    return html.A([
        html.Span(p.get('number', '').replace('Chapter ', 'Ch. ') or '•', className="guide-no"),
        html.Div([html.Div(p['title'], className="guide-t"), html.Div(meta, className="guide-m") if meta else None],
                 style={'minWidth': 0}),
    ], href=f"/admin/guides/{p['slug']}", className="guide-row", **ui.filter_item(search))


def layout(*args, **kwargs):
    pages = _pages()
    s = site_settings()
    if not pages:
        body = ui.alert("The guides haven't been built yet. Run scripts/build_guides.py (see its notes).", 'warn')
    else:
        # C-02: one tab per kind of guide, in the Website Content tab style; the search filters the open tab
        body = html.Div([
            html.Div(ui.search_box('#guide-lists', "Title, SOP number, owner or any word in a guide…", 'guide-search'),
                     className="list-search"),
            html.Div([
                dbc.Tabs([
                    dbc.Tab(html.Div([
                        html.Div(sub, className="text-muted mb-2", style={'fontSize': '.84rem'}),
                        html.Div(html.Div([_row(p) for p in pages if p['group'] == key], className="guide-list"),
                                 className="a-card", **ui.filter_group()),
                    ], className="pt-3"), label=title, tab_id=TAB_OF[key])
                    for key, title, sub in GROUPS
                ], id='guide-tabs', active_tab='sops', className="wc-tabs"),
                ui.filter_empty(),
            ], id='guide-lists'),
        ])
    drive = s.get('drive_sops_url')
    return html.Div([
        ui.page_header("Guides", "The SOPs and the User Manual for the website team. Open one, or print it as a PDF.",
                       crumbs=[ui.ADMIN_HOME, ("Help", "/admin/guides"), ("Guides", None)],
                       actions=[html.A(ui.ic("Open Drive folder", "external_link"), href=drive, target='_blank', rel='noopener',
                                       className="a-btn a-btn-light")] if drive else None),
        html.Div([
            html.P("The standard operating procedures and the screen-by-screen User Manual for running the Allura "
                   "website. Open a guide to read it, or print it as a PDF.", className="text-muted mb-3"),
            body,
        ], className="admin-container", style={'maxWidth': '1000px'}),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# One guide page
# ---------------------------------------------------------------------
def page_layout(slug):
    pages = _pages()
    page = next((p for p in pages if p['slug'] == slug), None)
    md = _content(slug) if page else None
    if not page or md is None:
        return html.Div([
            ui.page_header("Guide not found", crumbs=[ui.ADMIN_HOME, ("Help", "/admin/guides"), ("Guides", None)]),
            html.Div(html.Div([html.P("That guide doesn't exist (any more)."),
                               dcc.Link(ui.ic("Back to guides", "arrow_left"), href='/admin/guides', className="a-btn a-btn-primary")],
                              className="a-card a-card-body"), className="admin-container"),
        ], className="admin-shell")

    same = [p for p in pages if p['group'] == page['group']]
    i = same.index(page)
    prev_p, next_p = (same[i - 1] if i > 0 else None), (same[i + 1] if i + 1 < len(same) else None)
    subtitle = " · ".join(x for x in (f"Owner: {page['owner']}" if page.get('owner') else None,
                                      page.get('often')) if x) or page.get('summary')

    if page['group'] == 'other':           # Start Here, Social Media Plan: listed on Social Media & Drive
        crumbs = [ui.ADMIN_HOME, ("Website", "/admin/website"), SOCIAL_PAGE, (page['title'], None)]
        back = (f"Back to {SOCIAL_PAGE[0]}", SOCIAL_PAGE[1])
    else:
        tab_href = f"/admin/guides?tab={TAB_OF[page['group']]}"
        crumbs = [ui.ADMIN_HOME, ("Help", "/admin/guides"), ("Guides", tab_href), (page.get('number') or page['title'], None)]
        back = ("Back to guides", tab_href)
    actions = [
        ui.labeled("Paper size", dbc.Select(id='guide-paper', value='A4', className="a-input guide-paper",
                   options=[{'label': 'A4', 'value': 'A4'}, {'label': 'Letter', 'value': 'letter'},
                            {'label': 'Legal', 'value': 'legal'}]), for_id='guide-paper', on_green=True),
        html.Button(ui.ic("Print / PDF", "print"), id='guide-print', n_clicks=0, className="a-btn a-btn-light",
                    title="Print this guide, or choose “Save as PDF” in the print window"),
        dcc.Link(ui.ic(back[0], "arrow_left"), href=back[1], className="a-btn a-btn-light"),
    ]
    toc = html.Nav([
        html.Div("On this page", className="a-section-title"),
        *[html.A(sec['title'], href=f"#{sec['id']}", className="guide-toc-link") for sec in page.get('sections', [])],
    ], className="guide-toc") if page.get('sections') else None

    pager = html.Div([
        dcc.Link(ui.ic(_label(prev_p), "arrow_left"), href=f"/admin/guides/{prev_p['slug']}", className="guide-pg prev") if prev_p else html.Span(),
        dcc.Link(ui.ic_after(_label(next_p), "arrow_right"), href=f"/admin/guides/{next_p['slug']}", className="guide-pg next") if next_p else html.Span(),
    ], className="guide-pager")

    return html.Div([
        dcc.Store(id='guide-print-done'),
        dcc.Store(id='guide-scroll-done'),
        dcc.Store(id='guide-anchors', data=page.get('anchors', [])),
        ui.page_header(_label(page), subtitle, crumbs=crumbs, actions=actions),
        html.Div([
            html.Div([
                toc,
                html.Article([
                    # Shown only on paper: the guide's name at the top of the first page
                    html.Div([html.Div("Allura Enterprise · Website guides", className="gp-k"),
                              html.H1(_label(page)), html.Div(subtitle, className="gp-s") if subtitle else None],
                             className="guide-print-head"),
                    dcc.Markdown(md, className="guide-doc"),
                    pager,
                ], className="a-card guide-article"),
            ], className="guide-layout"),
        ], className="admin-container guide-shell"),
    ], className="admin-shell")


# Print: set the paper size for this print only, then open the browser's print window
clientside_callback(
    """
    function(n, paper) {
        if (!n) { return window.dash_clientside.no_update; }
        var el = document.getElementById('guide-page-size');
        if (!el) { el = document.createElement('style'); el.id = 'guide-page-size'; document.head.appendChild(el); }
        el.textContent = '@page { size: ' + (paper || 'A4') + ' portrait; margin: 16mm 14mm 18mm; }';
        document.body.classList.add('printing-guide');
        var done = function() { document.body.classList.remove('printing-guide'); el.textContent = '';
                                window.removeEventListener('afterprint', done); };
        window.addEventListener('afterprint', done);
        setTimeout(function() { window.print(); }, 50);
        return n;
    }
    """,
    Output('guide-print-done', 'data'),
    Input('guide-print', 'n_clicks'),
    State('guide-paper', 'value'),
    prevent_initial_call=True,
)

# Once the Markdown is drawn: give each heading its id (from pages.json, in order) so "On this page" and
# links like /admin/guides/manual-4#s-4-3 work, then scroll to the section named in the address. The
# screenshots above it load afterwards and push it down, so it scrolls again as each one finishes loading.
clientside_callback(
    """
    function(anchors) {
        var tries = 0;
        var go = function() {
            var hs = document.querySelectorAll('.guide-doc h1, .guide-doc h2, .guide-doc h3, .guide-doc h4');
            if (hs.length < (anchors || []).length) { if (tries++ < 40) { setTimeout(go, 100); } return; }
            for (var i = 0; i < anchors.length; i++) { hs[i].id = anchors[i]; hs[i].classList.add('guide-anchor'); }
            var hash = window.location.hash;
            var el = hash && hash.length > 1 && document.getElementById(decodeURIComponent(hash.slice(1)));
            if (!el) { return; }
            var moved = false, until = Date.now() + 4000;
            var jump = function() { if (!moved && Date.now() < until) { el.scrollIntoView({block: 'start'}); } };
            ['wheel', 'touchmove', 'keydown'].forEach(function(t) {
                window.addEventListener(t, function() { moved = true; }, {once: true, passive: true});
            });
            jump();
            document.querySelectorAll('.guide-doc img').forEach(function(img) {
                if (!img.complete) { img.addEventListener('load', jump, {once: true}); }
            });
        };
        setTimeout(go, 30);
        return (anchors || []).length;
    }
    """,
    Output('guide-scroll-done', 'data'),
    Input('guide-anchors', 'data'),
)


# /admin/guides?tab=manual opens the User Manual tab (breadcrumbs and Back on a manual chapter link there)
@callback(Output('guide-tabs', 'active_tab'), Input('url', 'search'))
def tab_from_link(search):
    tab = (parse_qs((search or '').lstrip('?')).get('tab') or [''])[0]
    if tab not in TAB_OF.values():
        raise dash.exceptions.PreventUpdate
    return tab
