"""
Guides: SOPs, User Manual, Start Here and the Social Media Plan (admin sidebar › Help). UAT D-19, Dec 8 item 09.

    /admin/guides                 index of every guide (SOPs and User Manual tabs)
    /admin/guides/<slug>          one SOP or manual chapter (e.g. sop-03, manual-4), with Print / PDF and Download as Word
    /admin/guides/<slug>/edit     the editor (accounts with "Can edit SOPs, manuals and links" only)
    /admin/guides/new/sop         a new SOP (or /new/manual: a User Manual chapter), same accounts

The guides are stored in the database (utils/admin_docs.py, tables admin_docs and admin_docs_history), so the
admin site is the master copy: staff with the edit power change them here, and every save is kept in the history
(Edit › History shows, and can restore, any earlier version). Everyone else reads them, with a note saying whom to
ask. The edit power is checked again on the server in every save callback, not only by hiding the buttons.

The text is Markdown. The editor has buttons for headings, bold, italic, lists, links, tables and pictures, and a
live preview, so nobody needs to know Markdown. A plain "SOP-03" in the text is shown as a link to that SOP.
Pictures added in the editor go into uploaded_images (/media/<id>); the original screenshots stay in
public_site/guides/images and are served by /guides-img/... to signed-in admins only.
Print / PDF prints just the document, on A4 by default (Letter or Legal can be chosen).
Download as Word (/guides-docx/<slug>.docx, utils/guide_docx.py) gives an editable copy, e.g. for Google Drive.
"""
import re
from urllib.parse import parse_qs

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update
from flask import Response, abort, request, send_from_directory

import admin_ui as ui
from utils import admin_docs as docs
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/admin/guides')

IMG_DIR = docs.GUIDES_DIR + '/images'
# The Guides page has two tabs (C-02). The 'other' guides (Start Here, Social Media Plan) are listed on the
# Social Media & Drive page instead.
GROUPS = [('sop', "SOPs", "Standard operating procedures: what to do, who does it and when."),
          ('manual', "User Manual", "Screen-by-screen how-to, with annotated screenshots.")]
TAB_OF = {'sop': 'sops', 'manual': 'manual'}
GROUP_OF_TAB = {v: k for k, v in TAB_OF.items()}
SOCIAL_PAGE = ("Social Media & Drive", "/admin/social-media")
CRUMBS = [ui.ADMIN_HOME, ("Help", "/admin/guides")]


def register_guides_routes(server):
    """Screenshots and Word downloads for the guides: signed-in admins only (the /assets folder is public)."""
    from utils.auth import current_email

    @server.route('/guides-img/<path:filename>')
    def guides_image(filename):
        if not current_email():
            abort(403)
        resp = send_from_directory(IMG_DIR, filename, max_age=3600)
        resp.headers['Cache-Control'] = 'private, max-age=3600'
        return resp

    @server.route('/guides-docx/<slug>.docx')
    def guides_docx(slug):
        if not current_email():
            abort(403)
        doc = docs.get_doc(slug)
        if not doc or (doc.get('hidden') and not docs.may_edit()):
            abort(404)
        from utils.guide_docx import guide_docx
        data = guide_docx(doc, _body(doc), base_url=request.host_url)
        name = re.sub(r'[^A-Za-z0-9 ._-]+', '', docs.label(doc)).strip()[:90] or slug
        return Response(data, headers={
            'Content-Type': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'Content-Disposition': f'attachment; filename="Allura {name}.docx"',
            'Cache-Control': 'private, no-store'})


def _body(doc):
    """The guide text as shown: a plain "SOP-03" becomes a link to that SOP."""
    slugs = {d['slug'] for d in docs.list_docs()}
    return docs.link_sops(doc.get('body') or '', slugs, current=doc['slug'])


def _plain(md, limit=6000):
    """Page text for the search box: Markdown marks, links and images removed."""
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', md or '')
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'[#*_|>`\\]+|:?-{3,}:?', ' ', t)
    return ' '.join(t.split())[:limit]


def _meta(doc):
    return " · ".join(x for x in (f"Owner: {doc['owner']}" if doc.get('owner') else None, doc.get('often')) if x) \
        or doc.get('summary') or ''


def _saved_text(doc):
    if not doc.get('updated_at') or (doc.get('updated_by') or 'system') == 'system':
        return "Not changed since the guides were published."
    return f"Last saved {ui.fmt_date(doc['updated_at'], with_time=True)} by {doc['updated_by']}."


def _edit_note(can_edit, doc=None, what="this guide"):
    """Item 09 on-page note: editors see that the content can be edited (with the Edit button); everyone else
    sees whom to ask."""
    if can_edit:
        text = [html.B("You can edit " + ("this guide. " if doc else "these guides. ")),
                _saved_text(doc) if doc else "Open a guide and choose Edit, or add a new one."]
        action = dcc.Link(ui.ic("Edit guide", "edit"), href=f"/admin/guides/{doc['slug']}/edit",
                          className="a-btn a-btn-primary a-btn-sm") if doc else None
        return html.Div([ui.icon("edit", cls="btn-i note-i"), html.Div(text, className="grow"), action],
                        className="edit-note is-editor")
    return html.Div([ui.icon("info", cls="btn-i note-i"), html.Div(docs.ask_text(what), className="grow")],
                    className="edit-note")


def _not_found(text="That guide doesn't exist (any more)."):
    return html.Div([
        ui.page_header("Guide not found", crumbs=CRUMBS + [("Guides", None)]),
        html.Div(html.Div([html.P(text),
                           dcc.Link(ui.ic("Back to guides", "arrow_left"), href='/admin/guides', className="a-btn a-btn-primary")],
                          className="a-card a-card-body"), className="admin-container"),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# Index
# ---------------------------------------------------------------------
def _row(p):
    meta = _meta(p)
    search = " ".join(x for x in (p.get('number'), p['title'], meta, _plain(p.get('body'))) if x)
    return html.A([
        html.Span((p.get('number') or '').replace('Chapter ', 'Ch. ') or '•', className="guide-no"),
        html.Div([html.Div([p['title'], html.Span("Hidden", className="chip chip-inactive plain ms-2")
                            if p.get('hidden') else None], className="guide-t"),
                  html.Div(meta, className="guide-m") if meta else None], style={'minWidth': 0}),
    ], href=f"/admin/guides/{p['slug']}", className="guide-row" + (" is-hidden" if p.get('hidden') else ""),
        **ui.filter_item(search))


def layout(*args, **kwargs):
    can_edit = docs.may_edit()
    pages = docs.list_docs(include_hidden=can_edit)
    s = site_settings()
    if not pages:
        body = ui.alert("The guides couldn't be loaded. Check the database connection and try again.", 'warn')
    else:
        # C-02: one tab per kind of guide, in the Website Content tab style; the search filters the open tab
        body = html.Div([
            html.Div(ui.search_box('#guide-lists', "Title, SOP number, owner or any word in a guide…", 'guide-search'),
                     className="list-search"),
            html.Div([
                dbc.Tabs([
                    dbc.Tab(html.Div([
                        html.Div(sub, className="text-muted mb-2", style={'fontSize': '.84rem'}),
                        html.Div(html.Div([_row(p) for p in pages if p['grp'] == key], className="guide-list"),
                                 className="a-card", **ui.filter_group()),
                    ], className="pt-3"), label=title, tab_id=TAB_OF[key])
                    for key, title, sub in GROUPS
                ], id='guide-tabs', active_tab='sops', className="wc-tabs"),
                ui.filter_empty(),
            ], id='guide-lists'),
        ])
    drive = s.get('drive_sops_url')
    actions = []
    if can_edit:
        actions.append(dcc.Link(ui.ic("New guide", "plus"), id='guide-new-link', href='/admin/guides/new/sop',
                                className="a-btn a-btn-light"))
    if drive:
        actions.append(html.A(ui.ic("Open Drive folder", "external_link"), href=drive, target='_blank', rel='noopener',
                              className="a-btn a-btn-light"))
    return html.Div([
        ui.page_header("Guides", "The SOPs and the User Manual for the website team. Open one, or print it as a PDF.",
                       crumbs=CRUMBS + [("Guides", None)], actions=actions or None),
        html.Div([
            html.P("The standard operating procedures and the screen-by-screen User Manual for running the Allura "
                   "website. Open a guide to read it, print it as a PDF or download it as a Word file.",
                   className="text-muted mb-3"),
            _edit_note(can_edit, what="a guide"),
            body,
        ], className="admin-container", style={'maxWidth': '1000px'}),
    ], className="admin-shell")


# "New guide" adds to the tab that is open
@callback(Output('guide-new-link', 'href'), Input('guide-tabs', 'active_tab'), prevent_initial_call=True)
def new_link_for_tab(tab):
    return f"/admin/guides/new/{GROUP_OF_TAB.get(tab, 'sop')}"


# /admin/guides?tab=manual opens the User Manual tab (breadcrumbs and Back on a manual chapter link there)
@callback(Output('guide-tabs', 'active_tab'), Input('url', 'search'))
def tab_from_link(search):
    tab = (parse_qs((search or '').lstrip('?')).get('tab') or [''])[0]
    if tab not in TAB_OF.values():
        raise dash.exceptions.PreventUpdate
    return tab


# ---------------------------------------------------------------------
# One guide page
# ---------------------------------------------------------------------
def _crumbs_back(doc):
    if doc['grp'] == 'other':           # Start Here, Social Media Plan: listed on Social Media & Drive
        return ([ui.ADMIN_HOME, ("Website", "/admin/website"), SOCIAL_PAGE, (doc['title'], None)],
                (f"Back to {SOCIAL_PAGE[0]}", SOCIAL_PAGE[1]))
    tab_href = f"/admin/guides?tab={TAB_OF.get(doc['grp'], 'sops')}"
    return (CRUMBS + [("Guides", tab_href), (doc.get('number') or doc['title'], None)], ("Back to guides", tab_href))


def page_layout(path):
    """/admin/guides/<slug>, /admin/guides/<slug>/edit and /admin/guides/new/<sop|manual> (routed from index.py)."""
    parts = [p for p in str(path or '').split('/') if p]
    if parts and parts[0] == 'new' and len(parts) <= 2:
        return editor_layout(None, parts[1] if len(parts) == 2 else 'sop')
    if len(parts) == 2 and parts[1] == 'edit':
        return editor_layout(parts[0])
    if len(parts) != 1:
        return _not_found()
    slug = parts[0]
    can_edit = docs.may_edit()
    doc = docs.get_doc(slug)
    if not doc or (doc.get('hidden') and not can_edit):
        return _not_found()

    same = [p for p in docs.list_docs() if p['grp'] == doc['grp']]
    i = next((n for n, p in enumerate(same) if p['slug'] == slug), None)
    prev_p = same[i - 1] if i is not None and i > 0 else None
    next_p = same[i + 1] if i is not None and i + 1 < len(same) else None
    subtitle = _meta(doc)
    crumbs, back = _crumbs_back(doc)
    body = _body(doc)
    sections, anchors = docs.outline(body)

    actions = [
        ui.labeled("Paper size", ui.select(id='guide-paper', value='A4', style={'width': '130px'},
                   options=[{'label': 'A4', 'value': 'A4'}, {'label': 'Letter', 'value': 'letter'},
                            {'label': 'Legal', 'value': 'legal'}]), for_id='guide-paper', on_green=True),
        html.Button(ui.ic("Print / PDF", "print"), id='guide-print', n_clicks=0, className="a-btn a-btn-light",
                    title="Print this guide, or choose “Save as PDF” in the print window"),
        html.A(ui.ic("Download as Word", "download"), href=f"/guides-docx/{slug}.docx", className="a-btn a-btn-light",
               title="An editable Word copy of this guide (.docx)"),
        dcc.Link(ui.ic(back[0], "arrow_left"), href=back[1], className="a-btn a-btn-light"),
    ]
    toc = html.Nav([
        html.Div("On this page", className="a-section-title"),
        *[html.A(sec['title'], href=f"#{sec['id']}", className="guide-toc-link") for sec in sections],
    ], className="guide-toc") if sections else None

    pager = html.Div([
        dcc.Link(ui.ic(docs.label(prev_p), "arrow_left"), href=f"/admin/guides/{prev_p['slug']}", className="guide-pg prev") if prev_p else html.Span(),
        dcc.Link(ui.ic_after(docs.label(next_p), "arrow_right"), href=f"/admin/guides/{next_p['slug']}", className="guide-pg next") if next_p else html.Span(),
    ], className="guide-pager")

    hidden_note = ui.alert([html.B("This guide is hidden. "), "Only people who can edit guides see it. To show it "
                            "again, choose Edit guide › Show guide."], 'warn') if doc.get('hidden') else None
    return html.Div([
        dcc.Store(id='guide-print-done'),
        dcc.Store(id='guide-scroll-done'),
        dcc.Store(id='guide-anchors', data=anchors),
        ui.page_header(docs.label(doc), subtitle, crumbs=crumbs, actions=actions),
        html.Div([
            html.Div([html.Div(className="guide-toc-space") if toc else None,
                      html.Div([hidden_note, _edit_note(can_edit, doc)])],
                     className="guide-layout guide-note-row no-print"),
            html.Div([
                toc,
                html.Article([
                    # Shown only on paper: the guide's name at the top of the first page
                    html.Div([html.Div("Allura Enterprise · Website guides", className="gp-k"),
                              html.H1(docs.label(doc)), html.Div(subtitle, className="gp-s") if subtitle else None],
                             className="guide-print-head"),
                    dcc.Markdown(body, className="guide-doc"),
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

# Once the Markdown is drawn: give each heading its id (from admin_docs.outline, in order) so "On this page" and
# links like /admin/guides/manual-4#s-4-3 work, then scroll to the section named in the address. The
# screenshots above it load afterwards and push it down, so it scrolls again as each one finishes loading.
clientside_callback(
    """
    function(anchors) {
        var tries = 0;
        var go = function() {
            var hs = document.querySelectorAll('.guide-article .guide-doc h1, .guide-article .guide-doc h2, ' +
                                               '.guide-article .guide-doc h3, .guide-article .guide-doc h4');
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


# ---------------------------------------------------------------------
# Editor (item 09)
# ---------------------------------------------------------------------
TOOLS = [  # (icon, accessible name, what the button inserts; see assets/js/guide_editor.js)
    ('heading_2', "Section heading", 'h2'), ('heading_3', "Sub-heading", 'h3'), ('bold', "Bold", 'bold'),
    ('italic', "Italic", 'italic'), ('list', "Bullet list", 'ul'), ('list_numbered', "Numbered list", 'ol'),
    ('link', "Link", 'link'), ('table', "Table", 'table'),
]
GROUP_CHOICES = [{'label': "SOP", 'value': 'sop'}, {'label': "User Manual chapter", 'value': 'manual'}]


def _field(label, component, for_id, help_text=None, cls=""):
    return html.Div([html.Label(label, htmlFor=for_id, className="a-label"), component,
                     html.Div(help_text, className="a-help") if help_text else None], className="form-field " + cls)


def _new_body(grp, number, title):
    head = f"# {number}  {title}" if number else f"# {title}"
    if grp == 'sop':
        return (f"{head}\n\n| **SOP no.** | {number or ''} |\n|---|---|\n| **Owner** |  |\n| **How often** |  |\n\n"
                "## 1. Purpose\n\nWhat this procedure is for.\n\n## 2. Scope\n\nWhat it covers.\n\n"
                "## 3. Procedure\n\n| Step | Action |\n|---|---|\n| 1 |  |\n| 2 |  |\n")
    n = (re.findall(r'\d+', number or '') or ['1'])[0]
    return f"# {n}. {title}\n\nWhat this chapter covers.\n\n## {n}.1 First section\n\nText.\n"


def editor_layout(slug, new_group='sop'):
    """The edit page. slug=None: a new guide of kind new_group ('sop' or 'manual'), with a starting outline."""
    if not docs.may_edit():
        return html.Div([
            ui.page_header("Edit guide", crumbs=CRUMBS + [("Guides", "/admin/guides"), ("Edit", None)]),
            html.Div(html.Div([
                html.P([html.B("You can read the guides, but not change them. "), docs.ask_text("a guide")]),
                dcc.Link(ui.ic("Back to guides", "arrow_left"), href=f"/admin/guides/{slug}" if slug else '/admin/guides',
                         className="a-btn a-btn-primary")], className="a-card a-card-body"), className="admin-container"),
        ], className="admin-shell")

    doc = docs.get_doc(slug) if slug else None
    if slug and (not doc or doc.get('from_files')):
        return _not_found("That guide can't be edited: it doesn't exist, or the database can't be reached.")
    is_new, doc_start = doc is None, None
    if is_new:
        grp = new_group if new_group in ('sop', 'manual') else 'sop'
        number = docs.next_number(grp)
        doc_start = {'grp': grp, 'number': number, 'title': '', 'body': _new_body(grp, number, "New guide title")}
    title = "New guide" if is_new else f"Edit {docs.label(doc)}"
    back = ('/admin/guides' if is_new else f"/admin/guides/{slug}")

    tools = [html.Button(ui.icon(name), className="a-btn a-btn-outline a-btn-sm a-btn-icon gd-tool", n_clicks=0,
                         **{'data-md': md}, **ui.named(label)) for name, label, md in TOOLS]
    tools.append(dcc.Upload(html.Button(ui.icon("image"), className="a-btn a-btn-outline a-btn-sm a-btn-icon",
                                        **ui.named("Insert picture")),
                            id='gd-pic', accept='image/png,image/jpeg,image/webp,image/gif', multiple=False,
                            className="gd-upload"))

    details = html.Div([
        # Only a new guide chooses its kind; the field stays in the page (hidden) so its callbacks always have it
        html.Div(_field("Kind of guide", ui.select(id='gd-group', value=(doc or doc_start)['grp'], options=GROUP_CHOICES),
                        'gd-group', "SOPs and User Manual chapters each have their own tab on the Guides page."),
                 style=None if is_new else {'display': 'none'}),
        _field("Title", dbc.Input(id='gd-title', value=(doc or {}).get('title', ''), className="a-input", maxLength=160),
               'gd-title', cls="wide"),
        _field("Number", dbc.Input(id='gd-number', value=(doc or doc_start).get('number') or '', className="a-input", maxLength=30),
               'gd-number', "e.g. SOP-16 or Chapter 13. Leave empty for an introduction page."),
        _field("Owner", dbc.Input(id='gd-owner', value=(doc or {}).get('owner') or '', className="a-input", maxLength=120),
               'gd-owner', "Shown under the title, e.g. Website Administrator."),
        _field("How often", dbc.Input(id='gd-often', value=(doc or {}).get('often') or '', className="a-input", maxLength=120),
               'gd-often', "Shown under the title, e.g. Every working day."),
        _field("Summary", dbc.Input(id='gd-summary', value=(doc or {}).get('summary') or '', className="a-input", maxLength=240),
               'gd-summary', "Shown in the list when there is no owner or how-often.", cls="wide"),
    ], className="gd-details")

    status = html.Div(_saved_text(doc) if doc else "Not saved yet.", id='gd-status', className="text-muted small")
    hide_btn = None if is_new else html.Button(
        ui.ic("Show guide" if doc.get('hidden') else "Hide guide", "eye", label_id='gd-hide-label'),
        id='gd-hide', n_clicks=0, className="a-btn a-btn-outline a-btn-sm",
        title="A hidden guide is not deleted: it leaves the lists and its page until it is shown again.")
    toolbar = html.Div([
        status,
        html.Div([
            dcc.Link(ui.ic("Cancel", "close"), href=back, className="a-btn a-btn-outline a-btn-sm"),
            hide_btn,
            None if is_new else html.Button(ui.ic("History", "restore"), id='gd-history-open', n_clicks=0,
                                            className="a-btn a-btn-outline a-btn-sm"),
            html.Button(ui.ic("Create guide" if is_new else "Save changes", "save"), id='gd-save', n_clicks=0,
                        className="a-btn a-btn-primary"),
        ], className="d-flex flex-wrap gap-2 align-items-center"),
    ], className="wc-toolbar")

    history_modal = dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Earlier versions", className="fw-bold"), close_button=True),
        dbc.ModalBody([
            html.P("Every save is kept. Restoring a version puts its text back as a new save, so it can be undone "
                   "the same way.", className="text-muted small"),
            html.Div(id='gd-history-list'),
            html.Div(id='gd-version-view'),
        ]),
    ], id='gd-history-modal', is_open=False, size='lg', scrollable=True, centered=True, className="a-modal")

    return html.Div([
        dcc.Store(id='gd-slug', data=slug),
        dcc.Store(id='gd-insert'),
        dcc.Store(id='gd-insert-done'),
        dcc.Store(id='gd-history-refresh', data=0),
        dcc.Location(id='gd-go', refresh='callback-nav'),      # moves to the new guide's page
        ui.page_header(title, "Change the text, then check it in the preview, which shows how the guide will look.",
                       crumbs=CRUMBS + [("Guides", "/admin/guides"),
                                        (docs.label(doc) if doc else "New guide", back if doc else None)]
                              + ([("Edit", None)] if doc else [])),
        html.Div([
            html.Div([toolbar, html.Div(id='gd-feedback')], className="wc-sticky"),
            html.Div(details, className="a-card a-card-body mb-3"),
            html.Div([
                html.Div([
                    html.Div([html.Label("Guide text", htmlFor='gd-body', className="a-label mb-0"),
                              html.Div(tools, className="gd-tools", role="toolbar", **{'aria-label': "Formatting"})],
                             className="gd-pane-head"),
                    dcc.Textarea(id='gd-body', value=(doc or doc_start).get('body', ''), className="a-input gd-text",
                                 spellCheck=True),
                    html.Div(["Select text, then use the buttons above: section heading, sub-heading, bold, italic, "
                              "lists, link, table or picture. A plain SOP number (e.g. SOP-03) becomes a link "
                              "to that SOP by itself."], className="a-help"),
                ], className="gd-pane"),
                html.Div([
                    html.Div(html.Span("Preview", className="a-label mb-0"), className="gd-pane-head"),
                    html.Div(dcc.Markdown(id='gd-preview', className="guide-doc"), className="gd-preview"),
                ], className="gd-pane"),
            ], className="gd-split"),
        ], className="admin-container gd-shell"),
        history_modal,
        ui.message_window('gd'),
    ], className="admin-shell")


@callback(
    Output('gd-number', 'value', allow_duplicate=True), Output('gd-body', 'value', allow_duplicate=True),
    Input('gd-group', 'value'), State('gd-slug', 'data'), State('gd-body', 'value'), State('gd-title', 'value'),
    prevent_initial_call=True,
)
def new_guide_kind(grp, slug, body, title):
    """Changing the kind of a new guide gives the matching number and outline (only while the text is untouched)."""
    if slug or not ctx.triggered_id:
        raise dash.exceptions.PreventUpdate
    untouched = any(body == _new_body(g, docs.next_number(g), "New guide title") for g in ('sop', 'manual'))
    number = docs.next_number(grp)
    return number, (_new_body(grp, number, (title or '').strip() or "New guide title") if untouched else no_update)


# Live preview (in the browser, so typing stays quick)
clientside_callback("function(v) { return v || ''; }", Output('gd-preview', 'children'), Input('gd-body', 'value'))

# A picture uploaded on the server comes back as Markdown, inserted where the cursor is
clientside_callback(
    """
    function(data) {
        if (!data || !data.text || !window.gdInsert) { return window.dash_clientside.no_update; }
        window.gdInsert(data.text);
        return data.n;
    }
    """,
    Output('gd-insert-done', 'data'),
    Input('gd-insert', 'data'),
    prevent_initial_call=True,
)


def _who():
    from database.db_handler import get_account_by_email
    from utils.auth import current_email
    email = current_email()
    acc = get_account_by_email(email) or {}
    return acc.get('name') or email or 'admin'


def _denied():
    return True, ui.problem_body("Not saved", intro="Your account can't edit guides. " + docs.ask_text("a guide"))


@callback(
    Output('gd-insert', 'data'),
    Output('gd-msg-modal', 'is_open', allow_duplicate=True),
    Output('gd-msg-body', 'children', allow_duplicate=True),
    Input('gd-pic', 'contents'),
    State('gd-pic', 'filename'),
    State('gd-insert', 'data'),
    prevent_initial_call=True,
)
def insert_picture(contents, filename, last):
    if not contents:
        raise dash.exceptions.PreventUpdate
    if not docs.may_edit():
        return (no_update,) + _denied()
    from database.db_handler import save_uploaded_image
    from utils.media import process_upload, validate_upload
    error = validate_upload(contents, filename or 'picture')
    if error:
        return no_update, True, ui.problem_body("Picture not added", intro=error)
    mime, blob, w, h = process_upload(contents)
    image_id = save_uploaded_image(filename or 'guide picture', mime, blob, w, h)
    if not image_id:
        return no_update, True, ui.problem_body("Picture not added", intro="It couldn't be saved. Please try another file.")
    alt = re.sub(r'[\[\]()]+', '', (filename or 'Picture').rsplit('.', 1)[0]).replace('_', ' ').strip() or 'Picture'
    return {'text': f"\n![{alt}](/media/{image_id})\n", 'n': ((last or {}).get('n') or 0) + 1}, no_update, no_update


@callback(
    Output('gd-feedback', 'children'),
    Output('gd-status', 'children'),
    Output('gd-go', 'href'),
    Output('gd-msg-modal', 'is_open', allow_duplicate=True),
    Output('gd-msg-body', 'children', allow_duplicate=True),
    Output('gd-history-refresh', 'data'),
    Input('gd-save', 'n_clicks'),
    State('gd-slug', 'data'),
    State('gd-group', 'value'),
    State('gd-title', 'value'),
    State('gd-number', 'value'),
    State('gd-owner', 'value'),
    State('gd-often', 'value'),
    State('gd-summary', 'value'),
    State('gd-body', 'value'),
    State('gd-history-refresh', 'data'),
    prevent_initial_call=True,
)
def save_guide(n, slug, grp, title, number, owner, often, summary, body, refresh):
    if not n:
        raise dash.exceptions.PreventUpdate
    if not docs.may_edit():                                # checked on the server, not just by hiding the button
        return (no_update, no_update, no_update) + _denied() + (no_update,)
    problems = []
    if not (title or '').strip():
        problems.append(("Title", "fill it in."))
    if len((body or '').strip()) < 10:
        problems.append(("Guide text", "write the guide's text (it is empty)."))
    if problems:
        return no_update, no_update, no_update, True, ui.problem_body("Not saved", problems,
                                                                      "Please fix the following, then save again:"), no_update
    fields = {'title': title, 'number': number, 'owner': owner, 'often': often, 'summary': summary, 'body': body}
    who = _who()
    if not slug:
        new = docs.create_doc(grp if grp in ('sop', 'manual') else 'sop', fields, who)
        if not new:
            return (ui.alert("The guide couldn't be created. Check the database connection and try again.", 'err'),
                    no_update, no_update, no_update, no_update, no_update)
        return no_update, no_update, f"/admin/guides/{new}", no_update, no_update, no_update
    if not docs.save_doc(slug, fields, who):
        return (ui.alert("The changes couldn't be saved. Check the database connection and try again.", 'err'),
                no_update, no_update, no_update, no_update, no_update)
    return (ui.alert([html.B("Saved. "), "Everyone now sees the new version. ",
                      dcc.Link("View guide", href=f"/admin/guides/{slug}")], 'ok'),
            _saved_text(docs.get_doc(slug)), no_update, no_update, no_update, (refresh or 0) + 1)


@callback(
    Output('gd-hide-label', 'children'),
    Output('gd-feedback', 'children', allow_duplicate=True),
    Output('gd-msg-modal', 'is_open', allow_duplicate=True),
    Output('gd-msg-body', 'children', allow_duplicate=True),
    Input('gd-hide', 'n_clicks'),
    State('gd-slug', 'data'),
    prevent_initial_call=True,
)
def toggle_hidden(n, slug):
    if not n or not slug:
        raise dash.exceptions.PreventUpdate
    if not docs.may_edit():
        return (no_update, no_update) + _denied()
    doc = docs.get_doc(slug)
    if not doc:
        raise dash.exceptions.PreventUpdate
    hide = not doc.get('hidden')
    if not docs.set_hidden(slug, hide, _who()):
        return no_update, ui.alert("That didn't work. Check the database connection and try again.", 'err'), no_update, no_update
    msg = ("Hidden. The guide is no longer listed and only people who can edit guides can open it. Nothing was deleted."
           if hide else "Shown again. The guide is back in the list for everyone.")
    return ("Show guide" if hide else "Hide guide"), ui.alert(msg, 'ok'), no_update, no_update


# ---------- History
def _when(v):
    return ui.fmt_date(v['saved_at'], with_time=True) if v.get('saved_at') else ''


ACTION_TEXT = {'original': "Original version", 'edit': "Saved", 'create': "Created", 'hide': "Hidden",
               'show': "Shown again", 'restore': "Restored an earlier version"}


@callback(
    Output('gd-history-modal', 'is_open'),
    Output('gd-history-list', 'children'),
    Output('gd-version-view', 'children'),
    Input('gd-history-open', 'n_clicks'),
    Input('gd-history-refresh', 'data'),
    State('gd-slug', 'data'),
    State('gd-history-modal', 'is_open'),
    prevent_initial_call=True,
)
def show_history(n, _refresh, slug, is_open):
    if not slug or (ctx.triggered_id == 'gd-history-open' and not n):
        raise dash.exceptions.PreventUpdate
    rows = docs.history(slug)
    if not rows:
        listing = html.P("No changes yet: this is the original version.", className="mb-0")
    else:
        listing = html.Div([html.Div([
            html.Div([html.Div(ACTION_TEXT.get(v['action'], v['action'].title()), className="fw-semibold"),
                      html.Div(f"{_when(v)} · {v.get('saved_by') or 'system'}", className="text-muted small")],
                     className="grow"),
            html.Button(ui.ic("View", "eye"), id={'type': 'gd-ver-view', 'id': v['id']}, n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm"),
            html.Button(ui.ic("Restore", "restore"), id={'type': 'gd-ver-restore', 'id': v['id']}, n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm") if i else html.Span("Current", className="chip chip-resolved plain"),
        ], className="gd-ver") for i, v in enumerate(rows)], className="gd-vers")
    opening = ctx.triggered_id == 'gd-history-open'
    return (True if opening else is_open), listing, (None if opening else no_update)


@callback(
    Output('gd-version-view', 'children', allow_duplicate=True),
    Input({'type': 'gd-ver-view', 'id': ALL}, 'n_clicks'),
    State('gd-slug', 'data'),
    prevent_initial_call=True,
)
def view_version(clicks, slug):
    if not ctx.triggered_id or not any(clicks or []):
        raise dash.exceptions.PreventUpdate
    v = docs.get_version(slug, ctx.triggered_id['id'])
    if not v:
        raise dash.exceptions.PreventUpdate
    return html.Div([
        html.Div(f"{ACTION_TEXT.get(v['action'], v['action'])} · {_when(v)} · {v.get('saved_by') or 'system'}",
                 className="a-section-title mt-3"),
        html.Div(dcc.Markdown(v['body'] or '', className="guide-doc"), className="gd-version-preview"),
    ])


@callback(
    Output('gd-title', 'value'), Output('gd-number', 'value', allow_duplicate=True), Output('gd-owner', 'value'),
    Output('gd-often', 'value'), Output('gd-summary', 'value'), Output('gd-body', 'value', allow_duplicate=True),
    Output('gd-status', 'children', allow_duplicate=True),
    Output('gd-feedback', 'children', allow_duplicate=True),
    Output('gd-history-modal', 'is_open', allow_duplicate=True),
    Output('gd-msg-modal', 'is_open', allow_duplicate=True),
    Output('gd-msg-body', 'children', allow_duplicate=True),
    Input({'type': 'gd-ver-restore', 'id': ALL}, 'n_clicks'),
    State('gd-slug', 'data'),
    prevent_initial_call=True,
)
def restore_version(clicks, slug):
    if not ctx.triggered_id or not any(clicks or []):
        raise dash.exceptions.PreventUpdate
    if not docs.may_edit():
        return (no_update,) * 9 + _denied()
    if not docs.restore_version(slug, ctx.triggered_id['id'], _who()):
        return (no_update,) * 7 + (ui.alert("That version couldn't be restored. Try again.", 'err'), False, no_update, no_update)
    d = docs.get_doc(slug)
    return (d['title'], d.get('number') or '', d.get('owner') or '', d.get('often') or '', d.get('summary') or '',
            d['body'], _saved_text(d),
            ui.alert([html.B("Restored. "), "Everyone now sees that version. To go back, open History and restore "
                      "the version before it."], 'ok'), False, no_update, no_update)


ui.register_message_close('gd')
