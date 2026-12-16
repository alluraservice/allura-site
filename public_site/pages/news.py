"""
News (A3, Dec 16): the public pages for the posts written in Admin › News (utils/news.py).

    /news                   every post on the website, newest first, as cards; ?category=Milestone filters
    /news/<slug>            one post

Only published posts whose publish date has come are shown (drafts, hidden and scheduled posts never appear).
Both pages end with the "Follow us for daily updates" band (Facebook and LinkedIn from Site settings), because
day-to-day updates are posted there and News is kept for the bigger stories.
latest_strip() is the "Latest news" row on Home: only posts ticked "Show on Home page", while the newest is recent
(see utils/news.py).
"""
from urllib.parse import parse_qs, quote

import dash
from dash import dcc, html

import site_ui as ui
from utils import news
from utils.site_content import settings as site_settings

dash.register_page(__name__, path='/news')

CAT_ICON = {"Announcement": "megaphone", "Project / Installation": "equipment_services", "Milestone": "star",
            "Event": "calendar"}


def fmt(d):
    return f"{d.strftime('%B')} {d.day}, {d.year}" if d else ''


def cover(post, cls="news-cover"):
    src = post.get('cover_image')
    if src:
        return html.Div(html.Img(src=ui.item_image_src(src), alt=""), className=cls)
    return html.Div(ui.icon(CAT_ICON.get(post.get('category'), 'megaphone')), className=f"{cls} is-empty")


def card(post):
    summary = post.get('summary') or news.plain(post.get('body'), 180)
    return dcc.Link([
        cover(post),
        html.Div([
            html.Div([html.Span(post['category'], className="news-cat"),
                      html.Span(fmt(post['publish_date']), className="news-date")], className="news-meta"),
            html.H3(post['title'], className="news-card-title"),
            html.P(summary, className="news-summary"),
            html.Span(ui.ic_after("Read more"), className="news-more"),
        ], className="news-card-body"),
    ], href=f"/news/{post['slug']}", className="news-card")


def follow_band():
    s = site_settings()
    links = [(s.get('facebook_url'), "facebook", "Allura Enterprise on Facebook", "Facebook"),
             (s.get('linkedin_url'), "linkedin", "Allura Enterprise on LinkedIn", "LinkedIn")]
    return html.Div([
        html.Div([
            html.P("Stay up to date", className="site-eyebrow light"),
            html.H2("Follow us for daily updates", className="news-follow-title"),
            html.P("Installations, events and day-to-day news are posted first on our official pages.",
                   className="news-follow-text"),
        ]),
        html.Div([html.A(ui.ic(label, icon_name), href=url, target="_blank", rel="noopener noreferrer",
                         className="btn-white", title=title)
                  for url, icon_name, title, label in links if url], className="news-follow-actions"),
    ], className="news-follow")


def latest_strip():
    """Home: the three newest posts ticked "Show on Home page" in Admin › News, or nothing when there are none or the
    newest of them is older than the setting allows."""
    try:
        posts = news.recent_posts(limit=3)
    except Exception as e:
        print(f"[news] latest strip: {e}")
        posts = []
    if not posts:
        return None
    return html.Div([
        ui.section_head("News", "Latest news", "Projects, milestones and announcements from Allura.", center=True),
        # Dec 17: the cards share the whole row (one post = one wide card, picture left, text right)
        html.Div([card(p) for p in posts], className=f"news-grid news-home-grid n-{len(posts)}"),
        html.Div(dcc.Link(ui.ic_after("See all news"), href="/news", className="a-btn a-btn-outline"),
                 className="text-center mt-3"),
    ], className="home-section news-home")


def layout(search=None, *args, **kwargs):
    q = parse_qs((search or '').lstrip('?'))
    category = (q.get('category') or [''])[0]
    if category not in news.CATEGORIES:
        category = ''
    posts = news.published(category or None)
    chips = [dcc.Link("All", href="/news", className="news-chip" + ("" if category else " active"))] + [
        dcc.Link(c, href=f"/news?category={quote(c)}", className="news-chip" + (" active" if c == category else ""))
        for c in news.CATEGORIES]
    if posts:
        body = html.Div([card(p) for p in posts], className="news-grid")
    else:
        body = html.Div([
            html.P(f"No {category.lower()} posts yet." if category else "No news yet.", className="mb-2 fs-5"),
            html.P(["See ", dcc.Link("all news", href="/news"), " or follow our pages below for daily updates."]
                   if category else "Follow our pages below for daily updates.", className="mb-0 small"),
        ], className="a-card catalog-empty")
    return html.Div([
        ui.page_header("News", "Projects, milestones, events and announcements from Allura Enterprise.",
                       crumbs=[("Home", "/home"), ("News", None)]),
        html.Div([
            html.Nav(chips, className="news-chips", **{'aria-label': "Filter news by category"}),
            html.P(f"{len(posts)} post{'s' if len(posts) != 1 else ''}", className="count news-count"),
            body,
            follow_band(),
        ], className="site-container"),
    ], className="site-shell")


def article_layout(slug):
    post = news.get_post(slug)
    if not post:
        from pages import not_found
        return not_found.layout(f"/news/{slug}", what="That news post")
    more = [p for p in news.published(limit=4) if p['id'] != post['id']][:3]
    return html.Div([
        ui.page_header(post['title'], f"{post['category']} · {fmt(post['publish_date'])}",
                       crumbs=[("Home", "/home"), ("News", "/news"), (post['category'], None)]),
        html.Div([
            html.Article([
                cover(post, "news-article-cover") if post.get('cover_image') else None,
                html.P(post['summary'], className="news-lead") if post.get('summary') else None,
                dcc.Markdown(post.get('body') or '', className="guide-doc news-body", link_target="_self"),
                html.Div(dcc.Link(ui.ic("All news", "arrow_left"), href="/news", className="a-btn a-btn-outline"),
                         className="mt-4"),
            ], className="a-card news-article"),
            html.Div([
                ui.section_head(None, "More news"),
                html.Div([card(p) for p in more], className="news-grid"),
            ], className="site-section") if more else None,
            follow_band(),
        ], className="site-container"),
    ], className="site-shell")
