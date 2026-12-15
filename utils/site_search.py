"""
Website search (A1, Dec 16): what the search box in the top bar finds, shown on /search?q=...

Results come in groups:
    Products    every visible item: its name, category, sub-group (modality) and description
    Services    the service areas and the rest of the Services page text
    Site pages  Home, About Us and Contact Us, including all the text edited in Admin › Website Content
    News        published news posts (only when there are any)

Matching ignores letter case and finds parts of words ("ultra" finds "Ultrasound"). With several words, a result
must contain all of them, anywhere in its text ("ct philips" finds a Philips CT). Results whose name matches come
first. Nothing here writes to the database.
"""
import re

from database.db_handler import _run
from utils.site_content import get_content, settings

SKIP_KEYS = {'photo', 'image', 'icon', 'url', 'map_url', 'answers'}     # file names and links aren't text to search


def _words(q):
    return [w for w in re.split(r'\s+', (q or '').lower().strip()) if w][:8]


def _flatten(value, out=None):
    """Every piece of text in a content section (nested lists and dicts), skipping links and file names."""
    out = [] if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in SKIP_KEYS and not str(k).endswith(('_url', '_photo', '_image')):
                _flatten(v, out)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _flatten(v, out)
    elif isinstance(value, str) and value.strip():
        out.append(value.strip())
    return out


def matches(words, *texts):
    hay = ' '.join(str(t or '') for t in texts).lower()
    return all(w in hay for w in words)


def snippet(text, words, width=170):
    """A short piece of text around the first match, with "…" where it was cut."""
    text = ' '.join(str(text or '').split())
    if not text:
        return ''
    low = text.lower()
    pos = min([p for p in (low.find(w) for w in words) if p >= 0] or [0])
    start = max(0, pos - width // 3)
    if start:
        sp = text.find(' ', start)
        start = sp + 1 if 0 <= sp < pos else start
    end = min(len(text), start + width)
    if end < len(text):
        sp = text.rfind(' ', start, end)
        end = sp if sp > pos else end
    return ('…' if start else '') + text[start:end] + ('…' if end < len(text) else '')


def _rank(words, name, phrase):
    name = str(name or '').lower()
    if phrase and phrase in name:
        return 0 if name.startswith(phrase) else 1
    return 2 if all(w in name for w in words) else 3


def _products(words, phrase):
    rows = _run("""
        SELECT i.id, i.name, COALESCE(i.description, '') AS description,
               COALESCE(m.name, '') AS modality, COALESCE(c.name, '') AS category
          FROM items i
          LEFT JOIN modalities m ON m.id = i.modality_id
          LEFT JOIN categories c ON c.id = m.category_id
         WHERE COALESCE(i.is_active, TRUE)
         ORDER BY i.name;""") or []
    out = []
    for r in rows:
        if matches(words, r['name'], r['category'], r['modality'], r['description']):
            where = " › ".join(x for x in (r['category'], r['modality']) if x)
            out.append({'title': r['name'], 'href': f"/product-details?id={r['id']}", 'where': where,
                        'text': snippet(r['description'], words) if matches(words, r['description']) else
                        (r['description'][:170] + ('…' if len(r['description']) > 170 else '')),
                        'rank': _rank(words, r['name'], phrase)})
    return sorted(out, key=lambda x: (x['rank'], x['title'].lower()))


def _services(words, phrase):
    c = get_content('services')
    out = []
    for a in c.get('areas') or []:
        text = ' '.join(_flatten({k: v for k, v in a.items() if k != 'title'}))
        if matches(words, a.get('title'), text):
            out.append({'title': a.get('title') or "Service", 'href': "/services", 'where': "Services",
                        'text': snippet(text, words), 'rank': _rank(words, a.get('title'), phrase)})
    rest = ' '.join(_flatten({k: v for k, v in c.items() if k != 'areas'}))
    if not out and matches(words, "Services", rest):
        out.append({'title': "Services", 'href': "/services", 'where': "Services page",
                    'text': snippet(rest, words), 'rank': _rank(words, "Services", phrase)})
    return sorted(out, key=lambda x: x['rank'])


def _pages(words, phrase):
    s = settings()
    contact = [s.get('head_office_label'), s.get('head_office'), s.get('main_office_label'), s.get('main_office'),
               s.get('phone'), s.get('email'), s.get('location_short'), "inquiry form office address map phone email",
               s.get('office_hours'), s.get('footer_text')]
    pages = [("Home", "/home", ' '.join(_flatten(get_content('home')))),
             ("About Us", "/about_us", ' '.join(_flatten(get_content('about')))),
             ("Contact Us", "/contact_us", ' '.join(str(x) for x in contact if x))]
    out = []
    for title, href, text in pages:
        if matches(words, title, text):
            out.append({'title': title, 'href': href, 'where': "Page", 'text': snippet(text, words),
                        'rank': _rank(words, title, phrase)})
    return sorted(out, key=lambda x: x['rank'])


def _news(words, phrase):
    try:
        from utils import news
        posts = news.published()
    except Exception:
        return []
    out = []
    for p in posts:
        body = news.plain(p.get('body'))
        if matches(words, p['title'], p['category'], p.get('summary'), body):
            out.append({'title': p['title'], 'href': f"/news/{p['slug']}",
                        'where': f"News · {p['category']}",
                        'text': snippet(' '.join(x for x in (p.get('summary'), body) if x), words),
                        'rank': _rank(words, p['title'], phrase)})
    return sorted(out, key=lambda x: x['rank'])


def search(q):
    """{'Products': [...], 'Services': [...], 'Site pages': [...], 'News': [...]} for the query (empty groups dropped)."""
    words = _words(q)
    if not words:
        return {}
    phrase = ' '.join(words)
    groups = [("Products", _products), ("Services", _services), ("Site pages", _pages), ("News", _news)]
    out = {}
    for name, fn in groups:
        try:
            found = fn(words, phrase)
        except Exception as e:
            print(f"[search] {name}: {e}")
            found = []
        if found:
            out[name] = found
    return out
