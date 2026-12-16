"""
News (A3, Dec 16): posts written in Admin › News and shown on the public /news pages.

Table news_articles (database/admin_schema.py). A post is on the website only when its status is 'published' and
its publish date has come (Philippine date). Drafts and hidden posts are seen only in Admin › News.
The "News" link in the top bar is shown only while at least one post is on the website (has_published), and the
Home page shows its "Latest news" strip only if the newest post is less than N months old (recent_posts), where
N is the "news_recent_months" setting in Admin › Website Content › Site settings (6 by default).

Who may add, edit, hide or delete posts: active accounts with can_manage_news ("Can manage news" on the Accounts
page). may_manage() reads it fresh from the database on every call, like admin_docs.may_edit().
"""
import re
import time
import unicodedata
from datetime import date, timedelta

from database.db_handler import _run
from utils.ph_time import now_ph

CATEGORIES = ["Announcement", "Project / Installation", "Milestone", "Event"]
STATUSES = [('draft', "Draft"), ('published', "Published"), ('hidden', "Hidden")]
STATUS_LABEL = dict(STATUSES)
CACHE_SECONDS = 20          # the navbar asks on every page view; a new post shows within this many seconds

_COLS = """id, slug, title, category, cover_image, summary, body, publish_date, status, show_on_home,
           created_at, created_by, updated_at, updated_by"""
_cache = {}


def today_ph():
    return now_ph().date()


def _clear_cache():
    _cache.clear()


# ---------------------------------------------------------------------------------------------- permission
def may_manage(email=None):
    """True if the signed-in account (or the given email) is active and has "Can manage news"."""
    if email is None:
        from utils.auth import current_email
        email = current_email()
    if not email:
        return False
    row = _run("""SELECT COALESCE(can_manage_news, FALSE) AS ok, COALESCE(status, 'Active') AS status
                    FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;""", [email], fetch='one')
    return bool(row and row['ok'] and row['status'] == 'Active')


def managers():
    rows = _run("""SELECT name, email FROM accounts WHERE COALESCE(can_manage_news, FALSE)
                     AND COALESCE(status, 'Active') = 'Active' ORDER BY name;""") or []
    return [r['name'] or r['email'] for r in rows]


def ask_text():
    names = managers()
    if not names:
        return "To post news, ask an account manager to give someone the “Can manage news” power."
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
    return f"To post or change news, ask {who} (they can manage news)."


# ---------------------------------------------------------------------------------------------- reading
def _public_where():
    return "status = 'published' AND publish_date <= %s"


def published(category=None, limit=None, home_only=False):
    """Posts on the website, newest first (optionally one category; home_only: only those ticked "Show on Home page")."""
    sql = f"SELECT {_COLS} FROM news_articles WHERE {_public_where()}"
    params = [today_ph()]
    if home_only:
        sql += " AND show_on_home"
    if category:
        sql += " AND category = %s"
        params.append(category)
    sql += " ORDER BY publish_date DESC, id DESC"
    if limit:
        sql += " LIMIT %s"
        params.append(int(limit))
    return _run(sql + ";", params) or []


def has_published():
    """Is at least one post on the website? Cached briefly: the navbar asks on every page view."""
    hit = _cache.get('has')
    if hit and time.time() - hit[0] < CACHE_SECONDS:
        return hit[1]
    n = _run(f"SELECT COUNT(*) FROM news_articles WHERE {_public_where()};", [today_ph()], fetch='scalar') or 0
    _cache['has'] = (time.time(), n > 0)
    return n > 0


def months_setting():
    from utils.site_content import settings
    try:
        n = int(str(settings().get('news_recent_months') or 6).strip())
    except ValueError:
        n = 6
    return max(1, min(n, 36))


def months_ago(months, today=None):
    """The date `months` calendar months before today (end-of-month safe)."""
    today = today or today_ph()
    y, m = today.year, today.month - months
    while m <= 0:
        m += 12
        y -= 1
    for d in (today.day, 30, 29, 28):
        try:
            return date(y, m, d)
        except ValueError:
            continue
    return today - timedelta(days=30 * months)


def recent_posts(limit=3):
    """For the Home strip: the newest published posts ticked "Show on Home page" (Dec 17), but only if the newest of
    them is within the last N months (else [])."""
    posts = published(limit=limit, home_only=True)
    if not posts or posts[0]['publish_date'] < months_ago(months_setting()):
        return []
    return posts


def get_post(slug, public=True):
    if public:
        return _run(f"SELECT {_COLS} FROM news_articles WHERE slug = %s AND {_public_where()};",
                    [slug, today_ph()], fetch='one')
    return _run(f"SELECT {_COLS} FROM news_articles WHERE slug = %s;", [slug], fetch='one')


def get_by_id(post_id):
    return _run(f"SELECT {_COLS} FROM news_articles WHERE id = %s;", [post_id], fetch='one')


def all_posts():
    """Every post, for Admin › News (newest date first)."""
    return _run(f"SELECT {_COLS} FROM news_articles ORDER BY publish_date DESC, id DESC;") or []


def public_state(post):
    """What visitors see, in words: 'On the website', 'Scheduled for 3 Jan 2027', 'Draft', 'Hidden'."""
    if post['status'] == 'published':
        return "On the website" if post['publish_date'] <= today_ph() else "Scheduled"
    return STATUS_LABEL.get(post['status'], post['status'])


# ---------------------------------------------------------------------------------------------- saving
def slugify(text):
    t = unicodedata.normalize('NFKD', str(text or '')).encode('ascii', 'ignore').decode().lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return (t[:80].rstrip('-') or 'post')


def unique_slug(title, exclude_id=None):
    base = slugify(title)
    slug, n = base, 2
    while _run("SELECT 1 FROM news_articles WHERE slug = %s AND id <> %s;", [slug, exclude_id or -1], fetch='scalar'):
        slug = f"{base}-{n}"
        n += 1
    return slug


def create_post(fields, who):
    slug = unique_slug(fields['title'])
    new_id = _run(f"""INSERT INTO news_articles (slug, title, category, cover_image, summary, body, publish_date, status,
                                                show_on_home, created_by, updated_at, updated_by)
                      VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s) RETURNING id;""",
                  [slug, fields['title'], fields['category'], fields.get('cover_image'), fields.get('summary'),
                   fields.get('body') or '', fields['publish_date'], fields['status'], bool(fields.get('show_on_home')),
                   who, who],
                  fetch='scalar', commit=True)
    _clear_cache()
    return new_id


def update_post(post_id, fields, who):
    """The address (slug) stays the same after the title changes, so links already shared keep working."""
    ok = _run("""UPDATE news_articles SET title = %s, category = %s, cover_image = %s, summary = %s, body = %s,
                        publish_date = %s, status = %s, show_on_home = %s, updated_at = NOW(), updated_by = %s
                    WHERE id = %s;""",
              [fields['title'], fields['category'], fields.get('cover_image'), fields.get('summary'),
               fields.get('body') or '', fields['publish_date'], fields['status'], bool(fields.get('show_on_home')),
               who, post_id],
              fetch='none', commit=True)
    _clear_cache()
    return bool(ok)


def set_status(post_id, status, who):
    ok = _run("UPDATE news_articles SET status = %s, updated_at = NOW(), updated_by = %s WHERE id = %s;",
              [status, who, post_id], fetch='none', commit=True)
    _clear_cache()
    return bool(ok)


def delete_post(post_id):
    post = get_by_id(post_id)
    ok = _run("DELETE FROM news_articles WHERE id = %s;", [post_id], fetch='none', commit=True)
    if ok and post and post.get('cover_image'):
        from database.db_handler import delete_image_if_unused
        delete_image_if_unused(post['cover_image'])
    _clear_cache()
    return bool(ok)


def plain(md, limit=None):
    """Post text without Markdown marks (for search and summaries)."""
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', md or '')
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'[#*_|>`\\]+|:?-{3,}:?', ' ', t)
    t = ' '.join(t.split())
    return t[:limit] if limit else t
