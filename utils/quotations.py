"""
Allura quotations (Part E · R4-10, R4-11, R4-12, Dec 17): the rules shared by the quotation form
(pages/admin/quote_editor.py), the PDF (utils/quotation_pdf.py) and the quotation history of an inquiry.

The format follows Allura's own quotation (sample RFQ 2026-070):
  header on every page: logo · "SALES QUOTATION" · "Quotation No.: <no.>" · "Inquiry ref.: <ALR no.>"
  date · recipient (name, title, institution) · "Dear …," · opening paragraph
  OFFER SUMMARY: Item | Descriptions | Qty | Unit Price | Total Price
  Terms and Conditions · Bank Details · closing paragraph · Prepared by / Reviewed and recommended by / Checked by
  ("Reviewed and recommended by" is always printed blank: the client fills it in and signs it, D19-01)
  footer on every page: ALLURA Enterprise · Head Office | Main Office · contact details · Page X of Y

TEMPLATE (the same on every quotation) lives in Admin › Website Content › Quotation settings (site_content section
'quotation'): the label before the number, greeting, default opening, the eight terms, bank details, closing
paragraph and contact number, the Checked by signatory and the two office addresses in the footer.
No DRAFT label or watermark (Developer decision Dec 17; QUOTATION_VALIDATED is no longer read). Bank details and names are
typed there by Allura: this repository is public, so they are never written in code or seed files.

DYNAMIC (changes from client to client) is typed in Admin › Inquiries › Print / PDF › Quotation: the quotation
number (typed by staff, e.g. "2026-026 rev.01", separate from the inquiry's ALR number; both are printed), date,
recipient, greeting, opening paragraph, the lines, VAT, the terms for this client and the signatories.

A line is either an ITEM (numbered: a bold title, more bold lines such as the model / serial no. and location, then
details) or a COST line (no number, e.g. "Travel, transportation, accommodation and other costs").
Details are written one per line:
    Scope of Work                         -> a bold heading
    - Supply and replacement of parts     -> a bullet
    - Flow Sensor | 59,670.00             -> a bullet with its own price (shown in the Unit Price column)
An item's total is Qty × Unit price; if the Unit price box is empty, the unit price is the sum of the bullet prices
(as in the sample: the parts' prices add up to the line's total).

EQUIPMENT QUOTATION (D19-10, Dec 19, Allura's second sample; the sample itself is never put in this public repository).
Optional parts of a quotation, all inside its doc, so a quotation saved before has none and prints as before:
  principal, product (the Name of the offer) · main_photo · summary_layout ('detailed' | 'price')
  term_order, term_labels (labels it was printed with) · offer = {'items': [{qty, name, desc, free, included}]}
printed after the signatories as OFFER OVERVIEW and OFFER DESCRIPTIONS (utils/quotation_pdf._offer_pages).
"""
import json
import re

from database.db_handler import _run

UNITS = ['lot', 'unit', 'units', 'pc', 'pcs', 'set', 'box', 'pack', 'roll', 'year', 'month', 'visit', 'service']
# D19-10: labels as printed on Allura's equipment quotation ("Delivery Lead Time", "Price Validity") and a ninth term,
# Machine Origin. The default order is the order below (service quotations print as before); staff can change the
# order on each quotation (doc['term_order']). Each quotation saved from Dec 19 keeps the labels it was printed with
# (doc['term_labels']); one saved before has none and keeps its old labels (OLD_TERM_LABELS).
TERMS = [('scope_of_work', "Scope of Work"), ('delivery', "Delivery Lead Time"), ('payment', "Payment Terms"),
         ('warranty', "Warranty"), ('validity', "Price Validity"), ('installation', "Installation"),
         ('cancellation', "Cancellation"), ('preventive_maintenance', "Preventive Maintenance"),
         ('machine_origin', "Machine Origin")]
OLD_TERM_LABELS = {'delivery': "Delivery Leadtime", 'validity': "Validity"}
TERM_KEYS = [k for k, _ in TERMS]
# D19-10: the first table of the quotation. 'detailed' = Item | Descriptions | Qty | Unit Price | Total Price (the
# service quotation, default); 'price' = Price Summary: Description | Unit Price (the equipment quotation).
SUMMARY_LAYOUTS = [('detailed', "Detailed (Item, Descriptions, Qty, Unit Price, Total Price)"),
                   ('price', "Price summary (Description, Unit Price)")]
OPENING_SENTENCE = ("On behalf of our principal, {principal}, we are pleased to submit our price offer for the {product} "
                    "for your perusal.")
VAT_MODES = [('none', "Show the total only (no VAT lines)"), ('incl', "Prices are VAT inclusive (show VAT)"),
             ('excl', "Prices are VAT exclusive (add 12% VAT)"), ('exempt', "VAT exempt")]
VAT_RATE = 0.12
NUMBER_HELP = "Numbers only, e.g. 1250000 or 1,250,000.50"
_NUMBER_RE = re.compile(r"^\s*(?:PHP|Php|P|₱)?\s*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*$")
_BULLET_RE = re.compile(r"^\s*[-•*●▪–]\s*")


# ---------------------------------------------------------------------------------------------- numbers
def parse_number(text):
    """'1,250,000.50' -> 1250000.5 ; '' or None -> None ; anything else -> raises ValueError (never dropped)."""
    if text is None or str(text).strip() == '':
        return None
    if isinstance(text, (int, float)):
        return float(text)
    s = str(text)
    if not _NUMBER_RE.match(s):
        raise ValueError(s)
    return float(re.sub(r"[^\d.]", "", s))


def money(x):
    return f"{x:,.2f}"


def qty_text(q):
    return f"{int(q):,}" if float(q).is_integer() else f"{q:,.2f}"


# ---------------------------------------------------------------------------------------------- lines
def parse_details(text):
    """The Details box -> [('head', text) | ('bullet', text, price_text) | ('gap',)]."""
    out = []
    for raw in str(text or '').replace('\r\n', '\n').split('\n'):
        line = raw.rstrip()
        if not line.strip():
            if out and out[-1][0] != 'gap':
                out.append(('gap',))
            continue
        if _BULLET_RE.match(line):
            body = _BULLET_RE.sub('', line, count=1)
            price = ''
            if '|' in body:
                body, price = body.rsplit('|', 1)
            out.append(('bullet', body.strip(), price.strip()))
        else:
            out.append(('head', line.strip()))
    while out and out[-1][0] == 'gap':
        out.pop()
    return out


def compute(lines, with_fields=False):
    """Checks and works out every line. Returns (computed, problems).
    computed: [{'kind', 'no', 'title', 'sub', 'blocks', 'qty', 'unit', 'unit_price', 'line_price', 'total', 'photo'}]
    blocks: [('head', text) | ('bullet', text, price or None) | ('gap',)]
    problems: [(where, what)], one for every box that isn't right; a line with a problem is still listed.
    with_fields=True (D18-02): each problem is (where, what, column, line key), so the box can be highlighted."""
    computed, problems = [], []

    def bad(where, what, col, ln):
        problems.append((where, what, col, ln.get('key')) if with_fields else (where, what))
    n_item = 0
    seen_item = False
    for i, ln in enumerate(lines or [], 1):
        kind = 'cost' if ln.get('kind') == 'cost' else 'item'
        # Dec 19: "Part of the item above (one price)": a second machine sold with the first under one price. It is
        # an item line of its own (title, details, photo, its own Offer details) but shares the price of the item
        # above in the Price Summary, so its Unit price may stay empty.
        bundle = kind == 'item' and ln.get('kind') == 'bundle'
        title = ' '.join(str(ln.get('title') or '').split())
        sub = [s.strip() for s in str(ln.get('sub') or '').split('\n') if s.strip()] if kind == 'item' else []
        details = parse_details(ln.get('details')) if kind == 'item' else []
        raw_q, raw_p = (ln.get('qty') if kind == 'item' else ''), ln.get('price')   # a cost line has no Qty
        if not title and not sub and not details and str(raw_p or '').strip() == '':
            continue                                          # an empty line is left out
        where = f"Line {i}" + (f" ({title[:40]})" if title else "")
        if not title:
            bad(where, "Title is empty.", 'title', ln)
        if bundle and not seen_item:
            bad(where, "“Part of the item above” needs an item line above it.", 'kind', ln)
        seen_item = seen_item or kind == 'item'
        try:
            qty = parse_number(raw_q)
        except ValueError:
            bad(where, f"Qty “{raw_q}” is not a number. {NUMBER_HELP}.", 'qty', ln)
            qty = None
        if qty is not None and qty <= 0:
            bad(where, "Qty must be more than 0.", 'qty', ln)
        try:
            price = parse_number(raw_p)
        except ValueError:
            bad(where, f"Unit price “{raw_p}” is not a number. {NUMBER_HELP}.", 'price', ln)
            price = None
        blocks, part_sum, any_part = [], 0.0, False
        for b in details:
            if b[0] != 'bullet':
                blocks.append(b)
                continue
            p = None
            if b[2]:
                try:
                    p = parse_number(b[2])
                    part_sum += p
                    any_part = True
                except ValueError:
                    bad(where, f"The price of “{b[1][:40]}” (“{b[2]}”) is not a number. {NUMBER_HELP}.", 'details', ln)
            blocks.append(('bullet', b[1], p))
        if price is None and not any_part and str(raw_p or '').strip() == '' and not bundle:
            bad(where, "Unit price is empty. Type the price (0 if free of charge)"
                + (", or add prices to the parts, e.g. “- Flow Sensor | 59,670.00”." if kind == 'item' else "."), 'price', ln)
        unit_price = price if price is not None else (part_sum if any_part else None)
        q = qty if qty is not None else 1
        total = q * unit_price if unit_price is not None else None
        if kind == 'item' and not bundle:
            n_item += 1
        computed.append({'kind': kind, 'no': n_item if kind == 'item' and not bundle else None, 'bundle': bundle,
                         'title': title, 'sub': sub,
                         'blocks': blocks, 'qty': (qty if qty is not None else 1) if kind == 'item' else None,
                         'unit': str(ln.get('unit') or '').strip() if kind == 'item' else '',
                         'unit_price': unit_price, 'line_price': price, 'total': total,
                         'photo': (ln.get('photo') or None) if kind == 'item' else None})
    return computed, problems


def totals(computed, vat_mode):
    """Returns (extra rows [(label, amount)], grand total, grand total label)."""
    subtotal = sum(c['total'] for c in computed if c['total'] is not None)
    if vat_mode == 'excl':
        vat = subtotal * VAT_RATE
        return [("Subtotal (VAT exclusive)", subtotal), ("Add: VAT (12%)", vat)], subtotal + vat, "TOTAL (VAT inclusive)"
    if vat_mode == 'incl':
        vat = subtotal * VAT_RATE / (1 + VAT_RATE)
        return [("VATable amount", subtotal - vat), ("VAT (12%)", vat)], subtotal, "TOTAL (VAT inclusive)"
    if vat_mode == 'exempt':
        return [], subtotal, "TOTAL (VAT exempt)"
    return [], subtotal, "TOTAL"


# ---------------------------------------------------------------------------------------------- D19-10 text rules
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)


def segments(text):
    """'Balance **of 50%** due' -> [('Balance ', False), ('of 50%', True), (' due', False)] (**two stars** = bold)."""
    out, pos = [], 0
    s = str(text or '')
    for m in _BOLD_RE.finditer(s):
        if m.start() > pos:
            out.append((s[pos:m.start()], False))
        out.append((m.group(1), True))
        pos = m.end()
    if pos < len(s):
        out.append((s[pos:], False))
    return out


def term_rows(doc):
    """[(label, text)] of the terms to print, in this quotation's order; empty terms are left out (D19-10).
    A quotation saved before Dec 19 has no term_labels and keeps its old labels and order."""
    terms = doc.get('terms') or {}
    labels = dict(TERMS)
    if 'term_labels' in doc:
        labels.update(doc.get('term_labels') or {})
    else:
        labels.update(OLD_TERM_LABELS)
    order = [k for k in (doc.get('term_order') or []) if k in labels]
    order += [k for k in TERM_KEYS if k not in order]
    return [(labels[k], terms[k]) for k in order if (terms.get(k) or '').strip()]


def parse_description(text):
    """An Offer details description (B3) -> [('text', [lines]) | ('bullet', text) | ('gap',)].
    A blank line starts a new paragraph; a line starting with "- " is a bullet; lines next to each other stay one
    paragraph with line breaks. **text** is printed bold (segments)."""
    out = []
    for raw in str(text or '').replace('\r\n', '\n').split('\n'):
        line = raw.rstrip()
        if not line.strip():
            if out and out[-1][0] != 'gap':
                out.append(('gap',))
        elif re.match(r"^\s*[-•]\s+", line):
            out.append(('bullet', re.sub(r"^\s*[-•]\s+", '', line, count=1)))
        elif out and out[-1][0] == 'text':
            out[-1][1].append(line.strip())
        else:
            out.append(('text', [line.strip()]))
    while out and out[-1][0] == 'gap':
        out.pop()
    return out


OFFER_COLS = ('qty', 'name', 'desc', 'free', 'included')
_ART_RE = re.compile(r"^\s*\**\s*art\.?\s*n(?:r|o)\.?\s*[:.]", re.I)


def offer_groups(doc):
    """([(heading, paid components)], free components): the Offer details to print, one group per machine / item.
    Dec 19: a quotation may offer two or more machines; each has its own Offer Overview and Offer Descriptions
    (Overview 1, Overview 2, …, Descriptions 1, Descriptions 2, …). Pos. numbers run on through all of them: the paid
    components of machine 1, then machine 2, …, then the free items of every machine, printed last under
    "Free Items:". Empty rows and machines without components are left out. A quotation saved before has no
    'machines': all its components are one machine, as before."""
    offer = doc.get('offer') or {}
    machines = offer.get('machines') or [{}]
    rows = [r for r in (offer.get('items') or [])
            if str(r.get('name') or '').strip() or str(r.get('desc') or '').strip()]
    groups = [[] for _ in machines]
    free = []
    for r in rows:
        m = r.get('machine') or 0
        m = m if isinstance(m, int) and 0 <= m < len(groups) else len(groups) - 1
        (free if r.get('free') else groups[m]).append(dict(r))
    n = 0
    for r in [x for g in groups for x in g] + free:
        n += 1
        r['pos'] = n
        r['qty_text'] = qty_display(r.get('qty'))
        r['included'] = r.get('included', True) is not False
    titles = [' '.join(str(ln.get('title') or '').split()) for ln in doc.get('lines') or []
              if ln.get('kind') != 'cost' and str(ln.get('title') or '').strip()]
    product = ' '.join(str(doc.get('product') or '').split())
    out = []
    for i, (m, g) in enumerate(zip(machines, groups)):
        if not g:
            continue
        name = ' '.join(str((m or {}).get('name') or '').split())
        if not name:
            if len(machines) == 1:
                name = product_name(doc)
            else:
                name = (product if i == 0 else '') or (titles[i] if i < len(titles) else '')
        out.append((name, g))
    return out, free


def offer_items(doc):
    """(paid, free): every component to print, with its Pos. number (see offer_groups)."""
    groups, free = offer_groups(doc)
    return [x for _, g in groups for x in g], free


def description_cell(item):
    """What one component's cell in the Offer Descriptions table holds: (bold lines, blocks).
    Bold lines: the Offer overview text (the part's name), then a first description line starting with "Art.Nr".
    The description is printed as pasted; if it starts with the part's name again, that line isn't repeated."""
    name_lines = [x.strip() for x in str(item.get('name') or '').replace('\r\n', '\n').split('\n') if x.strip()]
    lines = str(item.get('desc') or '').replace('\r\n', '\n').split('\n')
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and name_lines and lines[0].strip().strip('*').strip().lower() == name_lines[0].lower():
        lines.pop(0)
    bold = list(name_lines)
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and _ART_RE.match(lines[0]):
        bold.append(lines.pop(0).strip().strip('*').strip())
    return bold, parse_description("\n".join(lines))


def qty_display(raw):
    try:
        q = parse_number(raw)
    except ValueError:
        return str(raw or '').strip()
    return qty_text(q) if q is not None else '1'


def check_offer(rows):
    """Problems in the Offer details rows: [(where, what, column, row key)] (numbers only in Qty, a name on each row)."""
    problems = []
    for i, r in enumerate(rows or [], 1):
        name = ' '.join(str(r.get('name') or '').split())
        if not name and not str(r.get('desc') or '').strip():
            continue
        where = f"Offer details, component {i}" + (f" ({name[:40]})" if name else "")
        if not name:
            problems.append((where, "Offer overview is empty: type the part's name.", 'name', r.get('key')))
        try:
            q = parse_number(r.get('qty'))
            if q is not None and q <= 0:
                problems.append((where, "Qty must be more than 0.", 'qty', r.get('key')))
        except ValueError:
            problems.append((where, f"Qty “{r.get('qty')}” is not a number. {NUMBER_HELP}.", 'qty', r.get('key')))
    return problems


def paste_rows(text):
    """Rows copied from Excel or Word (Qty, Name, Art. Nr separated by tabs) -> [{'qty', 'name', 'art'}].
    A row whose first cell isn't a number is read as Name (and Art. Nr); a header row (Qty / Name) is skipped."""
    out = []
    for raw in str(text or '').replace('\r\n', '\n').split('\n'):
        cells = [c.strip() for c in raw.split('\t')]
        if not any(cells):
            continue
        if cells[0].lower().rstrip('.') in ('qty', 'quantity', 'pos', 'no') or \
                (len(cells) > 1 and cells[1].lower() in ('name', 'description')):
            continue
        try:
            num = parse_number(cells[0]) if len(cells) > 1 else None
        except ValueError:
            num = None
        if num is not None:
            qty, rest = cells[0], cells[1:]
        else:
            qty, rest = '1', cells
        rest = [c for c in rest if c] + ['', '']
        out.append({'qty': qty, 'name': rest[0], 'art': rest[1]})
    return [r for r in out if r['name'] or r['art']]


def product_name(doc):
    """The heading of the Offer pages: Product / system name, else the first line's title."""
    p = ' '.join(str(doc.get('product') or '').split())
    if p:
        return p
    first = next((ln for ln in doc.get('lines') or [] if str(ln.get('title') or '').strip()), None)
    return ' '.join(str((first or {}).get('title') or '').split())


def default_opening(t, principal='', product=''):
    """The opening of a new quotation: the greeting, then the default opening, or (with Principal and Product)
    "On behalf of our principal, … for your perusal." (D19-10 A3)."""
    principal, product = ' '.join(str(principal or '').split()), ' '.join(str(product or '').split())
    second = OPENING_SENTENCE.format(principal=principal, product=product) if principal and product \
        else (t.get('opening') or '')
    return "\n\n".join(x for x in (t.get('greeting'), second) if (x or '').strip())


def is_default_opening(text, t):
    """True while the opening is still one the form wrote (the template one or an "On behalf of …" one)."""
    s = str(text or '').replace('\r\n', '\n').strip()
    if not s or s == default_opening(t).strip():
        return True
    greeting = (t.get('greeting') or '').strip()
    body = s[len(greeting):].strip() if greeting and s.startswith(greeting) else s
    return bool(re.fullmatch(r"On behalf of our principal, .+, we are pleased to submit our price offer for the .+ "
                             r"for your perusal\.", body, re.S))


# ---------------------------------------------------------------------------------------------- template
def template():
    """The Quotation settings (Website Content › Quotation settings), with the site's contact details."""
    from utils.site_content import get_content, settings
    t = get_content('quotation')
    s = settings()
    t['_site'] = {k: s.get(k) or '' for k in ('company_name', 'phone', 'email', 'website', 'head_office', 'main_office')}
    return t


def closing_text(t):
    contact = (t.get('contact_number') or '').strip() or t['_site'].get('phone') or ''
    return str(t.get('closing') or '').replace('{contact_number}', contact)


def may_edit_settings(email=None):
    """Quotation settings hold the bank details, so only an active account with "Can grant access" saves them.
    Read fresh on every call from the signed session (like admin_docs.may_edit)."""
    if email is None:
        from utils.auth import current_email
        email = current_email()
    if not email:
        return False
    row = _run("""SELECT COALESCE(can_grant_access, FALSE) AS ok, COALESCE(status, 'Active') AS status
                    FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;""", [email], fetch='one')
    return bool(row and row['ok'] and row['status'] == 'Active')


def ask_settings_text(what="the quotation settings"):
    rows = _run("""SELECT name, email FROM accounts WHERE COALESCE(can_grant_access, FALSE)
                     AND COALESCE(status, 'Active') = 'Active' ORDER BY name;""") or []
    names = [r.get('name') or r.get('email') for r in rows]
    if not names:
        return f"To change {what}, ask an account manager."
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]
    return f"To change {what}, ask {who} (they can grant access)."


# ---------------------------------------------------------------------------------------------- revisions (R4-12)
def save(inquiry_id, quotation_no, doc, total, who):
    """Saves a quotation. The same number on the same inquiry updates that revision; a new number (e.g. "rev.02")
    adds a revision, so the inquiry keeps its quotation history. Returns the quotation id or None."""
    return _run("""INSERT INTO inquiry_quotations (inquiry_id, quotation_no, doc, total, created_by, updated_by)
                   VALUES (%s, %s, %s::jsonb, %s, %s, %s)
                   ON CONFLICT (inquiry_id, quotation_no)
                   DO UPDATE SET doc = EXCLUDED.doc, total = EXCLUDED.total, updated_at = NOW(),
                                 updated_by = EXCLUDED.updated_by
                   RETURNING id;""",
                [inquiry_id, quotation_no, json.dumps(doc), total, who, who], fetch='scalar', commit=True)


def history(inquiry_id):
    return _run("""SELECT id, quotation_no, total, created_at, created_by, updated_at, updated_by, sent_at, sent_by,
                          COALESCE(updated_at, created_at) AS saved_at
                     FROM inquiry_quotations WHERE inquiry_id = %s
                    ORDER BY COALESCE(updated_at, created_at) DESC, id DESC;""", [inquiry_id]) or []


def get(quotation_id):
    row = _run("SELECT id, inquiry_id, quotation_no, doc, total, created_at, updated_at, sent_at, sent_by "
               "FROM inquiry_quotations "
               "WHERE id = %s;", [quotation_id], fetch='one')
    if row and isinstance(row.get('doc'), str):
        row['doc'] = json.loads(row['doc'])
    return row


def latest(inquiry_id):
    h = history(inquiry_id)
    return get(h[0]['id']) if h else None


def file_name(quotation_no, institution=''):
    """e.g. 'Quotation 2026-070 - Example Hospital.pdf' (safe characters only)."""
    base = f"Quotation {quotation_no}" + (f" - {institution}" if institution else "")
    return re.sub(r'[^A-Za-z0-9._ ()-]+', '_', base)[:120].strip() + ".pdf"


# ---------------------------------------------------------------------------------------------- signing (D19-02)
# Allura's flow (Dec 19): the preparer (Sales or Service) signs "Prepared by", then the checker signs "Checked by",
# then the preparer sends it to the customer with both signatures. Either signatory can be switched off on a
# quotation (a house account has no Checked by); with only one, that person signs and sends.
# doc.signatories.<who> = {on, account_id, name, title, image_id, signed_at}
SIGNERS = (('prepared', "Prepared by"), ('checked', "Checked by"))


def signer_on(doc, who):
    p = (doc.get('signatories') or {}).get(who) or {}
    if who == 'checked' and doc.get('house_account'):
        return False
    return p.get('on', True) is not False


def needed(doc):
    """The signatories switched on, in signing order: [('prepared', {...}), ('checked', {...})]."""
    sig = doc.get('signatories') or {}
    return [(who, sig.get(who) or {}) for who, _ in SIGNERS if signer_on(doc, who)]


def stage(row):
    """('sent', None) · ('ready', None) · ('sign', who): who signs next · ('old', None): saved before signing moved
    into the admin site (Dec 19), signed by hand."""
    if row.get('sent_at'):
        return 'sent', None
    sig = row['doc'].get('signatories') or {}
    if not any('account_id' in (p or {}) for p in sig.values()):
        return 'old', None
    for who, p in needed(row['doc']):
        if not p.get('signed_at'):
            return 'sign', who
    return 'ready', None


def sender_id(doc):
    """Who sends it: the preparer; with Prepared by switched off, the checker."""
    n = needed(doc)
    return n[0][1].get('account_id') if n else None


def label(who):
    return dict(SIGNERS).get(who, who)


def sign(quotation_id, who, account, image_id, when_iso):
    """Puts the signer's name, signature image and time on the quotation (only that signatory's part changes)."""
    entry = {'account_id': account['id'], 'name': account.get('name') or '', 'image_id': image_id,
             'signed_at': when_iso}
    return _run("""UPDATE inquiry_quotations
                      SET doc = jsonb_set(doc, ARRAY['signatories', %s],
                                          COALESCE(doc->'signatories'->%s, '{}'::jsonb) || %s::jsonb)
                    WHERE id = %s AND sent_at IS NULL RETURNING id;""",
                [who, who, json.dumps(entry), quotation_id], fetch='scalar', commit=True)


def is_sent(inquiry_id, quotation_no):
    return bool(_run("SELECT 1 FROM inquiry_quotations WHERE inquiry_id = %s AND quotation_no = %s AND sent_at IS NOT NULL;",
                     [inquiry_id, quotation_no], fetch='scalar'))


def mark_sent(quotation_ids, who):
    """After the reply with the quotation PDF went out by email. Returns the rows newly marked."""
    if not quotation_ids:
        return []
    return _run("""UPDATE inquiry_quotations SET sent_at = NOW(), sent_by = %s
                    WHERE id = ANY(%s) AND sent_at IS NULL RETURNING id, inquiry_id, quotation_no, doc;""",
                [who, list(quotation_ids)], commit=True) or []


def waiting_for(account_id):
    """Quotations not yet sent where this person has something to do (sign, or send): for the Dashboard."""
    if not account_id:
        return []
    rows = _run("""SELECT q.id, q.inquiry_id, q.quotation_no, q.doc, q.sent_at, q.total,
                          COALESCE(q.updated_at, q.created_at) AS saved_at, i.reference_no, i.customer_name
                     FROM inquiry_quotations q JOIN inquiries i ON i.id = q.inquiry_id
                    WHERE q.sent_at IS NULL AND (q.doc->'signatories'->'prepared'->>'account_id' = %s
                                                 OR q.doc->'signatories'->'checked'->>'account_id' = %s)
                    ORDER BY COALESCE(q.updated_at, q.created_at) DESC LIMIT 50;""",
                [str(account_id), str(account_id)]) or []
    out = []
    for r in rows:
        if isinstance(r.get('doc'), str):
            r['doc'] = json.loads(r['doc'])
        st, who = stage(r)
        if st == 'sign' and str((r['doc']['signatories'].get(who) or {}).get('account_id')) == str(account_id):
            out.append({**r, 'todo': f"Sign as {label(who)}"})
        elif st == 'ready' and str(sender_id(r['doc'])) == str(account_id):
            out.append({**r, 'todo': "Send to the customer"})
    return out
