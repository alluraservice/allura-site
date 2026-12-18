"""
Admin › News (A3, Dec 16): the posts shown on the public /news pages (utils/news.py, table news_articles).

    /admin/news                 every post with its state (On the website, Scheduled, Draft, Hidden), search,
                                and Edit / Hide or Show / Delete for each
    /admin/news/new             a new post
    /admin/news/<id>/edit       edit a post

The text is written in the same word-processor editor as Admin › Guides (assets/js/guide_editor.js; here its ids
start with "nw-"), and stored as Markdown (utils/guide_html.py). A post has a title, a category (Announcement,
Project / Installation, Milestone, Event), a cover photo, a short summary for the cards, a publish date and a
status: Draft (not on the website), Published (on the website from the publish date) or Hidden (taken down,
nothing deleted).

Only accounts with "Can manage news" (Accounts page) can add, change, hide or delete posts; everyone else can
read the list. The power is checked again on the server in every save callback, not only by hiding buttons.
The callbacks live here (pages.admin…), so the sign-in guard in utils/auth.py protects them.
"""
import re
from datetime import date

import dash
import dash_bootstrap_components as dbc
from dash import ALL, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
from utils import news
from utils.guide_html import html_to_md, md_to_html

dash.register_page(__name__, path='/admin/news')

CRUMBS = [ui.ADMIN_HOME, ("Website", "/admin/website")]
GUIDE = 'manual-13'
PICTURE_TYPES = 'image/png,image/jpeg,image/webp,image/gif'
STATE_CHIP = {"On the website": "chip-resolved", "Scheduled": "chip-new", "Draft": "chip-pending",
              "Hidden": "chip-inactive"}
# Word-processor buttons (the Guides set without tables and pictures: news is short text; the cover photo is separate)
COMMANDS = [
    [('h2', "Heading", 'heading_2', "Make the line a heading"),
     ('h3', "Sub-heading", 'heading_3', "Make the line a smaller heading"),
     ('p', "Normal text", 'note', "Make the line normal text again")],
    [('bold', "Bold", 'bold', "Bold (Ctrl+B)"), ('italic', "Italic", 'italic', "Italic (Ctrl+I)")],
    [('ul', "Bullets", 'list', "Bullet list"), ('ol', "Numbering", 'list_numbered', "Numbered list")],
    [('link', "Link", 'link', "Link the selected words to a web page")],
    [('undo', "Undo", 'undo', "Undo (Ctrl+Z)"), ('redo', "Redo", 'redo', "Redo")],
]


def _fmt(d):
    return f"{d.strftime('%b')} {d.day}, {d.year}" if d else '—'


def _who():
    from database.db_handler import get_account_by_email
    from utils.auth import current_email
    email = current_email()
    acc = get_account_by_email(email) or {}
    return acc.get('name') or email or 'admin'


def _note(can):
    if can:
        return html.Div([ui.icon("edit", cls="btn-i note-i"),
                         html.Div([html.B("You can manage news. "), "Add a post, or choose Edit on one below. A post is "
                                   "on the website only when it is Published and its date has come."], className="grow")],
                        className="edit-note is-editor")
    return html.Div([ui.icon("info", cls="btn-i note-i"), html.Div(news.ask_text(), className="grow")],
                    className="edit-note")


def _denied():
    return True, ui.problem_body("Not saved", intro="Your account can't manage news. " + news.ask_text())


# ---------------------------------------------------------------------
# List
# ---------------------------------------------------------------------
def _row(p, can):
    state = news.public_state(p)
    when = _fmt(p['publish_date'])
    if state == "Scheduled":
        when = f"From {when}"
    actions = None
    if can:
        hidden = p['status'] == 'hidden'
        # Drafts have no Hide / Show: they aren't on the website yet (publish them in Edit)
        actions = html.Div([
            dcc.Link(ui.ic("Edit", "edit"), href=f"/admin/news/{p['id']}/edit", className="a-btn a-btn-outline a-btn-sm"),
            None if p['status'] == 'draft' else
            html.Button(ui.ic("Show" if hidden else "Hide", "eye"), id={'type': 'nw-hide', 'index': p['id']}, n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm",
                        title=("Put it back on the website (as Published)" if hidden else
                               "Take it off the website; nothing is deleted")),
            html.Button(ui.icon("trash"), id={'type': 'nw-del', 'index': p['id']}, n_clicks=0,
                        className="a-btn a-btn-danger a-btn-sm a-btn-icon", **ui.named(f"Delete “{p['title']}”")),
        ], className="nw-actions")
    view = dcc.Link(ui.ic("View", "external_link"), href=f"/news/{p['slug']}", target="_blank",
                    className="a-link small") if state == "On the website" else None
    search = " ".join(str(x or '') for x in (p['title'], p['category'], state, p.get('summary'), when))
    return html.Div([
        html.Div([
            html.Div([html.Span(state, className=f"chip {STATE_CHIP.get(state, 'chip-pending')}"),
                      html.Span(p['category'], className="chip plain"),
                      html.Span("On Home page", className="chip plain", title="Shown in Latest news on the Home page")
                      if p.get('show_on_home') else None,
                      html.Span(when, className="acc-meta")],
                     className="nw-meta"),
            html.B(p['title'], className="nw-title"),
            html.Div(p.get('summary') or news.plain(p.get('body'), 140), className="nw-sum"),
            view,
        ], className="grow"),
        actions,
    ], className="nw-row", **ui.filter_item(search))


def layout(*args, **kwargs):
    can = news.may_manage()
    posts = news.all_posts()
    on_site = sum(1 for p in posts if news.public_state(p) == "On the website")
    actions = [dcc.Link(ui.ic("Add news post", "plus"), href="/admin/news/new", className="a-btn a-btn-light")] if can else []
    actions.append(dcc.Link(ui.ic("View News page", "external_link"), href="/news", target="_blank",
                            className="a-btn a-btn-light"))
    if posts:
        body = html.Div([_row(p, can) for p in posts] + [ui.filter_empty()], id='nw-list', className="nw-list")
    else:
        body = html.Div([html.P("No news posts yet.", className="mb-1 fw-bold"),
                         html.P("While there are none, the News link is hidden from the website's top bar.",
                                className="text-muted small mb-0")], className="a-card-body text-center")
    return html.Div([
        dcc.Store(id='nw-refresh', data=0),
        dcc.Store(id='nw-target'),
        ui.page_header("News", "Posts for the website's News page. The News link and the Home page's Latest news row "
                               "appear by themselves when there is something to show.",
                       crumbs=CRUMBS + [("News", None)], actions=actions, guide=GUIDE),
        html.Div([
            _note(can),
            html.Div([
                html.Div([html.Div(str(on_site), className="v"), html.Div("On the website", className="k")], className="nw-stat"),
                html.Div([html.Div(str(len(posts)), className="v"), html.Div("Posts in total", className="k")], className="nw-stat"),
                html.Div([html.Div(f"{news.months_setting()} months", className="v"),
                          html.Div(["Home shows Latest news for (", dcc.Link("change", href="/admin/website"), ")"],
                                   className="k")], className="nw-stat"),
            ], className="nw-stats"),
            html.Div(ui.search_box('#nw-list', "Title, category, state or date…", 'nw-search'), className="mb-3")
            if posts else None,
            html.Div(html.Div(body, id='nw-body'), className="a-card"),
            html.Div(id='nw-feedback'),
        ], className="admin-container"),
        ui.delete_modal('nw', "Delete news post?", confirm="Delete permanently"),
        ui.message_window('nw'),
    ], className="admin-shell")


@callback(
    Output('nw-delete-modal', 'is_open'),
    Output('nw-delete-text', 'children'),
    Output('nw-target', 'data'),
    Input({'type': 'nw-del', 'index': ALL}, 'n_clicks'),
    Input('nw-delete-cancel', 'n_clicks'),
    prevent_initial_call=True,
)
def ask_delete(_clicks, _cancel):
    if ctx.triggered_id == 'nw-delete-cancel':
        return False, no_update, None
    if not (ctx.triggered and ctx.triggered[0].get('value')) or not isinstance(ctx.triggered_id, dict):
        raise dash.exceptions.PreventUpdate
    p = news.get_by_id(ctx.triggered_id['index'])
    if not p:
        raise dash.exceptions.PreventUpdate
    return True, [html.B(p['title']), " and its cover photo will be removed permanently. To take it off the website "
                  "for now, choose Hide instead."], p['id']


@callback(
    Output('nw-delete-modal', 'is_open', allow_duplicate=True),
    Output('nw-msg-modal', 'is_open'),
    Output('nw-msg-body', 'children'),
    Output('nw-body', 'children'),
    Input('nw-delete-confirm', 'n_clicks'),
    State('nw-target', 'data'),
    running=ui.deleting_state('nw'),
    prevent_initial_call=True,
)
def do_delete(n, post_id):
    if not n or not post_id:
        raise dash.exceptions.PreventUpdate
    if not news.may_manage():
        return (False,) + _denied() + (no_update,)
    p = news.get_by_id(post_id)
    if not p or not news.delete_post(post_id):
        return False, True, ui.problem_body("Not deleted", intro="The post couldn't be deleted. It may already be gone, "
                                            "or the database couldn't be reached."), no_update
    return False, True, _done("Post deleted", [html.B(p['title']), " was deleted."]), _list_body()


def _done(title, text):
    return html.Div([html.Div("✓", className="done-tick"), html.H4(title, className="fw-bold mb-2"),
                     html.P(text, className="mb-0")], className="inquiry-done text-center")


def _list_body():
    can = news.may_manage()
    posts = news.all_posts()
    if not posts:
        return html.Div([html.P("No news posts yet.", className="mb-1 fw-bold")], className="a-card-body text-center")
    return html.Div([_row(p, can) for p in posts] + [ui.filter_empty()], id='nw-list', className="nw-list")


@callback(
    Output('nw-msg-modal', 'is_open', allow_duplicate=True),
    Output('nw-msg-body', 'children', allow_duplicate=True),
    Output('nw-body', 'children', allow_duplicate=True),
    Input({'type': 'nw-hide', 'index': ALL}, 'n_clicks'),
    prevent_initial_call=True,
)
def toggle_hidden(_clicks):
    if not (ctx.triggered and ctx.triggered[0].get('value')) or not isinstance(ctx.triggered_id, dict):
        raise dash.exceptions.PreventUpdate
    if not news.may_manage():
        return _denied() + (no_update,)
    p = news.get_by_id(ctx.triggered_id['index'])
    if not p:
        raise dash.exceptions.PreventUpdate
    hide = p['status'] != 'hidden'
    if not news.set_status(p['id'], 'hidden' if hide else 'published', _who()):
        return True, ui.problem_body("That didn't work", intro="Check the database connection and try again."), no_update
    if hide:
        msg = _done("Post hidden", [html.B(p['title']), " is no longer on the website. Nothing was deleted: choose "
                                    "Show to put it back."])
    else:
        later = p['publish_date'] > news.today_ph()
        msg = _done("Post shown", [html.B(p['title']), (f" will appear on the website on {_fmt(p['publish_date'])}."
                                                        if later else " is back on the website.")])
    return True, msg, _list_body()


ui.register_message_close('nw')


# ---------------------------------------------------------------------
# Editor
# ---------------------------------------------------------------------
def _field(label, component, for_id, help_text=None, cls=""):
    return html.Div([html.Label(label, htmlFor=for_id, className="a-label"), component,
                     html.Div(help_text, className="a-help") if help_text else None], className="form-field " + cls)


def _command_bar():
    return html.Div([
        html.Div([html.Button(ui.ic(label, icon_name), className="a-btn a-btn-outline a-btn-sm gd-cmd", n_clicks=0,
                              title=tip, **{'data-cmd': cmd}) for cmd, label, icon_name, tip in group],
                 className="gd-cmd-group")
        for group in COMMANDS], className="gd-cmdbar", role="toolbar", **{'aria-label': "Formatting"})


def _cover_view(url):
    if url:
        return html.Img(src=ui.item_image_src(url), alt="Cover photo", className="nw-cover-img")
    return html.Div([html.Div(ui.icon("image"), className="big"),
                     html.Div([html.B("Add a cover photo"), " (optional): click or drop a file here"]),
                     html.Div("JPG, PNG, WEBP or GIF, up to 8 MB. Landscape photos look best.", className="a-help m-0")])


def editor_layout(post_id=None, search=None):
    """post_id None: a new post. ?saved=1 (after Create post) shows that it was created."""
    if not news.may_manage():
        return html.Div([
            ui.page_header("News", crumbs=CRUMBS + [("News", "/admin/news"), ("Edit", None)], guide=GUIDE),
            html.Div(html.Div([html.P([html.B("You can read the news list, but not change it. "), news.ask_text()]),
                               dcc.Link(ui.ic("Back to News", "arrow_left"), href="/admin/news", className="a-btn a-btn-primary")],
                              className="a-card a-card-body"), className="admin-container"),
        ], className="admin-shell")
    p = news.get_by_id(post_id) if post_id else None
    if post_id and not p:
        return html.Div([
            ui.page_header("Post not found", crumbs=CRUMBS + [("News", "/admin/news"), ("Edit", None)]),
            html.Div(html.Div([html.P("That news post doesn't exist (any more)."),
                               dcc.Link(ui.ic("Back to News", "arrow_left"), href="/admin/news", className="a-btn a-btn-primary")],
                              className="a-card a-card-body"), className="admin-container"),
        ], className="admin-shell")
    is_new = p is None
    src = p or {'title': '', 'category': news.CATEGORIES[0], 'summary': '', 'body': '', 'cover_image': None,
                'publish_date': news.today_ph(), 'status': 'draft', 'show_on_home': False}

    details = html.Div([
        _field("Title", dbc.Input(id='nw-title', value=src['title'], className="a-input", maxLength=160),
               'nw-title', "Shown on the card and at the top of the post.", cls="wide"),
        _field("Category", ui.select(id='nw-category', value=src['category'],
                                     options=[{'label': c, 'value': c} for c in news.CATEGORIES]), 'nw-category'),
        _field("Publish date", dbc.Input(id='nw-date', type='date', value=str(src['publish_date']), className="a-input"),
               'nw-date', "A Published post appears on the website from this date (Philippine time)."),
        _field("Status", ui.select(id='nw-status', value=src['status'],
                                   options=[{'label': "Draft: not on the website yet", 'value': 'draft'},
                                            {'label': "Published: on the website", 'value': 'published'},
                                            {'label': "Hidden: taken off the website", 'value': 'hidden'}]), 'nw-status'),
        # Dec 17: Home's "Latest news" shows only posts with this switched on; the News page lists every published post
        _field("Home page", dbc.Switch(id='nw-home', value=bool(src.get('show_on_home')), label="Show on Home page",
                                       className="nw-home-switch"),
               'nw-home', "Also show this post in “Latest news” on the Home page (while it is Published). "
                          "It is always on the News page.", cls="wide"),
        _field("Summary", dbc.Textarea(id='nw-summary', value=src.get('summary') or '', className="a-input", rows=2,
                                       maxLength=300),
               'nw-summary', "One or two sentences for the news cards and search results (up to 300 characters).",
               cls="full"),
    ], className="gd-details nw-details")

    cover = html.Div([
        html.Div([html.H6("Cover photo"), html.Span("Optional", className="text-muted", style={'fontSize': '.78rem'})],
                 className="a-card-head"),
        html.Div([
            dcc.Upload(id='nw-cover-upload', children=html.Div(_cover_view(src.get('cover_image')), id='nw-cover-view'),
                       multiple=False, className="photo-drop nw-cover-drop",
                       className_active="photo-drop nw-cover-drop dragging", max_size=-1),
            html.Button(ui.ic("Remove photo", "trash"), id='nw-cover-remove', n_clicks=0,
                        className="a-btn a-btn-outline a-btn-sm mt-2",
                        style=None if src.get('cover_image') else {'display': 'none'}),
        ], className="a-card-body"),
    ], className="a-card mb-3")

    saved_when = p.get('updated_at') or p.get('created_at') if p else None
    status = html.Div([html.Span("Not saved yet." if is_new else
                                 "Last saved" + (f" {ui.fmt_date(saved_when, with_time=True)}" if saved_when else "")
                                 + (f" by {p['updated_by']}." if p.get('updated_by') else "."), id='nw-status-text'),
                       html.Span("Unsaved changes", id='nw-unsaved', className="chip chip-pending plain ms-2 gd-unsaved")],
                      className="text-muted small")
    toolbar = html.Div([
        status,
        html.Div([
            dcc.Link(ui.ic("Cancel", "close"), href="/admin/news", className="a-btn a-btn-outline a-btn-sm",
                     title="Leave without saving"),
            None if is_new else dcc.Link(ui.ic("View on website", "external_link"), href=f"/news/{p['slug']}",
                                         target="_blank", className="a-btn a-btn-outline a-btn-sm",
                                         title="Opens the post's page (only works while it is on the website)"),
            html.Button(ui.ic("Create post" if is_new else "Save changes", "save", label_id='nw-save-label'),
                        id='nw-save', n_clicks=0, className="a-btn a-btn-primary"),
        ], className="d-flex flex-wrap gap-2 align-items-center"),
    ], className="wc-toolbar")

    how_to = html.Div([ui.icon("info", cls="btn-i note-i"), html.Div([
        html.B("How to write: "), "click in the box below and type, as in Word or Google Docs. Select words and use the "
        "buttons above to format them. Nothing changes on the website until you choose ",
        html.B("Create post" if is_new else "Save changes"), " with the status set to Published."], className="grow")],
        className="edit-note is-editor gd-howto")

    return html.Div([
        dcc.Store(id='nw-id', data=p['id'] if p else None),
        dcc.Store(id='nw-cover', data=src.get('cover_image')),
        dcc.Store(id='nw-html'),
        dcc.Store(id='nw-html-init', data={'html': md_to_html(src.get('body') or ''), 'n': 1}),
        dcc.Store(id='nw-init-done'),
        dcc.Location(id='nw-go', refresh='callback-nav'),
        ui.page_header("New news post" if is_new else "Edit news post",
                       "Write it here; it looks the way it will on the website.",
                       crumbs=CRUMBS + [("News", "/admin/news"), ("New post" if is_new else "Edit", None)], guide=GUIDE),
        html.Div([
            html.Div([toolbar, _command_bar(), html.Div(id='nw-tip', className="gd-tip", role="status")],
                     className="wc-sticky gd-sticky"),
            ui.alert([html.B("Post created. "), {"On the website": "It is on the website now.",
                                                 "Scheduled": "It will appear on the website on its publish date."}
                      .get(news.public_state(p), "It is not on the website yet: set Status to Published and save "
                                                 "when it is ready.")], 'ok')
            if p and 'saved=1' in str(search or '') else None,
            html.Div([html.Div(html.Div(details, className="a-card-body"), className="a-card mb-3"), cover],
                     className="nw-top"),
            how_to,
            html.Article(html.Div(id='nw-visual', contentEditable='true', className="guide-doc news-body gd-visual nw-visual",
                                  spellCheck=True, role="textbox",
                                  **{'aria-multiline': 'true', 'aria-label': "News post text"}),
                         className="a-card guide-article gd-visual-card"),
        ], className="admin-container gd-shell"),
        ui.message_window('nwe'),
    ], className="admin-shell")


clientside_callback(
    """
    function(init) {
        var el = document.getElementById('nw-visual');
        if (!init || !el) { return window.dash_clientside.no_update; }
        el.innerHTML = init.html || '<p><br></p>';
        if (window.gdResetHistory) { window.gdResetHistory(); }
        return init.n;
    }
    """,
    Output('nw-init-done', 'data'),
    Input('nw-html-init', 'data'),
)


@callback(
    Output('nw-cover', 'data'),
    Output('nw-cover-view', 'children'),
    Output('nw-cover-remove', 'style'),
    Output('nwe-msg-modal', 'is_open', allow_duplicate=True),
    Output('nwe-msg-body', 'children', allow_duplicate=True),
    Input('nw-cover-upload', 'contents'),
    Input('nw-cover-remove', 'n_clicks'),
    State('nw-cover-upload', 'filename'),
    prevent_initial_call=True,
)
def set_cover(contents, _remove, filename):
    if ctx.triggered_id == 'nw-cover-remove':
        return None, _cover_view(None), {'display': 'none'}, no_update, no_update
    if not contents:
        raise dash.exceptions.PreventUpdate
    if not news.may_manage():
        return (no_update,) * 3 + _denied()
    from utils.media import process_upload, release_memory, validate_upload
    error = validate_upload(contents, filename or 'photo')
    if error:
        return no_update, no_update, no_update, True, ui.problem_body("Photo not added", intro=error)
    from database.db_handler import save_uploaded_image
    mime, blob, w, h = process_upload(contents)
    release_memory()
    image_id = save_uploaded_image(filename or 'news cover', mime, blob, w, h)
    if not image_id:
        return no_update, no_update, no_update, True, ui.problem_body("Photo not added",
                                                                      intro="It couldn't be saved. Please try again.")
    url = f"/media/{image_id}"
    return url, _cover_view(url), {}, no_update, no_update


@callback(
    Output('nwe-msg-modal', 'is_open', allow_duplicate=True),
    Output('nwe-msg-body', 'children', allow_duplicate=True),
    Output('nw-status-text', 'children'),
    Output('nw-go', 'href'),
    Output('nw-html', 'data', allow_duplicate=True),
    Input('nw-save', 'n_clicks'),
    State('nw-id', 'data'),
    State('nw-title', 'value'),
    State('nw-category', 'value'),
    State('nw-date', 'value'),
    State('nw-status', 'value'),
    State('nw-home', 'value'),
    State('nw-summary', 'value'),
    State('nw-cover', 'data'),
    State('nw-html', 'data'),
    State('nw-html-init', 'data'),
    running=[(Output('nw-save', 'disabled'), True, False)],          # no double save while it runs
    prevent_initial_call=True,
)
def save_post(n, post_id, title, category, pub_date, status, show_on_home, summary, cover, edited_html, init):
    if not n:
        raise dash.exceptions.PreventUpdate
    keep = (no_update,) * 3
    if not news.may_manage():                          # checked on the server, not just by hiding the button
        return _denied() + keep
    old = news.get_by_id(post_id) if post_id else None
    if edited_html is not None:
        body = html_to_md(edited_html)
    else:
        body = (old or {}).get('body') or html_to_md((init or {}).get('html') or '')
    problems = []
    title = ' '.join((title or '').split())
    if not title:
        problems.append(("Title", "fill it in.", 'nw-title'))
    if category not in news.CATEGORIES:
        problems.append(("Category", "choose one.", 'nw-category'))
    try:
        d = date.fromisoformat(str(pub_date or '').strip())
    except ValueError:
        d = None
        problems.append(("Publish date", "choose a date.", 'nw-date'))
    if status not in news.STATUS_LABEL:
        problems.append(("Status", "choose Draft, Published or Hidden.", 'nw-status'))
    if len(re.sub(r'\s+', '', news.plain(body))) < 20:
        problems.append(("Text", "write the post (at least a sentence).", 'nw-visual'))
    if problems:
        return True, ui.problem_body("Not saved", problems, "Please fix the following, then save again:"), no_update, \
            no_update, no_update
    fields = {'title': title, 'category': category, 'publish_date': d, 'status': status, 'show_on_home': bool(show_on_home),
              'summary': ' '.join((summary or '').split()) or None, 'cover_image': cover, 'body': body}
    who = _who()
    if not post_id:
        new_id = news.create_post(fields, who)
        if not new_id:
            return True, ui.problem_body("Not saved", intro="The post couldn't be created. Check the database "
                                                            "connection and try again."), no_update, no_update, no_update
        return no_update, no_update, no_update, f"/admin/news/{new_id}/edit?saved=1", no_update
    if not news.update_post(post_id, fields, who):
        return True, ui.problem_body("Not saved", intro="The changes couldn't be saved. Check the database connection "
                                                        "and try again."), no_update, no_update, no_update
    if old and old.get('cover_image') and old['cover_image'] != cover:
        from database.db_handler import delete_image_if_unused
        delete_image_if_unused(old['cover_image'])
    p = news.get_by_id(post_id)
    state = news.public_state(p)
    where = {"On the website": "It is on the website now.",
             "Scheduled": f"It will appear on the website on {_fmt(p['publish_date'])}.",
             "Draft": "It is a draft: not on the website.", "Hidden": "It is hidden: not on the website."}[state]
    return (True, _done("Saved", [html.B(p['title']), " was saved. ", where]),
            f"Last saved {ui.fmt_date(p.get('updated_at'), with_time=True)} by {who}.", no_update, None)


# After a save, the "Unsaved changes" mark goes away
clientside_callback(
    "function(s) { if (s && window.gdMarkSaved) { window.gdMarkSaved(); } return window.dash_clientside.no_update; }",
    Output('nw-init-done', 'data', allow_duplicate=True),
    Input('nw-status-text', 'children'),
    prevent_initial_call=True,
)

ui.register_message_close('nwe')
