"""
Emails to the Allura team about work on an inquiry (D19-04, Dec 19). They go to the admins involved, at the email
of their account, each with an "Open in the admin site" button; the person who did it never gets one.

When                                         Who gets it
A quotation waits for someone's signature    that signatory (Prepared by, then Checked by)
A quotation is signed by everyone            the person who sends it (the preparer)
A quotation went to the customer             the other signatories and the inquiry's assignee
A new internal note                          everyone involved (see involved())
The customer replied by email (D19-05)       everyone involved

Sent in the background (a thread), so the page doesn't wait for the mail server; each email is recorded in the
inquiry's Emails list like the other website emails.
"""
import html as _html
import threading

from database.db_handler import EMAIL_KINDS, _run

EMAIL_KINDS.update({'quotation_sign': "Quotation to sign (to Allura)", 'quotation_ready': "Quotation ready to send (to Allura)",
                    'quotation_sent': "Quotation sent (to Allura)", 'inquiry_note': "Internal note (to Allura)",
                    'customer_reply': "Customer replied (to Allura)"})


def admin_link(inquiry_id, base=None):
    from utils.mailer import site_url
    return f"{(base or site_url()).rstrip('/')}/admin/inquiries?open={inquiry_id}"


def _accounts(ids):
    ids = sorted({int(i) for i in ids if i})
    if not ids:
        return []
    return _run("""SELECT id, name, email FROM accounts
                    WHERE id = ANY(%s) AND COALESCE(status, 'Active') = 'Active' AND COALESCE(email, '') <> '';""",
                [ids]) or []


def involved(inquiry_id):
    """Account ids involved in an inquiry: the assignee, the signatories of its quotations, and everyone who wrote a
    reply or an internal note on it."""
    ids = set()
    row = _run("SELECT assigned_to FROM inquiries WHERE id = %s;", [inquiry_id], fetch='one') or {}
    if row.get('assigned_to'):
        ids.add(row['assigned_to'])
    for r in _run("""SELECT DISTINCT p.value->>'account_id' AS id
                       FROM inquiry_quotations q, jsonb_each(COALESCE(q.doc->'signatories', '{}'::jsonb)) p
                      WHERE q.inquiry_id = %s AND p.value->>'account_id' ~ '^[0-9]+$';""", [inquiry_id]) or []:
        ids.add(int(r['id']))
    for r in _run("""SELECT DISTINCT a.id FROM inquiry_messages m JOIN accounts a ON LOWER(a.email) = LOWER(m.author_email)
                      WHERE m.inquiry_id = %s AND m.kind IN ('reply', 'note');""", [inquiry_id]) or []:
        ids.add(r['id'])
    return ids


def _send_all(people, subject, intro, rows, quote, inquiry_id, reference_no, kind, actor, base):
    from utils import mailer
    link = admin_link(inquiry_id, base)
    e = _html.escape
    table = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#5b6b5b;'>{e(k)}</td>"
                    f"<td style='padding:4px 0;'><b>{e(str(v or '-'))}</b></td></tr>" for k, v in rows)
    for p in people:
        hello = f"Hi {(p.get('name') or '').split(' ')[0] or 'there'},"
        body = (f"<p>{e(hello)}</p><p>{e(intro)}</p><table style='font-size:14px;'>{table}</table>"
                + (f"<div style='background:#f4f6f1;border-radius:8px;padding:10px 12px;margin-top:12px;'>"
                   f"{mailer.text_to_html(quote)}</div>" if quote else "")
                + mailer._button("Open in the admin site", link))
        text = (f"{hello}\n\n{intro}\n\n" + "\n".join(f"{k}: {v or '-'}" for k, v in rows)
                + (f"\n\n{quote}" if quote else "") + f"\n\nOpen in the admin site: {link}\n")
        html_body = mailer._branded_html(subject, body, "You get this email because you are involved in this inquiry "
                                                        "in the Allura admin site.", base=base)
        mailer.send_email(p['email'], subject, text, html_body,
                          log={'kind': kind, 'inquiry_id': inquiry_id, 'reference_no': reference_no, 'sent_by': actor})


def notify(account_ids, subject, intro, rows, inquiry_id, reference_no, kind, actor_name=None, actor_email=None,
           quote=None, wait=False):
    """Emails these accounts (not the actor). Returns the names emailed. wait=True sends before returning (tests)."""
    people = [p for p in _accounts(account_ids) if (p['email'] or '').lower() != (actor_email or '').lower()]
    if not people:
        return []
    from utils.mailer import site_url
    base = site_url()            # read here: the thread can't see the address the page was opened on
    job = threading.Thread(target=_send_all, daemon=True,
                           args=(people, subject, intro, rows, quote, inquiry_id, reference_no, kind, actor_name, base))
    job.start()
    if wait:
        job.join()
    return [p['name'] for p in people]


def _inquiry(inquiry_id):
    return _run("SELECT id, reference_no, customer_name, contact_person FROM inquiries WHERE id = %s;",
                [inquiry_id], fetch='one') or {'id': inquiry_id}


def quotation_turn(row, who, actor_name, actor_email):
    """row: the quotation; who: 'prepared' / 'checked' (that person signs next) or None (ready: the sender sends)."""
    from utils import quotations as Q
    iq = _inquiry(row['inquiry_id'])
    doc = row['doc']
    if who:
        target = (doc.get('signatories') or {}).get(who) or {}
        subject = f"Please sign quotation {row['quotation_no']} [{iq.get('reference_no')}]"
        intro = (f"{actor_name or 'A colleague'} " + ("signed" if Q.needed(doc)[0][0] != who else "saved")
                 + f" quotation {row['quotation_no']}. It is your turn to "
                 + ("check it and sign as Checked by." if who == 'checked' else "sign it as Prepared by."))
        kind = 'quotation_sign'
    else:
        target = next((p for _, p in Q.needed(doc)), {})
        subject = f"Quotation {row['quotation_no']} is signed and ready to send [{iq.get('reference_no')}]"
        intro = f"{actor_name or 'A colleague'} signed quotation {row['quotation_no']}. Every signature is in: you can now send it to the customer."
        kind = 'quotation_ready'
    rows = [("Quotation No.", row['quotation_no']), ("Inquiry", iq.get('reference_no')),
            ("Customer", iq.get('customer_name')), ("Total", f"PHP {Q.money(float(row.get('total') or 0))}")]
    return notify([target.get('account_id')], subject, intro, rows, iq['id'], iq.get('reference_no'), kind,
                  actor_name, actor_email)


def quotation_sent(row, actor_name, actor_email):
    from utils import quotations as Q
    iq = _inquiry(row['inquiry_id'])
    ids = [p.get('account_id') for _, p in Q.needed(row['doc'])]
    a = _run("SELECT assigned_to FROM inquiries WHERE id = %s;", [iq['id']], fetch='scalar')
    subject = f"Quotation {row['quotation_no']} was sent to the customer [{iq.get('reference_no')}]"
    intro = f"{actor_name or 'A colleague'} sent quotation {row['quotation_no']} to the customer by email."
    rows = [("Quotation No.", row['quotation_no']), ("Inquiry", iq.get('reference_no')), ("Customer", iq.get('customer_name'))]
    return notify(ids + [a], subject, intro, rows, iq['id'], iq.get('reference_no'), 'quotation_sent', actor_name, actor_email)


def internal_note(inquiry_id, note, actor_name, actor_email):
    iq = _inquiry(inquiry_id)
    subject = f"New internal note on {iq.get('reference_no')} ({iq.get('customer_name') or 'inquiry'})"
    intro = f"{actor_name or 'A colleague'} added an internal note (team only, not sent to the customer):"
    rows = [("Inquiry", iq.get('reference_no')), ("Customer", iq.get('customer_name'))]
    return notify(involved(inquiry_id), subject, intro, rows, inquiry_id, iq.get('reference_no'), 'inquiry_note',
                  actor_name, actor_email, quote=note)


def customer_reply(inquiry_id, from_addr, text):
    """D19-05: the customer answered by email; the reply is already in the conversation."""
    iq = _inquiry(inquiry_id)
    subject = f"The customer replied to {iq.get('reference_no')} ({iq.get('customer_name') or 'inquiry'})"
    intro = f"{iq.get('contact_person') or iq.get('customer_name') or from_addr} replied by email. It was added to the inquiry's conversation:"
    rows = [("Inquiry", iq.get('reference_no')), ("From", from_addr)]
    snippet = (text or '').strip()
    snippet = snippet[:1200] + ("…" if len(snippet) > 1200 else "")
    return notify(involved(inquiry_id), subject, intro, rows, inquiry_id, iq.get('reference_no'), 'customer_reply',
                  quote=snippet)
