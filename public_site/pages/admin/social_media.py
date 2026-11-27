"""
Social Media & Drive (admin sidebar › Website). UAT D-19 / D-10, split into tabs by C-02:
- Posts: launch posts with captions to copy, the Social Media Plan and the posting SOPs, and the pages to post on;
- Brand Library: logos, letterhead and templates (editable master files in Drive);
- Drive files: the Drive folder, the other files, and the Start Here guide to the Drive folders.
The files stay in Google Drive, but staff open them straight from here. The search filters the open tab.

- Links: Website Content › Site settings › Google Drive links ("Social media files" list, the folder links).
- Captions and schedule: public_site/guides/social_posts.json, built from the Drive export by
  scripts/build_guides.py. A file whose name starts with the post's number ("03 Website post") is shown
  with that post.
"""
import json
import os
import re

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html

import admin_ui as ui
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/social-media')

POSTS_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'guides', 'social_posts.json'))


def _posts():
    try:
        return json.load(open(POSTS_FILE, encoding='utf-8'))
    except (OSError, ValueError):
        return []


def _num(text):
    m = re.match(r'^\s*(\d{2})(?!\d)', text or '')
    return m.group(1) if m else None


def _words(text):
    return set(re.findall(r'[a-z]+', (text or '').lower()))


def _matches(label, file_code):
    """'03 Website post' belongs to the post graphic '03_Allura_Website_Post': same number and a shared word
    ("02 Social Media folder" does not match '02_LinkedIn_Cover_1128x191')."""
    return _num(label) == _num(file_code) and bool(_words(label) & _words(file_code))


def _file_link(f):
    """A Drive file in a plain link list (file names aren't button labels, docs/BRAND_RULES.md 3)."""
    return html.Li(html.A(f"{f['label']} ↗", href=f['url'], target='_blank', rel='noopener'), **ui.ITEM)


def _link_list(items):
    return html.Ul(items, className="sm-links")


def _card(title, body, extra=None, search=None):
    """A section card; search = extra words the page search should find it by (the whole card is one block)."""
    return html.Div([html.Div([html.H6(title), extra] if extra else html.H6(title), className="a-card-head"),
                     html.Div(body, className="a-card-body")], className="a-card mb-3",
                    **ui.filter_group(f"{title} {search or ''}"))


def _caption(p):
    cid = f"sm-cap-{p['platform'].lower()}-{p['no']}"
    no_caption = p['caption'].startswith('(')
    return html.Div([
        html.Div([
            html.B(p['platform']), html.Span(f" · {p['schedule']}", className="text-muted"),
            html.Span(f" · link: {p['link']}", className="text-muted") if p.get('link') else None,
            dcc.Clipboard(content=p['caption'], className="sm-copy", title="Copy caption")   # label from CSS
            if not no_caption else None,
        ], className="sm-cap-head"),
        html.Div(p['caption'], id=cid, className="sm-cap-text"),
    ], className="sm-cap")


def layout(*args, **kwargs):
    s = site_settings()
    files = [f for f in (s.get('social_files') or []) if (f.get('url') or '').startswith('https://')]
    files = [f for f in files if f['url'] != s.get('drive_social_url')]      # the folder has its own button
    posts = _posts()

    # Launch posts: one block per graphic (same file on Facebook and LinkedIn), in posting order
    by_file, order = {}, []
    for p in posts:
        key = p['file']
        if key not in by_file:
            by_file[key] = []
            order.append(key)
        by_file[key].append(p)
    order.sort(key=lambda k: (_num(k) or '99', k))
    used = set()
    blocks = []
    for key in order:
        group = by_file[key]
        f = next((f for f in files if _matches(f['label'], key)), None)
        if f:
            used.add(f['url'])
        blocks.append(html.Div([
            html.Div([
                html.Div([html.Div(group[0]['post'], className="sm-post-t"),
                          html.Div(group[0]['file'].replace('_', ' '), className="text-muted", style={'fontSize': '.78rem'})]),
                html.A(ui.ic("Open post file", "external_link"), href=f['url'], target='_blank', rel='noopener',
                       className="a-btn a-btn-primary a-btn-sm", title=f['label']) if f else
                html.Span("File link not set", className="chip plain", title="Add it in Website Content › Site settings"),
            ], className="sm-post-head"),
            *[_caption(p) for p in group],
        ], className="sm-post", **ui.ITEM))

    other_files = [f for f in files if f['url'] not in used]
    drive_tip = ["In Google Drive, open the file and choose ", html.B("File › Download"), " (or right-click › ",
                 html.B("Download"), "). Drive has no “Save” option. You need view access to the files; ask the "
                 "Brand Custodian if a link says you don't have access."]
    pages = [html.A(ui.ic(label, "external_link"), href=s[key], target='_blank', rel='noopener', className="a-btn a-btn-outline a-btn-sm")
             for label, key in (("Open Facebook", 'facebook_url'), ("Open LinkedIn", 'linkedin_url')) if s.get(key)]

    def tab(children, label, key):
        return dbc.Tab(html.Div(children, className="pt-3"), label=label, tab_id=key)

    posts_tab = [
        _card("Launch posts and captions", blocks or html.Div("No launch posts found.", className="text-muted"),
              extra=html.Span("Copy the caption as is; SOP-07 says who clears a post first.",
                              className="text-muted", style={'fontSize': '.78rem'})),
        _card("Plan and guides", _link_list([
            html.Li(dcc.Link("Social Media Plan", href='/admin/guides/social-media-plan'), **ui.ITEM),
            html.Li(dcc.Link("SOP-07 Social media posting and page care", href='/admin/guides/sop-07'), **ui.ITEM),
            html.Li(dcc.Link("SOP-15 Content planning", href='/admin/guides/sop-15'), **ui.ITEM),
            html.Li(dcc.Link("User Manual chapter 9: Facebook and LinkedIn pages", href='/admin/guides/manual-9'), **ui.ITEM),
        ])),
        _card("Post on", html.Div(pages, className="d-flex gap-2 flex-wrap") if pages else
              html.Div("No social media pages are set in Website Content › Site settings.", className="text-muted"),
              search="Facebook LinkedIn pages"),
    ]
    brand_tab = [
        _card("Brand Library", [
            html.P("Logos, letterhead and templates. These are the editable master files: make a copy before you "
                   "change one.", className="mb-3"),
            ui.drive_button(s.get('drive_brand_url')),
        ], search="logos letterhead templates brand bible"),
    ]
    drive_tab = [
        _card("Google Drive", [
            ui.drive_button(s.get('drive_social_url'), "Open Drive folder"),
            html.Div("Other files", className="a-section-title mt-3") if other_files else None,
            _link_list([_file_link(f) for f in other_files]) if other_files else None,
            html.Div(drive_tip, className="a-help mt-3"),
        ]),
        _card("Start here", _link_list([
            html.Li(dcc.Link("Start Here: Allura Website Files in Google Drive", href='/admin/guides/start-here'), **ui.ITEM),
        ]), search="folders guide"),
    ]

    return html.Div([
        ui.page_header("Social Media & Drive",
                       "Launch posts, captions, brand files and the Google Drive folders. Open them from here.",
                       crumbs=[ui.ADMIN_HOME, ("Website", "/admin/website"), ("Social Media & Drive", None)], guide='manual-9'),
        html.Div([
            html.Div(ui.search_box('#sm-sections', "Post, caption, file or guide…", 'sm-search'), className="list-search"),
            html.Div([
                dbc.Tabs([tab(posts_tab, "Posts", 'posts'), tab(brand_tab, "Brand Library", 'brand'),
                          tab(drive_tab, "Drive files", 'drive')], id='sm-tabs', active_tab='posts', className="wc-tabs"),
                ui.filter_empty(),
            ], id='sm-sections'),
        ], className="admin-container", style={'maxWidth': '1000px'}),
    ], className="admin-shell")
