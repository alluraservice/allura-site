"""
Inquiries inbox — a Gmail-style workspace for every inquiry sent from the website.

Layout (Dec 8 item 08, Gmail style):  [ folders ]  [ message list  OR  the open inquiry ]
Clicking an inquiry replaces the list with the whole inquiry (reading pane + reply composer). Its top bar has
"Back to list" (same folder, filters, search and scroll position: the list is only hidden, never rebuilt for this)
and Previous / Next with "3 of 22", which move through the inquiries in the current list (inq-visible-ids).
Every inquiry shows WHERE it came from (its channel) and its REFERENCE NUMBER:
    Product Page  - "Contact Sales" on a product (the product name is shown with it)
    Service Page  - the Service Inquiry form on the Services page
    Contact Us    - the inquiry form on the Contact Us page
    Phone / Email / Walk-in - R4-08: received outside the website and typed in by staff with "New inquiry"
                    (same record, same ALR reference number, replied to, assigned and quoted the same way)
The folder rail has a "Channels" section for each one, and the Source filter narrows any view.
The reference number appears in the list, the reading pane, search, CSV export, and in every reply
emailed to the customer (subject line and message).

Other features: folders with counts (unread, starred, assigned to me, by status, archived, labels),
search + filters + sort, star / read / archive, bulk actions, status / priority / assignee / labels
per inquiry (autosaved), reply by email with templates, internal notes, activity thread, CSV export.
/admin/inquiries?open=<id> opens that inquiry directly (used by the dashboard).

Print / PDF (button in the reading pane) prints either:
    Inquiry record - the inquiry on letterhead, optionally with replies and internal notes
    Quotation      - a client quotation (line items, VAT, validity, delivery, warranty, payment terms)
The document is built in print_docs.py, loaded into a hidden frame and sent to the browser's print
dialog; choose "Save as PDF" there to get the PDF. Printing a quotation is logged in the activity thread.
"""
import csv
import io
import json
import re
import time
from datetime import date, datetime
from urllib.parse import parse_qs

from utils.ph_time import now_ph, to_ph, today_ph

import dash
import dash_bootstrap_components as dbc
from dash import ALL, MATCH, Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

import admin_ui as ui
import email_window as mail
import public_site.print_docs as print_docs
from pages.admin import quote_editor          # R4-13 to R4-15: quotation line items
from pages.admin import offer_editor          # D19-10: Offer details (equipment quotation)
from utils import quotations as Q               # Part E (Dec 17): Allura quotation format and revisions
from utils import signatures as SIGNATURES      # D18-06: optional signature images on quotations
from database.db_handler import (INQUIRY_LABELS, INQUIRY_PRIORITIES, INQUIRY_SOURCES, INQUIRY_STATUSES,
                                 SOURCE_DESCRIPTIONS, add_inquiry_message, bulk_update_inquiries,
                                 get_account_by_email, get_all_accounts, get_inquiries_by_ids, get_inquiry_detail,
                                 count_inquiry_folders, get_inquiry_messages, search_inquiries,
                                 update_inquiry_fields)
from database.db_handler import EMAIL_KINDS, email_history, get_inquiry_message, mark_reply_sent
from database.db_handler import OFFLINE_SOURCES, create_staff_inquiry
from database.db_handler import (add_inquiry_attachment, attach_to_message, delete_pending_attachment,
                                 get_inquiry_attachment_data, get_inquiry_attachments)
from utils.mailer import NOT_SET_UP, send_inquiry_reply
from database.db_handler import CHECKER_ROLES, PREPARER_ROLES
from utils.media import release_memory
from utils.site_content import fill

dash.register_page(__name__, path='/admin/inquiries')

ANY = '_'
FOLDERS_MAIN = [('inbox', 'Inbox', '✉'), ('unread', 'Unread', '●'), ('starred', 'Starred', '★'), ('mine', 'Assigned to me', '◎')]
FOLDERS_SOURCE = [('source:Product Page', 'Product Page', html.Span(className="dot dot-product")),
                  ('source:Service Page', 'Service Page', html.Span(className="dot dot-service")),
                  ('source:Contact Us', 'Contact Us', html.Span(className="dot dot-contact")),
                  # R4-08: received outside the website, typed in by staff
                  ('source:Phone', 'Phone', html.Span(className="dot dot-phone")),
                  ('source:Email', 'Email', html.Span(className="dot dot-email")),
                  ('source:Walk-in', 'Walk-in', html.Span(className="dot dot-walkin"))]
FOLDERS_STATUS = [('New', 'New', '◆'), ('Urgent', 'Urgent', '!'), ('In Progress', 'In Progress', '◐'), ('Resolved', 'Resolved', '✓')]
FOLDERS_OTHER = [('archived', 'Archived', '▤')]
FOLDER_TITLES = {f: t for f, t, _ in FOLDERS_MAIN + FOLDERS_SOURCE + FOLDERS_STATUS + FOLDERS_OTHER}
CHANNEL_NAMES = {'Product Page': "From the Product Page", 'Service Page': "From the Service Page",
                 'Contact Us': "From Contact Us", 'Phone': "By phone", 'Email': "By email", 'Walk-in': "Walk-in"}
FOLDER_TITLES.update({f'source:{s}': CHANNEL_NAMES.get(s, s) for s in INQUIRY_SOURCES})
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# R4-09: files that can go with a reply. The first bytes of each file are checked too, so a renamed file is refused.
ATTACH_TYPES = {
    '.pdf': ('application/pdf', (b'%PDF',)),
    '.png': ('image/png', (b'\x89PNG',)),
    '.jpg': ('image/jpeg', (b'\xff\xd8',)), '.jpeg': ('image/jpeg', (b'\xff\xd8',)),
    '.gif': ('image/gif', (b'GIF8',)),
    '.webp': ('image/webp', (b'RIFF',)),
    '.docx': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', (b'PK',)),
    '.xlsx': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', (b'PK',)),
}
ATTACH_MAX_TOTAL = 10 * 1048576          # 10 MB for all files of one reply
ATTACH_UPLOAD_MAX = 11 * 1048576         # the browser refuses a single file above this before uploading it

# Signature and phone number come from Admin › Website Content › Site settings ({company}, {email}, {phone})
SIGNATURE_TAIL = "{company}\n{email}  |  {phone}"
TEMPLATES = {
    'ack': ("Acknowledge receipt",
            "Dear {contact},\n\nThank you for reaching out to Allura Enterprise regarding {topic} (reference no. {ref}). "
            "We have received your inquiry and a member of our team will get back to you as soon as possible."),
    'quote': ("Quotation to follow",
              "Dear {contact},\n\nThank you for your interest in {topic}. We are preparing a formal quotation for "
              "{customer} and will send it to you shortly. It will include pricing, lead time, installation "
              "requirements and warranty coverage."),
    'details': ("Ask for more details",
                "Dear {contact},\n\nThank you for your inquiry regarding {topic}. So we can recommend the right "
                "configuration, could you share the following:\n\n  • Intended clinical use / department\n"
                "  • Expected patient volume per day\n  • Target delivery date and budget range\n"
                "  • Room dimensions or site layout, if available"),
    'visit': ("Schedule a site visit",
              "Dear {contact},\n\nRegarding {topic}, we would like to schedule a site visit at "
              "{customer} to assess the installation area and power requirements. Please let us know two or three "
              "dates and times that work for your team."),
    'service': ("Service request received",
                "Dear {contact},\n\nWe have logged your service request regarding {topic} under reference no. {ref}. "
                "Our field engineer will contact you to confirm the visit schedule. For urgent concerns, call us at "
                "{phone} and mention your reference number."),
    'close': ("Close the inquiry",
              "Dear {contact},\n\nThank you again for considering Allura Enterprise. We're marking inquiry {ref} as "
              "resolved, but please don't hesitate to reply to this email if you need anything else."),
}



def _folder_button(key, label, icon):
    return html.Button([
        html.Span(icon, className="ico"),
        html.Span(label),
        html.Span("", id={'type': 'inq-count', 'folder': key}, className="count"),
    ], id={'type': 'inq-folder', 'folder': key}, n_clicks=0, className="folder" + (" active" if key == 'inbox' else ""),
        title=SOURCE_DESCRIPTIONS.get(key[7:]) if key.startswith('source:') else None)


def _select(id_, options, placeholder=None, value=None, cls="a-input"):
    # dbc.Select hides an option whose value is '' so the "any / none" choice uses ANY ('_') instead
    opts = ([{'label': placeholder, 'value': ANY}] if placeholder is not None else []) + \
           [o if isinstance(o, dict) else {'label': o, 'value': o} for o in options]
    if value is None:
        value = ANY if placeholder is not None else opts[0]['value']
    return ui.select(id=id_, options=opts, value=value, className=cls)


def _v(x):
    """Select value -> None when it's the "any / none" choice."""
    return None if x in (None, '', ANY) else x


def _field(label, component, hint=None):
    return html.Div([html.Label(label, className="a-label"), component,
                     html.Div(hint, className="pr-hint") if hint else None])


def _print_modal(accounts=()):
    """Print / PDF window: choose the document, adjust it, then print."""
    record_opts = html.Div([
        html.Div("Include", className="a-label"),
        dbc.Checklist(id='inq-pr-include', value=['thread'], className="pr-checks", options=[
            {'label': "Email replies sent to the client", 'value': 'thread'},
            {'label': "Internal notes and activity (team only, don't send to the client)", 'value': 'internal'},
        ]),
    ], id='inq-pr-record-opts')

    # Part E (R4-10 to R4-12, Dec 17): Allura's own quotation format (utils/quotations.py). Template parts come from
    # Website Content › Quotation settings; everything here is for this client. The lines editor is
    # pages/admin/quote_editor.py (R4-13 to R4-15: Enter to the next box, numbers-only checks).
    def area(id_, h=64, **kw):
        return dbc.Textarea(id=id_, className="a-input", style={'height': f'{h}px'}, **kw)
    quote_opts = html.Div([
        _field("Saved quotations of this inquiry", ui.select(id='inq-pr-saved', value='new', className="a-input",
                                                             options=[{'label': "New quotation", 'value': 'new'}]),
               "Open one to print it again or to make a revision (change the Quotation No., e.g. add rev.01)."),
        html.Div([
            _field("Quotation No. *", dbc.Input(id='inq-pr-qno', className="a-input", placeholder="e.g. 2026-070"),
                   "Typed by you, e.g. 2026-026 rev.01. Printed top right with the inquiry's ALR ref. under it."),
            _field("Date", dbc.Input(id='inq-pr-date', type='date', className="a-input")),
        ], className="pr-grid mt-2"),
        html.Div("Addressed to", className="pr-sec"),
        html.Div([
            _field("Name *", dbc.Input(id='inq-pr-rname', className="a-input", placeholder="e.g. Dr. Juan Dela Cruz"),
                   "Printed in bold."),
            _field("Title / position", dbc.Input(id='inq-pr-rtitle', className="a-input",
                                                 placeholder="e.g. Chief of Hospital")),
            _field("Hospital or company", dbc.Input(id='inq-pr-rinst', className="a-input")),
            _field("Address (optional)", dbc.Input(id='inq-pr-raddr', className="a-input")),
        ], className="pr-grid"),
        _field("Greeting", dbc.Input(id='inq-pr-salutation', className="a-input", placeholder="e.g. Dear Dr. Dela Cruz,")),
        # D19-10 A3: for an equipment quotation; with both filled, the default opening names them. The name of the
        # offer (doc['product']) is also the Price Summary's description and the Offer pages' heading (Dec 19).
        html.Div([
            _field("Principal (optional)", dbc.Input(id='inq-pr-principal', className="a-input",
                                                     placeholder="e.g. the manufacturer we represent")),
            _field("Name of the offer (optional)", dbc.Input(id='inq-pr-product', className="a-input",
                                                             placeholder="e.g. Sample Imaging System"),
                   "Printed in the Price Summary (first line) and as the heading of the Offer pages."),
        ], className="pr-grid"),
        _field("Opening", area('inq-pr-intro', 96),
               "A blank line starts a new paragraph. With Principal and Name of the offer filled, the default "
               "opening reads “On behalf of our principal, …, we are pleased to submit our price offer for the … "
               "for your perusal.” You can still type your own."),
        # D19-10 A2: one picture printed centred under the opening
        _field("Main photo (optional)", html.Div([
            dcc.Dropdown(id='inq-pr-mainphoto', options=[], clearable=True, searchable=True,
                         placeholder="Choose a product photo…", className="qli-photo"),
            dcc.Upload(html.Button(ui.ic("Upload", "upload"), type="button", className="a-btn a-btn-outline a-btn-sm"),
                       id='inq-pr-mainphoto-up', accept="image/*", multiple=False),
        ], className="qli-photo-row"), "Printed centred under the opening, about 6.3 cm wide."),
        html.Div(id='inq-pr-mainphoto-msg', className="qli-err"),

        html.Div("Offer summary", className="pr-sec"),
        _field("Summary layout", ui.select(id='inq-pr-layout', value='detailed', className="a-input",
                                           options=[{'label': lb, 'value': v} for v, lb in Q.SUMMARY_LAYOUTS]),
               "Price summary prints “Price Summary:” with Description | Unit Price (VAT Inc when VAT inclusive)."),
        html.Div(className="mt-2"),
        quote_editor.editor(),
        html.Div([
            _field("VAT", ui.select(id='inq-pr-vat', value='none', className="a-input",
                                     options=[{'label': label, 'value': v} for v, label in Q.VAT_MODES])),
            html.Div(id='inq-pr-total', className="pr-total"),
        ], className="pr-grid mt-2"),

        html.Div("Offer details (optional)", className="pr-sec"),
        offer_editor.editor(),

        html.Div("Terms and Conditions", className="pr-sec"),
        html.Div("Filled in from Website Content › Quotation settings; change them for this client if needed. "
                 "A term left empty is not printed. Bank details come from Quotation settings. Use the arrows to "
                 "change the order they are printed in.", className="pr-hint mb-2"),
        dcc.Store(id='inq-pr-term-order', data=Q.TERM_KEYS),
        html.Div([_term_box(key, label) for key, label in Q.TERMS], className="pr-grid pr-terms"),
        html.Div(["Line breaks are kept. Put ", html.B("**two stars**"), " around words to make them bold."],
                 className="pr-hint mt-1"),
        _field("Closing paragraph", area('inq-pr-closing', 70)),

        html.Div("Signatories", className="pr-sec"),
        # D19-01: the client fills in and signs "Reviewed and recommended by" on the printed copy
        html.Div("“Reviewed and recommended by” is printed blank for the client to fill in and sign.",
                 className="pr-hint mb-2"),
        # D19-02: who signs is chosen from the accounts by Admin role; they sign in the admin site after saving
        # (Prepared by first, then Checked by), then the preparer sends it. Either can be switched off.
        dbc.Checkbox(id='inq-pr-house', value=False, className="pr-house",
                     label="House account (no Checked by)"),
        html.Div([
            html.Div([
                dbc.Switch(id='inq-pr-prep-on', value=True, label=html.B("Prepared by"), className="pr-sig-switch"),
                html.Div([
                    _field("Name", ui.select(id='inq-pr-prep-acc', className="a-input", placeholder="Choose…",
                                             options=_signer_options(accounts, PREPARER_ROLES)),
                           "Admin role Quotation Preparer or Quotation Checker (Sales or Service)."),
                    _field("Designation", dbc.Input(id='inq-pr-prep-title', className="a-input"),
                           "Their job title; change it here if needed."),
                ], id='inq-pr-prep-box'),
            ], className="pr-sig-col"),
            html.Div([
                dbc.Switch(id='inq-pr-chk-on', value=True, label=html.B("Checked by"), className="pr-sig-switch"),
                html.Div([
                    _field("Name", ui.select(id='inq-pr-chk-acc', className="a-input", placeholder="Choose…",
                                             options=_signer_options(accounts, CHECKER_ROLES)),
                           "Admin role Quotation Checker."),
                    _field("Designation", dbc.Input(id='inq-pr-chk-title', className="a-input")),
                ], id='inq-pr-chk-box'),
            ], className="pr-sig-col"),
        ], className="pr-grid"),
        html.Div("After saving, the signatories sign it in the inquiry's Quotations list with the signature saved in "
                 "My Account: Prepared by first, then Checked by. Then the preparer sends it to the customer. "
                 "Each step is emailed to the next person.", className="pr-hint mt-1"),
    ], id='inq-pr-quote-opts', style={'display': 'none'})

    return dbc.Modal(dbc.ModalBody([
        html.Div([
            html.Div([
                html.H4("Print or save as PDF"),
                html.P(["Opens your browser's print window. To get a PDF, choose ",
                        html.B("Save as PDF"), " as the printer."], className="modal-sub mb-0"),
            ]),
            html.Button(type="button", id='inq-pr-x', className="btn-close ms-auto", **{"aria-label": "Close"}),
        ], className="d-flex align-items-start gap-3 mb-3"),

        dbc.RadioItems(id='inq-pr-kind', value='record', className="pr-kind", inline=True,
                       inputClassName="btn-check", labelClassName="pr-kind-btn",
                       labelCheckedClassName="active", options=[
                           {'label': html.Span([html.B("Inquiry record"),
                                                html.Span("The inquiry on letterhead, for filing")]), 'value': 'record'},
                           {'label': html.Span([html.B("Quotation"),
                                                html.Span("Prices and terms, to send to the client")]), 'value': 'quote'},
                       ]),
        html.Div([record_opts, quote_opts], className="mt-3"),
        html.Div(id='inq-pr-status', className="mt-2"),
        # Pop-up for anything missing before printing (UAT T5.4: the note should be in a window)
        dbc.Modal(dbc.ModalBody([
            html.Div([html.Span("!", className="warn-badge"), html.H5("Before printing", className="mb-0")],
                     className="d-flex align-items-center gap-2 mb-2"),
            html.Div(id='inq-pr-warn-body'),
            html.Div(html.Button(ui.ic("OK, I'll fix it", "check"), id='inq-pr-warn-ok', n_clicks=0, className="a-btn a-btn-primary"),
                     className="modal-actions"),
        ]), id='inq-pr-warn', is_open=False, centered=True, size='sm', className="a-modal pr-warn-modal"),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='inq-pr-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Print / Save as PDF", "print"), id='inq-pr-go', n_clicks=0, className="a-btn a-btn-primary"),
            html.Button(ui.ic("Save and make PDF", "save"), id='inq-pr-qsave', n_clicks=0, className="a-btn a-btn-primary",
                        style={'display': 'none'}),
        ], className="modal-actions"),
    ]), id='inq-pr-modal', is_open=False, size='xl', centered=True, scrollable=True, className="a-modal")


def _term_box(key, label):
    """D19-10 A4: one term with Move up / Move down (the order is kept per quotation in doc['term_order'])."""
    btn = "a-btn a-btn-outline a-btn-sm a-btn-icon"
    return html.Div([
        html.Div([
            html.Label(label, className="a-label mb-0", htmlFor=json.dumps({'key': key, 'type': 'inq-pr-term'},
                                                                           sort_keys=True, separators=(',', ':'))),
            html.Div([
                html.Button(ui.icon("chevron_down"), id={'type': 'inq-pr-term-mv', 'key': key, 'dir': 'up'}, n_clicks=0,
                            type="button", className=btn + " mv-up", **ui.named(f"Move {label} up")),
                html.Button(ui.icon("chevron_down"), id={'type': 'inq-pr-term-mv', 'key': key, 'dir': 'down'},
                            n_clicks=0, type="button", className=btn, **ui.named(f"Move {label} down")),
            ], className="ms-auto d-flex gap-1"),
        ], className="d-flex align-items-center gap-2 mb-1"),
        dbc.Textarea(id={'type': 'inq-pr-term', 'key': key}, className="a-input", style={'height': '58px'}),
    ], id={'type': 'inq-pr-term-box', 'key': key})


def _signer_options(accounts, roles):
    """D19-02: active accounts whose Admin role may sign this block."""
    return [{'label': a['name'] + (f" · {a['job_title']}" if a.get('job_title') else ''), 'value': a['id']}
            for a in accounts if a.get('role') in roles]


def _quote_done_window():
    """After a quotation is saved: open its PDF (a link, so no pop-up blocker); sign it if you sign first (D19-02)."""
    return dbc.Modal(dbc.ModalBody([
        html.Div(id='inq-q-done-body'),
        html.Div([
            html.A(ui.ic("Open PDF", "external_link"), id='inq-q-open', href='#', target='_blank', rel='noopener',
                   className="a-btn a-btn-outline a-btn-lg"),
            html.Button(ui.ic("Close", "close"), id='inq-q-done-x', n_clicks=0, className="a-btn a-btn-outline a-btn-lg"),
        ], className="modal-actions justify-content-center flex-wrap"),
    ]), id='inq-q-done', is_open=False, centered=True, className="a-modal inquiry-done-modal")


def _sign_window():
    """D19-02: "Sign quotation …?" confirmation, then the result in a window (same style as the inquiry forms)."""
    return html.Div([
        dbc.Modal(dbc.ModalBody([
            html.H4("Sign this quotation?", id='inq-sign-title'),
            html.Div(id='inq-sign-text', className="modal-sub"),
            html.Div([
                html.Button(ui.ic("Cancel", "close"), id='inq-sign-cancel', n_clicks=0, className="a-btn a-btn-outline"),
                html.Button(ui.ic("Sign", "edit"), id='inq-sign-ok', n_clicks=0, className="a-btn a-btn-primary"),
            ], className="modal-actions"),
        ]), id='inq-sign-modal', is_open=False, centered=True, className="a-modal"),
        dcc.Store(id='inq-sign-pending'),
        ui.message_window('inq-sign'),
    ])


def quotations_sent(iq, files, author, s_email):
    """D19-02: a reply that went out with a signed quotation's PDF marks that quotation as sent."""
    qids = [f['quotation_id'] for f in files or [] if f and f.get('quotation_id')]
    for r in Q.mark_sent(qids, author):
        add_inquiry_message(iq['id'], 'event', f"sent quotation {r['quotation_no']} to the customer by email",
                            author=author, author_email=s_email)
        notify_sent(r, iq, author, s_email)


def notify_sent(row, iq, actor, actor_email=None):
    """D19-04: emails the other signatories and the assignee that the quotation went to the customer."""
    from utils import notify
    return bool(notify.quotation_sent(row, actor, actor_email))


def notify_signer(qid, who, actor, actor_email=None):
    """D19-04: emails the person who signs next (who) or, with who=None, the one who sends it. True if emailed."""
    from utils import notify
    row = Q.get(qid)
    return bool(row and notify.quotation_turn(row, who, actor, actor_email))


def _new_inquiry_modal(accounts):
    """R4-08 (Dec 16 Round 4 UAT): New inquiry, for inquiries received by phone, email or walk-in. Saved as a normal
    inquiry (with its ALR reference number), so staff reply, assign and quote it like a website inquiry."""
    def f(label, comp, req=False, full=False, hint=None):
        return html.Div([html.Label([label, html.Span(" *", className="req") if req else None], className="a-label"),
                         comp, html.Div(hint, className="a-help") if hint else None], className="full" if full else None)
    return dbc.Modal(dbc.ModalBody([
        html.Div([html.H4("New inquiry"),
                  html.Button(id='inq-new-x', n_clicks=0, className="btn-close", **{'aria-label': 'Close'})],
                 className="d-flex justify-content-between align-items-center"),
        html.P("For an inquiry that came by phone, email or a walk-in visit. It gets an ALR reference number and is "
               "handled like a website inquiry (assign, reply, quotation).", className="modal-sub"),
        html.Div([
            f("Received by", dbc.RadioItems(id='inq-new-source', options=[{'label': s, 'value': s} for s in OFFLINE_SOURCES],
                                            value='Phone', inline=True, className="inq-new-source"), req=True, full=True),
            f("Customer / hospital name", dbc.Input(id='inq-new-customer', className="a-input",
                                                    placeholder="e.g. Bicol Regional Hospital"), req=True, full=True),
            f("Contact person", dbc.Input(id='inq-new-person', className="a-input", placeholder="e.g. Dr. Ana Reyes")),
            f("Department and title", dbc.Input(id='inq-new-dept', className="a-input", placeholder="e.g. Radiology, Head")),
            f("Contact no.", dbc.Input(id='inq-new-phone', className="a-input", placeholder="+63 9XX XXX XXXX")),
            f("Email", dbc.Input(id='inq-new-email', type='email', className="a-input", placeholder="name@hospital.ph"),
              hint="Needed to reply by email from the website."),
            f("Office address", dbc.Input(id='inq-new-address', className="a-input"), full=True),
            f("Product or service (optional)", dbc.Input(id='inq-new-detail', className="a-input",
                                                         placeholder="e.g. Affiniti 70, or Preventive maintenance"), full=True),
            f("What they need", dbc.Textarea(id='inq-new-inquiry', className="a-input", style={'height': '110px'},
                                             placeholder="What the customer asked for, in their words."), req=True, full=True),
            f("Remarks (optional)", dbc.Textarea(id='inq-new-remarks', className="a-input", style={'height': '60px'}), full=True),
            f("Priority", _select('inq-new-priority', INQUIRY_PRIORITIES, None, value='Normal')),
            f("Assign to", _select('inq-new-assignee', [{'label': a['name'], 'value': str(a['id'])} for a in accounts],
                                   'Unassigned')),
        ], className="form-grid"),
        html.Div([
            html.Button(ui.ic("Cancel", "close"), id='inq-new-cancel', n_clicks=0, className="a-btn a-btn-outline"),
            html.Button(ui.ic("Save inquiry", "save", label_id='inq-new-save-label'), id='inq-new-save', n_clicks=0,
                        className="a-btn a-btn-primary"),
        ], className="modal-actions"),
    ]), id='inq-new-modal', size='lg', centered=True, scrollable=True, is_open=False, className="a-modal", backdrop='static')


def layout():
    accounts = [a for a in get_all_accounts() if (a.get('status') or 'Active') == 'Active']
    assignee_opts = [{'label': 'Unassigned', 'value': 'unassigned'}] + \
                    [{'label': a['name'], 'value': str(a['id'])} for a in accounts]

    folders = html.Div([
        html.Div("Mailbox", className="a-section-title"),
        *[_folder_button(*f) for f in FOLDERS_MAIN],
        html.Div(className="folder-divider"),
        html.Div("Channels", className="a-section-title"),
        *[_folder_button(*f) for f in FOLDERS_SOURCE],
        html.Div(className="folder-divider"),
        html.Div("Status", className="a-section-title"),
        *[_folder_button(*f) for f in FOLDERS_STATUS],
        html.Div(className="folder-divider"),
        *[_folder_button(*f) for f in FOLDERS_OTHER],
        html.Div(className="folder-divider"),
        html.Div("Labels", className="a-section-title"),
        *[_folder_button(f"label:{lb}", lb, '#') for lb in INQUIRY_LABELS],
    ], className="a-card folders")

    filters = html.Div([
        ui.labeled("Search", html.Div(dbc.Input(id='inq-search', type='search', debounce=True, className="a-input",
                           placeholder="Reference no., customer, contact, email, phone, product or message…"),
                 className="a-search"), for_id='inq-search', cls="grow"),
        ui.labeled("Channel", _select('inq-f-source', [{'label': CHANNEL_NAMES.get(s, s), 'value': s} for s in INQUIRY_SOURCES],
                                      'All channels'),
                   for_id='inq-f-source', cls="fit"),
        ui.labeled("Priority", _select('inq-f-priority', INQUIRY_PRIORITIES, 'Any priority'), for_id='inq-f-priority', cls="fit"),
        ui.labeled("Assigned to", _select('inq-f-assignee', assignee_opts, 'Anyone'), for_id='inq-f-assignee', cls="fit"),
        ui.labeled("Received", _select('inq-f-period', [{'label': 'Today', 'value': 'today'}, {'label': 'Last 7 days', 'value': '7d'},
                                          {'label': 'Last 30 days', 'value': '30d'}, {'label': 'Last 90 days', 'value': '90d'},
                                          {'label': 'This year', 'value': 'year'}], 'Any time'), for_id='inq-f-period', cls="fit"),
        ui.labeled("Sort by", _select('inq-sort', [{'label': 'Newest first', 'value': 'newest'}, {'label': 'Oldest first', 'value': 'oldest'},
                                      {'label': 'Recently updated', 'value': 'updated'}, {'label': 'Priority', 'value': 'priority'},
                                      {'label': 'Status', 'value': 'status'}, {'label': 'Customer A–Z', 'value': 'customer'}],
                         None, value='newest'), for_id='inq-sort', cls="fit"),
    ], className="a-toolbar mb-3")

    message_list = html.Div([
        html.Div([
            html.Div([
                html.Div([
                    dbc.Checkbox(id='inq-select-all', value=False, className="me-1"),
                    html.Span(id='inq-list-title', className="fw-bold", style={'color': 'var(--dark-green)'}),
                ], className="d-flex align-items-center gap-1"),
                html.Span(id='inq-list-count'),
            ], className="inq-list-meta"),
        ], className="inq-list-tools"),
        html.Div([
            html.Span(id='inq-bulk-count', className="fw-bold me-1", style={'fontSize': '.8rem'}),
            html.Button(ui.ic("Mark read", "check"), id='inq-bulk-read', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            html.Button(ui.ic("Mark unread", "bell"), id='inq-bulk-unread', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            html.Button(ui.ic("Star", "star"), id='inq-bulk-star', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            html.Button(ui.ic("Archive", "archive"), id='inq-bulk-archive', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
            ui.labeled("Set status", _select('inq-bulk-status', INQUIRY_STATUSES, 'Choose…', cls="a-input form-select-sm"),
                       for_id='inq-bulk-status'),
            ui.labeled("Assign to", _select('inq-bulk-assign', assignee_opts, 'Choose…', cls="a-input form-select-sm"),
                       for_id='inq-bulk-assign'),
        ], id='inq-bulkbar', className="inq-bulkbar", style={'display': 'none'}),
        dcc.Loading(html.Div(id='inq-list'), type='dot', color='#006400', parent_className="inq-list",
                    overlay_style={'visibility': 'visible', 'opacity': .6}),
    ], id='inq-list-card', className="a-card inq-list-card")

    reader = html.Div([
        html.Div([
            html.Img(src='/assets/icons/inquiries.svg'),
            html.H5("Select an inquiry to read it", className="mb-1"),
            html.Div("Replies, notes and status changes all live here.", style={'fontSize': '.85rem'}),
        ], id='inq-reader-empty', className="reader-empty"),

        # C-17: the reading pane is a stack of cards with the same padding, gap and header (icon + title):
        # Summary, Handle this inquiry, Details, Message and conversation, Reply.
        html.Div([
          # Dec 8 item 08: back to the list, and previous / next through the current list
          html.Div([
              html.Button(ui.ic("Back to list", "arrow_left"), id='inq-back', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
              html.Span(id='inq-pos', className="inq-pos ms-auto"),
              html.Button(ui.icon("chevron_right", rotate=180), id='inq-prev', n_clicks=0,
                          className="a-btn a-btn-outline a-btn-sm a-btn-icon", **ui.named("Previous inquiry")),
              html.Button(ui.icon("chevron_right"), id='inq-next', n_clicks=0,
                          className="a-btn a-btn-outline a-btn-sm a-btn-icon", **ui.named("Next inquiry")),
          ], className="reader-nav"),
          html.Div([
            html.Div([
                _pane_card("inquiries", "Summary", [
                    html.Div(id='inq-reader-head', style={'minWidth': 0}),
                    html.Div([
                        html.Button(ui.ic("Print / PDF", "print"), id='inq-act-print', n_clicks=0,
                                    className="a-btn a-btn-outline a-btn-sm", title="Print the inquiry or a quotation"),
                        # Text labels, not symbols (docs/BRAND_RULES.md 3: icons only from the Allura set)
                        html.Button(ui.ic("Star", "star"), id='inq-act-star', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
                        html.Button(ui.ic("Mark unread", "bell"), id='inq-act-unread', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
                        html.Button(ui.ic("Archive", "archive"), id='inq-act-archive', n_clicks=0, className="a-btn a-btn-outline a-btn-sm"),
                    ], className="reader-actions"),
                ]),

                # UAT D-16: everything staff do to handle an inquiry (assign, status, internal note) in one card
                _pane_card("settings", "Handle this inquiry", [
                    html.Div([
                        html.Div([html.Label("Assigned to", className="a-label", htmlFor='inq-ctl-assignee'),
                                  html.Div([
                                      _select('inq-ctl-assignee', [{'label': a['name'], 'value': str(a['id'])} for a in accounts],
                                              'Unassigned', cls="a-input"),
                                      html.Button(ui.ic("Assign to me", "user_plus"), id='inq-assign-me', n_clicks=0,
                                                  className="a-btn a-btn-outline a-btn-sm", title="Assign this inquiry to yourself"),
                                  ], className="handle-assign")]),
                        html.Div([html.Label("Status", className="a-label", htmlFor='inq-ctl-status'),
                                  _select('inq-ctl-status', INQUIRY_STATUSES, None, value='New', cls="a-input")]),
                        html.Div([html.Label("Priority", className="a-label", htmlFor='inq-ctl-priority'),
                                  _select('inq-ctl-priority', INQUIRY_PRIORITIES, None, value='Normal', cls="a-input")]),
                        html.Div([html.Label("Labels", className="a-label"),
                                  dcc.Dropdown(id='inq-ctl-labels', options=INQUIRY_LABELS, multi=True, value=[],
                                               placeholder="Add labels", clearable=True, searchable=True)]),
                    ], className="reader-controls"),
                    html.Div([
                        html.Label(["Internal note ", html.Span("(team only, never sent to the client)", className="handle-hint")],
                                   className="a-label", htmlFor='inq-note-body'),
                        dbc.Textarea(id='inq-note-body', className="a-input", style={'height': '70px'},
                                     placeholder="e.g. Called the client, waiting for their PO."),
                        html.Div([html.Div(id='inq-note-status', className="composer-status mt-0"),
                                  html.Button(ui.ic("Add note", "note"), id='inq-add-note', n_clicks=0, className="a-btn a-btn-primary a-btn-sm ms-auto")],
                                 className="composer-row mt-2"),
                    ], className="handle-note"),
                ], extra=html.Span("Changes save automatically.", className="handle-hint")),

                # Details and Message and conversation (drawn by render_reader)
                html.Div(id='inq-reader-body', className="reader-cards"),

                _pane_card("reply", "Reply to the client by email", [
                    html.Div([
                        html.Div([
                            ui.labeled("Subject", dbc.Input(id='inq-reply-subject', className="a-input", placeholder="Subject"),
                                       for_id='inq-reply-subject', cls="grow"),
                            ui.labeled("Template", _select('inq-template', [{'label': v[0], 'value': k} for k, v in TEMPLATES.items()],
                                             'Insert template…', cls="a-input"), for_id='inq-template', cls="fit-200"),
                        ], className="composer-row mb-2"),
                        # R4-06: larger box (about 10 lines) that grows with the text, up to 60% of the screen
                        dbc.Textarea(id='inq-reply-body', className="a-input auto-grow reply-box",
                                     style={'height': '220px', 'minHeight': '220px'},
                                     placeholder="Write your reply to the client. It is emailed from Allura (with the reference "
                                                 "number) and saved to this thread."),
                        # R4-09: files sent with the reply (kept with it in the history)
                        html.Div([
                            dcc.Upload(html.Span(ui.ic("Attach files", "upload"), className="a-btn a-btn-outline a-btn-sm"),
                                       id='inq-attach-upload', multiple=True, max_size=ATTACH_UPLOAD_MAX,
                                       accept=",".join(ATTACH_TYPES)),
                            html.Span("PDF, pictures, Word (.docx) or Excel (.xlsx); up to 10 MB in total.",
                                      className="handle-hint"),
                        ], className="attach-row mt-2"),
                        html.Div(id='inq-attach-list', className="attach-list"),
                        html.Div([
                            ui.labeled("After sending", _select('inq-reply-then', [{'label': 'Set to In Progress', 'value': 'In Progress'},
                                                                {'label': 'Set to Resolved', 'value': 'Resolved'}],
                                             'Keep current status', cls="a-input form-select-sm"), for_id='inq-reply-then', cls="fit-200"),
                            html.Button(ui.ic("Send reply", "send"), id='inq-send', n_clicks=0, className="a-btn a-btn-primary ms-auto"),
                        ], className="composer-row mt-2"),
                    ], id='inq-compose-reply'),
                    html.Div(id='inq-compose-status', className="composer-status"),
                ], extra=html.Span("Saved to the conversation above.", className="handle-hint")),
            ], className="reader-stack"),
          ], id='inq-reader-scroll', className="reader-scroll"),
        ], id='inq-reader-main', className="flex-column", style={'display': 'none', 'height': '100%', 'minHeight': 0}),   # no d-flex: it would override display:none
    ], id='inq-reader-card', className="a-card reader", style={'display': 'none'})

    return html.Div([
        dcc.Store(id='inq-folder', data='inbox'),
        dcc.Store(id='inq-active', data=None),
        dcc.Store(id='inq-refresh', data=0),
        dcc.Interval(id='inq-count-tick', interval=60_000),   # D18-04: sidebar counts refresh every minute
        dcc.Store(id='inq-visible-ids', data=[]),
        dcc.Store(id='inq-nav-ids', data=None),
        dcc.Store(id='inq-anim-done'),
        dcc.Store(id='inq-grow-done'),           # R4-06 / R4-07: outputs for the two browser-only callbacks
        dcc.Store(id='inq-status-done'),   # the list's order when an inquiry was opened (Previous / Next)
        dcc.Store(id='inq-print-doc', data=None),
        dcc.Download(id='inq-download'),
        # Hidden frame the printable document is loaded into (see the clientside callback at the bottom)
        # The A4-sized frame sits in a zero-size box that hides its overflow, so it never makes the page longer
        # (it used to leave a blank band under the inbox). Its own A4 layout for printing is unchanged.
        html.Div(html.Iframe(id='inq-print-frame', title="Print preview",
                             style={'position': 'absolute', 'left': '-10000px', 'top': 0, 'width': '210mm', 'height': '297mm',
                                    'border': 0}),
                 className="no-print", style={'position': 'absolute', 'width': 0, 'height': 0, 'overflow': 'hidden'}),
        html.Div(id='inq-print-dummy', style={'display': 'none'}),
        _print_modal(accounts),
        _quote_done_window(),
        _sign_window(),
        dcc.Store(id='inq-q-last'),              # Part E: the quotation just saved (its id)
        _new_inquiry_modal(accounts),
        ui.message_window('inq-new'),
        ui.message_window('inq-att'),
        dcc.Store(id='inq-attach-ids', data=[]),   # R4-09: files chosen for the next reply (ids only, never the files)
        dcc.Store(id='inq-retry-msg'),           # the reply to send again with Try again (D15-02)
        mail.sending_window('inq'),
        mail.result_window('inq'),

        ui.page_header(
            "Inquiries",
            "Every quote and service request: from the website, or logged by staff (phone, email, walk-in).",
            crumbs=[ui.ADMIN_HOME, ("Inquiries", None)], guide='manual-4',
            actions=[html.Button(ui.ic("New inquiry", "plus"), id='inq-new-open', n_clicks=0, className="a-btn a-btn-light",
                                 title="Log an inquiry received by phone, email or walk-in (R4-08)"),
                     html.Button(ui.ic("Export CSV", "download"), id='inq-export', n_clicks=0, className="a-btn a-btn-light")],
        ),
        html.Div([
            dbc.Alert(id='inq-toast', is_open=False, duration=5000, dismissable=True,
                      className="a-alert a-alert-ok mb-3"),
            filters,
            html.Div([folders, html.Div([message_list, reader], className="inbox-main")], className="inbox"),
        ], className="admin-container"),
    ], className="admin-shell")


# ---------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------
def _me(session_email):
    return get_account_by_email(session_email) if session_email else None


def _clicked():
    """True only for a real click (ignores components that were just re-rendered)."""
    return bool(ctx.triggered_id) and bool(ctx.triggered and ctx.triggered[0].get('value'))


def _subject_line(text, n=70):
    first = (text or '').strip().split('\n')[0]
    return first if len(first) <= n else first[:n].rsplit(' ', 1)[0] + '…'


def _topic(iq):
    """The product for Contact Sales quotes, otherwise the first sentence of the client's message."""
    first = re.split(r'(?<=[.!?])\s|\n', (iq.get('machine_inquiry') or '').strip(), maxsplit=1)[0]
    return iq.get('source_detail') or _subject_line(first, 80).rstrip('.!?…') or 'your request'


def _template_topic(iq):
    """D17-01: what a reply template says the inquiry is about. The product the client chose on the website (or the
    one typed by staff) when there is one; otherwise a general phrase. The client's own message is never put into
    the sentence (it used to read e.g. "Thank you for your interest in Our CT scanner UPS is beeping")."""
    return (iq.get('source_detail') or '').strip() or "the equipment and services you asked about"


def _row(iq, active_id):
    labels = [lb for lb in (iq.get('labels') or '').split(',') if lb]
    cls = "inq-row" + ("" if iq['is_read'] else " unread") + (" active" if iq['id'] == active_id else "")
    tags = [ui.status_chip(iq['status']), ui.source_chip(iq['source'])]
    tags += [html.Span(lb, className="chip chip-label plain") for lb in labels[:2]]
    meta = []
    if iq.get('reply_count'):
        meta.append(f"{iq['reply_count']} {'reply' if iq['reply_count'] == 1 else 'replies'}")
    if iq.get('assignee_name'):
        meta.append(iq['assignee_name'].split(' ')[0])
    subject = _subject_line(iq.get('machine_inquiry'))
    if iq.get('source_detail'):
        subject = f"{iq['source_detail']} — {subject}"
    return html.Div([
        dbc.Checkbox(id={'type': 'inq-check', 'index': iq['id']}, value=False),
        html.Button("★" if iq['is_starred'] else "☆", id={'type': 'inq-star', 'index': iq['id']}, n_clicks=0,
                    className="star-btn" + (" on" if iq['is_starred'] else ""), title="Star",
                    **{'aria-label': 'Unstar' if iq['is_starred'] else 'Star'}),
        # Dec 8 item 08: the list is full width, so each row reads across: who | subject and tags | when
        html.Div([
            html.Div([
                html.Div([html.Span(className=f"prio prio-{iq['priority']}", title=f"{iq['priority']} priority"),
                          html.Span(iq.get('customer_name') or '(no name)', className="name")], className="inq-row-top"),
                html.Div(iq.get('reference_no') or '', className="refline"),
            ], className="inq-c-who"),
            html.Div([html.Div(subject, className="subject"), html.Div(tags, className="inq-row-tags")], className="inq-c-text"),
            html.Div([html.Span(ui.short_when(iq.get('created_at')), className="when"),
                      html.Span("  ·  ".join(meta), className="meta") if meta else None], className="inq-c-when"),
        ], id={'type': 'inq-open', 'index': iq['id']}, n_clicks=0, className="inq-row-main"),
    ], className=cls)


def _pane_card(icon_name, title, body, extra=None):
    """C-17: one card of the reading pane, with a small header (icon + title, optional note on the right)."""
    return html.Div([
        html.Div([html.Span(ui.icon(icon_name), className="ip-ico"), html.H6(title), extra], className="ip-head"),
        html.Div(body, className="ip-body"),
    ], className="ip-card")


def _quote_stage(h, me_id):
    """D19-02: where a quotation is in the flow (sign → check → send), with the button for the person whose turn
    it is."""
    row = Q.get(h['id']) or {}
    doc = row.get('doc') or {}
    st, who = Q.stage(row) if row else ('ready', None)
    btn = None
    if st == 'old':
        return html.Div(html.Span("Saved before signing in the admin site (Dec 19): sign the printed copy by hand",
                                  className="q-stage sent"), className="q-stage-row")
    if st == 'sent':
        text = f"Sent to the customer {ui.fmt_date(row['sent_at'], True)}" + (f" by {row['sent_by']}" if row.get('sent_by') else "")
        cls = "q-stage sent"
    elif st == 'sign':
        p = (doc.get('signatories') or {}).get(who) or {}
        done = [Q.label(w) for w, x in Q.needed(doc) if x.get('signed_at')]
        text = (f"Signed: {', '.join(done)}. " if done else "") + \
            f"Waiting for {p.get('name') or 'someone to be chosen'} to sign as {Q.label(who)}"
        cls = "q-stage wait"
        if p.get('account_id') and p.get('account_id') == me_id:
            btn = html.Button(ui.ic(f"Sign as {Q.label(who)}", "edit"), id={'type': 'inq-q-sign', 'qid': h['id'], 'who': who, 'at': 'list'},
                              n_clicks=0, className="a-btn a-btn-primary a-btn-sm")
    else:
        sender = next((p for _, p in Q.needed(doc)), {})
        text = f"Signed. Ready for {sender.get('name') or 'the preparer'} to send to the customer"
        cls = "q-stage ready"
        if sender.get('account_id') == me_id:
            btn = html.Button(ui.ic("Send to customer", "send"), id={'type': 'inq-q-send', 'qid': h['id']}, n_clicks=0,
                              className="a-btn a-btn-primary a-btn-sm")
    return html.Div([html.Span(text, className=cls), btn], className="q-stage-row")


def _quotations_card(iq, me_id=None):
    """R4-12 (Part E): every saved quotation of the inquiry (newest first), each with Open PDF. A new number (e.g.
    "2026-070 rev.01") is a new revision; the earlier ones stay. None saved: no card."""
    rows = Q.history(iq['id'])
    if not rows:
        return None
    items = []
    for h in rows:
        doc = (Q.get(h['id']) or {}).get('doc') or {}
        r = doc.get('recipient') or {}
        name = Q.file_name(h['quotation_no'], r.get('institution') or r.get('name'))
        when = ui.fmt_date(h['saved_at'], True)
        who = h.get('updated_by') or h.get('created_by') or ''
        items.append(html.Li([
            html.Div([html.B(f"Quotation No. {h['quotation_no']}"),
                      html.Span(f"PHP {Q.money(float(h['total'] or 0))} · saved {when}" + (f" by {who}" if who else ""),
                                className="sub")], className="grow"),
            html.A(ui.ic("Open PDF", "external_link"), href=f"/quotation-pdf/{h['id']}/{name}", target='_blank',
                   rel='noopener', className="a-btn a-btn-outline a-btn-sm"),
        ], className="q-hist-row"))
        items.append(html.Li(_quote_stage(h, me_id), className="q-hist-stage"))
    note = html.Div("To print one again or make a revision: Print / PDF › Quotation › Saved quotations.",
                    className="a-help mt-2")
    return _pane_card("quote", f"Quotations ({len(rows)})", [html.Ul(items, className="q-hist"), note])


def _pill(chip, title):
    """A status / source / priority pill on one line; long text is cut with "…" and shown in full as a tooltip."""
    return html.Span(chip, className="ip-pill", title=title) if chip is not None else None


def _detail_item(label, value):
    return html.Div([html.Div(label, className="k"), html.Div(value or '—', className="v")])


def email_list(rows, empty):
    """The emails the website tried to send (D15-02): when, what, to whom, and whether it went out.
    Shared with the Accounts page."""
    if not rows:
        return html.Div(empty, className="text-muted small")
    out = []
    for r in rows:
        ok = r.get('ok')
        out.append(html.Div([
            html.Span("Sent" if ok else "NOT sent", className="chip " + ("chip-resolved" if ok else "chip-urgent")),
            html.Div([html.B(EMAIL_KINDS.get(r.get('kind'), r.get('kind'))),
                      html.Span(f" to {r.get('recipient') or '—'}"),
                      html.Div([ui.fmt_date(r.get('sent_at'), True),
                                f" · by {r['sent_by']}" if r.get('sent_by') else "",
                                html.Span(" · " + ("website email is off" if NOT_SET_UP in (r.get('error') or '') or
                                                   "Website email is off" in (r.get('error') or '') else r['error']),
                                          className="mail-err") if not ok and r.get('error') else None],
                               className="text-muted small")], className="grow"),
        ], className="mail-row"))
    return html.Div(out, className="mail-list")


def _email_card(iq):
    return _pane_card("email", "Emails", email_list(email_history(inquiry_id=iq['id']),
                                                    "No emails recorded for this inquiry yet."))


def _size_text(n):
    return f"{n / 1048576:.1f} MB" if (n or 0) >= 1048576 else f"{max(1, round((n or 0) / 1024))} KB"


def _attachment_links(files):
    """R4-09: the files sent with a reply, as links (open in a new tab; signed-in staff only)."""
    if not files:
        return None
    return html.Div([html.A([ui.icon("file_text"), html.Span(f"{a['filename']} ({_size_text(a['size_bytes'])})")],
                            href=f"/inquiry-files/{a['id']}/{a['filename']}", target="_blank", rel="noopener",
                            className="attach-chip", title="Open the file that was sent")
                     for a in files], className="attach-list mt-2")


def _thread(iq, messages):
    items = [html.Div([
        html.Div([html.Span([html.B(iq.get('contact_person') or iq.get('customer_name')), f"  <{iq.get('email') or 'no email'}>"]),
                  html.Span(ui.fmt_date(iq.get('created_at'), True))], className="mc-head"),
        html.Div(iq.get('machine_inquiry') or '', className="mc-body"),
        html.Div([html.Hr(className="my-2"), html.Div("Remarks", className="a-label"),
                  html.Div(iq.get('remarks'), className="mc-body")]) if (iq.get('remarks') or '').strip() else None,
    ], className="message-card from-client")]

    reply_ids = [m['id'] for m in messages if m['kind'] in ('reply', 'customer')]
    files = {}
    for a in get_inquiry_attachments(message_ids=reply_ids) if reply_ids else []:
        files.setdefault(a['message_id'], []).append(a)
    for m in messages:
        when = ui.fmt_date(m.get('created_at'), True)
        if m['kind'] == 'event':
            items.append(html.Div(f"{m.get('author') or 'System'} {m['body']}  ·  {when}", className="thread-event"))
        elif m['kind'] == 'customer':
            # D19-05: the customer's answer by email, read from the website's mailbox (utils/inbound_mail.py)
            items.append(html.Div([
                html.Div([html.Span([html.B(m.get('author') or 'Customer'), f"  <{m.get('author_email') or ''}>  replied by email"]),
                          html.Span(when)], className="mc-head"),
                html.Div(m.get('subject') or '', className="fw-bold mb-1", style={'fontSize': '.84rem'}) if m.get('subject') else None,
                html.Div(m['body'], className="mc-body"),
                _attachment_links(files.get(m['id'])),
            ], className="message-card from-client"))
        elif m['kind'] == 'note':
            items.append(html.Div([
                html.Div([html.Span([html.B(m.get('author') or 'Team'), "  added an internal note"]), html.Span(when)], className="mc-head"),
                html.Div(m['body'], className="mc-body"),
            ], className="message-card note"))
        else:
            status = "replied by email" if m.get('sent_ok') else "reply NOT delivered (saved only)"
            items.append(html.Div([
                html.Div([html.Span([html.B(m.get('author') or 'Allura'), f"  {status}"]), html.Span(when)], className="mc-head"),
                html.Div(m.get('subject') or '', className="fw-bold mb-1", style={'fontSize': '.84rem'}) if m.get('subject') else None,
                html.Div(m['body'], className="mc-body"),
                _attachment_links(files.get(m['id'])),
            ], className="message-card reply" + ("" if m.get('sent_ok') else " failed")))
    return items


# ---------------------------------------------------------------------
# Folder selection
# ---------------------------------------------------------------------
@callback(
    Output('inq-folder', 'data'),
    Output({'type': 'inq-folder', 'folder': ALL}, 'className'),
    Output('inq-active', 'data', allow_duplicate=True),
    Input({'type': 'inq-folder', 'folder': ALL}, 'n_clicks'),
    State({'type': 'inq-folder', 'folder': ALL}, 'id'),
    prevent_initial_call=True,
)
def choose_folder(_, ids):
    """A folder (mailbox, channel, status, archived or label) shows its list. If an inquiry is open, it closes,
    as with "Back to list", so the list of the chosen folder appears right away (Dec 8 feedback)."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    chosen = ctx.triggered_id['folder']
    return chosen, ["folder" + (" active" if i['folder'] == chosen else "") for i in ids], None


# ---------------------------------------------------------------------
# Message list + folder counts
# ---------------------------------------------------------------------
@callback(
    Output('inq-list', 'children'),
    Output('inq-list-title', 'children'),
    Output('inq-list-count', 'children'),
    Output({'type': 'inq-count', 'folder': ALL}, 'children'),
    Output('inq-visible-ids', 'data'),
    Output('inq-select-all', 'value'),
    Output('inq-bulk-archive', 'children'),
    Input('inq-folder', 'data'),
    Input('inq-search', 'value'),
    Input('inq-f-source', 'value'),
    Input('inq-f-priority', 'value'),
    Input('inq-f-assignee', 'value'),
    Input('inq-f-period', 'value'),
    Input('inq-sort', 'value'),
    Input('inq-refresh', 'data'),
    State('inq-active', 'data'),
    State('session-admin-email', 'data'),
)
def render_list(folder, search, source, priority, assignee, period, sort, _refresh, active_id, session_email):
    me = _me(session_email)
    me_id = me['id'] if me else None
    rows = search_inquiries(folder or 'inbox', search, _v(source), _v(priority), _v(assignee),
                            _v(period), _v(sort) or 'newest', me_id)
    count_out = _sidebar_counts(ctx.outputs_list[3], search, source, priority, assignee, period, me_id)

    title = FOLDER_TITLES.get(folder, folder.replace('label:', 'Label: ') if folder else 'Inbox')
    if rows:
        body = [_row(r, active_id) for r in rows]
    else:
        body = html.Div([html.Div("✉", className="big"),
                         html.Div("Nothing here.", className="fw-bold mt-1"),
                         html.Div("Try another folder or clear the filters.", style={'fontSize': '.82rem'})],
                        className="inq-empty")
    count_txt = f"{len(rows)} {'inquiry' if len(rows) == 1 else 'inquiries'}"
    return (body, title, count_txt, count_out, [r['id'] for r in rows], False,
            ui.ic("Move to inbox", "restore") if folder == 'archived' else ui.ic("Archive", "archive"))


def _sidebar_counts(outputs, search, source, priority, assignee, period, me_id):
    """D18-04: each folder's count is the length of the list that folder opens, with the same filters (one shared
    query, db_handler._inquiry_where). Before, Inbox showed the unread number, "Assigned to me" left out Resolved
    inquiries, and no count followed the search or the filters. 0 shows as nothing."""
    folders = [o['id']['folder'] for o in outputs]
    counts = count_inquiry_folders(folders, search, _v(source), _v(priority), _v(assignee), _v(period), me_id)
    return [str(counts[f]) if counts.get(f) else "" for f in folders]


@callback(
    Output({'type': 'inq-count', 'folder': ALL}, 'children', allow_duplicate=True),
    Input('inq-count-tick', 'n_intervals'),
    State('inq-search', 'value'),
    State('inq-f-source', 'value'),
    State('inq-f-priority', 'value'),
    State('inq-f-assignee', 'value'),
    State('inq-f-period', 'value'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def refresh_counts(_n, search, source, priority, assignee, period, session_email):
    """D18-04: the counts also refresh every minute, so inquiries that arrive from the website (or changes made by
    other staff) show without reloading the page. Only the counts change; the list and any ticked boxes stay."""
    me = _me(session_email)
    return _sidebar_counts(ctx.outputs_list, search, source, priority, assignee, period, me['id'] if me else None)


# ---------------------------------------------------------------------
# Open an inquiry (marks it read) — from the list, or from ?open=<id>
# ---------------------------------------------------------------------
@callback(
    Output('inq-active', 'data'),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-nav-ids', 'data'),
    Input({'type': 'inq-open', 'index': ALL}, 'n_clicks'),
    State('inq-refresh', 'data'),
    State('inq-visible-ids', 'data'),
    prevent_initial_call=True,
)
def open_inquiry(_, refresh, ids):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    iid = ctx.triggered_id['index']
    update_inquiry_fields(iid, is_read=True)
    # Keep the list's order as it is now: in Unread, the opened inquiry leaves the list once it's read, but
    # Previous / Next should still walk the list the user opened it from (like Gmail)
    return iid, (refresh or 0) + 1, list(ids or [])


@callback(
    Output('inq-f-period', 'value'),
    Input('url', 'search'),
)
def period_from_link(search):
    """/admin/inquiries?period=today (the Dashboard's "View today's inquiries") opens with that filter set."""
    value = (parse_qs((search or '').lstrip('?')).get('period') or [None])[0]
    if value not in ('today', '7d', '30d', '90d', 'year'):
        raise dash.exceptions.PreventUpdate
    return value


@callback(
    Output('inq-active', 'data', allow_duplicate=True),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-nav-ids', 'data', allow_duplicate=True),
    Input('url', 'search'),
    State('inq-refresh', 'data'),
    prevent_initial_call='initial_duplicate',
)
def open_from_link(search, refresh):
    value = (parse_qs((search or '').lstrip('?')).get('open') or [None])[0]
    if not value or not str(value).isdigit():
        raise dash.exceptions.PreventUpdate
    update_inquiry_fields(int(value), is_read=True)
    return int(value), (refresh or 0) + 1, None     # no snapshot: Previous / Next follow the Inbox as it loads


@callback(
    Output('inq-refresh', 'data', allow_duplicate=True),
    Input({'type': 'inq-star', 'index': ALL}, 'n_clicks'),
    State('inq-refresh', 'data'),
    prevent_initial_call=True,
)
def star_from_list(_, refresh):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    iid = ctx.triggered_id['index']
    iq = get_inquiry_detail(iid)
    if iq:
        update_inquiry_fields(iid, is_starred=not bool(iq.get('is_starred')))
    return (refresh or 0) + 1


# ---------------------------------------------------------------------
# Reading pane
# ---------------------------------------------------------------------
@callback(
    Output('inq-reader-empty', 'style'),
    Output('inq-reader-main', 'style'),
    Output('inq-reader-head', 'children'),
    Output('inq-reader-body', 'children'),
    Output('inq-ctl-status', 'value'),
    Output('inq-ctl-priority', 'value'),
    Output('inq-ctl-assignee', 'value'),
    Output('inq-ctl-labels', 'value'),
    Output('inq-act-star', 'children'),
    Output('inq-act-star', 'className'),
    Output('inq-act-archive', 'children'),
    Output('inq-reply-subject', 'value'),
    Input('inq-active', 'data'),
    Input('inq-refresh', 'data'),
    State('session-admin-email', 'data'),
)
def render_reader(active_id, _refresh, s_email=None):
    hidden = {'display': 'none'}
    shown = {'display': 'flex', 'height': '100%', 'minHeight': 0}
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        return ({}, hidden, None, None, no_update, no_update, no_update, no_update,
                no_update, no_update, no_update, no_update)

    contact_bits = []
    if iq.get('email'):
        contact_bits += [html.A(iq['email'], href=f"mailto:{iq['email']}")]
    if iq.get('phone'):
        contact_bits += (["  ·  "] if contact_bits else []) + [html.A(iq['phone'], href=f"tel:{iq['phone']}")]
    source = iq.get('source_v') or 'Contact Us'
    source_label = f"{source}: {iq['source_detail']}" if iq.get('source_detail') else source
    head = [
        html.H3(iq.get('customer_name') or '(no name)'),
        html.Div(contact_bits, className="sub"),
        html.Div([_pill(ui.ref_chip(iq.get('reference_no')), f"Reference number {iq.get('reference_no')}"),
                  # R4-07: "inq-status-pill" lets the browser recolour it the moment the status changes
                  html.Span(ui.status_chip(iq.get('status')), className="ip-pill inq-status-pill",
                            title=f"Status: {iq.get('status') or 'New'}"),
                  _pill(ui.source_chip(iq.get('source_v'), iq.get('source_detail')), f"Came from the {source_label}"),
                  _pill(html.Span(f"{iq.get('priority_v')} priority", className="chip plain"), f"{iq.get('priority_v')} priority")],
                 className="ip-pills"),
    ]

    details = html.Div([
        _detail_item("Reference no.", iq.get('reference_no')),
        _detail_item("Came from", SOURCE_DESCRIPTIONS.get(iq.get('source_v'), iq.get('source_v'))),
        _detail_item("Product / service", iq.get('source_detail')),
        _detail_item("Received (PH time)", ui.fmt_date(iq.get('created_at'), True)),
        _detail_item("Contact person", iq.get('contact_person')),
        _detail_item("Department & title", iq.get('department')),
        _detail_item("Office address", iq.get('address')),
        _detail_item("Assigned to", iq.get('assignee_name') or 'Unassigned'),
        _detail_item("First response", ui.fmt_date(iq.get('first_response_at'), True) if iq.get('first_response_at') else 'Not yet replied'),
        _detail_item("Resolved", ui.fmt_date(iq.get('resolved_at'), True) if iq.get('resolved_at') else '—'),
    ], className="detail-grid")
    body = [_pane_card("info", "Details", details),
            # D19-06: a long conversation scrolls inside its card and opens at the newest message
            _pane_card("inquiries", "Message and conversation",
                       html.Div(_thread(iq, get_inquiry_messages(iq['id'])), className="thread-scroll",
                                tabIndex="0", **{'aria-label': "Conversation (scrolls)"})),
            _quotations_card(iq, (_me(s_email) or {}).get('id')),
            _email_card(iq)]

    starred = bool(iq.get('is_starred'))
    labels = [lb for lb in (iq.get('labels') or '').split(',') if lb]
    subject = no_update
    if ctx.triggered_id == 'inq-active':
        topic = iq.get('source_detail') or _subject_line(iq.get('machine_inquiry'), 50)
        subject = f"Re: Your inquiry with Allura Enterprise – {topic}"
    return ({'display': 'none'}, shown, head, body,
            iq.get('status') or 'New', iq.get('priority_v') or 'Normal',
            str(iq['assigned_to']) if iq.get('assigned_to') else ANY, labels,
            ui.ic("Starred" if starred else "Star", "star"), "a-btn a-btn-sm " + ("a-btn-primary" if starred else "a-btn-outline"),
            ui.ic("Move to inbox", "restore") if iq.get('is_archived') else ui.ic("Archive", "archive"), subject)


clientside_callback(
    """function(body) {
        setTimeout(function() {
            document.querySelectorAll('.thread-scroll').forEach(function(el) { el.scrollTop = el.scrollHeight; });
        }, 60);
        return window.dash_clientside.no_update;
    }""",
    Output('inq-reader-body', 'className'),
    Input('inq-reader-body', 'children'),
    prevent_initial_call=True,
)


# ---------------------------------------------------------------------
# Gmail-style view (Dec 8 item 08): the list OR the open inquiry, Back, Previous / Next
# ---------------------------------------------------------------------
@callback(
    Output('inq-pos', 'children'),
    Output('inq-prev', 'disabled'),
    Output('inq-next', 'disabled'),
    Input('inq-active', 'data'),
    Input('inq-visible-ids', 'data'),
    Input('inq-nav-ids', 'data'),
)
def reader_position(active_id, visible, snapshot):
    """ "3 of 22" in the list the inquiry was opened from. One opened from a link that isn't in the list shows none."""
    ids = snapshot or visible or []
    if active_id not in ids:
        return "", True, True
    i = ids.index(active_id)
    return f"{i + 1} of {len(ids)}", i == 0, i == len(ids) - 1


@callback(
    Output('inq-active', 'data', allow_duplicate=True),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Input('inq-back', 'n_clicks'),
    Input('inq-prev', 'n_clicks'),
    Input('inq-next', 'n_clicks'),
    State('inq-active', 'data'),
    State('inq-visible-ids', 'data'),
    State('inq-nav-ids', 'data'),
    State('inq-refresh', 'data'),
    prevent_initial_call=True,
)
def reader_navigate(_b, _p, _n, active_id, visible, snapshot, refresh):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'inq-back':
        return None, no_update
    ids = snapshot or visible or []
    if active_id not in ids:
        raise dash.exceptions.PreventUpdate
    j = ids.index(active_id) + (1 if ctx.triggered_id == 'inq-next' else -1)
    if not 0 <= j < len(ids):
        raise dash.exceptions.PreventUpdate
    update_inquiry_fields(ids[j], is_read=True)          # opening it counts as reading it, like a click in the list
    return ids[j], (refresh or 0) + 1


# Show the list or the open inquiry. Runs in the browser, so switching is instant and the list's scroll position
# is remembered when an inquiry opens and put back on "Back to list" (the list itself is never rebuilt for this).
clientside_callback(
    """
    function(activeId, navIds, visibleIds) {
        var list = document.querySelector('#inq-list-card .inq-list');
        var prev = window.__inqShown || null;
        window.__inqShown = activeId || null;
        if (activeId) {
            if (list && list.offsetParent !== null) { window.__inqListScroll = list.scrollTop; }
            // Smoother switch (Dec 8): hide the old inquiry at once; the new one slides in when it arrives
            // (inq_animate_in below). Up when opened from the list, from the right for Next, from the left for Previous.
            var ids = navIds || visibleIds || [];
            window.__inqAnim = !prev ? 'open' : (ids.indexOf(activeId) < ids.indexOf(prev) ? 'prev' : 'next');
            var scroller = document.getElementById('inq-reader-scroll');
            if (scroller && prev !== activeId) { scroller.classList.add('inq-pending'); }
            setTimeout(function () {
                var c = document.getElementById('inq-reader-card');
                if (c && c.getBoundingClientRect().top < 0) { c.scrollIntoView({block: 'start'}); }
            }, 0);
            return [{'display': 'none'}, {}];
        }
        setTimeout(function () {
            var card = document.getElementById('inq-list-card');
            var l = document.querySelector('#inq-list-card .inq-list');
            if (l) { l.scrollTop = window.__inqListScroll || 0; }
            if (card && prev && window.inqAnimate) { window.inqAnimate(card, 'inq-anim-back'); }
        }, 0);
        return [{}, {'display': 'none'}];
    }
    """,
    Output('inq-list-card', 'style'),
    Output('inq-reader-card', 'style'),
    Input('inq-active', 'data'),
    State('inq-nav-ids', 'data'),
    State('inq-visible-ids', 'data'),
)

# When the opened inquiry's content arrives: show it with the animation chosen above (only after an open,
# Previous or Next; autosave refreshes redraw the same inquiry without animating)
clientside_callback(
    """
    function(_head) {
        if (!window.inqAnimate) {
            window.inqAnimate = function (el, cls) {
                el.classList.remove('inq-anim-open', 'inq-anim-next', 'inq-anim-prev', 'inq-anim-back');
                void el.offsetWidth;                           // restart the animation
                el.classList.add(cls);
                el.addEventListener('animationend', function done() {
                    el.classList.remove(cls); el.removeEventListener('animationend', done);
                });
            };
        }
        var kind = window.__inqAnim;
        var scroller = document.getElementById('inq-reader-scroll');
        if (!kind || !scroller) { return window.dash_clientside.no_update; }
        window.__inqAnim = null;
        scroller.scrollTop = 0;
        scroller.classList.remove('inq-pending');
        window.inqAnimate(scroller, 'inq-anim-' + kind);
        return kind;
    }
    """,
    Output('inq-anim-done', 'data'),
    Input('inq-reader-head', 'children'),
)


# ---------------------------------------------------------------------
# Autosave status / priority / assignee / labels from the reading pane
# ---------------------------------------------------------------------
@callback(
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-toast', 'children', allow_duplicate=True),
    Output('inq-toast', 'is_open', allow_duplicate=True),
    Input('inq-ctl-status', 'value'),
    Input('inq-ctl-priority', 'value'),
    Input('inq-ctl-assignee', 'value'),
    Input('inq-ctl-labels', 'value'),
    State('inq-active', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def autosave_controls(status, priority, assignee, labels, active_id, refresh, s_name, s_email):
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        raise dash.exceptions.PreventUpdate
    me = _me(s_email)
    author = (me or {}).get('name') or s_name or 'Admin'

    changes, events = {}, []
    if status and status != iq.get('status'):
        changes['status'] = status
        events.append(f"changed status to {status}")
    if priority and priority != iq.get('priority_v'):
        changes['priority'] = priority
        events.append(f"set priority to {priority}")
    new_assignee = int(assignee) if _v(assignee) else None
    if new_assignee != iq.get('assigned_to'):
        changes['assigned_to'] = new_assignee
        name = next((a['name'] for a in get_all_accounts() if a['id'] == new_assignee), None)
        events.append(f"assigned this to {name}" if name else "removed the assignee")
    new_labels = ','.join(labels or [])
    if new_labels != (iq.get('labels') or ''):
        changes['labels'] = new_labels
        events.append(f"set labels: {', '.join(labels)}" if labels else "cleared labels")
    if not changes:
        raise dash.exceptions.PreventUpdate

    update_inquiry_fields(active_id, **changes)
    for e in events:
        add_inquiry_message(active_id, 'event', e, author=author, author_email=s_email)
    return (refresh or 0) + 1, "Saved. " + "; ".join(e[0].upper() + e[1:] for e in events) + ".", True


# ---------------------------------------------------------------------
# Reading pane actions: star / mark unread / archive
# ---------------------------------------------------------------------
@callback(
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-active', 'data', allow_duplicate=True),
    Input('inq-act-star', 'n_clicks'),
    Input('inq-act-unread', 'n_clicks'),
    Input('inq-act-archive', 'n_clicks'),
    State('inq-active', 'data'),
    State('inq-refresh', 'data'),
    prevent_initial_call=True,
)
def reader_actions(_s, _u, _a, active_id, refresh):
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq or not _clicked():
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'inq-act-star':
        update_inquiry_fields(active_id, is_starred=not bool(iq.get('is_starred')))
        return (refresh or 0) + 1, no_update
    if ctx.triggered_id == 'inq-act-unread':
        update_inquiry_fields(active_id, is_read=False)
        return (refresh or 0) + 1, None
    update_inquiry_fields(active_id, is_archived=not bool(iq.get('is_archived')))
    return (refresh or 0) + 1, None


# ---------------------------------------------------------------------
# Selection + bulk actions
# ---------------------------------------------------------------------
@callback(
    Output({'type': 'inq-check', 'index': ALL}, 'value'),
    Input('inq-select-all', 'value'),
    State({'type': 'inq-check', 'index': ALL}, 'id'),
    prevent_initial_call=True,
)
def select_all(checked, ids):
    if ctx.triggered_id != 'inq-select-all':
        raise dash.exceptions.PreventUpdate
    return [bool(checked)] * len(ids)


@callback(
    Output('inq-bulkbar', 'style'),
    Output('inq-bulk-count', 'children'),
    Input({'type': 'inq-check', 'index': ALL}, 'value'),
)
def show_bulkbar(values):
    n = sum(1 for v in (values or []) if v)
    return ({'display': 'flex'} if n else {'display': 'none'}), f"{n} selected"


@callback(
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-bulk-status', 'value'),
    Output('inq-bulk-assign', 'value'),
    Output('inq-toast', 'children', allow_duplicate=True),
    Output('inq-toast', 'is_open', allow_duplicate=True),
    Input('inq-bulk-read', 'n_clicks'),
    Input('inq-bulk-unread', 'n_clicks'),
    Input('inq-bulk-star', 'n_clicks'),
    Input('inq-bulk-archive', 'n_clicks'),
    Input('inq-bulk-status', 'value'),
    Input('inq-bulk-assign', 'value'),
    State({'type': 'inq-check', 'index': ALL}, 'value'),
    State({'type': 'inq-check', 'index': ALL}, 'id'),
    State('inq-folder', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def bulk_actions(_r, _u, _s, _a, status, assign, checks, ids, folder, refresh, s_name, s_email):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    selected = [i['index'] for i, v in zip(ids, checks) if v]
    if not selected:
        raise dash.exceptions.PreventUpdate

    t = ctx.triggered_id
    if t in ('inq-bulk-status', 'inq-bulk-assign') and not _v(ctx.triggered[0].get('value')):
        raise dash.exceptions.PreventUpdate
    me = _me(s_email)
    author = (me or {}).get('name') or s_name or 'Admin'
    n = len(selected)
    if t == 'inq-bulk-read':
        bulk_update_inquiries(selected, is_read=True); msg = f"Marked {n} as read."
    elif t == 'inq-bulk-unread':
        bulk_update_inquiries(selected, is_read=False); msg = f"Marked {n} as unread."
    elif t == 'inq-bulk-star':
        bulk_update_inquiries(selected, is_starred=True); msg = f"Starred {n}."
    elif t == 'inq-bulk-archive':
        to_archive = folder != 'archived'
        bulk_update_inquiries(selected, is_archived=to_archive)
        msg = f"{'Archived' if to_archive else 'Moved to inbox'}: {n}."
    elif t == 'inq-bulk-status':
        bulk_update_inquiries(selected, status=status)
        for iid in selected:
            add_inquiry_message(iid, 'event', f"changed status to {status}", author=author, author_email=s_email)
        msg = f"Set {n} to {status}."
    else:
        new_id = None if assign == 'unassigned' else int(assign)
        bulk_update_inquiries(selected, assigned_to=new_id)
        name = next((a['name'] for a in get_all_accounts() if a['id'] == new_id), None)
        for iid in selected:
            add_inquiry_message(iid, 'event', f"assigned this to {name}" if name else "removed the assignee",
                                author=author, author_email=s_email)
        msg = f"Assigned {n} to {name}." if name else f"Unassigned {n}."
    return (refresh or 0) + 1, ANY, ANY, msg, True


# ---------------------------------------------------------------------
# Composer: mode toggle, templates, send reply, add note
# ---------------------------------------------------------------------
@callback(
    Output('inq-ctl-assignee', 'value', allow_duplicate=True),
    Input('inq-assign-me', 'n_clicks'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def assign_to_me(_, s_email):
    """One click to take an inquiry (saved by autosave_controls like any assignee change)."""
    me = _me(s_email)
    if not _clicked() or not me:
        raise dash.exceptions.PreventUpdate
    return str(me['id'])


@callback(
    Output('inq-reply-body', 'value', allow_duplicate=True),
    Output('inq-template', 'value'),
    Input('inq-template', 'value'),
    State('inq-active', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def apply_template(key, active_id, s_name, s_email):
    if not key or key not in TEMPLATES or not active_id:
        raise dash.exceptions.PreventUpdate
    iq = get_inquiry_detail(active_id) or {}
    me = _me(s_email) or {}
    text = fill(TEMPLATES[key][1]).format(contact=iq.get('contact_person') or iq.get('customer_name') or 'Sir/Madam',
                                    customer=iq.get('customer_name') or 'your facility',
                                    topic=_template_topic(iq), ref=iq.get('reference_no') or '')
    agent = me.get('name') or s_name or 'The Allura Team'
    role = f"{me['role']}\n" if me.get('role') else ""
    text += f"\n\nBest regards,\n{agent}\n{role}{fill(SIGNATURE_TAIL)}"
    return text, ANY


@callback(
    Output('inq-compose-status', 'children'),
    Output('inq-reply-body', 'value'),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-reply-then', 'value'),
    *mail.result_outputs('inq'),
    Output('inq-retry-msg', 'data'),
    Output('inq-attach-ids', 'data', allow_duplicate=True),
    Input('inq-send', 'n_clicks'),
    State('inq-attach-ids', 'data'),
    State('inq-reply-body', 'value'),
    State('inq-reply-subject', 'value'),
    State('inq-reply-then', 'value'),
    State('inq-active', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    running=mail.sending_state('inq', 'inq-send'),       # "Sending email…" window; Send disabled (no double send)
    prevent_initial_call=True,
)
def send_reply(_, attach_ids, body, subject, then_status, active_id, refresh, s_name, s_email):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        raise dash.exceptions.PreventUpdate
    quiet = (no_update,) * 6
    if not body or not body.strip():
        return (ui.alert("Write a reply before sending.", 'warn'),) + quiet + (no_update, no_update)
    if not iq.get('email'):
        return (ui.alert("This inquiry has no email address to reply to.", 'err'),) + quiet + (no_update, no_update)
    # R4-09: the chosen files (only this inquiry's, not yet sent), with their contents for the email
    files = [get_inquiry_attachment_data(a['id']) for a in get_inquiry_attachments(ids=attach_ids or [])
             if a['inquiry_id'] == active_id and not a.get('message_id')]
    files = [f for f in files if f]

    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    ref = iq.get('reference_no')
    subject = (subject or '').strip() or "Re: Your inquiry with Allura Enterprise"
    if ref and ref not in subject:
        subject = f"[{ref}] {subject}"     # the customer sees the reference number in the subject and the message
    ok, info = send_inquiry_reply(iq['email'], subject, body.strip(), agent_name=author, reply_to=me.get('email'),
                                  reference_no=ref, log={'kind': 'inquiry_reply', 'inquiry_id': active_id,
                                                         'reference_no': ref, 'sent_by': author},
                                  attachments=files)
    msg_id = add_inquiry_message(active_id, 'reply', body.strip(), author=author, author_email=s_email, subject=subject,
                                 sent_ok=ok)
    if msg_id and files:
        attach_to_message([f['id'] for f in files], msg_id, active_id)     # kept with the reply in the history
    if ok:
        quotations_sent(iq, files, author, s_email)
    files = None
    release_memory()

    then_status = _v(then_status)
    if then_status and then_status != iq.get('status'):
        update_inquiry_fields(active_id, status=then_status)
        add_inquiry_message(active_id, 'event', f"changed status to {then_status}", author=author, author_email=s_email)
    elif ok and iq.get('status') == 'New':
        update_inquiry_fields(active_id, status='In Progress')
        add_inquiry_message(active_id, 'event', "changed status to In Progress (first reply sent)", author=author, author_email=s_email)

    window = mail.result(ok, iq['email'], info, saved="The reply was saved to the inquiry's conversation.",
                         reference=iq.get('reference_no'))
    if ok:
        return (ui.alert(f"Reply sent to {iq['email']} and saved to the thread.", 'ok'), '', (refresh or 0) + 1, ANY) \
            + window + (None, [])
    # The text stays in the box only until it is safely saved in the thread; it is cleared so it can't be sent twice
    why = "Website email is off on the current hosting plan." if NOT_SET_UP in (info or '') else info
    return (ui.alert(["Reply was saved to the thread but NOT emailed. ", html.Span(why)], 'err'), '' if msg_id else no_update,
            (refresh or 0) + 1, ANY) + window + ({'message_id': msg_id, 'inquiry_id': active_id} if msg_id else None,
                                                 [] if msg_id else no_update)


@callback(
    *mail.result_outputs('inq'),
    Output('inq-retry-msg', 'data', allow_duplicate=True),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-compose-status', 'children', allow_duplicate=True),
    Input('inq-mail-retry', 'n_clicks'),
    State('inq-retry-msg', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    running=mail.sending_state('inq', 'inq-send'),
    prevent_initial_call=True,
)
def retry_reply(n, target, refresh, s_name, s_email):
    """Try again (D15-02): sends the reply that was saved but not emailed. It is not added to the thread again;
    when it goes out, that reply is marked "replied by email"."""
    if not n or not target:
        raise dash.exceptions.PreventUpdate
    m = get_inquiry_message(target.get('message_id'))
    iq = get_inquiry_detail(target.get('inquiry_id'))
    if not m or not iq or m.get('sent_ok'):
        raise dash.exceptions.PreventUpdate
    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    files = [get_inquiry_attachment_data(a['id']) for a in get_inquiry_attachments(message_ids=[m['id']])]  # R4-09
    sent_files = [{'quotation_id': f.get('quotation_id')} for f in files if f]
    ok, info = send_inquiry_reply(iq['email'], m.get('subject') or "Re: Your inquiry with Allura Enterprise", m['body'],
                                  agent_name=m.get('author') or author, reply_to=me.get('email'),
                                  reference_no=iq.get('reference_no'),
                                  log={'kind': 'inquiry_reply', 'inquiry_id': iq['id'],
                                       'reference_no': iq.get('reference_no'), 'sent_by': author},
                                  attachments=[f for f in files if f])
    files = None
    release_memory()
    if ok:
        mark_reply_sent(m['id'])
        quotations_sent(iq, sent_files, author, s_email)
        add_inquiry_message(iq['id'], 'event', "sent the saved reply by email (Try again)", author=author,
                            author_email=s_email)
    status = ui.alert(f"Reply sent to {iq['email']}.", 'ok') if ok else no_update
    return mail.result(ok, iq['email'], info, saved="The reply is still saved in the inquiry's conversation.",
                         reference=iq.get('reference_no')) + \
        (None if ok else target, (refresh or 0) + 1, status)


mail.register_close('inq')


@callback(
    Output('inq-note-status', 'children'),
    Output('inq-note-body', 'value'),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Input('inq-add-note', 'n_clicks'),
    State('inq-note-body', 'value'),
    State('inq-active', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def add_note(_, body, active_id, refresh, s_name, s_email):
    if not _clicked() or not active_id:
        raise dash.exceptions.PreventUpdate
    if not body or not body.strip():
        return ui.alert("Write a note first.", 'warn'), no_update, no_update
    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    add_inquiry_message(active_id, 'note', body.strip(), author=author, author_email=s_email)
    # D19-04: everyone else involved in the inquiry gets an email with a button back to it
    from utils import notify
    told = notify.internal_note(active_id, body.strip(), author, s_email)
    return ui.alert("Note added to the conversation below." + (f" Emailed to {', '.join(told)}." if told else ""),
                    'ok'), '', (refresh or 0) + 1


@callback(
    Output('inq-compose-status', 'children', allow_duplicate=True),
    Output('inq-note-status', 'children', allow_duplicate=True),
    Input('inq-active', 'data'),
    prevent_initial_call=True,
)
def clear_compose_status(_):
    return None, None


# ---------------------------------------------------------------------
# Print / PDF
# ---------------------------------------------------------------------
@callback(
    Output('inq-pr-modal', 'is_open'),
    Output('inq-pr-status', 'children'),
    Input('inq-act-print', 'n_clicks'),
    Input('inq-pr-cancel', 'n_clicks'),
    Input('inq-pr-x', 'n_clicks'),
    State('inq-active', 'data'),
    prevent_initial_call=True,
)
def open_print_window(_p, _c, _x, active_id):
    """Opens or closes the print window (the quotation boxes are filled by fill_quote_form)."""
    if ctx.triggered_id != 'inq-act-print':
        return False, None
    if not active_id or not _clicked():
        raise dash.exceptions.PreventUpdate
    return True, None


# Part E: every box of the quotation, in this order (fill_quote_form and save_quotation use the same list)
QUOTE_FIELDS = ['inq-pr-qno', 'inq-pr-date', 'inq-pr-rname', 'inq-pr-rtitle', 'inq-pr-rinst', 'inq-pr-raddr',
                'inq-pr-salutation', 'inq-pr-intro', 'inq-pr-vat', 'inq-pr-closing', 'inq-pr-prep-acc',
                'inq-pr-prep-title', 'inq-pr-chk-acc', 'inq-pr-chk-title', 'inq-pr-prep-on', 'inq-pr-chk-on',
                'inq-pr-house',
                # D19-10: Summary layout, Main photo, Principal, Product / system name
                'inq-pr-layout', 'inq-pr-mainphoto', 'inq-pr-principal', 'inq-pr-product']
TERM_IDS = {'type': 'inq-pr-term', 'key': ALL}


def _new_quote(iq, me, t):
    """A new quotation for this inquiry: the client from the inquiry, everything else from Quotation settings."""
    contact = (iq.get('contact_person') or '').strip()
    # D19-02: a Quotation Checker starting a quotation is its Checked by (they choose who prepares it); anyone else
    # with a preparing role is its Prepared by, and Checked by is the checker if there is only one. A checker is
    # never pre-filled for someone else without them choosing it (the quotation would wait for the wrong person).
    accounts = [a for a in get_all_accounts() if (a.get('status') or 'Active') == 'Active']
    if me.get('role') in CHECKER_ROLES:
        prep, chk = {}, me
    else:
        checkers = [a for a in accounts if a.get('role') in CHECKER_ROLES and a['id'] != me.get('id')]
        prep = me if me.get('role') in PREPARER_ROLES else {}
        chk = checkers[0] if len(checkers) == 1 else {}
    sig = {'prepared': {'on': True, 'account_id': prep.get('id'), 'name': prep.get('name') or '',
                        'title': prep.get('job_title') or ''},
           'checked': {'on': True, 'account_id': chk.get('id'), 'name': chk.get('name') or '',
                       'title': chk.get('job_title') or ''}}
    opening = "\n\n".join(x for x in (t.get('greeting'), t.get('opening')) if (x or '').strip())
    first = quote_editor.new_row(1, title=iq.get('source_detail') or '')
    return {'quotation_no': '', 'date': today_ph().isoformat(),
            'recipient': {'name': contact or iq.get('customer_name') or '', 'title': iq.get('department') or '',
                          'institution': iq.get('customer_name') if contact else '', 'address': iq.get('address') or ''},
            'salutation': f"Dear {contact}," if contact else "Dear Sir or Madam,", 'opening': opening,
            'lines': [first], 'vat': 'none', 'terms': {k: t.get(k) or '' for k, _ in Q.TERMS},
            'closing': Q.closing_text(t), 'signatories': sig, 'house_account': False,
            # D19-10: a new quotation starts as a service quotation; the equipment parts are optional
            'summary_layout': 'detailed', 'main_photo': None, 'principal': '', 'product': '',
            'term_order': list(Q.TERM_KEYS), 'offer': None}


def _form_values(doc):
    r, sig = doc.get('recipient') or {}, doc.get('signatories') or {}
    p = lambda who, k: (sig.get(who) or {}).get(k) or ''
    return ([doc.get('quotation_no') or '', doc.get('date') or today_ph().isoformat(), r.get('name') or '',
             r.get('title') or '', r.get('institution') or '', r.get('address') or '', doc.get('salutation') or '',
             doc.get('opening') or '', doc.get('vat') or 'none', doc.get('closing') or '',
             (sig.get('prepared') or {}).get('account_id'), p('prepared', 'title'),
             (sig.get('checked') or {}).get('account_id'), p('checked', 'title'),
             (sig.get('prepared') or {}).get('on', True) is not False,
             (sig.get('checked') or {}).get('on', True) is not False, bool(doc.get('house_account')),
             doc.get('summary_layout') or 'detailed', doc.get('main_photo') or None, doc.get('principal') or '',
             doc.get('product') or ''],
            [(doc.get('terms') or {}).get(k) or '' for k, _ in Q.TERMS],
            [{**quote_editor.new_row(i), **{c: ln.get(c) for c in quote_editor.COLS if c in ln}}
             for i, ln in enumerate(doc.get('lines') or [{}], 1)])


def _saved_options(inquiry_id):
    opts = [{'label': "New quotation", 'value': 'new'}]
    for h in Q.history(inquiry_id):
        opts.append({'label': f"{h['quotation_no']} · PHP {Q.money(float(h['total'] or 0))} · saved "
                              f"{ui.fmt_date(h['saved_at'], True)}", 'value': str(h['id'])})
    return opts


@callback(
    Output('inq-pr-saved', 'options'),
    Output('inq-pr-saved', 'value'),
    *[Output(i, 'value') for i in QUOTE_FIELDS],
    Output(TERM_IDS, 'value'),
    Output('inq-pr-rows', 'data'),
    Output('inq-pr-mainphoto', 'options'),
    Output('inq-pr-term-order', 'data'),
    Output('inq-pr-offer', 'data'),
    Output('inq-pr-offer-src', 'options'),
    Output('inq-pr-offer-msg', 'children', allow_duplicate=True),
    Input('inq-act-print', 'n_clicks'),
    Input('inq-pr-saved', 'value'),
    State('inq-active', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def fill_quote_form(_p, saved, active_id, s_email):
    """Opening the window shows the latest saved quotation of the inquiry (or a new one); choosing another saved
    quotation, or New quotation, fills the boxes with it."""
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        raise dash.exceptions.PreventUpdate
    opening = ctx.triggered_id == 'inq-act-print'
    if opening and not _clicked():
        raise dash.exceptions.PreventUpdate
    opts = _saved_options(iq['id'])
    if opening:
        saved = opts[1]['value'] if len(opts) > 1 else 'new'
    doc = None
    if saved and saved != 'new':
        row = Q.get(int(saved))
        doc = row['doc'] if row and row['inquiry_id'] == iq['id'] else None
    if doc is None:
        saved, doc = 'new', _new_quote(iq, _me(s_email) or {}, Q.template())
    fields, terms, rows = _form_values(doc)
    # D19-10: Main photo choices (product photos, plus this quotation's uploaded one), term order, Offer details
    photos = quote_editor._photo_options()
    if doc.get('main_photo') and not any(o['value'] == doc['main_photo'] for o in photos):
        photos = [{'label': "Uploaded picture", 'value': doc['main_photo']}] + photos
    order = [k for k in (doc.get('term_order') or []) if k in Q.TERM_KEYS]
    order += [k for k in Q.TERM_KEYS if k not in order]
    src = offer_editor.sources(int(saved) if saved != 'new' else None)
    return (opts, saved, *fields, terms, rows, photos, order, offer_editor.from_doc(doc), src, "")


@callback(
    Output('inq-pr-intro', 'value', allow_duplicate=True),
    Input('inq-pr-principal', 'value'),
    Input('inq-pr-product', 'value'),
    State('inq-pr-intro', 'value'),
    prevent_initial_call=True,
)
def opening_from_principal(principal, product, opening):
    """D19-10 A3: while the opening is still the default one, it follows Principal and Product / system name
    ("On behalf of our principal, …"). An opening staff typed themselves is never changed."""
    t = Q.template()
    if not Q.is_default_opening(opening, t):
        raise dash.exceptions.PreventUpdate
    new = Q.default_opening(t, principal, product)
    if new == (opening or ''):
        raise dash.exceptions.PreventUpdate
    return new


@callback(
    Output('inq-pr-term-order', 'data', allow_duplicate=True),
    Input({'type': 'inq-pr-term-mv', 'key': ALL, 'dir': ALL}, 'n_clicks'),
    State('inq-pr-term-order', 'data'),
    prevent_initial_call=True,
)
def move_term(_n, order):
    """D19-10 A4: Move up / Move down changes the order the terms are printed in (this quotation only)."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    key, up = ctx.triggered_id['key'], ctx.triggered_id['dir'] == 'up'
    order = [k for k in (order or []) if k in Q.TERM_KEYS] + [k for k in Q.TERM_KEYS if k not in (order or [])]
    i = order.index(key)
    j = i - 1 if up else i + 1
    if j < 0 or j >= len(order):
        raise dash.exceptions.PreventUpdate
    order[i], order[j] = order[j], order[i]
    return order


@callback(
    Output({'type': 'inq-pr-term-box', 'key': ALL}, 'style'),
    Output({'type': 'inq-pr-term-mv', 'key': ALL, 'dir': ALL}, 'disabled'),
    Input('inq-pr-term-order', 'data'),
    State({'type': 'inq-pr-term-box', 'key': ALL}, 'id'),
    State({'type': 'inq-pr-term-mv', 'key': ALL, 'dir': ALL}, 'id'),
)
def show_term_order(order, boxes, buttons):
    """The terms are shown in their print order (CSS order, so what was typed is kept)."""
    order = [k for k in (order or []) if k in Q.TERM_KEYS] + [k for k in Q.TERM_KEYS if k not in (order or [])]
    pos = {k: i for i, k in enumerate(order)}
    return ([{'order': pos[b['key']]} for b in boxes],
            [(b['dir'] == 'up' and pos[b['key']] == 0) or (b['dir'] == 'down' and pos[b['key']] == len(order) - 1)
             for b in buttons])


@callback(
    Output('inq-pr-mainphoto', 'options', allow_duplicate=True),
    Output('inq-pr-mainphoto', 'value', allow_duplicate=True),
    Output('inq-pr-mainphoto-msg', 'children'),
    Output('inq-pr-mainphoto-up', 'contents'),
    Input('inq-pr-mainphoto-up', 'contents'),
    State('inq-pr-mainphoto-up', 'filename'),
    State('inq-pr-mainphoto', 'options'),
    prevent_initial_call=True,
)
def upload_main_photo(contents, filename, options):
    """D19-10 A2: a picture for the top of the quotation, made smaller and kept like the line photos (R4-10)."""
    if not contents:
        raise dash.exceptions.PreventUpdate
    from database.db_handler import save_uploaded_image
    from utils.media import process_upload, validate_upload
    problem = validate_upload(contents, filename or 'picture')
    if problem:
        return no_update, no_update, problem, None
    mime, data, w, h = process_upload(contents)
    image_id = save_uploaded_image(filename or 'quotation-photo', mime, data, w, h)
    del data
    release_memory()
    if not image_id:
        return no_update, no_update, "The picture couldn't be saved. Please try again.", None
    value = f"media/{image_id}"
    return [{'label': f"Uploaded: {filename or 'picture'}", 'value': value}] + (options or []), value, "", None


@callback(
    Output('inq-pr-prep-title', 'value', allow_duplicate=True),
    Input('inq-pr-prep-acc', 'value'),
    prevent_initial_call=True,
)
def preparer_title(acc):
    """D19-02: choosing the person fills in their job title (it can still be changed)."""
    if not _clicked() or not acc:
        raise dash.exceptions.PreventUpdate
    a = next((x for x in get_all_accounts() if str(x['id']) == str(acc)), None)
    return (a or {}).get('job_title') or ''


@callback(
    Output('inq-pr-chk-title', 'value', allow_duplicate=True),
    Input('inq-pr-chk-acc', 'value'),
    prevent_initial_call=True,
)
def checker_title(acc):
    if not _clicked() or not acc:
        raise dash.exceptions.PreventUpdate
    a = next((x for x in get_all_accounts() if str(x['id']) == str(acc)), None)
    return (a or {}).get('job_title') or ''


# D19-02: a switched-off signatory hides its boxes; House account switches Checked by off and locks it
clientside_callback(
    """function(prepOn, chkOn, house) {
        var hide = {display: 'none'};
        var t = (window.dash_clientside.callback_context.triggered || []).map(function(x) { return x.prop_id; });
        if (t.indexOf('inq-pr-house.value') >= 0) { chkOn = !house; }     // unticking switches Checked by back on
        return [prepOn ? {} : hide, (chkOn && !house) ? {} : hide, house ? false : chkOn, !!house];
    }""",
    Output('inq-pr-prep-box', 'style'),
    Output('inq-pr-chk-box', 'style'),
    Output('inq-pr-chk-on', 'value', allow_duplicate=True),
    Output('inq-pr-chk-on', 'disabled'),
    Input('inq-pr-prep-on', 'value'),
    Input('inq-pr-chk-on', 'value'),
    Input('inq-pr-house', 'value'),
    prevent_initial_call='initial_duplicate',
)


@callback(
    Output('inq-pr-record-opts', 'style'),
    Output('inq-pr-quote-opts', 'style'),
    Output('inq-pr-go', 'style'),
    Output('inq-pr-qsave', 'style'),
    Input('inq-pr-kind', 'value'),
)
def print_kind(kind):
    quote, hide = kind == 'quote', {'display': 'none'}
    return (hide if quote else {}), ({} if quote else hide), (hide if quote else {}), ({} if quote else hide)


@callback(
    Output('inq-pr-total', 'children'),
    *quote_editor.INPUTS,
    Input('inq-pr-vat', 'value'),
    State('inq-pr-rows', 'data'),
)
def quote_total_preview(*args):
    *values, vat_mode, rows = args
    computed, problems = quote_editor.check_rows(quote_editor.rows_from_states(rows, values))
    if problems:
        return html.Span("Fix the boxes marked in red to see the total.", className="text-danger")
    if not computed:
        return "Add at least one line."
    extra, total, label = Q.totals(computed, vat_mode)
    bits = [html.Span(f"{k}: {Q.money(v)}", className="me-3") for k, v in extra]
    return [*bits, html.B(f"{label}: PHP {Q.money(total)}")]


@callback(
    Output('inq-pr-warn-body', 'children', allow_duplicate=True),
    Output('inq-pr-warn', 'is_open', allow_duplicate=True),
    Output('inq-pr-modal', 'is_open', allow_duplicate=True),
    Output('inq-q-done', 'is_open'),
    Output('inq-q-done-body', 'children'),
    Output('inq-q-open', 'href'),
    Output('inq-q-last', 'data'),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Input('inq-pr-qsave', 'n_clicks'),
    *[State(i, 'value') for i in QUOTE_FIELDS],
    State(TERM_IDS, 'value'),
    State('inq-pr-rows', 'data'),
    *quote_editor.STATES,
    State('inq-active', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    State('inq-pr-term-order', 'data'),
    State('inq-pr-offer', 'data'),
    *offer_editor.STATES,
    prevent_initial_call=True,
)
def save_quotation(n, *args):
    """Checks every box (R4-15), saves the quotation as a revision of the inquiry (R4-12) and offers its PDF.
    Quotations are PDF only (D19-11, Dec 19: the Word download of D18-07 was removed)."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    k = len(QUOTE_FIELDS)
    f = dict(zip(QUOTE_FIELDS, args[:k]))
    terms, rows = args[k], args[k + 1]
    line_values = args[k + 2:k + 2 + len(quote_editor.COLS)]
    active_id, refresh, s_name, s_email = args[k + 2 + len(quote_editor.COLS):k + 6 + len(quote_editor.COLS)]
    rest = args[k + 6 + len(quote_editor.COLS):]
    term_order, offer_rows = rest[0], offer_editor.rows_from_states(rest[1], rest[2:2 + len(offer_editor.STATES)])
    keep = (no_update,) * 6
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        return "Open an inquiry first.", True, *keep
    lines = quote_editor.rows_from_states(rows, line_values)
    # D18-02: every problem names its box, which is highlighted in red with the message under it
    computed, problems = quote_editor.check_rows(lines, with_fields=True)
    qno = ' '.join(str(f['inq-pr-qno'] or '').split())
    if not qno:
        problems.insert(0, ("Quotation No.", "Type the quotation number, e.g. 2026-070.", 'inq-pr-qno'))
    if not (f['inq-pr-rname'] or '').strip() and not (f['inq-pr-rinst'] or '').strip():
        problems.insert(1 if qno == '' else 0, ("Addressed to", "Type the name or the hospital.", 'inq-pr-rname'))
        problems.insert(2 if qno == '' else 1, ("", "Or type the hospital.", 'inq-pr-rinst'))
    # D19-02: at least one signatory; each one switched on needs a person; the checker is someone else
    prep_on, house = bool(f['inq-pr-prep-on']), bool(f['inq-pr-house'])
    chk_on = bool(f['inq-pr-chk-on']) and not house
    if not prep_on and not chk_on:
        problems.append(("Signatories", "Switch on Prepared by or Checked by.", 'inq-pr-prep-on'))
    if prep_on and not f['inq-pr-prep-acc']:
        problems.append(("Prepared by", "Choose who prepares it.", 'inq-pr-prep-acc'))
    if chk_on and not f['inq-pr-chk-acc']:
        problems.append(("Checked by", "Choose who checks it, or tick House account.", 'inq-pr-chk-acc'))
    if prep_on and chk_on and f['inq-pr-prep-acc'] and str(f['inq-pr-prep-acc']) == str(f['inq-pr-chk-acc']):
        problems.append(("Checked by", "Choose someone other than the preparer.", 'inq-pr-chk-acc'))
    if qno and Q.is_sent(iq['id'], qno):
        problems.append(("Quotation No.", f"Quotation {qno} was already sent to the customer. Give the changed one "
                                          "a new number, e.g. add rev.01.", 'inq-pr-qno'))
    # D19-10: Offer details: numbers only in Qty, a name on every component
    problems += [(w, why, {'type': 'qoi', 'col': col, 'row': key}) for w, why, col, key in Q.check_offer(offer_editor.components(offer_rows))]
    if not computed and not problems:
        problems.append(("Offer summary", "Add at least one line.", {'type': 'qli', 'col': 'title', 'row': (rows or [{}])[0].get('key')}))
    if problems:
        shown = [(w, why) for w, why, _ in problems if w]
        marks = [(fid, why, 'addr' if fid in ('inq-pr-rname', 'inq-pr-rinst') else None) for _, why, fid in problems]
        return [html.P("The quotation was not saved. Fix these, then press Save again:", className="mb-2"),
                html.Ul([html.Li([html.B(w + ": "), why]) for w, why in shown], className="small mb-0"),
                ui.field_marks(marks)], True, *keep

    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    t = Q.template()
    people = {a['id']: a for a in get_all_accounts()}

    def person(on, acc, title):
        a = people.get(int(acc)) if on and acc else None
        return {'on': on, 'account_id': a['id'] if a else None, 'name': (a or {}).get('name') or '',
                'title': (title or '').strip(), 'image_id': None, 'signed_at': None}

    earlier = next((h for h in Q.history(iq['id']) if h['quotation_no'] == qno), None)
    was_signed = bool(earlier and any(p.get('signed_at') for _, p in Q.needed((Q.get(earlier['id']) or {}).get('doc') or {})))
    doc = {'quotation_no': qno, 'date': f['inq-pr-date'],
           'recipient': {'name': f['inq-pr-rname'] or '', 'title': f['inq-pr-rtitle'] or '',
                         'institution': f['inq-pr-rinst'] or '', 'address': f['inq-pr-raddr'] or ''},
           'salutation': f['inq-pr-salutation'] or '', 'opening': f['inq-pr-intro'] or '',
           'lines': [{c: ln.get(c) for c in quote_editor.COLS} for ln in lines], 'vat': f['inq-pr-vat'] or 'none',
           'terms': {key: (terms[i] if i < len(terms or []) else '') or '' for i, (key, _) in enumerate(Q.TERMS)},
           'closing': f['inq-pr-closing'] or '',
           # D19-02: saved unsigned; each person signs it afterwards (image_id and signed_at are filled in then).
           # Saving again under the same number clears the signatures, because the quotation changed.
           'signatories': {'prepared': person(prep_on, f['inq-pr-prep-acc'], f['inq-pr-prep-title']),
                           'checked': person(chk_on, f['inq-pr-chk-acc'], f['inq-pr-chk-title'])},
           'house_account': house,
           # D19-10: the equipment quotation's parts (all optional; a quotation without them prints as before)
           'summary_layout': 'price' if f['inq-pr-layout'] == 'price' else 'detailed',
           'main_photo': f['inq-pr-mainphoto'] or None,
           'principal': ' '.join(str(f['inq-pr-principal'] or '').split()),
           'product': ' '.join(str(f['inq-pr-product'] or '').split()),
           'term_order': [x for x in (term_order or []) if x in Q.TERM_KEYS] +
                         [x for x in Q.TERM_KEYS if x not in (term_order or [])],
           'term_labels': dict(Q.TERMS),            # the labels it is printed with, kept with the quotation
           'offer': offer_editor.to_doc(offer_rows),
           'inquiry_ref': iq.get('reference_no') or '',
           # kept with the quotation, so printing it again later gives the same document
           'ref_label': t.get('ref_label') or '',
           'bank': {key: t.get(key) or '' for key in ('bank_name', 'account_name', 'account_label', 'account_number')}}
    _, total, label = Q.totals(computed, doc['vat'])
    qid = Q.save(iq['id'], qno, doc, round(total, 2), author)
    if not qid:
        return "The quotation couldn't be saved. Check the database connection and try again.", True, *keep
    add_inquiry_message(active_id, 'event', f"saved quotation {qno} · {label}: PHP {Q.money(total)}",
                        author=author, author_email=s_email)
    name = Q.file_name(qno, doc['recipient']['institution'] or doc['recipient']['name'])
    # D19-02: what happens next. The first signatory signs now (if that is you) or gets an email.
    first_who, first = Q.needed(doc)[0]
    mine = first.get('account_id') == me.get('id')
    if mine:
        nxt = [html.P("Check the PDF, then sign it:", className="mb-2"),
               html.Button(ui.ic(f"Sign as {Q.label(first_who)}", "edit"),
                           id={'type': 'inq-q-sign', 'qid': qid, 'who': first_who, 'at': 'saved'}, n_clicks=0,
                           className="a-btn a-btn-primary a-btn-lg")]
    else:
        notified = notify_signer(qid, first_who, author, s_email)
        nxt = [html.P(f"{first.get('name') or 'The signatory'} signs it next as {Q.label(first_who)}"
                      + (" (they get an email)." if notified else "."), className="mb-0")]
    body = html.Div([
        html.Div("✓", className="done-tick"),
        html.H4(f"Quotation {qno} saved", className="fw-bold mb-2"),
        html.P([f"{label}: PHP {Q.money(total)}. ",
                "The signatures were cleared because the quotation changed. " if was_signed else "",
                "It is listed in the inquiry under Quotations."], className="mb-2"),
        *nxt,
    ], className="inquiry-done text-center")
    return (no_update, False, False, True, body, f"/quotation-pdf/{qid}/{name}", qid, (refresh or 0) + 1)


@callback(
    Output('inq-q-done', 'is_open', allow_duplicate=True),
    Input('inq-q-done-x', 'n_clicks'),
    prevent_initial_call=True,
)
def close_quote_done(_):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    return False


@callback(
    Output('inq-sign-modal', 'is_open'),
    Output('inq-sign-text', 'children'),
    Output('inq-sign-pending', 'data'),
    Output('inq-q-done', 'is_open', allow_duplicate=True),
    Output('inq-sign-ok', 'style'),
    Input({'type': 'inq-q-sign', 'qid': ALL, 'who': ALL, 'at': ALL}, 'n_clicks'),
    Input('inq-sign-cancel', 'n_clicks'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def ask_to_sign(_n, _c, s_email):
    """D19-02: Sign as … asks first, and says which signature will be printed."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id == 'inq-sign-cancel':
        return False, no_update, None, no_update, no_update
    qid, who = ctx.triggered_id['qid'], ctx.triggered_id['who']
    row = Q.get(qid)
    if not row:
        raise dash.exceptions.PreventUpdate
    me = _me(s_email) or {}
    has = bool(SIGNATURES.saved_id(me.get('id')))
    text = [html.P(f"Quotation {row['quotation_no']}, as {Q.label(who)}. Your signature saved in My Account is printed "
                   "above your name.")]
    if not has:
        text = [html.P(["You have no saved signature yet, so the quotation can't be signed. Add one in ",
                        html.A("My Account", href="/admin/my-account"), ", then come back and sign."])]
    # without a saved signature there is nothing to sign with: the Sign button is hidden (only Cancel is left)
    return True, text, {'qid': qid, 'who': who} if has else None, False, None if has else {'display': 'none'}


@callback(
    Output('inq-sign-modal', 'is_open', allow_duplicate=True),
    Output('inq-sign-msg-modal', 'is_open'),
    Output('inq-sign-msg-body', 'children'),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Input('inq-sign-ok', 'n_clicks'),
    State('inq-sign-pending', 'data'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def sign_quotation(_, pending, refresh, s_name, s_email):
    """D19-02: signs for the signed-in person only, in order (Prepared by before Checked by), never after sending.
    The signature saved in My Account is copied onto the quotation, so it prints the same later."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    if not pending:     # never closes without a word: say why nothing was signed
        return False, True, ui.problem_body("Not signed", intro="You have no saved signature yet. Add one in My "
                                            "Account, then sign."), no_update
    row = Q.get(pending['qid'])
    me = _me(s_email) or {}
    who = pending.get('who')
    fail = lambda why: (False, True, ui.problem_body("Not signed", intro=why), no_update)
    if not row:
        return fail("The quotation was not found. It may have been deleted.")
    st, turn = Q.stage(row)
    p = (row['doc'].get('signatories') or {}).get(who) or {}
    if st == 'sent':
        return fail("This quotation was already sent to the customer.")
    if turn != who:
        return fail(f"It isn't time to sign as {Q.label(who)} yet: {Q.label(turn)} signs first." if turn
                    else "It is already signed.")
    if p.get('account_id') != me.get('id'):
        return fail(f"Only {p.get('name') or 'the chosen person'} can sign as {Q.label(who)}.")
    image_id = SIGNATURES.copy_saved(me.get('id'), s_email)
    if not image_id:
        return fail("You have no saved signature yet. Add one in My Account, then sign.")
    if not Q.sign(row['id'], who, me, image_id, now_ph().isoformat(timespec='minutes')):
        SIGNATURES.discard(image_id)
        return fail("The quotation couldn't be signed. Check the database connection and try again.")
    author = me.get('name') or s_name or 'Admin'
    add_inquiry_message(row['inquiry_id'], 'event', f"signed quotation {row['quotation_no']} as {Q.label(who)}",
                        author=author, author_email=s_email)
    row = Q.get(row['id'])
    st, nxt = Q.stage(row)
    if st == 'sign':
        np = row['doc']['signatories'].get(nxt) or {}
        sent = notify_signer(row['id'], nxt, author, s_email)
        after = f"{np.get('name') or 'The checker'} signs next as {Q.label(nxt)}" + \
            (" (they get an email)." if sent else ".")
    else:
        sender = next((x for _, x in Q.needed(row['doc'])), {})
        if sender.get('account_id') == me.get('id'):
            after = "It is ready: press Send to customer in the Quotations list."
        else:
            sent = notify_signer(row['id'], None, author, s_email)
            after = f"It is ready for {sender.get('name')} to send to the customer" + \
                (" (they get an email)." if sent else ".")
    body = html.Div([html.Div("✓", className="done-tick"),
                     html.H4(f"Quotation {row['quotation_no']} signed", className="fw-bold mb-2"),
                     html.P(after, className="mb-0")], className="inquiry-done text-center")
    return False, True, body, (refresh or 0) + 1


ui.register_message_close('inq-sign')


@callback(
    Output('inq-attach-ids', 'data', allow_duplicate=True),
    Output('inq-att-msg-modal', 'is_open', allow_duplicate=True),
    Output('inq-att-msg-body', 'children', allow_duplicate=True),
    Input({'type': 'inq-q-send', 'qid': ALL}, 'n_clicks'),
    State('inq-attach-ids', 'data'),
    State('inq-active', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def send_quotation(_, ids, active_id, s_name, s_email):
    """D19-02 Send to customer: only when every signatory has signed, by the preparer (or the checker if there is no
    Prepared by). The signed PDF is attached to the reply; sending the reply marks the quotation as sent."""
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    row = Q.get(ctx.triggered_id['qid'])
    if not row or row['inquiry_id'] != active_id:
        raise dash.exceptions.PreventUpdate
    me = _me(s_email) or {}
    st, _who = Q.stage(row)
    if st != 'ready' or Q.sender_id(row['doc']) != me.get('id'):
        return no_update, True, ui.problem_body("Not attached", intro="Only the preparer sends it, after every "
                                                "signatory has signed.")
    from utils.quotation_pdf import make_pdf
    data = make_pdf(row['doc'])
    r = row['doc'].get('recipient') or {}
    name = Q.file_name(row['quotation_no'], r.get('institution') or r.get('name'))
    att = add_inquiry_attachment(active_id, name, 'application/pdf', data, created_by=s_name, source='quotation',
                                 quotation_id=row['id'])
    del data
    release_memory()
    if not att:
        return no_update, True, ui.problem_body("The quotation wasn't attached",
                                                intro="Check the database connection and try again.")
    body = html.Div([html.Div("✓", className="done-tick"),
                     html.H4("Signed quotation attached", className="fw-bold mb-2"),
                     html.P("Write your message in the reply box and press Send. The quotation is marked as sent "
                            "once the email goes out.", className="mb-0")], className="inquiry-done text-center")
    return [a for a in (ids or []) if a != att] + [att], True, body


@callback(
    Output('inq-pr-warn', 'is_open', allow_duplicate=True),
    Input('inq-pr-warn-ok', 'n_clicks'),
    prevent_initial_call=True,
)
def close_print_warning(n):
    if not n:
        raise dash.exceptions.PreventUpdate
    return False


@callback(
    Output('inq-print-doc', 'data'),
    Output('inq-pr-warn-body', 'children'),
    Output('inq-pr-warn', 'is_open', allow_duplicate=True),
    Output('inq-pr-modal', 'is_open', allow_duplicate=True),
    Input('inq-pr-go', 'n_clicks'),
    State('inq-pr-include', 'value'),
    State('inq-active', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def build_print_doc(n, include, active_id, s_name, s_email):
    """Inquiry record (browser print window). Quotations are PDFs made on the server since Part E (save_quotation)."""
    if not n:
        raise dash.exceptions.PreventUpdate
    iq = get_inquiry_detail(active_id) if active_id else None
    if not iq:
        return no_update, "Open an inquiry first.", True, no_update
    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    include = include or []
    page, title = print_docs.inquiry_record_html(
        iq, get_inquiry_messages(iq['id']), include_thread='thread' in include,
        include_internal='internal' in include, printed_by=author,
        source_description=SOURCE_DESCRIPTIONS.get(iq.get('source_v')))
    # time_ns: printing the same document twice still triggers the print
    return {'html': page, 'title': title, 'n': time.time_ns()}, no_update, no_update, False


# R4-06: the reply box grows with its text, also when the text is put in by "Insert template" or cleared after Send.
clientside_callback(
    """
    function(_value) {
        var el = document.getElementById('inq-reply-body');
        if (el && window.alluraAutoGrow) { setTimeout(function () { window.alluraAutoGrow(el); }, 0); }
        return window.dash_clientside.no_update;
    }
    """,
    Output('inq-grow-done', 'data'),
    Input('inq-reply-body', 'value'),
    prevent_initial_call=True,
)


# R4-07 (Dec 16 Round 4 UAT): the status colour changes the moment a status is chosen. Before, the colour only changed
# after the server had saved the status and redrawn the inquiry (two trips to the server), so on the live site the old
# colour stayed for a while and looked stuck. Now the browser recolours at once: the Status pill in the Summary, the
# inquiry's row in the list, and the coloured dot in the Status box (D18-03; was a coloured edge). The server still saves and redraws.
clientside_callback(
    """
    function(status, activeId) {
        if (!status) { return window.dash_clientside.no_update; }
        var cls = 'chip chip-' + status.toLowerCase().replace(/ /g, '-');
        var box = document.getElementById('inq-ctl-status');
        if (box) { box.setAttribute('data-status', status); }
        document.querySelectorAll('#inq-reader-head .inq-status-pill .chip').forEach(function (c) {
            c.className = cls; c.textContent = status;
            var pill = c.closest('.inq-status-pill'); if (pill) { pill.title = 'Status: ' + status; }
        });
        if (activeId !== null && activeId !== undefined) {
            var row = document.getElementById(JSON.stringify({index: activeId, type: 'inq-open'}));
            var chip = row && row.querySelector('.inq-row-tags .chip');
            if (chip) { chip.className = cls; chip.textContent = status; }
        }
        return window.dash_clientside.no_update;
    }
    """,
    Output('inq-status-done', 'data'),
    Input('inq-ctl-status', 'value'),
    State('inq-active', 'data'),
    prevent_initial_call=True,
)


# Loads the document into the hidden frame, waits for the font and logo, then opens the print dialog.
# The page title is swapped for a moment so "Save as PDF" suggests e.g. "ALR-2610-00042 Quotation - Hospital".
clientside_callback(
    """
    function(doc) {
        if (!doc || !doc.html) { return ''; }
        var frame = document.getElementById('inq-print-frame');
        if (!frame) { return ''; }
        frame.onload = function () {
            var w = frame.contentWindow;
            var ready = (w.document.fonts && w.document.fonts.ready) ? w.document.fonts.ready : Promise.resolve();
            ready.then(function () {
                setTimeout(function () {
                    var oldTitle = document.title;
                    document.title = doc.title || oldTitle;
                    w.focus();
                    w.print();
                    setTimeout(function () { document.title = oldTitle; }, 1000);
                }, 150);
            });
        };
        frame.srcdoc = doc.html;
        return '';
    }
    """,
    Output('inq-print-dummy', 'children'),
    Input('inq-print-doc', 'data'),
    prevent_initial_call=True,
)


# ---------------------------------------------------------------------
# R4-09: files attached to a reply
# ---------------------------------------------------------------------
def _attach_list(ids):
    files = get_inquiry_attachments(ids=ids or [])
    if not files:
        return None
    total = sum(a['size_bytes'] for a in files)
    chips = [html.Span([ui.icon("file_text"), html.Span(f"{a['filename']} ({_size_text(a['size_bytes'])})"),
                        html.Button(ui.icon("close"), id={'type': 'inq-attach-remove', 'index': a['id']}, n_clicks=0,
                                    className="attach-x", **ui.named(f"Remove {a['filename']}"))],
                       className="attach-chip") for a in files]
    return [*chips, html.Span(f"{len(files)} file{'s' if len(files) != 1 else ''}, {_size_text(total)} of 10 MB",
                              className="handle-hint")]


@callback(
    Output('inq-attach-ids', 'data', allow_duplicate=True),
    Output('inq-attach-upload', 'contents'),
    Output('inq-att-msg-modal', 'is_open'),
    Output('inq-att-msg-body', 'children'),
    Input('inq-attach-upload', 'contents'),
    State('inq-attach-upload', 'filename'),
    State('inq-attach-ids', 'data'),
    State('inq-active', 'data'),
    State('session-admin-name', 'data'),
    prevent_initial_call=True,
)
def receive_attachments(contents, names, ids, active_id, s_name):
    """Checks each chosen file (type, real contents, 10 MB in total) and keeps the good ones for the reply."""
    import base64
    if not contents or not active_id:
        raise dash.exceptions.PreventUpdate
    ids = list(ids or [])
    total = sum(a['size_bytes'] for a in get_inquiry_attachments(ids=ids))
    problems = []
    for content, name in zip(contents, names or []):
        name = (name or 'file').strip()
        ext = ('.' + name.rsplit('.', 1)[-1].lower()) if '.' in name else ''
        kind = ATTACH_TYPES.get(ext)
        if not kind:
            problems.append((name, "this kind of file can't be attached. Use PDF, a picture (JPG, PNG), Word (.docx) "
                                   "or Excel (.xlsx)."))
            continue
        try:
            data = base64.b64decode(content.split(',', 1)[1])
        except Exception:
            problems.append((name, "the file couldn't be read."))
            continue
        if not data.startswith(kind[1]) or (ext == '.webp' and data[8:12] != b'WEBP'):
            problems.append((name, f"the file is not a real {ext[1:].upper()} file."))
            continue
        if total + len(data) > ATTACH_MAX_TOTAL:
            problems.append((name, f"it would bring the files to {_size_text(total + len(data))}; one reply can carry "
                                   "10 MB in total. Send it in a second reply, or share a link instead."))
            continue
        new_id = add_inquiry_attachment(active_id, name, kind[0], data, created_by=s_name)
        if new_id:
            ids.append(new_id)
            total += len(data)
        else:
            problems.append((name, "it couldn't be saved. Try again."))
        data = None
    release_memory()
    window = (True, ui.problem_body("Some files weren't attached", problems,
                                    "The other files are attached. Fix these, then attach them again:")) if problems \
        else (no_update, no_update)
    return (ids, None) + window


@callback(
    Output('inq-attach-ids', 'data', allow_duplicate=True),
    Input({'type': 'inq-attach-remove', 'index': ALL}, 'n_clicks'),
    State('inq-attach-ids', 'data'),
    State('inq-active', 'data'),
    prevent_initial_call=True,
)
def remove_attachment(_, ids, active_id):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    att = ctx.triggered_id['index']
    delete_pending_attachment(att, active_id)
    return [i for i in (ids or []) if i != att]


@callback(Output('inq-attach-list', 'children'), Input('inq-attach-ids', 'data'))
def show_attachments(ids):
    return _attach_list(ids)


@callback(
    Output('inq-attach-ids', 'data', allow_duplicate=True),
    Input('inq-active', 'data'),
    prevent_initial_call=True,
)
def clear_attachments_on_switch(_):
    """Files chosen for one inquiry never go with another inquiry's reply."""
    return []


ui.register_message_close('inq-att')


# ---------------------------------------------------------------------
# R4-08: New inquiry (phone / email / walk-in)
# ---------------------------------------------------------------------
NEW_FIELDS = ['inq-new-customer', 'inq-new-person', 'inq-new-dept', 'inq-new-phone', 'inq-new-email', 'inq-new-address',
              'inq-new-detail', 'inq-new-inquiry', 'inq-new-remarks']


@callback(
    Output('inq-new-modal', 'is_open'),
    *[Output(i, 'value', allow_duplicate=True) for i in NEW_FIELDS],
    Output('inq-new-source', 'value'),
    Output('inq-new-priority', 'value'),
    Output('inq-new-assignee', 'value'),
    Input('inq-new-open', 'n_clicks'),
    Input('inq-new-cancel', 'n_clicks'),
    Input('inq-new-x', 'n_clicks'),
    State('session-admin-email', 'data'),
    prevent_initial_call=True,
)
def toggle_new_inquiry(_o, _c, _x, s_email):
    if not _clicked():
        raise dash.exceptions.PreventUpdate
    if ctx.triggered_id != 'inq-new-open':
        return (False,) + (no_update,) * (len(NEW_FIELDS) + 3)
    me = _me(s_email) or {}
    # Assigned to the person typing it in, unless they choose someone else
    return (True,) + ('',) * len(NEW_FIELDS) + ('Phone', 'Normal', str(me['id']) if me.get('id') else ANY)


@callback(
    Output('inq-new-modal', 'is_open', allow_duplicate=True),
    Output('inq-active', 'data', allow_duplicate=True),
    Output('inq-refresh', 'data', allow_duplicate=True),
    Output('inq-nav-ids', 'data', allow_duplicate=True),
    Output('inq-new-msg-modal', 'is_open'),
    Output('inq-new-msg-body', 'children'),
    Input('inq-new-save', 'n_clicks'),
    State('inq-new-source', 'value'),
    *[State(i, 'value') for i in NEW_FIELDS],
    State('inq-new-priority', 'value'),
    State('inq-new-assignee', 'value'),
    State('inq-refresh', 'data'),
    State('session-admin-name', 'data'),
    State('session-admin-email', 'data'),
    running=[(Output('inq-new-save', 'disabled'), True, False),
             (Output('inq-new-save-label', 'children'), "Saving…", "Save inquiry")],
    prevent_initial_call=True,
)
def save_new_inquiry(n, source, customer, person, dept, phone, email, address, detail, inquiry, remarks, priority,
                     assignee, refresh, s_name, s_email):
    if not n:
        raise dash.exceptions.PreventUpdate
    clean = lambda v: ' '.join(str(v or '').split()) or None
    customer, person, dept, phone, email, address, detail = map(clean, (customer, person, dept, phone, email, address, detail))
    inquiry, remarks = (inquiry or '').strip() or None, (remarks or '').strip() or None
    problems = []
    if source not in OFFLINE_SOURCES:
        problems.append(("Received by", "choose Phone, Email or Walk-in.", 'inq-new-source'))
    if not customer:
        problems.append(("Customer / hospital name", "is required.", 'inq-new-customer'))
    if not inquiry:
        problems.append(("What they need", "is required.", 'inq-new-inquiry'))
    if not phone and not email:
        problems += [("Contact no. or Email", "enter at least one, so Allura can get back to them.", 'inq-new-phone', 'contact'),
                     ("", "or an email.", 'inq-new-email', 'contact')]
    if email and not EMAIL_RE.match(email):
        problems.append(("Email", "doesn't look like an email address.", 'inq-new-email'))
    if problems:
        return (no_update,) * 4 + (True, ui.problem_body("Please check the inquiry", problems,
                                                       "Nothing was saved yet. Fix the following, then press Save inquiry:"))
    me = _me(s_email) or {}
    author = me.get('name') or s_name or 'Admin'
    new = create_staff_inquiry(source, customer, address, person, dept, phone, email.lower() if email else None, inquiry,
                               remarks, source_detail=detail, priority=priority,
                               assigned_to=int(assignee) if _v(assignee) else None)
    if not new:
        return (no_update,) * 4 + (True, ui.problem_body("The inquiry couldn't be saved",
                                                       intro="Check the connection and press Save inquiry again."))
    how = {'Phone': "a phone call", 'Email': "an email", 'Walk-in': "a walk-in visit"}[source]
    add_inquiry_message(new['id'], 'event', f"logged this inquiry from {how} ({new.get('reference_no')})",
                        author=author, author_email=s_email)
    if _v(assignee):
        name = next((a['name'] for a in get_all_accounts() if str(a['id']) == str(assignee)), None)
        if name:
            add_inquiry_message(new['id'], 'event', f"assigned this to {name}", author=author, author_email=s_email)
    done = html.Div([
        html.Div("✓", className="done-tick"),
        html.H4("Inquiry saved", className="fw-bold mb-2"),
        html.P(["Reference number ", html.B(new.get('reference_no') or '—'), ". It is open now: assign it, reply or "
                "make a quotation as for any website inquiry."], className="mb-0"),
    ], className="inquiry-done text-center")
    return False, new['id'], (refresh or 0) + 1, None, True, done


ui.register_message_close('inq-new')


# ---------------------------------------------------------------------
# Export current view
# ---------------------------------------------------------------------
@callback(
    Output('inq-download', 'data'),
    Input('inq-export', 'n_clicks'),
    State('inq-visible-ids', 'data'),
    prevent_initial_call=True,
)
def export_csv(n, ids):
    if not n:
        raise dash.exceptions.PreventUpdate
    rows = get_inquiries_by_ids(ids or [])
    # Times in Philippine time, labelled as such (UAT D-15)
    time_cols = ('created_at', 'first_response_at', 'resolved_at')
    for r in rows:
        for c in time_cols:
            v = to_ph(r.get(c))
            r[c] = v.strftime('%Y-%m-%d %H:%M') if isinstance(v, datetime) else v
    # Written with Python's own csv module (code optimization, Dec 9): pandas, which did this before, cost about
    # 40 MB of memory. Same columns, order and quoting; empty values stay empty.
    columns = list(rows[0].keys()) if rows else ['reference_no', 'id', 'created_at', 'customer_name', 'source']
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow([f"{c} (PH time)" if c in time_cols else c for c in columns])
    for r in rows:
        writer.writerow(['' if r.get(c) is None else r.get(c) for c in columns])
    stamp = now_ph().strftime('%Y%m%d-%H%M')
    return dcc.send_string(out.getvalue(), f"allura-inquiries-{stamp}.csv")
