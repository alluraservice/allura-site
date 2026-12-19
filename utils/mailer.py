"""
Outgoing email: admin invites, password emails, inquiry acknowledgements, replies and new-inquiry notices to Allura.

Configure with environment variables, or put them in a `.env` file in the project root
(see `.env.example`; that file is read automatically, no extra package needed):
    SMTP_HOST        e.g. smtp.gmail.com  /  smtp.office365.com  /  your host's SMTP server
    SMTP_PORT        587 (STARTTLS, default) or 465 (SSL)
    SMTP_USER        the mailbox that sends, e.g. info@alluraenterpriseph.com
    SMTP_PASSWORD    that mailbox's password (for Gmail/Google Workspace: an App Password)
    SMTP_FROM        optional, defaults to SMTP_USER
    SMTP_FROM_NAME   optional, defaults to "Allura Enterprise"
    SITE_URL         the public address of the website, used in links (e.g. https://allura.onrender.com)
    INQUIRY_NOTIFY_TO optional: extra addresses for the "new inquiry" notice (commas for several). The notice
                     goes to every active account with "Gets new-inquiry emails" (Accounts page, Dec 17) plus these;
                     if there are none, to the email in Website Content › Site settings (D16-07)

If SMTP isn't configured, nothing is sent: the message is saved as an .eml file in /outbox
so you can open it and see exactly what would have gone out, and the caller is told it was not sent.
"""
import html as _html
import os
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from utils.ph_time import now_ph

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUTBOX_DIR = os.path.join(ROOT, 'outbox')

BRAND_GREEN = "#006400"
BRAND_DARK = "#084008"
BRAND_LIGHT = "#eef3e4"


def _load_dotenv():
    """Reads KEY=VALUE lines from <project>/.env (or site/.env) without overriding real env vars."""
    for path in (os.path.join(ROOT, '.env'), os.path.join(ROOT, 'site', '.env')):
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#') or '=' not in line:
                        continue
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
        except OSError as e:
            print(f"[mailer] Could not read {path}: {e}")


_load_dotenv()


def is_configured():
    return bool(os.environ.get('SMTP_HOST') and os.environ.get('SMTP_USER') and os.environ.get('SMTP_PASSWORD'))


def site_url(fallback=None):
    """Base address for links in emails: SITE_URL, else the address the request came in on."""
    url = os.environ.get('SITE_URL') or fallback
    if not url:
        try:
            from flask import request
            url = request.host_url
        except Exception:
            url = _website_setting() or 'http://127.0.0.1:8050/'
    return url.rstrip('/')


def _website_setting():
    """D19-05: outside a page request (the mailbox reader), links use the website in Site settings."""
    try:
        from utils.site_content import settings
        w = (settings().get('website') or '').strip()
    except Exception:
        return None
    if not w or os.environ.get('RENDER') is None:
        return None
    return w if w.startswith('http') else f"https://{w}"


def _with_inbound(reply_to):
    """D19-05: adds the website's mailbox to Reply-To, so the customer's answer also reaches the inquiry."""
    try:
        from utils.inbound_mail import reply_address
        box = reply_address()
    except Exception:
        box = None
    parts = [x for x in (reply_to, box) if x]
    return ", ".join(dict.fromkeys(parts)) or None


def _site():
    """Company details for the email footer (Admin › Website Content › Site settings)."""
    try:
        from utils.site_content import settings
        s = settings()
    except Exception:
        s = {}
    return {'company': s.get('company_name') or "Allura Enterprise", 'email': s.get('email') or "",
            'phone': s.get('phone') or "",
            'head': s.get('footer_head_office') or s.get('head_office') or "",
            'main': s.get('footer_main_office') or s.get('main_office') or "",
            'facebook': s.get('facebook_url') or "", 'linkedin': s.get('linkedin_url') or ""}


def _branded_html(title, body_html, footer_note="This message was sent by Allura Enterprise.", base=None):
    """D19-08 (Dec 19): one look for every Allura email. Header: the logo on white with an Allura Green band;
    footer: both offices, phone, email, website and social links, then why the person got this email.
    Tables and inline styles only (what email programs show reliably); Arial is the email font."""
    c = _site()
    base = (base or site_url()).rstrip('/')       # base: given when made outside a request (a thread)
    e = _html.escape
    link = f"color:{BRAND_GREEN};text-decoration:none;font-weight:bold;"
    contact = " · ".join(x for x in (
        f'<a href="tel:{e(c["phone"].replace(" ", ""))}" style="{link}">{e(c["phone"])}</a>' if c['phone'] else "",
        f'<a href="mailto:{e(c["email"])}" style="{link}">{e(c["email"])}</a>' if c['email'] else "",
        f'<a href="{e(base)}" style="{link}">{e(base.split("://")[-1])}</a>') if x)
    social = " · ".join(x for x in (
        f'<a href="{e(c["facebook"])}" style="{link}">Facebook</a>' if c['facebook'] else "",
        f'<a href="{e(c["linkedin"])}" style="{link}">LinkedIn</a>' if c['linkedin'] else "") if x)
    offices = "".join(
        f'<td valign="top" style="padding:0 12px 0 0;width:50%;font-size:12px;line-height:1.5;color:#3d4d3d;">'
        f'<b style="color:{BRAND_DARK};">{label}</b><br>{e(addr)}</td>'
        for label, addr in (("Head Office", c['head']), ("Main Office", c['main'])) if addr)
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f6f1;font-family:Arial,Helvetica,sans-serif;color:{BRAND_DARK};">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f1;padding:24px 0;">
    <tr><td align="center" style="padding:0 12px;">
      <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:14px;overflow:hidden;border:1px solid #e3e9da;">
        <tr><td style="padding:20px 28px 16px;background:#ffffff;">
          <a href="{e(base)}"><img src="{e(base)}/assets/logos/email_logo.png" width="180" height="56" alt="{e(c['company'])}" style="display:block;border:0;width:180px;height:auto;"></a>
        </td></tr>
        <tr><td style="height:6px;line-height:6px;font-size:0;background:{BRAND_DARK};background-image:linear-gradient(90deg,{BRAND_DARK},{BRAND_GREEN});">&nbsp;</td></tr>
        <tr><td style="padding:28px 28px 8px;">
          <h2 style="margin:0 0 16px 0;font-size:20px;line-height:1.3;color:{BRAND_DARK};">{e(title)}</h2>
          <div style="font-size:15px;line-height:1.6;color:#2b3a2b;">{body_html}</div>
        </td></tr>
        <tr><td style="padding:20px 28px 8px;">
          <div style="border-top:1px solid #e3e9da;padding-top:16px;font-size:13px;font-weight:bold;color:{BRAND_DARK};">{e(c['company'])}</div>
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-top:8px;"><tr>{offices}</tr></table>
          <div style="font-size:12px;line-height:1.7;margin-top:10px;color:#3d4d3d;">{contact}{'<br>' + social if social else ''}</div>
        </td></tr>
        <tr><td style="background:{BRAND_LIGHT};padding:12px 28px;font-size:11px;line-height:1.5;color:#5b6b5b;">{e(footer_note)}</td></tr>
      </table>
    </td></tr>
  </table>
</body></html>"""


def _button(label, href):
    return (f'<p style="margin:22px 0;"><a href="{_html.escape(href)}" style="background:{BRAND_GREEN};color:#ffffff;'
            f'text-decoration:none;font-weight:bold;padding:12px 24px;border-radius:999px;display:inline-block;">'
            f'{_html.escape(label)}</a></p>')


def _ref_box(reference_no):
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" style="background:{BRAND_LIGHT};border-radius:10px;'
            f'padding:12px 18px;margin:0 0 18px 0;"><tr><td style="color:#5b6b5b;font-size:12px;">Reference no.</td></tr>'
            f'<tr><td style="font-size:18px;font-weight:bold;font-family:Consolas,Menlo,monospace;letter-spacing:1px;">'
            f'{_html.escape(reference_no)}</td></tr></table>')


def text_to_html(text):
    """Escapes plain text and keeps its line breaks."""
    return _html.escape(text or "").replace("\n", "<br>")


NOT_SET_UP = "Email is not set up on this server yet"


def send_email(to, subject, text_body, html_body=None, reply_to=None, log=None, attachments=None):
    """Sends one email. Returns (ok: bool, message: str). Never raises.
    log: what the email is about, recorded with the result in the email_log table (D15-02, Dec 16), e.g.
    {'kind': 'inquiry_reply', 'inquiry_id': 5, 'reference_no': 'AE-…', 'sent_by': 'Ana'} or
    {'kind': 'password_reset', 'account_id': 3}. Shown in the inquiry's and the account's history.
    attachments (R4-09): [{'filename', 'mime_type', 'data'}, ...] sent as files with the email."""
    ok, message = _send(to, subject, text_body, html_body, reply_to, attachments)
    if log:
        try:
            from database.db_handler import log_email
            log_email(log.get('kind') or 'other', to, subject, ok, None if ok else message,
                      inquiry_id=log.get('inquiry_id'), account_id=log.get('account_id'),
                      reference_no=log.get('reference_no'), sent_by=log.get('sent_by'))
        except Exception as e:                      # the record must never stop the email itself
            print(f"[mailer] email_log not written: {e}")
    return ok, message


def _send(to, subject, text_body, html_body=None, reply_to=None, attachments=None):
    if not to:
        return False, "No recipient email address."

    sender = os.environ.get('SMTP_FROM') or os.environ.get('SMTP_USER') or 'no-reply@alluraenterpriseph.com'
    sender_name = os.environ.get('SMTP_FROM_NAME', 'Allura Enterprise')

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = formataddr((sender_name, sender))
    msg['To'] = to
    msg['Message-ID'] = make_msgid(domain=sender.split('@')[-1])
    if reply_to:
        msg['Reply-To'] = reply_to
    msg.set_content(text_body or "")
    if html_body:
        msg.add_alternative(html_body, subtype='html')
    for a in attachments or []:                     # R4-09: files attached to an inquiry reply
        maintype, _, subtype = (a.get('mime_type') or 'application/octet-stream').partition('/')
        msg.add_attachment(bytes(a['data']), maintype=maintype, subtype=subtype or 'octet-stream',
                           filename=a.get('filename') or 'attachment')

    if not is_configured():
        path = _save_to_outbox(msg, to)
        return False, f"{NOT_SET_UP} (SMTP settings missing). A copy was saved to {path}."

    host = os.environ['SMTP_HOST']
    port = int(os.environ.get('SMTP_PORT', 587))
    user = os.environ['SMTP_USER']
    password = os.environ['SMTP_PASSWORD']
    try:
        context = ssl.create_default_context()
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=context, timeout=20) as server:
                server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=20) as server:
                server.starttls(context=context)
                server.login(user, password)
                server.send_message(msg)
        return True, f"Sent to {to}."
    except Exception as e:
        print(f"[mailer] Failed to send to {to}: {e}")
        return False, f"Could not send email to {to}: {e}"


def _save_to_outbox(msg, to):
    os.makedirs(OUTBOX_DIR, exist_ok=True)
    safe_to = ''.join(c if c.isalnum() else '_' for c in to)[:40]
    name = f"{now_ph():%Y%m%d-%H%M%S}-{safe_to}.eml"
    path = os.path.join(OUTBOX_DIR, name)
    with open(path, 'wb') as f:
        f.write(bytes(msg))
    return os.path.join('outbox', name)


def _first(full_name):
    return (full_name or '').split(' ')[0] or 'there'


# ------------------------------------------------------------------
# Admin accounts
# ------------------------------------------------------------------
def send_admin_invite(to, full_name, temp_password, role, invited_by=None, login_url=None, log=None):
    """New admin: invite sent to the email that was typed in, with that email + a temporary password."""
    url = site_url(login_url)
    first = _first(full_name)
    phrase = f"{invited_by} has invited you" if invited_by else "You've been invited"
    title = "You're invited to manage the Allura Enterprise website"
    text = (
        f"Hi {first},\n\n"
        f"{phrase} to be an admin of the Allura Enterprise website"
        f"{f' (admin role: {role})' if role else ''}.\n\n"
        f"Sign in with:\n  Email: {to}\n  Temporary password: {temp_password}\n\n"
        f"Go to {url}/home?login=1 and use the Login icon at the top right. "
        f"You'll be asked to choose your own password right after signing in.\n\n"
        f"If you weren't expecting this invitation, you can ignore this email.\n\n- Allura Enterprise"
    )
    body = f"""
      <p>Hi {_html.escape(first)},</p>
      <p>{_html.escape(phrase)} to be an <b>admin of the Allura Enterprise website</b>{
        f' (admin role: <b>{_html.escape(role)}</b>)' if role else ''}.</p>
      <table role="presentation" cellpadding="0" cellspacing="0" style="background:{BRAND_LIGHT};border-radius:10px;padding:16px 20px;margin:18px 0;width:100%;">
        <tr><td style="padding:4px 0;color:#5b6b5b;font-size:13px;">Email</td></tr>
        <tr><td style="padding:0 0 10px 0;font-size:16px;font-weight:bold;">{_html.escape(to)}</td></tr>
        <tr><td style="padding:4px 0;color:#5b6b5b;font-size:13px;">Temporary password</td></tr>
        <tr><td style="padding:0;font-size:18px;font-weight:bold;font-family:Consolas,Menlo,monospace;letter-spacing:1px;">{_html.escape(temp_password)}</td></tr>
      </table>
      {_button("Accept invite & sign in", f"{url}/home?login=1")}
      <p>For your security you'll be asked to choose your own password right after signing in.</p>
      <p style="color:#5b6b5b;font-size:13px;">If you weren't expecting this invitation, you can ignore this email.</p>
    """
    return send_email(to, title, text, _branded_html(title, body,
                      "You received this because an Allura Enterprise administrator invited this email address."), log=log)


def send_account_credentials(to, full_name, allura_email, temp_password, role, login_url=None, is_reset=False, log=None):
    """Temporary password email (used when an administrator resets someone's password)."""
    url = site_url(login_url)
    first = _first(full_name)
    if is_reset:
        title = "Your Allura account password was reset"
        intro = "An administrator reset the password for your Allura Enterprise admin account."
    else:
        title = "Your Allura Enterprise admin account"
        intro = f"An account has been created for you on the Allura Enterprise admin site with the admin role <b>{_html.escape(role or '')}</b>."
    text = (f"Hi {first},\n\n{'An administrator reset your Allura Enterprise account password.' if is_reset else 'An Allura Enterprise admin account has been created for you.'}\n\n"
            f"Login email: {allura_email}\nTemporary password: {temp_password}\n\n"
            f"Sign in at {url}/home?login=1. You will be asked to choose your own password right after signing in.\n\n"
            f"If you weren't expecting this email, contact your administrator.\n\n- Allura Enterprise")
    body = f"""
      <p>Hi {_html.escape(first)},</p><p>{intro}</p>
      <table role="presentation" cellpadding="0" cellspacing="0" style="background:{BRAND_LIGHT};border-radius:10px;padding:16px 20px;margin:18px 0;width:100%;">
        <tr><td style="padding:4px 0;color:#5b6b5b;font-size:13px;">Login email</td></tr>
        <tr><td style="padding:0 0 10px 0;font-size:16px;font-weight:bold;">{_html.escape(allura_email)}</td></tr>
        <tr><td style="padding:4px 0;color:#5b6b5b;font-size:13px;">Temporary password</td></tr>
        <tr><td style="padding:0;font-size:18px;font-weight:bold;font-family:Consolas,Menlo,monospace;letter-spacing:1px;">{_html.escape(temp_password)}</td></tr>
      </table>
      {_button("Sign in", f"{url}/home?login=1")}
      <p style="color:#5b6b5b;font-size:13px;">If you weren't expecting this email, please contact your administrator.</p>
    """
    return send_email(to, title, text, _branded_html(title, body), log=log)


def send_password_reset_link(to, full_name, link, minutes=60, log=None):
    first = _first(full_name)
    title = "Reset your Allura password"
    text = (f"Hi {first},\n\nWe received a request to reset the password for your Allura Enterprise admin account.\n\n"
            f"Open this link to choose a new password (it works once and expires in {minutes} minutes):\n{link}\n\n"
            f"If you didn't ask for this, you can ignore this email; your password won't change.\n\n- Allura Enterprise")
    body = (f"<p>Hi {_html.escape(first)},</p>"
            f"<p>We received a request to reset the password for your Allura Enterprise admin account.</p>"
            f"{_button('Choose a new password', link)}"
            f"<p style='color:#5b6b5b;font-size:13px;'>This link works once and expires in {minutes} minutes. "
            f"If the button doesn't work, copy this address into your browser:<br>{_html.escape(link)}</p>"
            f"<p style='color:#5b6b5b;font-size:13px;'>If you didn't ask for this, you can ignore this email; your password won't change.</p>")
    return send_email(to, title, text, _branded_html(title, body, "Account recovery for the Allura Enterprise website."), log=log)


def send_password_changed_notice(to, full_name, log=None):
    first = _first(full_name)
    when = now_ph().strftime('%B %d, %Y at %I:%M %p') + " (Philippine time)"
    title = "Your Allura password was changed"
    text = (f"Hi {first},\n\nThe password for your Allura Enterprise admin account was changed on {when}.\n"
            f"If this was you, no action is needed. If it wasn't, contact your administrator right away.\n\n- Allura Enterprise")
    body = (f"<p>Hi {_html.escape(first)},</p><p>The password for your Allura Enterprise admin account was changed on "
            f"<b>{when}</b>.</p><p>If this was you, no action is needed. If it wasn't, contact your administrator right away.</p>")
    return send_email(to, title, text, _branded_html(title, body), log=log)


# ------------------------------------------------------------------
# Inquiries
# ------------------------------------------------------------------
def send_inquiry_acknowledgement(to, contact_name, reference_no, source, summary, log=None):
    """Sent to the customer right after they submit a form, so they have the reference number."""
    first = (contact_name or '').strip() or 'Sir/Madam'
    title = f"We received your inquiry [{reference_no}]"
    text = (f"Dear {first},\n\nThank you for contacting Allura Enterprise. We received your inquiry "
            f"({source}) and our team will get back to you as soon as possible.\n\n"
            f"Reference no.: {reference_no}\n\nYour message:\n{summary}\n\n"
            f"Please mention the reference number if you call or email us about this request.\n\n- Allura Enterprise")
    body = (f"<p>Dear {_html.escape(first)},</p>"
            f"<p>Thank you for contacting Allura Enterprise. We received your inquiry and our team will get back to you "
            f"as soon as possible.</p>{_ref_box(reference_no)}"
            f"<p style='color:#5b6b5b;font-size:13px;margin-bottom:4px;'>Your message</p>"
            f"<div style='background:#f4f6f1;border-radius:8px;padding:10px 12px;'>{text_to_html(summary)}</div>"
            f"<p style='margin-top:18px;'>Please mention the reference number if you call or email us about this request.</p>")
    return send_email(to, title, text, _branded_html(title, body, f"Inquiry received via {source}."), log=log,
                      reply_to=_with_inbound(None))


def inquiry_notice_recipients():
    """Who hears about a new inquiry (E-05):
      - every active admin account with "Gets new-inquiry emails" switched on (Accounts › Manage, Dec 17), and
      - INQUIRY_NOTIFY_TO on Render (one address, or several separated by commas), if set;
      - if that gives nobody, the email address in Website Content › Site settings (D16-07), as before.
    Each address once, whatever its capitals."""
    out, seen = [], set()

    def add(addresses):
        for a in addresses:
            a = (a or '').strip()
            if a and a.lower() not in seen:
                seen.add(a.lower())
                out.append(a)
    try:
        from database.db_handler import get_inquiry_alert_emails
        add(get_inquiry_alert_emails())
    except Exception as e:
        print(f"[mailer] accounts for the new-inquiry notice not read: {e}")
    add(os.environ.get('INQUIRY_NOTIFY_TO', '').split(','))
    if not out:
        try:
            from utils.site_content import settings
            add((settings().get('email') or '').split(','))
        except Exception:
            pass
    return out


def send_new_inquiry_notice(reference_no, source, source_detail, customer, person, phone, email, summary,
                            admin_link=None, log=None):
    """Tells the Allura team that a new inquiry came in from the website (D16-07). Replying to this email
    goes straight to the client; the inquiry itself is handled in Admin › Inquiries (SOP-03)."""
    to = inquiry_notice_recipients()
    if not to:
        return False, "No address to notify (switch on “Gets new-inquiry emails” for an account, or set the site email)."
    where = source + (f" – {source_detail}" if source_detail else "")
    title = f"New inquiry [{reference_no}] from {customer or person}"
    rows = [("Reference no.", reference_no), ("Came from", where), ("Hospital / company", customer),
            ("Contact person", person), ("Phone", phone), ("Email", email)]
    text = "A new inquiry came in from the website.\n\n" + "\n".join(f"{k}: {v or '-'}" for k, v in rows) \
        + f"\n\nMessage:\n{summary}\n\n" + (f"Open it in the admin site: {admin_link}\n" if admin_link else "") \
        + "Handle it in Admin › Inquiries (SOP-03). Replying to this email writes to the client directly."
    table = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#5b6b5b;'>{_html.escape(k)}</td>"
                    f"<td style='padding:4px 0;'><b>{_html.escape(str(v or '-'))}</b></td></tr>" for k, v in rows)
    body = (f"<p>A new inquiry came in from the website.</p><table style='font-size:14px;'>{table}</table>"
            f"<p style='color:#5b6b5b;font-size:13px;margin:16px 0 4px;'>Message</p>"
            f"<div style='background:#f4f6f1;border-radius:8px;padding:10px 12px;'>{text_to_html(summary)}</div>"
            + (_button('Open in Admin › Inquiries', admin_link) if admin_link else "")
            + "<p style='color:#5b6b5b;font-size:13px;'>Handle it in Admin › Inquiries (SOP-03). "
              "Replying to this email writes to the client directly.</p>")
    return send_email(", ".join(to), title, text, _branded_html(title, body, "New inquiry notice for the Allura team."),
                      reply_to=email or None, log=log)


def send_inquiry_reply(to, subject, reply_text, agent_name=None, reply_to=None, reference_no=None, log=None,
                       attachments=None):
    """reply_to = the agent's Allura email, so when the client hits Reply it reaches the team.
    attachments (R4-09): files chosen in the reply box, sent with the email."""
    if reference_no and reference_no not in (subject or ''):
        subject = f"[{reference_no}] {subject}"
    body = (_ref_box(reference_no) if reference_no else "") + f"<div>{text_to_html(reply_text)}</div>"
    text = (f"Reference no.: {reference_no}\n\n" if reference_no else "") + (reply_text or "")
    return send_email(to, subject, text, _branded_html(subject, body,
                      f"Reply from {agent_name or 'Allura Enterprise'} regarding your inquiry"
                      + (f" {reference_no}." if reference_no else ".")), reply_to=_with_inbound(reply_to), log=log,
                      attachments=attachments)
