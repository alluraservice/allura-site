"""
Social Media & Drive (admin sidebar › Website). UAT D-19 / D-10; tabs from C-02, visuals and Brand Library from C-14,
post templates and "Create post" from C-15.
Each tab opens with an icon, a title and a one-line help:
- Posts and templates (megaphone): "Create post" and "Add template"; the post templates as thumbnail cards;
  the plan and posting SOPs; the pages to post on;
- Captions (caption): the caption rules and every template's ready captions with "Copy caption";
- Brand Library (palette): the Brand Library links from Website Content › Site settings, grouped by section;
- Drive folders (folder): the Drive folders and other files, and the Start Here guide.

Templates (C-15) are rows in the social_templates table (database/admin_schema.py), seeded once from
database/seed/social_templates.json; thumbnails of the seeded ones are in assets/pictures/social/, uploaded ones are
stored like item photos (/media/<id>). Clicking a template opens its Google Slides file in a new tab (no Google API):
staff make a copy there and edit it. The caption rules come from the same JSON file.

Live previews: a card's picture is /social-thumb/<id> (register_social_routes). It fetches Google Drive's own preview
of the Slides file, so an edit to the post shows here too (Google refreshes its preview a few minutes after an edit;
this site keeps a copy for LIVE_THUMB_SECONDS). That only works when the file is shared as "Anyone with the link can
view"; otherwise Google answers with a sign-in page and the stored picture is shown instead.
"""
import json
import os
import re
import threading
import time
import urllib.request
from urllib.parse import parse_qs

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html, no_update
from flask import Response, abort, redirect

import admin_ui as ui
from database.db_handler import (create_social_template, delete_social_template, find_social_template_by_name,
                                 get_social_template, list_social_templates, save_uploaded_image)
from site_ui import icon
from utils.media import process_upload, validate_upload
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/social-media')

SEED_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'database', 'seed',
                                         'social_templates.json'))
GROUPS = [('reusable', "Reusable templates"), ('launch', "Launch posts")]   # shown in this order (reusable first)
CHANNELS = ('Facebook', 'LinkedIn')
DRIVE_LINK_START = ('https://docs.google.com/', 'https://drive.google.com/')
NO_THUMB = '/assets/icons/image.svg'

# ---------------------------------------------------------------------
# Live previews from Google Drive
# ---------------------------------------------------------------------
LIVE_THUMB_SECONDS = 30 * 60      # how long a fetched preview is reused before asking Google again
FAILED_SECONDS = 10 * 60          # after a failure (file not shared by link, Google unreachable), wait this long
MAX_THUMB_BYTES = 5 * 1024 * 1024
_DRIVE_ID = re.compile(r'(?:/d/|[?&]id=)([A-Za-z0-9_-]{20,})')
_thumb_cache = {}                 # template id -> (time, mime, bytes or None)
_thumb_lock = threading.Lock()


def drive_file_id(url):
    """The Google Drive file id in a Slides / Drive link, or None."""
    m = _DRIVE_ID.search(url or '')
    return m.group(1) if m else None


def _fetch_drive_preview(file_id):
    """Google's current preview of the file as (mime, bytes), or None when it isn't shared by link."""
    req = urllib.request.Request(f"https://drive.google.com/thumbnail?id={file_id}&sz=w800",
                                 headers={'User-Agent': 'Mozilla/5.0 (compatible; website-preview)'})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            mime = (r.headers.get('Content-Type') or '').split(';')[0].strip().lower()
            if not mime.startswith('image/'):          # a sign-in page: the file isn't shared by link
                return None
            data = r.read(MAX_THUMB_BYTES + 1)
            return (mime, data) if 0 < len(data) <= MAX_THUMB_BYTES else None
    except Exception:
        return None


def register_social_routes(server):
    """/social-thumb/<id>: the template's live Google preview (signed-in admins only), else its stored picture."""
    @server.route('/social-thumb/<int:template_id>')
    def social_thumb(template_id):
        from utils.auth import current_email
        if not current_email():
            abort(403)
        t = get_social_template(template_id)
        if not t:
            abort(404)
        now = time.time()
        with _thumb_lock:
            hit = _thumb_cache.get(template_id)
        fresh = hit and now - hit[0] < (LIVE_THUMB_SECONDS if hit[2] else FAILED_SECONDS)
        if not fresh:
            file_id = drive_file_id(t.get('open_url'))
            got = _fetch_drive_preview(file_id) if file_id else None
            hit = (now, got[0], got[1]) if got else (now, None, None)
            with _thumb_lock:
                _thumb_cache[template_id] = hit
        if hit[2]:
            resp = Response(hit[2], mimetype=hit[1])
            resp.headers['X-Content-Type-Options'] = 'nosniff'
            resp.headers['Cache-Control'] = 'private, max-age=300'
            return resp
        return redirect(t.get('thumbnail') or NO_THUMB, code=302)   # stored picture

# Icons for the Brand Library sections (Website Content › Site settings › Brand Library links); others get "folder"
BRAND_ICONS = {'brand bible': 'book', 'logos': 'image', 'icons and fonts': 'icons_bank', 'document templates': 'file_text',
               'presentations and print': 'print', 'email': 'send', 'how to use the templates': 'info'}


def _caption_rules():
    try:
        return json.load(open(SEED_FILE, encoding='utf-8')).get('caption_rules') or {}
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------
# Small pieces
# ---------------------------------------------------------------------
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


def _intro(icon_name, title, text, actions=None):
    """The top of a tab: a large green icon, the title and one line of help (and buttons on the right)."""
    return html.Div([
        html.Span(icon(icon_name), className="sm-intro-ico"),
        html.Div([html.H5(title, className="mb-1"), html.Div(text, className="text-muted")], className="grow"),
        html.Div(actions, className="sm-intro-actions") if actions else None,
    ], className="sm-intro")


def _caption(platform, c, cid):
    """One ready caption with its Copy button."""
    text = (c.get('caption') or '').strip()
    no_caption = not text or text.startswith('(')
    return html.Div([
        html.Div([
            html.B(platform),
            html.Span(f" · {c['schedule']}", className="text-muted") if c.get('schedule') else None,
            html.Span(f" · link: {c['link']}", className="text-muted") if c.get('link') else None,
            dcc.Clipboard(content=text, className="sm-copy", title="Copy caption") if not no_caption else None,  # label from CSS
        ], className="sm-cap-head"),
        html.Div(text or "(No caption yet)", id=cid, className="sm-cap-text"),
        html.Div(c['notes'], className="a-help mt-1") if c.get('notes') else None,
    ], className="sm-cap")


def _captions_of(t, prefix):
    caps = t.get('captions') or {}
    return [_caption(p, caps[p], f"{prefix}-{t['id']}-{p.lower()}") for p in CHANNELS if caps.get(p)] + \
           [_caption(p, c, f"{prefix}-{t['id']}-{i}") for i, (p, c) in enumerate(caps.items()) if p not in CHANNELS]


def _chips(t):
    return html.Div([html.Span(x, className="chip plain") for x in (t.get('kind'), t.get('size_px'), t.get('channels')) if x],
                    className="d-flex gap-1 flex-wrap")


def _thumb(t):
    # The live Google preview when the link is a Drive / Slides file (falls back to the stored picture by itself)
    src = f"/social-thumb/{t['id']}" if drive_file_id(t.get('open_url')) else (t.get('thumbnail') or NO_THUMB)
    return html.Div(html.Img(src=src, alt=f"{t['name']}: preview",
                             className="sm-thumb-img" + (" is-icon" if src == NO_THUMB else "")), className="sm-thumb")


def _template_card(t):
    """A template in the Posts tab: preview, name, size and channels, open and delete."""
    n_caps = len([c for c in (t.get('captions') or {}).values() if (c.get('caption') or '').strip()])
    return html.Div([
        html.A(_thumb(t), href=t['open_url'], target='_blank', rel='noopener', tabIndex='-1', **{'aria-hidden': 'true'}),
        html.Div([
            html.Div(t['name'], className="sm-post-t"),
            _chips(t),
            html.Div(f"{n_caps} ready caption{'s' if n_caps != 1 else ''}" if n_caps else "No ready caption",
                     className="sm-post-f"),
        ], className="sm-tpl-body"),
        html.Div([
            html.A(ui.ic("Open in Slides", "external_link"), href=t['open_url'], target='_blank', rel='noopener',
                   className="a-btn a-btn-primary a-btn-sm", title="Opens the Google Slides file in a new tab"),
            html.Button(ui.icon("trash"), id={'type': 'sm-tdel', 'index': t['id']}, n_clicks=0,
                        className="a-btn a-btn-danger a-btn-sm a-btn-icon", **ui.named(f"Delete template {t['name']}")),
        ], className="sm-tpl-actions"),
    ], className="sm-tpl", **ui.filter_item(f"{t['name']} {t.get('kind') or ''} {t.get('channels') or ''} template"))


def _pick_card(t, selected=None):
    """A template in the Create post gallery: the whole card opens the Slides file and shows its captions below."""
    return html.A([
        _thumb(t),
        html.Div([html.Div(t['name'], className="sm-post-t"), _chips(t)], className="sm-tpl-body"),
    ], href=t['open_url'], target='_blank', rel='noopener', id={'type': 'sm-pick', 'index': t['id']}, n_clicks=0,
        className="sm-tpl sm-tpl-pick" + (" selected" if selected == t['id'] else ""),
        title=f"Open “{t['name']}” in Google Slides (new tab)")


def _grouped(templates, render):
    out = []
    for key, title in GROUPS:
        rows = [t for t in templates if (t.get('grp') or 'reusable') == key]
        if rows:
            out.append(html.Div([html.Div(title, className="a-section-title"),
                                 html.Div([render(t) for t in rows], className="sm-tpl-grid")], className="mb-3"))
    return out


def _rules_card():
    r = _caption_rules()
    rows = [(k, r.get(k)) for k in ('language', 'hashtags', 'length', 'cadence') if r.get(k)]
    return html.Div([
        html.Div([html.Span(icon("caption"), className="sm-card-ico"), html.H6("Caption rules", className="mb-0")],
                 className="sm-card-head"),
        html.Dl([x for k, v in rows for x in (html.Dt(k.capitalize()), html.Dd(v))], className="sm-rules"),
        html.Div([html.Div("Content pillars", className="a-section-title"),
                  html.Div([html.Span(p, className="chip plain") for p in r.get('pillars', [])],
                           className="d-flex gap-1 flex-wrap")]) if r.get('pillars') else None,
    ], className="sm-card mb-3")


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


# ---------------------------------------------------------------------
# Windows: Create post, Add template
# ---------------------------------------------------------------------
def _create_window(pages):
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Create a post"), close_button=True),
        dbc.ModalBody([
            html.Div([html.Span("1", className="sm-step-no"),
                      html.Div([html.H6("Pick a template", className="mb-0"),
                                html.Div(["It opens in Google Slides in a new tab. Choose ", html.B("File › Make a copy"),
                                          ", edit the copy, then ", html.B("File › Download"), " it as PNG or JPG."],
                                         className="text-muted")])], className="sm-step"),
            html.Div(id='sm-gallery'),
            html.Div([html.Span("2", className="sm-step-no"),
                      html.Div([html.H6("Write the caption", className="mb-0"),
                                html.Div("Use the ready caption, or write one with the rules below.", className="text-muted")])],
                     className="sm-step"),
            html.Div(html.Div("Pick a template above to see its ready captions here.", className="a-card a-card-body text-muted"),
                     id='sm-helper', className="mb-3"),
            _rules_card(),
            html.Div([html.Span("3", className="sm-step-no"),
                      html.Div([html.H6("Get it cleared, then post", className="mb-0"),
                                html.Div(["SOP-07 says who clears a post before it goes out. ",
                                          dcc.Link("Open SOP-07", href='/admin/guides/sop-07', target='_blank'), "."],
                                         className="text-muted")])], className="sm-step"),
            html.Div(pages, className="d-flex gap-2 flex-wrap") if pages else None,
        ]),
    ], id='sm-create-modal', size='xl', scrollable=True, centered=True, is_open=False, className="a-modal")


def _field(label, component, for_id, help_text=None, full=False):
    return html.Div([html.Label(label, className="a-label", htmlFor=for_id), component,
                     html.Div(help_text, className="a-help") if help_text else None],
                    className="wc-field" + (" full" if full else ""))


def _add_window():
    return dbc.Modal(dbc.ModalBody([
        html.H4("Add a template", className="mb-1"),
        html.P("A Google Slides file staff can copy for new posts. Upload it to the Templates folder in Drive first.",
               className="modal-sub mb-3"),
        html.Div([
            _field("Name", dbc.Input(id='sm-add-name', className="a-input", maxLength=160,
                                     placeholder="e.g. Event announcement (square)"), 'sm-add-name', full=True),
            _field("Google Slides link", dbc.Input(id='sm-add-url', className="a-input", placeholder="https://docs.google.com/presentation/…"),
                   'sm-add-url', "Open the file in Drive and copy the address from the browser's address bar.", full=True),
            _field("Kind", dbc.Select(id='sm-add-grp', className="a-input", value='reusable',
                                      options=[{'label': 'Reusable template', 'value': 'reusable'},
                                               {'label': 'Launch post', 'value': 'launch'}]), 'sm-add-grp'),
            _field("Size", dbc.Input(id='sm-add-size', className="a-input", maxLength=60, placeholder="1080 × 1080"), 'sm-add-size'),
            _field("Type (optional)", dbc.Input(id='sm-add-kind', className="a-input", maxLength=60, placeholder="Square post"),
                   'sm-add-kind'),
            _field("Channels", dbc.Input(id='sm-add-channels', className="a-input", maxLength=120, value="Facebook + LinkedIn"),
                   'sm-add-channels'),
            _field("Preview picture (optional)", html.Div([
                dcc.Upload(html.Span(ui.ic("Choose picture", "upload"), className="a-btn a-btn-outline"), id='sm-add-thumb',
                           accept='image/*', multiple=False, max_size=-1),
                html.Span("No picture chosen", id='sm-add-thumb-name', className="text-muted bank-file"),
            ], className="d-flex align-items-center gap-2"), 'sm-add-thumb',
                "In Slides: File › Download › JPEG of the first slide. JPG, PNG or WEBP.", full=True),
            _field("Facebook caption (optional)", dbc.Textarea(id='sm-add-fb', className="a-input", style={'height': '90px'}),
                   'sm-add-fb', full=True),
            _field("LinkedIn caption (optional)", dbc.Textarea(id='sm-add-li', className="a-input", style={'height': '90px'}),
                   'sm-add-li', full=True),
        ], className="form-row"),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='sm-add-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Add template", "plus", label_id='sm-add-save-label'), id='sm-add-save', n_clicks=0,
                        className="a-btn a-btn-primary"),
        ], className="modal-actions"),
    ]), id='sm-add-modal', size='lg', centered=True, is_open=False, className="a-modal")


# ---------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------
def layout(*args, **kwargs):
    s = site_settings()
    templates = list_social_templates()
    template_urls = {t['open_url'] for t in templates}
    files = [f for f in (s.get('social_files') or []) if (f.get('url') or '').startswith('https://')]
    # The folder has its own button, and the templates' own files are on their cards
    other_files = [f for f in files if f['url'] != s.get('drive_social_url') and f['url'] not in template_urls]
    drive_tip = ["In Google Drive, open the file and choose ", html.B("File › Download"), " (or right-click › ",
                 html.B("Download"), "). Drive has no “Save” option. You need view access to the files; ask the "
                 "Brand Custodian if a link says you don't have access."]
    pages = [html.A(ui.ic(label, "external_link"), href=s[key], target='_blank', rel='noopener', className="a-btn a-btn-outline a-btn-sm")
             for label, key in (("Open Facebook", 'facebook_url'), ("Open LinkedIn", 'linkedin_url')) if s.get(key)]
    folders = [(label, note, s.get(key)) for label, note, key in (
        ("02 Social Media", "Launch posts, covers, templates and caption sheets.", 'drive_social_url'),
        ("03 Brand Library", "Logos, letterhead and templates (editable master files).", 'drive_brand_url'),
        ("01 SOPs and User Manuals", "The master copies of the Guides.", 'drive_sops_url'),
        ("Allura Website Files", "The main folder with all of the above.", 'drive_files_url'))]

    def tab(children, label, key):
        return dbc.Tab(html.Div(children, className="pt-3"), label=label, tab_id=key)

    posts_tab = [
        _intro("megaphone", "Posts and templates",
               "Start a new post from a template, or open a launch post. Templates open in Google Slides.",
               actions=[html.Button(ui.ic("Create post", "plus"), id='sm-create', n_clicks=0, className="a-btn a-btn-primary"),
                        html.Button(ui.ic("Add template", "upload"), id='sm-add', n_clicks=0, className="a-btn a-btn-outline")]),
        html.Div(id='sm-templates', className="mb-2"),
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
               "Ready captions for every template. Copy the caption as is; SOP-07 says who clears a post first."),
        _rules_card(),
        html.Div(id='sm-captions'),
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
        dcc.Store(id='sm-refresh', data=0),
        dcc.Store(id='sm-add-file'),
        dcc.Store(id='sm-del-target'),
        ui.page_header("Social Media & Drive",
                       "Launch posts, captions, brand files and the Google Drive folders. Open them from here.",
                       crumbs=[ui.ADMIN_HOME, ("Website", "/admin/website"), ("Social Media & Drive", None)],
                       actions=[html.A(ui.ic("SOP-07 Posting", "file_text"), href='/admin/guides/sop-07', target='_blank',
                                       rel='noopener', className="a-btn a-btn-light",
                                       title="Open SOP-07 Social media posting and page care")],
                       guide='manual-9'),
        html.Div([
            dbc.Alert(id='sm-toast', is_open=False, duration=5000, dismissable=True, className="a-alert a-alert-ok mb-3"),
            html.Div(ui.search_box('#sm-sections', "Post, template, caption, file or brand item…", 'sm-search'),
                     className="list-search"),
            html.Div([
                dbc.Tabs([tab(posts_tab, "Posts and templates", 'posts'), tab(captions_tab, "Captions", 'captions'),
                          tab(brand_tab, "Brand Library", 'brand'), tab(drive_tab, "Drive folders", 'drive')],
                         id='sm-tabs', active_tab='posts', className="wc-tabs"),
                ui.filter_empty(),
            ], id='sm-sections'),
        ], className="admin-container", style={'maxWidth': '1100px'}),
        _create_window(pages),
        _add_window(),
        ui.delete_modal('sm', "Delete template?", confirm="Delete template"),
        ui.message_window('sm'),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# Lists (redrawn after a template is added or deleted)
# ---------------------------------------------------------------------
@callback(
    Output('sm-templates', 'children'),
    Output('sm-captions', 'children'),
    Output('sm-gallery', 'children'),
    Input('sm-refresh', 'data'),
)
def render_templates(_):
    templates = list_social_templates()
    if not templates:
        empty = html.Div("No templates yet. Press Add template.", className="a-card a-card-body text-muted")
        return empty, empty, empty
    with_caps = [t for t in templates if any((c.get('caption') or '').strip() for c in (t.get('captions') or {}).values())]
    captions = [html.Div([
        html.Div([html.Div(t['name'], className="sm-post-t"), html.Div(t.get('channels') or '', className="sm-post-f")],
                 className="sm-post-head"),
        *_captions_of(t, 'sm-cap'),
    ], className="sm-post", **ui.ITEM) for t in with_caps]
    return (_grouped(templates, _template_card),
            html.Div(captions, className="a-card a-card-body") if captions else
            html.Div("No ready captions yet.", className="a-card a-card-body text-muted"),
            _grouped(templates, _pick_card))


# ---------------------------------------------------------------------
# Create post: open the window; picking a template (it opens in a new tab) shows its captions
# ---------------------------------------------------------------------
@callback(Output('sm-create-modal', 'is_open'), Input('sm-create', 'n_clicks'), prevent_initial_call=True)
def open_create(n):
    if not n:
        raise dash.exceptions.PreventUpdate
    return True


@callback(
    Output('sm-helper', 'children'),
    Output({'type': 'sm-pick', 'index': ALL}, 'className'),
    Input({'type': 'sm-pick', 'index': ALL}, 'n_clicks'),
    State({'type': 'sm-pick', 'index': ALL}, 'id'),
    prevent_initial_call=True,
)
def pick_template(_, ids):
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    tid = ctx.triggered_id['index']
    t = get_social_template(tid)
    classes = ["sm-tpl sm-tpl-pick" + (" selected" if i['index'] == tid else "") for i in ids]
    if not t:
        raise dash.exceptions.PreventUpdate
    caps = _captions_of(t, 'sm-help')
    body = html.Div([
        html.Div([html.Span(icon("check"), className="sm-card-ico"),
                  html.Div([html.Div(["Opened ", html.B(t['name']), " in a new tab."]),
                            html.Div(f"{t.get('size_px') or ''} · {t.get('channels') or ''}".strip(' ·'), className="sm-post-f")])],
                 className="sm-card-head mb-2"),
        *(caps or [html.Div("This template has no ready caption. Write one with the rules below.", className="text-muted")]),
    ], className="sm-post")
    return body, classes


# ---------------------------------------------------------------------
# Add a template
# ---------------------------------------------------------------------
FORM_IDS = ['sm-add-name', 'sm-add-url', 'sm-add-size', 'sm-add-kind', 'sm-add-fb', 'sm-add-li']


@callback(
    Output('sm-add-modal', 'is_open'),
    *[Output(i, 'value') for i in FORM_IDS],
    Output('sm-add-file', 'data'),
    Output('sm-add-thumb-name', 'children'),
    Input('sm-add', 'n_clicks'),
    Input('sm-add-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def open_add(_, __):
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'sm-add-cancel':
        return (False,) + (no_update,) * (len(FORM_IDS) + 2)
    return (True,) + ('',) * len(FORM_IDS) + (None, "No picture chosen")


@callback(
    Output('sm-add-file', 'data', allow_duplicate=True),
    Output('sm-add-thumb-name', 'children', allow_duplicate=True),
    Output('sm-add-thumb', 'contents'),
    Input('sm-add-thumb', 'contents'),
    State('sm-add-thumb', 'filename'),
    prevent_initial_call=True,
)
def receive_thumb(contents, filename):
    if not contents:
        raise dash.exceptions.PreventUpdate
    # Clear the Upload's own copy so choosing the same file again still triggers
    return {'contents': contents, 'filename': filename}, filename or "picture", None


@callback(
    Output('sm-add-modal', 'is_open', allow_duplicate=True),
    Output('sm-refresh', 'data', allow_duplicate=True),
    Output('sm-toast', 'children', allow_duplicate=True),
    Output('sm-toast', 'is_open', allow_duplicate=True),
    Output('sm-msg-modal', 'is_open', allow_duplicate=True),
    Output('sm-msg-body', 'children', allow_duplicate=True),
    Input('sm-add-save', 'n_clicks'),
    *[State(i, 'value') for i in FORM_IDS],
    State('sm-add-grp', 'value'),
    State('sm-add-channels', 'value'),
    State('sm-add-file', 'data'),
    State('sm-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=[(Output('sm-add-save', 'disabled'), True, False),
             (Output('sm-add-save-label', 'children'), "Adding…", "Add template")],
    prevent_initial_call=True,
)
def save_template(n, name, url, size, kind, fb, li, grp, channels, file, refresh, s_email):
    if not n:
        raise dash.exceptions.PreventUpdate
    keep = (no_update,) * 4
    name = ' '.join((name or '').split())
    url = (url or '').strip()
    problems = []
    if not name:
        problems.append(("Name", "enter a name for the template."))
    elif find_social_template_by_name(name):
        problems.append(("Name", f"a template called “{find_social_template_by_name(name)['name']}” already exists."))
    if not url:
        problems.append(("Google Slides link", "paste the link to the Slides file."))
    elif not url.startswith(DRIVE_LINK_START):
        problems.append(("Google Slides link", "it must be a Google Drive or Google Slides link (https://docs.google.com/… "
                                               "or https://drive.google.com/…)."))
    if file:
        err = validate_upload(file.get('contents'), file.get('filename') or 'picture')
        if err:
            problems.append(("Preview picture", err))
    if problems:
        return keep + (True, ui.problem_body("Not added yet", problems, "Fix the following, then press Add template again:"))

    thumbnail = None
    if file:
        try:
            mime, data, w, h = process_upload(file['contents'])
            image_id = save_uploaded_image(file.get('filename') or 'template', mime, data, w, h)
            thumbnail = f"/media/{image_id}" if image_id else None
        except Exception:
            thumbnail = None
        if not thumbnail:
            return keep + (True, ui.problem_body("Not added", intro="The preview picture couldn't be saved. Please try again."))
    captions = {p: {'caption': text.strip()} for p, text in (('Facebook', fb), ('LinkedIn', li)) if (text or '').strip()}
    new_id = create_social_template(name[:160], url, grp if grp in dict(GROUPS) else 'reusable', (channels or '').strip(),
                                    (size or '').strip(), (kind or '').strip(), thumbnail, captions, s_email)
    if not new_id:
        return keep + (True, ui.problem_body("Not added", intro="The template couldn't be saved. Please try again."))
    return False, (refresh or 0) + 1, f"Template “{name}” added.", True, no_update, no_update


# ---------------------------------------------------------------------
# Delete a template
# ---------------------------------------------------------------------
@callback(
    Output('sm-delete-modal', 'is_open'),
    Output('sm-delete-text', 'children'),
    Output('sm-del-target', 'data'),
    Input({'type': 'sm-tdel', 'index': ALL}, 'n_clicks'),
    Input('sm-delete-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def ask_delete(_, __):
    if ctx.triggered_id == 'sm-delete-cancel':
        return False, no_update, None
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    t = get_social_template(ctx.triggered_id['index'])
    if not t:
        raise dash.exceptions.PreventUpdate
    return True, [html.B(t['name']), " will be removed from this page, with its ready captions. The Google Slides "
                  "file in Drive is not deleted."], t['id']


@callback(
    Output('sm-delete-modal', 'is_open', allow_duplicate=True),
    Output('sm-refresh', 'data', allow_duplicate=True),
    Output('sm-toast', 'children', allow_duplicate=True),
    Output('sm-toast', 'is_open', allow_duplicate=True),
    Output('sm-msg-modal', 'is_open', allow_duplicate=True),
    Output('sm-msg-body', 'children', allow_duplicate=True),
    Input('sm-delete-confirm', 'n_clicks'),
    State('sm-del-target', 'data'),
    State('sm-refresh', 'data'),
    running=ui.deleting_state('sm', label="Delete template"),
    prevent_initial_call=True,
)
def confirm_delete(n, tid, refresh):
    if not n or not tid:
        raise dash.exceptions.PreventUpdate
    ok, msg = delete_social_template(tid)
    if not ok:
        return False, no_update, no_update, no_update, True, ui.problem_body("Not deleted", intro=msg)
    return False, (refresh or 0) + 1, msg, True, no_update, no_update


ui.register_message_close('sm')


# /admin/social-media?tab=brand opens that tab (posts, captions, brand, drive)
@callback(Output('sm-tabs', 'active_tab'), Input('url', 'search'))
def tab_from_link(search):
    tab = (parse_qs((search or '').lstrip('?')).get('tab') or [''])[0]
    if tab not in ('posts', 'captions', 'brand', 'drive'):
        raise dash.exceptions.PreventUpdate
    return tab
