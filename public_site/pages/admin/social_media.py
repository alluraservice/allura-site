"""
Social Media & Drive (admin sidebar › Website). UAT D-19 / D-10; tabs from C-02, visuals and Brand Library from C-14.
Each tab opens with an icon, a title and a one-line help:
- Posts and templates (megaphone): the launch posts as cards with their Drive file, the plan and posting SOPs,
  and the pages to post on;
- Captions (caption): every post's ready captions with "Copy caption";
- Brand Library (palette): the Brand Library links from Website Content › Site settings, grouped by section;
- Drive folders (folder): the Drive folders and other files, and the Start Here guide.
The files stay in Google Drive, but staff open them straight from here.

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
from urllib.parse import parse_qs

from dash import Input, Output, callback, dcc, html

import admin_ui as ui
from site_ui import icon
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


# Icons for the Brand Library sections (Website Content › Site settings › Brand Library links); others get "folder"
BRAND_ICONS = {'brand bible': 'book', 'logos': 'image', 'icons and fonts': 'icons_bank', 'document templates': 'file_text',
               'presentations and print': 'print', 'email': 'send', 'how to use the templates': 'info'}


def _intro(icon_name, title, text):
    """The top of a tab: a large green icon, the title and one line of help."""
    return html.Div([
        html.Span(icon(icon_name), className="sm-intro-ico"),
        html.Div([html.H5(title, className="mb-1"), html.Div(text, className="text-muted")]),
    ], className="sm-intro")


def _channel_chips(group):
    return html.Div([html.Span([html.B(p['platform']), f" · {p['schedule']}"], className="chip plain") for p in group],
                    className="d-flex gap-2 flex-wrap")


def _brand_library(rows):
    sections, order = {}, []
    for r in rows:
        if not (r.get('url') or '').startswith('https://'):
            continue
        name = (r.get('section') or 'Other').strip() or 'Other'
        if name not in sections:
            sections[name] = []
            order.append(name)
        sections[name].append({'label': r.get('label') or r['url'], 'url': r['url']})
    return [html.Div([
        html.Div([html.Span(icon(BRAND_ICONS.get(name.lower(), 'folder')), className="sm-card-ico"), html.H6(name, className="mb-0")],
                 className="sm-card-head"),
        _link_list([_file_link(f) for f in sections[name]]),
    ], className="sm-card", **ui.filter_group(name)) for name in order]


def layout(*args, **kwargs):
    s = site_settings()
    files = [f for f in (s.get('social_files') or []) if (f.get('url') or '').startswith('https://')]
    files = [f for f in files if f['url'] != s.get('drive_social_url')]      # the folder has its own button
    posts = _posts()

    # Launch posts: one card per graphic (same file on Facebook and LinkedIn), in posting order
    by_file, order = {}, []
    for p in posts:
        if p['file'] not in by_file:
            by_file[p['file']] = []
            order.append(p['file'])
        by_file[p['file']].append(p)
    order.sort(key=lambda k: (_num(k) or '99', k))
    used, post_cards, caption_blocks = set(), [], []
    for key in order:
        group = by_file[key]
        f = next((f for f in files if _matches(f['label'], key)), None)
        if f:
            used.add(f['url'])
        title = group[0]['post']
        file_name = group[0]['file'].replace('_', ' ')
        post_cards.append(html.Div([
            html.Div([html.Span(_num(key) or '•', className="sm-post-no"),
                      html.Div([html.Div(title, className="sm-post-t"), html.Div(file_name, className="sm-post-f")],
                               style={'minWidth': 0})], className="sm-card-head"),
            _channel_chips(group),
            html.Div(html.A(ui.ic("Open post file", "external_link"), href=f['url'], target='_blank', rel='noopener',
                            className="a-btn a-btn-primary a-btn-sm", title=f['label']) if f else
                     html.Span("File link not set", className="chip plain", title="Add it in Website Content › Site settings"),
                     className="mt-auto pt-2"),
        ], className="sm-card", **ui.ITEM))
        caption_blocks.append(html.Div([
            html.Div([html.Div(title, className="sm-post-t"), html.Div(file_name, className="sm-post-f")],
                     className="sm-post-head"),
            *[_caption(p) for p in group],
        ], className="sm-post", **ui.ITEM))

    other_files = [f for f in files if f['url'] not in used]
    drive_tip = ["In Google Drive, open the file and choose ", html.B("File › Download"), " (or right-click › ",
                 html.B("Download"), "). Drive has no “Save” option. You need view access to the files; ask the "
                 "Brand Custodian if a link says you don't have access."]
    pages = [html.A(ui.ic(label, "external_link"), href=s[key], target='_blank', rel='noopener', className="a-btn a-btn-outline a-btn-sm")
             for label, key in (("Open Facebook", 'facebook_url'), ("Open LinkedIn", 'linkedin_url')) if s.get(key)]
    folders = [(label, note, s.get(key)) for label, note, key in (
        ("02 Social Media", "Launch posts, covers and caption sheets.", 'drive_social_url'),
        ("03 Brand Library", "Logos, letterhead and templates (editable master files).", 'drive_brand_url'),
        ("01 SOPs and User Manuals", "The master copies of the Guides.", 'drive_sops_url'),
        ("Allura Website Files", "The main folder with all of the above.", 'drive_files_url'))]

    def tab(children, label, key):
        return dbc.Tab(html.Div(children, className="pt-3"), label=label, tab_id=key)

    posts_tab = [
        _intro("megaphone", "Posts and templates",
               "Each launch post and the Google Slides file it is made in. Open the file to download or edit the picture."),
        html.Div(post_cards or html.Div("No launch posts found.", className="text-muted"), className="sm-grid mb-3"),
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
    captions_tab = [
        _intro("caption", "Captions",
               "Ready captions for every post. Copy the caption as is; SOP-07 says who clears a post first."),
        html.Div(caption_blocks or html.Div("No captions found.", className="text-muted"), className="a-card a-card-body"),
    ]
    brand = _brand_library(s.get('brand_library') or [])
    brand_tab = [
        _intro("palette", "Brand Library",
               "Logos, templates and the Brand Bible. These are the editable master files: make a copy before you change one."),
        html.Div(ui.drive_button(s.get('drive_brand_url'), "Open Brand Library folder"), className="mb-3"),
        html.Div(brand, className="sm-grid") if brand else
        html.Div(["No Brand Library links yet. Add them in ", dcc.Link("Website Content › Site settings", href='/admin/website'),
                  " › Brand Library links."], className="a-card a-card-body text-muted"),
    ]
    drive_tab = [
        _intro("folder", "Drive folders", "Where each kind of file lives in Google Drive. Drive keeps the master copies."),
        html.Div([html.Div([
            html.Div([html.Span(icon("folder"), className="sm-card-ico"),
                      html.Div([html.H6(label, className="mb-0"), html.Div(note, className="sm-post-f")])],
                     className="sm-card-head"),
            html.Div(ui.drive_button(url, "Open folder"), className="mt-auto pt-2"),
        ], className="sm-card", **ui.filter_group(f"{label} {note}")) for label, note, url in folders], className="sm-grid mb-3"),
        _card("Other files", [
            _link_list([_file_link(f) for f in other_files]) if other_files else
            html.Div("No other files.", className="text-muted"),
            html.Div(drive_tip, className="a-help mt-3"),
        ], search="download"),
        _card("Start here", _link_list([
            html.Li(dcc.Link("Start Here: Allura Website Files in Google Drive", href='/admin/guides/start-here'), **ui.ITEM),
        ]), search="folders guide"),
    ]

    return html.Div([
        ui.page_header("Social Media & Drive",
                       "Launch posts, captions, brand files and the Google Drive folders. Open them from here.",
                       crumbs=[ui.ADMIN_HOME, ("Website", "/admin/website"), ("Social Media & Drive", None)],
                       actions=[html.A(ui.ic("SOP-07 Posting", "file_text"), href='/admin/guides/sop-07', target='_blank',
                                       rel='noopener', className="a-btn a-btn-light",
                                       title="Open SOP-07 Social media posting and page care")],
                       guide='manual-9'),
        html.Div([
            html.Div(ui.search_box('#sm-sections', "Post, caption, file or brand item…", 'sm-search'), className="list-search"),
            html.Div([
                dbc.Tabs([tab(posts_tab, "Posts and templates", 'posts'), tab(captions_tab, "Captions", 'captions'),
                          tab(brand_tab, "Brand Library", 'brand'), tab(drive_tab, "Drive folders", 'drive')],
                         id='sm-tabs', active_tab='posts', className="wc-tabs"),
                ui.filter_empty(),
            ], id='sm-sections'),
        ], className="admin-container", style={'maxWidth': '1100px'}),
    ], className="admin-shell")


# /admin/social-media?tab=brand opens that tab (posts, captions, brand, drive)
@callback(Output('sm-tabs', 'active_tab'), Input('url', 'search'))
def tab_from_link(search):
    tab = (parse_qs((search or '').lstrip('?')).get('tab') or [''])[0]
    if tab not in ('posts', 'captions', 'brand', 'drive'):
        raise dash.exceptions.PreventUpdate
    return tab
