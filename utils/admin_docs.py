"""
Editable guides: the SOPs, the User Manual, Start Here and the Social Media Plan (Dec 8 item 09).

Each guide is one row of the `admin_docs` table (database/admin_schema.py): its title, number, owner, how often
it is used, a short summary and the guide text in Markdown. Every save also goes into `admin_docs_history`, so
an edit can be undone or an older version restored from Admin › Guides › Edit › History.

Where the guides come from
- public_site/guides/ (written by scripts/build_guides.py from the Google Drive export) fills the table: any
  guide the table doesn't have yet is added on app start. After that the database is the master copy; a later
  build never overwrites a guide that is already in the table.
- If the database can't be reached, the pages fall back to those files (read-only).

Who can edit
- Only active accounts with the "Can edit SOPs and manuals" power (accounts.can_edit_admin_content).
  may_edit() checks the signed-in session on the server, so every save checks it, not just the buttons.

"On this page" and links to a section (/admin/guides/manual-4#s-4-3) use heading ids made by outline(), with
the same rule as scripts/build_guides.py, so links written before the guides moved here keep working.
"""
import json
import os
import re

from database.db_handler import _run

GUIDES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'public_site', 'guides'))
GROUP_ORDER = {'sop': 0, 'manual': 1, 'other': 2}
GROUP_NAMES = {'sop': "SOP", 'manual': "User Manual chapter", 'other': "Other guide"}
FIELDS = ('title', 'number', 'owner', 'often', 'summary', 'body')
_COLS = "slug, grp, title, number, owner, often, summary, body, position, hidden, updated_at, updated_by"


# ---------------------------------------------------------------------------------------------- reading
def _from_files():
    """The guides as built into public_site/guides/ (used only when the database can't be read)."""
    try:
        pages = json.load(open(os.path.join(GUIDES_DIR, 'pages.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return []
    out = []
    for n, p in enumerate(pages):
        path = os.path.join(GUIDES_DIR, 'content', f"{p['slug']}.md")
        if not os.path.isfile(path):
            continue
        out.append({'slug': p['slug'], 'grp': p['group'], 'title': p['title'], 'number': p.get('number'),
                    'owner': p.get('owner'), 'often': p.get('often'), 'summary': p.get('summary'),
                    'body': open(path, encoding='utf-8').read(), 'position': (n + 1) * 10, 'hidden': False,
                    'updated_at': None, 'updated_by': None, 'from_files': True})
    return out


def list_docs(include_hidden=False):
    """Every guide, SOPs first, then the User Manual, then the others, each in its saved order."""
    rows = _run(f"SELECT {_COLS} FROM admin_docs;")
    rows = [dict(r) for r in rows] if rows else _from_files()
    if not include_hidden:
        rows = [r for r in rows if not r.get('hidden')]
    return sorted(rows, key=lambda r: (GROUP_ORDER.get(r['grp'], 9), r.get('position') or 0, r['slug']))


def get_doc(slug):
    row = _run(f"SELECT {_COLS} FROM admin_docs WHERE slug = %s;", [slug], fetch='one')
    if row:
        return dict(row)
    if _run("SELECT 1 FROM admin_docs LIMIT 1;", fetch='scalar'):
        return None                       # the table works; the guide just doesn't exist
    return next((p for p in _from_files() if p['slug'] == slug), None)


def label(doc):
    return f"{doc['number']}: {doc['title']}" if doc.get('number') else doc['title']


# ---------------------------------------------------------------------------------------------- headings
def _plain(text):
    """Heading text without Markdown marks: '**4\\. Inquiries**' -> '4. Inquiries' (as in build_guides.py)."""
    text = re.sub(r'\\(.)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    return ' '.join(text.replace('**', '').replace('↗', '').split())


def _slugify(text):
    return re.sub(r'[^a-z0-9]+', '-', _plain(text).lower()).strip('-')[:60] or 'section'


def outline(md):
    """(sections, anchors): sections = the level-2 headings for "On this page" [{'id', 'title'}];
    anchors = one id per heading (levels 1-4) in order, which the page gives to the headings in the browser.
    Numbered headings get s-<number> ('4.3 Filters' -> s-4-3), others h-<words>."""
    used, sections, anchors, fenced = set(), [], [], False
    for line in str(md or '').split('\n'):
        if line.lstrip().startswith('```'):
            fenced = not fenced
            continue
        m = None if fenced else re.match(r'^(#{1,4})\s+(.*)$', line)
        if not m:
            continue
        title = _plain(m.group(2))
        num = re.match(r'^(\d+(?:\.\d+)*)\.?\s', title + ' ')
        anchor = ('s-' + num.group(1).replace('.', '-')) if num else 'h-' + _slugify(title)
        base, i = anchor, 2
        while anchor in used:
            anchor, i = f'{base}-{i}', i + 1
        used.add(anchor)
        if len(m.group(1)) == 2:
            sections.append({'id': anchor, 'title': title})
        anchors.append(anchor)
    return sections, anchors


# ---------------------------------------------------------------------------------------------- SOP links
_SKIP = re.compile(r'!?\[[^\]]*\]\([^)]*\)|`[^`]*`|<[^>]+>|https?://\S+')
_SOP = re.compile(r'(?<![\w/#-])SOP-(\d{2})(?![\w-])')


def link_sops(md, slugs, current=None):
    """Turns a plain "SOP-03" typed in a guide into a link to that SOP's page (the build did this for the text
    that came from Drive). Text that is already a link, code, a web address or a heading is left alone, and so is
    the guide's own number (SOP-03 on the SOP-03 page)."""
    def sub(text):
        return _SOP.sub(lambda m: f"[SOP-{m.group(1)}](/admin/guides/sop-{m.group(1)})"
                        if f"sop-{m.group(1)}" in slugs and f"sop-{m.group(1)}" != current else m.group(0), text)
    out, fenced = [], False
    for line in str(md or '').split('\n'):
        if line.lstrip().startswith('```'):
            fenced = not fenced
        if fenced or re.match(r'^\s{0,3}#', line) or 'SOP-' not in line:
            out.append(line)
            continue
        parts, pos = [], 0
        for m in _SKIP.finditer(line):
            parts += [sub(line[pos:m.start()]), m.group(0)]
            pos = m.end()
        out.append(''.join(parts) + sub(line[pos:]))
    return '\n'.join(out)


# ---------------------------------------------------------------------------------------------- permission
def may_edit(email=None):
    """True if the signed-in account (or the given email) may edit the guides (SOPs, manuals): an active account
    with can_edit_admin_content. The Drive and Brand Library links have their own power since Dec 17
    (may_edit_links). Read fresh from the database on every call, so removing the power takes effect
    at once. Without an email it uses the signed session cookie, which the browser can't change."""
    if email is None:
        from utils.auth import current_email
        email = current_email()
    if not email:
        return False
    row = _run("""SELECT COALESCE(can_edit_admin_content, FALSE) AS ok, COALESCE(status, 'Active') AS status
                    FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;""", [email], fetch='one')
    return bool(row and row['ok'] and row['status'] == 'Active')


def may_edit_links(email=None):
    """Dec 17: True if the signed-in account (or the given email) may edit the Brand Library links, Social media files
    and Google Drive folder links: an active account with can_edit_drive_links ("Can edit Drive and Brand Library
    links" on the Accounts page). Read fresh on every call, like may_edit."""
    if email is None:
        from utils.auth import current_email
        email = current_email()
    if not email:
        return False
    row = _run("""SELECT COALESCE(can_edit_drive_links, FALSE) AS ok, COALESCE(status, 'Active') AS status
                    FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;""", [email], fetch='one')
    return bool(row and row['ok'] and row['status'] == 'Active')


def editors(column='can_edit_admin_content'):
    from database.db_handler import get_content_editors
    return get_content_editors(column)


def ask_text(what="this guide"):
    """'To change this guide, ask Ana Cruz or Ben Reyes.' for people who can't edit."""
    names = editors()
    if not names:
        return f"To change {what}, ask an account manager to give someone the “Can edit SOPs and manuals” power."
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
    return f"To change {what}, ask {who} (they can edit SOPs and manuals)."


def ask_links_text(what="these links"):
    """Dec 17: the same note for the Drive and Brand Library links."""
    names = editors('can_edit_drive_links')
    if not names:
        return (f"To change {what}, ask an account manager to give someone the “Can edit Drive and Brand Library "
                "links” power.")
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
    return f"To change {what}, ask {who} (they can edit the Drive and Brand Library links)."


# ---------------------------------------------------------------------------------------------- saving
def _snapshot(slug, action, by):
    _run("""INSERT INTO admin_docs_history (slug, action, title, number, owner, often, summary, body, hidden, saved_by)
            SELECT slug, %s, title, number, owner, often, summary, body, hidden, %s FROM admin_docs WHERE slug = %s;""",
         [action, by, slug], fetch='none', commit=True)


def _keep_original(slug):
    """Before the first change to a guide, its original text goes into the history, so it can be restored."""
    if not _run("SELECT 1 FROM admin_docs_history WHERE slug = %s LIMIT 1;", [slug], fetch='scalar'):
        _run("""INSERT INTO admin_docs_history (slug, action, title, number, owner, often, summary, body, hidden,
                                                saved_by, saved_at)
                SELECT slug, 'original', title, number, owner, often, summary, body, hidden,
                       COALESCE(updated_by, 'system'), COALESCE(updated_at, created_at) FROM admin_docs WHERE slug = %s;""",
             [slug], fetch='none', commit=True)


def _clean(fields):
    out = {k: (str(fields.get(k) or '').strip() or None) for k in FIELDS if k != 'body'}
    out['body'] = str(fields.get('body') or '').replace('\r\n', '\n').rstrip() + '\n'
    return out


def save_doc(slug, fields, by):
    """Saves a guide's details and text and keeps a copy in the history. Returns True on success."""
    _keep_original(slug)
    f = _clean(fields)
    ok = _run("""UPDATE admin_docs SET title = %s, number = %s, owner = %s, often = %s, summary = %s, body = %s,
                        updated_at = NOW(), updated_by = %s WHERE slug = %s;""",
              [f['title'], f['number'], f['owner'], f['often'], f['summary'], f['body'], by, slug],
              fetch='none', commit=True)
    if ok:
        _snapshot(slug, 'edit', by)
    return bool(ok)


def new_slug(grp, number, title):
    """sop-16 / manual-13 from the number, else the title in lower case with dashes; made unique."""
    digits = re.findall(r'\d+', number or '')
    if grp == 'sop' and digits:
        base = f"sop-{int(digits[0]):02d}"
    elif grp == 'manual' and digits:
        base = f"manual-{int(digits[0])}"
    else:
        base = _slugify(title)[:60]
    slug, n = base, 2
    while _run("SELECT 1 FROM admin_docs WHERE slug = %s;", [slug], fetch='scalar'):
        slug, n = f"{base}-{n}", n + 1
    return slug


def next_number(grp):
    """The number a new guide in this group would get: 'SOP-16', 'Chapter 13' (None for other guides)."""
    nums = [int(d) for r in list_docs(include_hidden=True) if r['grp'] == grp
            for d in re.findall(r'\d+', r.get('number') or '')[:1]]
    n = max(nums or [0]) + 1
    return {'sop': f"SOP-{n:02d}", 'manual': f"Chapter {n}"}.get(grp)


def create_doc(grp, fields, by):
    """Adds a guide at the end of its group. Returns its slug, or None if it couldn't be saved."""
    f = _clean(fields)
    slug = new_slug(grp, f['number'], f['title'])
    pos = _run("SELECT COALESCE(MAX(position), 0) + 10 FROM admin_docs;", fetch='scalar') or 10
    ok = _run("""INSERT INTO admin_docs (slug, grp, title, number, owner, often, summary, body, position,
                                         updated_at, updated_by) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s);""",
              [slug, grp, f['title'], f['number'], f['owner'], f['often'], f['summary'], f['body'], pos, by],
              fetch='none', commit=True)
    if not ok:
        return None
    _snapshot(slug, 'create', by)
    return slug


def set_hidden(slug, hidden, by):
    """Hides a guide from the lists and its page (nothing is deleted), or shows it again."""
    _keep_original(slug)
    ok = _run("UPDATE admin_docs SET hidden = %s, updated_at = NOW(), updated_by = %s WHERE slug = %s;",
              [bool(hidden), by, slug], fetch='none', commit=True)
    if ok:
        _snapshot(slug, 'hide' if hidden else 'show', by)
    return bool(ok)


def history(slug, limit=40):
    return _run("""SELECT id, action, title, number, saved_by, saved_at, length(body) AS size
                     FROM admin_docs_history WHERE slug = %s ORDER BY id DESC LIMIT %s;""", [slug, limit]) or []


def get_version(slug, version_id):
    return _run("""SELECT id, action, title, number, owner, often, summary, body, saved_by, saved_at
                     FROM admin_docs_history WHERE slug = %s AND id = %s;""", [slug, version_id], fetch='one')


def restore_version(slug, version_id, by):
    """Puts an older version's details and text back (as a new save, so this can be undone too)."""
    v = get_version(slug, version_id)
    if not v:
        return False
    ok = _run("""UPDATE admin_docs SET title = %s, number = %s, owner = %s, often = %s, summary = %s, body = %s,
                        updated_at = NOW(), updated_by = %s WHERE slug = %s;""",
              [v['title'], v['number'], v['owner'], v['often'], v['summary'], v['body'], by, slug],
              fetch='none', commit=True)
    if ok:
        _snapshot(slug, 'restore', by)
    return bool(ok)
