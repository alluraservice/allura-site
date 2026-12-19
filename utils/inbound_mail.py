"""
Customer replies by email go into the inquiry's conversation (D19-05, Dec 19).

How it works
- Emails to the customer (replies and the "we received your inquiry" email) carry the inquiry's reference number
  (e.g. ALR-2612-00029) in the subject, and their Reply-To holds the staff member's own email plus the website's
  mailbox (INBOUND_ADDRESS). So when the customer presses Reply, the staff member gets it as usual and the website
  gets a copy.
- Every few minutes the website reads that mailbox (IMAP, read-only: nothing is marked read, moved or deleted, so
  people who also use the mailbox see it unchanged). A new email whose subject has a reference number, or that
  comes from the email address of an open inquiry, is added to that inquiry's conversation as "replied by email",
  with its attached files (up to 10 MB each). The text quoted from earlier emails is left out.
- Everyone involved in the inquiry gets an email with a button to open it (utils/notify.customer_reply).
- Each email is read once: its Message-ID is kept in the inbound_emails table.

Switched on by environment variables on Render (off when IMAP_HOST is empty):
  IMAP_HOST        e.g. imap.gmail.com
  IMAP_PORT        default 993 (SSL)
  IMAP_USER        default SMTP_USER
  IMAP_PASSWORD    default SMTP_PASSWORD
  IMAP_FOLDER      default INBOX
  INBOUND_ADDRESS  the mailbox's email address, added to Reply-To; default IMAP_USER
  INBOUND_MINUTES  how often to look, default 3
"""
import email
import imaplib
import os
import re
import threading
import time
from datetime import datetime, timedelta
from email import policy
from email.utils import getaddresses, parseaddr

REF_RE = re.compile(r"\bALR-\d{4}-\d{5}\b", re.I)
MAX_FILE = 10 * 1024 * 1024
LOCK_KEY = 190519            # one reader at a time, even with several workers
_started = False


def settings():
    host = (os.environ.get('IMAP_HOST') or '').strip()
    user = os.environ.get('IMAP_USER') or os.environ.get('SMTP_USER') or ''
    return {'host': host, 'port': int(os.environ.get('IMAP_PORT') or 993), 'user': user,
            'password': os.environ.get('IMAP_PASSWORD') or os.environ.get('SMTP_PASSWORD') or '',
            'folder': os.environ.get('IMAP_FOLDER') or 'INBOX',
            'address': (os.environ.get('INBOUND_ADDRESS') or user or '').strip(),
            'minutes': max(1, int(os.environ.get('INBOUND_MINUTES') or 3))}


def is_on():
    s = settings()
    return bool(s['host'] and s['user'] and s['password'])


def reply_address():
    """The website's mailbox, added to Reply-To of customer emails (None when reading replies is off)."""
    return settings()['address'] if is_on() else None


# ---------------------------------------------------------------------------------------------- reading one email
_QUOTE_START = [re.compile(p, re.I | re.M) for p in (
    r"^\s*On .{0,200}wrote:\s*$",                       # Gmail / Apple Mail
    r"^\s*-{2,}\s*Original Message\s*-{2,}",              # Outlook
    r"^\s*_{10,}\s*$",                                    # Outlook web line
    r"^\s*From:\s.+\n\s*(Sent|Date):\s",                  # Outlook header block
    r"^\s*Noong .{0,200}sumulat\s",                       # Gmail in Filipino
)]


def strip_quoted(text):
    """Leaves out the earlier messages that email programs copy under a reply."""
    text = (text or '').replace('\r\n', '\n')
    cut = len(text)
    for rx in _QUOTE_START:
        m = rx.search(text)
        if m:
            cut = min(cut, m.start())
    lines = [ln for ln in text[:cut].split('\n') if not ln.lstrip().startswith('>')]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _html_to_text(h):
    h = re.sub(r"(?is)<(script|style|head).*?</\1>", "", h or "")
    h = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    import html as _html
    return _html.unescape(h)


def parse(raw):
    """Raw email bytes -> {message_id, subject, from_name, from_addr, text, files, date}."""
    m = email.message_from_bytes(raw, policy=policy.default)
    name, addr = parseaddr(str(m.get('From') or ''))
    body = m.get_body(preferencelist=('plain', 'html'))
    text = ''
    if body is not None:
        try:
            text = body.get_content()
        except Exception:
            text = (body.get_payload(decode=True) or b'').decode('utf-8', 'replace')
        if body.get_content_type() == 'text/html':
            text = _html_to_text(text)
    files = []
    for part in m.iter_attachments():
        fn = part.get_filename()
        if not fn:
            continue
        data = part.get_payload(decode=True) or b''
        if 0 < len(data) <= MAX_FILE:
            files.append({'filename': fn[:150], 'mime_type': part.get_content_type(), 'data': data})
    return {'message_id': str(m.get('Message-ID') or '').strip() or None, 'subject': str(m.get('Subject') or ''),
            'from_name': name, 'from_addr': (addr or '').lower(), 'text': strip_quoted(text), 'files': files,
            'to': [a.lower() for _, a in getaddresses([str(m.get('To') or ''), str(m.get('Cc') or '')])]}


def match_inquiry(msg):
    """The inquiry this email answers: by reference number in the subject; otherwise the newest unarchived inquiry
    from the same email address. Emails from Allura's own accounts are not customer replies."""
    from database.db_handler import _run
    if _run("SELECT 1 FROM accounts WHERE LOWER(email) = %s;", [msg['from_addr']], fetch='scalar'):
        return None
    ref = REF_RE.search(msg['subject'] or '')
    if ref:
        row = _run("SELECT id FROM inquiries WHERE UPPER(reference_no) = UPPER(%s);", [ref.group(0)], fetch='one')
        if row:
            return row['id']
    if not msg['from_addr']:
        return None
    row = _run("""SELECT id FROM inquiries WHERE LOWER(email) = %s AND NOT COALESCE(is_archived, FALSE)
                   ORDER BY created_at DESC LIMIT 1;""", [msg['from_addr']], fetch='one')
    return row['id'] if row else None


def store(msg):
    """Adds one customer email to its inquiry. Returns the inquiry id, or None (not ours / already read)."""
    from database.db_handler import _run, add_inquiry_attachment, add_inquiry_message, attach_to_message
    key = msg['message_id'] or f"no-id:{msg['from_addr']}:{msg['subject']}:{hash(msg['text'])}"
    if _run("SELECT 1 FROM inbound_emails WHERE message_id = %s;", [key], fetch='scalar'):
        return None
    inquiry_id = match_inquiry(msg)
    _run("INSERT INTO inbound_emails (message_id, inquiry_id, sender) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING;",
         [key, inquiry_id, msg['from_addr']], fetch='none', commit=True)
    if not inquiry_id:
        return None
    text = msg['text'] or ("(No text: see the attached files.)" if msg['files'] else "(Empty email.)")
    mid = add_inquiry_message(inquiry_id, 'customer', text, author=msg['from_name'] or msg['from_addr'],
                              author_email=msg['from_addr'], subject=msg['subject'][:300])
    if mid and msg['files']:
        ids = [add_inquiry_attachment(inquiry_id, f['filename'], f['mime_type'], f['data'],
                                      created_by=msg['from_addr'], source='customer') for f in msg['files']]
        attach_to_message([i for i in ids if i], mid, inquiry_id)
    _run("UPDATE inquiries SET updated_at = NOW() WHERE id = %s;", [inquiry_id], fetch='none', commit=True)
    try:
        from utils import notify
        notify.customer_reply(inquiry_id, msg['from_addr'], msg['text'])
    except Exception as e:
        print(f"[inbound] notice not sent: {e}")
    return inquiry_id


# ---------------------------------------------------------------------------------------------- the mailbox
def check_once(days=3):
    """Reads the last few days of the mailbox once. Returns how many emails were added to inquiries."""
    if not is_on():
        return 0
    from database.dbconnect import getdblocation
    s = settings()
    lock = getdblocation()
    added = 0
    try:
        cur = lock.cursor()
        cur.execute("SELECT pg_try_advisory_lock(%s);", [LOCK_KEY])
        if not cur.fetchone()[0]:
            return 0
        try:
            box = imaplib.IMAP4_SSL(s['host'], s['port'], timeout=60)
            box.login(s['user'], s['password'])
            box.select(s['folder'], readonly=True)            # read-only: nothing is marked as read
            since = (datetime.utcnow() - timedelta(days=days)).strftime("%d-%b-%Y")
            _, data = box.uid('search', None, 'SINCE', since)
            for uid in (data[0] or b'').split():
                _, parts = box.uid('fetch', uid, '(BODY.PEEK[])')
                raw = next((p[1] for p in parts if isinstance(p, tuple)), None)
                if not raw:
                    continue
                if store(parse(raw)):
                    added += 1
                raw = None
            box.logout()
        finally:
            cur.execute("SELECT pg_advisory_unlock(%s);", [LOCK_KEY])
            lock.commit()
    except Exception as e:
        print(f"[inbound] mailbox not read: {e}")
    finally:
        lock.close()
    if added:
        try:
            from utils.media import release_memory
            release_memory()
        except Exception:
            pass
    return added


def _loop():
    time.sleep(30)                       # let the site start first
    while True:
        try:
            check_once()
        except Exception as e:
            print(f"[inbound] {e}")
        time.sleep(settings()['minutes'] * 60)


def start():
    """Called once when the site starts (index.py); does nothing unless IMAP_HOST is set."""
    global _started
    if _started or not is_on():
        return False
    _started = True
    threading.Thread(target=_loop, daemon=True, name="inbound-mail").start()
    print("[inbound] reading customer replies every", settings()['minutes'], "minutes")
    return True
