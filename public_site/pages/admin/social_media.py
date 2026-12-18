"""
Social Media & Drive (admin sidebar › Website). UAT D-19 / D-10; tabs from C-02, visuals and Brand Library from C-14,
post templates and "Create post" from C-15.
Each tab opens with an icon, a title and a one-line help:
- Posts and templates (megaphone): "Create post" and "Add template"; the post templates as cards;
  the plan and posting SOPs; the pages to post on;
- Captions (caption): the caption rules and every template's ready captions with "Copy caption";
- Brand Library (palette): the Brand Library links from Website Content › Admin links, grouped by section.
  Dec 17: accounts with "Can edit Drive and Brand Library links" change them right here with Edit links (a window
  with the folder link and one row per link: section, name, Google Drive link; add, move up/down, remove). Saved to
  the same place as Website Content › Admin links (site_content 'admin_links', with history and Undo there);
- Drive folders (folder): the Drive folders and other files, and the Start Here guide.

Templates (C-15) are rows in the social_templates table (database/admin_schema.py), seeded once from
database/seed/social_templates.json. Clicking a template opens its Google Slides file in a new tab (no Google API):
staff make a copy there and edit it. The caption rules come from the same JSON file.

Cards (Dec 8): no preview pictures any more. Stored pictures and Google's previews often showed an older version of
the post, so each card shows a FORMAT SHAPE instead: an outline drawn to the post's real proportions (from its size,
e.g. 1080 × 1350 is tall, a cover is wide), which is always correct. The old `thumbnail` column is left unused.
"""
import json
import os
import re
from urllib.parse import parse_qs

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, ctx, dcc, html, no_update

import admin_ui as ui
from utils import admin_docs
from database.db_handler import (create_social_template, delete_social_template, find_social_template_by_name,
                                 list_social_templates)
from site_ui import icon
from utils.site_content import get_content, save_content, settings as site_settings

dash.register_page(__name__, path='/admin/social-media')

SEED_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'database', 'seed',
                                         'social_templates.json'))
GROUPS = [('reusable', "Reusable templates"), ('launch', "Launch posts")]   # shown in this order (reusable first)
CHANNELS = ('Facebook', 'LinkedIn')
DRIVE_LINK_START = ('https://docs.google.com/', 'https://drive.google.com/')

# Icons for the Brand Library sections (Website Content › Admin links › Brand Library links); others get "folder"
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


_SIZE = re.compile(r'(\d{2,5})\s*[x×X*]\s*(\d{2,5})')


def _format_tile(t):
    """The post's shape instead of a preview picture: an outline with the post's real proportions
    (1080 × 1350 tall, 1080 × 1080 square, 1128 × 191 a thin wide band), centred in a small square tile.
    Without a readable size it shows the generic picture icon."""
    m = _SIZE.search(t.get('size_px') or '')
    if not m:
        return html.Span(icon("image"), className="sm-format", **{'aria-hidden': 'true'})
    w, h = int(m.group(1)), int(m.group(2))
    big = 34   # px: the longer side of the outline
    sw, sh = (big, max(6, round(big * h / w))) if w >= h else (max(6, round(big * w / h)), big)
    return html.Span(html.Span(className="sm-format-shape", style={'width': f'{sw}px', 'height': f'{sh}px'}),
                     className="sm-format", title=f"{w} × {h}", **{'aria-hidden': 'true'})


def _card_head(t):
    return html.Div([_format_tile(t), html.Div([html.Div(t['name'], className="sm-post-t"), _chips(t)],
                                                className="sm-tpl-titles")], className="sm-tpl-head")


def _template_card(t):
    """A template in the Posts tab: format shape, name, size and channels, captions, open and delete."""
    n_caps = len([c for c in (t.get('captions') or {}).values() if (c.get('caption') or '').strip()])
    return html.Div([
        html.Div([
            _card_head(t),
            html.Div([icon("caption"), f"{n_caps} ready caption{'s' if n_caps != 1 else ''}" if n_caps else "No ready caption"],
                     className="sm-post-f sm-caps" + ("" if n_caps else " is-none")),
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
        html.Div(_card_head(t), className="sm-tpl-body"),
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


LINKS_PAGE = '/admin/website?tab=admin_links'


def _links_note(can_edit, here=False):
    """Item 09 on-page note under the Brand Library and Drive folders tabs. The links can be changed only by accounts
    with "Can edit Drive and Brand Library links" (Dec 17): the Brand Library ones here (here=True, Edit links at
    the top of the tab), the Drive folders and Social media files in Website Content › Admin links."""
    if can_edit and here:
        return html.Div([icon("edit", cls="btn-i note-i"),
                         html.Div([html.B("You can edit these links. "), "Choose Edit links at the top of this tab to "
                                   "add, rename, move or remove them."], className="grow")],
                        className="edit-note is-editor mt-3")
    if can_edit:
        return html.Div([icon("edit", cls="btn-i note-i"),
                         html.Div([html.B("You can edit these links "), "in Website Content › Admin links."], className="grow"),
                         dcc.Link(ui.ic("Edit links", "edit"), href=LINKS_PAGE, className="a-btn a-btn-primary a-btn-sm")],
                        className="edit-note is-editor mt-3")
    return html.Div([icon("info", cls="btn-i note-i"), html.Div(admin_docs.ask_links_text("these links"), className="grow")],
                    className="edit-note mt-3")


# ---------------------------------------------------------------------
# Dec 17: Edit links window for the Brand Library (accounts with "Can edit Drive and Brand Library links")
# ---------------------------------------------------------------------
BL_COLS = ('section', 'label', 'url')
BL_SECTIONS = ["Brand Bible", "Logos", "Icons and fonts", "Document templates", "Presentations and print", "Email",
               "How to use the templates"]


def _bl_row(r, n, last):
    k = r['key']

    def box(col, label, placeholder, **kw):
        bid = {'type': 'sm-bl', 'col': col, 'row': k}
        return html.Div([
            html.Label(f"{label}", className="a-label", htmlFor=json.dumps(bid, sort_keys=True, separators=(',', ':'))),
            dcc.Input(id=bid, value=r.get(col) or '', type='text', placeholder=placeholder, className="a-input",
                      autoComplete='off', debounce=False, **kw),
        ], className=f"bl-cell bl-{col}")

    def btn(kind, icon_name, name, disabled=False):
        return html.Button(ui.icon(icon_name), id={'type': f'sm-bl-{kind}', 'row': k}, n_clicks=0, type="button",
                           disabled=disabled, className=f"a-btn a-btn-outline a-btn-sm a-btn-icon bl-{kind}",
                           **ui.named(name))

    return html.Div([
        html.Div(str(n), className="bl-n"),
        box('section', "Section", "e.g. Logos", list='sm-bl-sections'),
        box('label', "Name", "e.g. Logo, colour (PNG)"),
        box('url', "Google Drive link", "https://drive.google.com/…", inputMode='url'),
        html.Div([btn('up', "chevron_down", f"Move link {n} up", n == 1),
                  btn('down', "chevron_down", f"Move link {n} down", last),
                  btn('del', "trash", f"Remove link {n}")], className="bl-tools"),
    ], className="bl-row")


def _bl_window():
    return dbc.Modal(dbc.ModalBody([
        html.Div([
            html.Div([html.H4("Edit Brand Library links"),
                      html.P("Changes show on this page as soon as you save. Links open in Google Drive, so staff "
                             "need view access there too.", className="modal-sub mb-0")]),
            html.Button(type="button", id='sm-bl-x', n_clicks=0, className="btn-close ms-auto", **{"aria-label": "Close"}),
        ], className="d-flex align-items-start gap-3 mb-3"),
        html.Label("Brand Library folder (Google Drive link)", className="a-label", htmlFor='sm-bl-folder'),
        dcc.Input(id='sm-bl-folder', type='text', className="a-input w-100", placeholder="https://drive.google.com/…"),
        html.Div("The “Open Brand Library folder” button.", className="a-help mb-3"),
        html.Div("Links", className="a-label"),
        html.Div("Links are grouped by section on the page, in this order. Use one of the suggested section names to "
                 "keep its icon.", className="a-help mb-2"),
        html.Datalist([html.Option(value=s) for s in BL_SECTIONS], id='sm-bl-sections'),
        dcc.Store(id='sm-bl-rows', data=[]),
        html.Div(id='sm-bl-list', className="bl-list"),
        html.Button(ui.ic("Add link", "plus"), id='sm-bl-add', n_clicks=0, type="button",
                    className="a-btn a-btn-outline a-btn-sm mt-2"),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='sm-bl-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Save links", "save"), id='sm-bl-save', n_clicks=0, className="a-btn a-btn-primary"),
        ], className="modal-actions"),
    ]), id='sm-bl-modal', is_open=False, size='lg', centered=True, scrollable=True, className="a-modal")


def _brand_area(s, can_edit):
    """The Brand Library tab's folder button and link cards (redrawn after Edit links › Save links)."""
    brand = _brand_library(s.get('brand_library') or [])
    empty = (["No Brand Library links yet. Choose Edit links to add them."] if can_edit else
             ["No Brand Library links yet."])
    return [
        html.Div(ui.drive_button(s.get('drive_brand_url'), "Open Brand Library folder"), className="mb-3"),
        html.Div(brand, className="sm-grid") if brand else html.Div(empty, className="a-card a-card-body text-muted"),
    ]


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
            _field("Kind", ui.select(id='sm-add-grp', className="a-input", value='reusable',
                                      options=[{'label': 'Reusable template', 'value': 'reusable'},
                                               {'label': 'Launch post', 'value': 'launch'}]), 'sm-add-grp'),
            _field("Size", dbc.Input(id='sm-add-size', className="a-input", maxLength=60, placeholder="1080 × 1080"), 'sm-add-size'),
            _field("Type (optional)", dbc.Input(id='sm-add-kind', className="a-input", maxLength=60, placeholder="Square post"),
                   'sm-add-kind'),
            _field("Channels", dbc.Input(id='sm-add-channels', className="a-input", maxLength=120, value="Facebook + LinkedIn"),
                   'sm-add-channels'),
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
        ("01 SOPs and User Manuals", "Copies of the Guides. The current version is always in Admin › Guides.", 'drive_sops_url'),
        ("Allura Website Files", "The main folder with all of the above.", 'drive_files_url'))]

    can_edit_links = admin_docs.may_edit_links()
    links_note = _links_note(can_edit_links)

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
    brand_tab = [
        _intro("palette", "Brand Library",
               "Logos, templates and the Brand Bible. These are the editable master files: make a copy before you change one.",
               actions=[html.Button(ui.ic("Edit links", "edit"), id='sm-bl-open', n_clicks=0,
                                    className="a-btn a-btn-outline")] if can_edit_links else None),
        html.Div(_brand_area(s, can_edit_links), id='sm-brand-area'),
        _links_note(can_edit_links, here=True),
    ]
    drive_tab = [
        _intro("folder", "Drive folders", "Where each kind of file lives in Google Drive."),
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
        links_note,
    ]

    return html.Div([
        dcc.Store(id='sm-refresh', data=0),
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
        _bl_window(),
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
    Input('sm-add', 'n_clicks'),
    Input('sm-add-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def open_add(_, __):
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'sm-add-cancel':
        return (False,) + (no_update,) * len(FORM_IDS)
    return (True,) + ('',) * len(FORM_IDS)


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
    State('sm-refresh', 'data'),
    State('session-admin-email', 'data'),
    running=[(Output('sm-add-save', 'disabled'), True, False),
             (Output('sm-add-save-label', 'children'), "Adding…", "Add template")],
    prevent_initial_call=True,
)
def save_template(n, name, url, size, kind, fb, li, grp, channels, refresh, s_email):
    if not n:
        raise dash.exceptions.PreventUpdate
    keep = (no_update,) * 4
    name = ' '.join((name or '').split())
    url = (url or '').strip()
    problems = []
    if not name:
        problems.append(("Name", "enter a name for the template.", 'sm-add-name'))
    elif find_social_template_by_name(name):
        problems.append(("Name", f"a template called “{find_social_template_by_name(name)['name']}” already exists.",
                         'sm-add-name'))
    if not url:
        problems.append(("Google Slides link", "paste the link to the Slides file.", 'sm-add-url'))
    elif not url.startswith(DRIVE_LINK_START):
        problems.append(("Google Slides link", "it must be a Google Drive or Google Slides link (https://docs.google.com/… "
                                               "or https://drive.google.com/…).", 'sm-add-url'))
    if problems:
        return keep + (True, ui.problem_body("Not added yet", problems, "Fix the following, then press Add template again:"))

    captions = {p: {'caption': text.strip()} for p, text in (('Facebook', fb), ('LinkedIn', li)) if (text or '').strip()}
    new_id = create_social_template(name[:160], url, grp if grp in dict(GROUPS) else 'reusable', (channels or '').strip(),
                                    (size or '').strip(), (kind or '').strip(), None, captions, s_email)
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


# ---------------------------------------------------------------------
# Dec 17: Edit Brand Library links
# ---------------------------------------------------------------------
def _bl_current(rows, values):
    by_col = dict(zip(BL_COLS, values))
    return [{'key': r['key'], **{c: (by_col[c][i] if i < len(by_col[c] or []) else '') or '' for c in BL_COLS}}
            for i, r in enumerate(rows or [])]


_BL_STATES = [State({'type': 'sm-bl', 'col': c, 'row': ALL}, 'value') for c in BL_COLS]


@callback(
    Output('sm-bl-modal', 'is_open'),
    Output('sm-bl-rows', 'data'),
    Output('sm-bl-folder', 'value'),
    Output('sm-msg-modal', 'is_open', allow_duplicate=True),
    Output('sm-msg-body', 'children', allow_duplicate=True),
    Input('sm-bl-open', 'n_clicks'),
    Input('sm-bl-cancel', 'n_clicks'),
    Input('sm-bl-x', 'n_clicks'),
    prevent_initial_call=True,
)
def open_brand_links(_o, _c, _x):
    """Opens the window with the links as saved now (or closes it; nothing is saved)."""
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id != 'sm-bl-open':
        return False, no_update, no_update, no_update, no_update
    if not admin_docs.may_edit_links():                   # checked on the server, not only by hiding the button
        return False, no_update, no_update, True, ui.problem_body("You can't edit these links",
                                                                   intro=admin_docs.ask_links_text("these links"))
    links = get_content('admin_links')
    rows = [{'key': i, 'section': r.get('section') or '', 'label': r.get('label') or '', 'url': r.get('url') or ''}
            for i, r in enumerate(links.get('brand_library') or [], 1)]
    return True, rows or [{'key': 1, 'section': '', 'label': '', 'url': ''}], links.get('drive_brand_url') or '', \
        no_update, no_update


@callback(Output('sm-bl-list', 'children'), Input('sm-bl-rows', 'data'))
def draw_brand_links(rows):
    rows = rows or []
    return [_bl_row(r, n, n == len(rows)) for n, r in enumerate(rows, 1)]


@callback(
    Output('sm-bl-rows', 'data', allow_duplicate=True),
    Input('sm-bl-add', 'n_clicks'),
    Input({'type': 'sm-bl-del', 'row': ALL}, 'n_clicks'),
    Input({'type': 'sm-bl-up', 'row': ALL}, 'n_clicks'),
    Input({'type': 'sm-bl-down', 'row': ALL}, 'n_clicks'),
    State('sm-bl-rows', 'data'),
    *_BL_STATES,
    prevent_initial_call=True,
)
def change_brand_rows(_a, _d, _u, _dn, rows, *values):
    """Add, remove or move a link. What was typed is kept (read from the boxes, not from the saved copy)."""
    if not (ctx.triggered and ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    now = _bl_current(rows, values)
    t = ctx.triggered_id
    if t == 'sm-bl-add':
        return now + [{'key': max([r['key'] for r in now] or [0]) + 1, 'section': (now[-1]['section'] if now else ''),
                       'label': '', 'url': ''}]
    i = next((j for j, r in enumerate(now) if r['key'] == t.get('row')), None)
    if i is None:
        raise dash.exceptions.PreventUpdate
    if t['type'] == 'sm-bl-del':
        return now[:i] + now[i + 1:]
    j = i - 1 if t['type'] == 'sm-bl-up' else i + 1
    if not 0 <= j < len(now):
        raise dash.exceptions.PreventUpdate
    now[i], now[j] = now[j], now[i]
    return now


@callback(
    Output('sm-bl-modal', 'is_open', allow_duplicate=True),
    Output('sm-brand-area', 'children'),
    Output('sm-toast', 'children', allow_duplicate=True),
    Output('sm-toast', 'is_open', allow_duplicate=True),
    Output('sm-msg-modal', 'is_open', allow_duplicate=True),
    Output('sm-msg-body', 'children', allow_duplicate=True),
    Input('sm-bl-save', 'n_clicks'),
    State('sm-bl-folder', 'value'),
    State('sm-bl-rows', 'data'),
    *_BL_STATES,
    State('session-admin-email', 'data'),
    State('session-admin-name', 'data'),
    prevent_initial_call=True,
)
def save_brand_links(n, folder, rows, *rest):
    """Saves the folder link and the links (Website Content › Admin links keeps the history; Undo last save is
    there). Every problem is listed in a window and nothing is saved until all are fixed."""
    if not n:
        raise dash.exceptions.PreventUpdate
    *values, email, name = rest
    keep = (no_update,) * 4
    if not admin_docs.may_edit_links():
        return (no_update,) + keep[:3] + (True, ui.problem_body("Not saved", intro=admin_docs.ask_links_text("these links")))
    problems, links = [], []
    folder = (folder or '').strip()
    if folder and not folder.startswith('https://'):
        problems.append(("Brand Library folder", "the link must start with https://", 'sm-bl-folder'))
    for i, r in enumerate(_bl_current(rows, values), 1):
        section, label, url = (' '.join(r[c].split()) for c in BL_COLS)
        if not (section or label or url):
            continue                                      # an empty row is left out
        if not label:
            problems.append((f"Link {i}", "type the name shown on the page", {'type': 'sm-bl', 'col': 'label', 'row': r['key']}))
        if not url:
            problems.append((f"Link {i}" + (f" ({label})" if label else ""), "paste the Google Drive link",
                             {'type': 'sm-bl', 'col': 'url', 'row': r['key']}))
        elif not url.startswith('https://'):
            problems.append((f"Link {i}" + (f" ({label})" if label else ""), "the link must start with https://",
                             {'type': 'sm-bl', 'col': 'url', 'row': r['key']}))
        links.append({'section': section or 'Other', 'label': label, 'url': url})
    if problems:
        return (no_update,) + keep[:3] + (True, ui.problem_body("The links were not saved", problems,
                                                               "Fix these, then choose Save links again:"))
    current = get_content('admin_links')
    current['drive_brand_url'] = folder
    current['brand_library'] = links
    from database.db_handler import get_account_by_email
    who = ((get_account_by_email(email) or {}).get('name') if email else None) or name or email or 'admin'
    if not save_content('admin_links', current, saved_by=who):
        return (no_update,) + keep[:3] + (True, ui.problem_body(
            "The links were not saved", intro="Check the database connection and try again."))
    s = site_settings()
    return False, _brand_area(s, True), f"Saved {len(links)} Brand Library link{'s' if len(links) != 1 else ''}.", True, \
        no_update, no_update


# /admin/social-media?tab=brand opens that tab (posts, captions, brand, drive)
@callback(Output('sm-tabs', 'active_tab'), Input('url', 'search'))
def tab_from_link(search):
    tab = (parse_qs((search or '').lstrip('?')).get('tab') or [''])[0]
    if tab not in ('posts', 'captions', 'brand', 'drive'):
        raise dash.exceptions.PreventUpdate
    return tab
