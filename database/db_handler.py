from utils.ph_time import SQL_PH_TODAY_START, SQL_PH_YEAR_START, now_ph, ph_to_utc, sql_ph, to_ph
from database.dbconnect import getdblocation


def get_categories_by_type(type_name):
    """Fetches categories linked to a specific type name (e.g., Product or Service)"""
    db = getdblocation()
    cur = db.cursor()
    query = """
        SELECT c.id, c.name, c.description, c.image_url, c.icon
        FROM categories c
        JOIN types t ON c.type_id = t.id
        WHERE LOWER(t.name) = LOWER(%s);
    """
    cur.execute(query, (type_name,))
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.close()
    return results


def get_items_by_modality(modality_id, include_hidden=False):
    """Fetches items linked to a specific modality ID (hidden items only when include_hidden=True)"""
    db = getdblocation()
    cur = db.cursor()
    query = f"""
        SELECT id, modality_id, name, image_url, is_active, is_featured, description
        FROM items
        WHERE modality_id = %s {'' if include_hidden else 'AND COALESCE(is_active, TRUE)'}
        ORDER BY name;
    """
    cur.execute(query, (modality_id,))
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.close()
    return results


def get_modalities():
    """Fetches all modalities for homepage carousels or general views"""
    db = getdblocation()
    cur = db.cursor()
    cur.execute("SELECT id, name, description, image_url, category_id, icon FROM modalities;")
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.close()
    return results


def get_categories_with_types():
    """Fetches product categories (excluding services) and nests their modalities for the sidebar."""
    db = getdblocation()
    cur = db.cursor()
    query = """
        SELECT
            c.id AS category_id,
            c.name AS category_name,
            COALESCE(
                json_agg(
                    json_build_object('id', m.id, 'name', m.name, 'icon', m.icon) ORDER BY m.id
                ) FILTER (WHERE m.id IS NOT NULL), '[]'
            ) AS types,
            c.icon AS category_icon
        FROM categories c
        JOIN types t ON c.type_id = t.id
        LEFT JOIN modalities m ON c.id = m.category_id
        WHERE LOWER(t.name) NOT LIKE '%service%'
        GROUP BY c.id, c.name, c.icon
        ORDER BY c.id;
    """
    cur.execute(query)
    rows = cur.fetchall()
    categories = [{"id": row[0], "name": row[1], "types": row[2], "icon": row[3]} for row in rows]
    cur.close()
    db.close()
    return categories


def get_all_items(include_hidden=False):
    """Fetches all active items across all modalities and categories (hidden ones only for the admin)"""
    db = getdblocation()
    cur = db.cursor()
    query = f"""
        SELECT id, modality_id, name, image_url, is_active, is_featured, description
        FROM items
        {'' if include_hidden else 'WHERE COALESCE(is_active, TRUE)'}
        ORDER BY name;
    """
    cur.execute(query)
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.close()
    return results


def get_items_by_category(category_id, include_hidden=False):
    """Fetches all items linked to modalities belonging to a specific category ID"""
    db = getdblocation()
    cur = db.cursor()
    query = f"""
        SELECT i.id, i.modality_id, i.name, i.image_url, i.is_active, i.is_featured, i.description
        FROM items i
        JOIN modalities m ON i.modality_id = m.id
        WHERE m.category_id = %s {'' if include_hidden else 'AND COALESCE(i.is_active, TRUE)'}
        ORDER BY i.name;
    """
    cur.execute(query, (category_id,))
    columns = [desc[0] for desc in cur.description]
    results = [dict(zip(columns, row)) for row in cur.fetchall()]
    db.close()
    return results


def get_item_by_id(item_id):
    """Fetches a single product/item by its ID, joining category and modality names."""
    db = getdblocation()
    if not db:
        return None
    try:
        cur = db.cursor()
        query = """
            SELECT i.id, i.name, i.description, i.image_url, c.name AS category_name, m.name AS modality_name,
                   i.modality_id, m.category_id, COALESCE(i.is_active, TRUE), COALESCE(i.is_featured, FALSE),
                   c.icon, m.icon, i.datasheet_file_id, f.filename, f.size_bytes
            FROM items i
            LEFT JOIN modalities m ON i.modality_id = m.id
            LEFT JOIN categories c ON m.category_id = c.id
            LEFT JOIN uploaded_files f ON f.id = i.datasheet_file_id
            WHERE i.id = %s;
        """
        cur.execute(query, (item_id,))
        row = cur.fetchone()
        if row:
            return {
                "id": row[0], "name": row[1], "description": row[2], "image_url": row[3],
                "category_name": row[4] or "Products", "modality_name": row[5] or "General",
                "modality_id": row[6], "category_id": row[7], "is_active": row[8], "is_featured": row[9],
                "category_icon": row[10], "modality_icon": row[11],
                "datasheet_file_id": row[12], "datasheet_name": row[13], "datasheet_size": row[14],
            }
        return None
    except Exception as e:
        print(f"Error fetching item by id ({item_id}): {e}")
        return None
    finally:
        db.close()


# =====================================================================
#  Shared query helper
# =====================================================================
import json
from datetime import timedelta

_DEFAULTS = {'all': [], 'one': None, 'scalar': None, 'none': False}


def _run(sql, params=None, fetch='all', commit=False):
    """Runs one statement and returns dict rows / one dict / a scalar / True. Never raises."""
    db = None
    try:
        db = getdblocation()
        cur = db.cursor()
        cur.execute(sql, params or ())
        result = True
        if fetch == 'all':
            cols = [d[0] for d in cur.description]
            result = [dict(zip(cols, r)) for r in cur.fetchall()]
        elif fetch == 'one':
            row = cur.fetchone()
            result = dict(zip([d[0] for d in cur.description], row)) if row else None
        elif fetch == 'scalar':
            row = cur.fetchone()
            result = row[0] if row else None
        if commit:
            db.commit()
        cur.close()
        return result
    except Exception as e:
        print(f"[db] {e}\n     SQL: {' '.join(sql.split())[:200]}")
        if db:
            db.rollback()
        return _DEFAULTS[fetch]
    finally:
        if db:
            db.close()


# =====================================================================
#  Inquiries
# =====================================================================
INQUIRY_STATUSES = ['New', 'Urgent', 'In Progress', 'Resolved']
INQUIRY_PRIORITIES = ['High', 'Normal', 'Low']
# Which website form the inquiry came from
SOURCE_PRODUCT, SOURCE_SERVICE, SOURCE_CONTACT = 'Product Page', 'Service Page', 'Contact Us'
WEB_SOURCES = [SOURCE_PRODUCT, SOURCE_SERVICE, SOURCE_CONTACT]
# R4-08: inquiries that reached Allura outside the website, typed in by staff with Admin › Inquiries › New inquiry
SOURCE_PHONE, SOURCE_EMAIL, SOURCE_WALKIN = 'Phone', 'Email', 'Walk-in'
OFFLINE_SOURCES = [SOURCE_PHONE, SOURCE_EMAIL, SOURCE_WALKIN]
INQUIRY_SOURCES = WEB_SOURCES + OFFLINE_SOURCES
SOURCE_DESCRIPTIONS = {
    SOURCE_PRODUCT: "“Contact Sales” on a product page",
    SOURCE_SERVICE: "Service inquiry form on the Services page",
    SOURCE_CONTACT: "Inquiry form on the Contact Us page",
    SOURCE_PHONE: "Phone call, logged by staff",
    SOURCE_EMAIL: "Email to Allura, logged by staff",
    SOURCE_WALKIN: "Walk-in visit, logged by staff",
}
INQUIRY_LABELS = ['Quotation Sent', 'Follow-up', 'Site Visit', 'Demo Request',
                  'Service Contract', 'Warranty', 'Government / Bidding']


DUPLICATE_WINDOW_MINUTES = 10


def create_inquiry(customer_name, address, contact_person, department, phone, email, machine_inquiry, remarks,
                   source=SOURCE_CONTACT, source_detail=None):
    """
    Saves a customer inquiry from one of the website forms.
    Returns {'id': ..., 'reference_no': 'ALR-2610-00042'} or None.
    The reference number is set by the database trigger (see admin_schema.py).

    The same inquiry sent again within DUPLICATE_WINDOW_MINUTES (e.g. the Submit button pressed twice
    while the page was still working) is not saved twice: the first one is returned instead (UAT D-01).
    """
    source = source if source in WEB_SOURCES else SOURCE_CONTACT
    existing = _run(f"""
        SELECT id, reference_no FROM inquiries
        WHERE LOWER(COALESCE(email, '')) = LOWER(%s)
          AND COALESCE(customer_name, '') = %s
          AND COALESCE(machine_inquiry, '') = %s
          AND COALESCE(source, '') = %s
          AND COALESCE(source_detail, '') = COALESCE(%s, '')
          AND created_at >= NOW() - INTERVAL '{DUPLICATE_WINDOW_MINUTES} minutes'
        ORDER BY id DESC LIMIT 1;
    """, [email or '', customer_name or '', machine_inquiry or '', source, source_detail], fetch='one')
    if existing:
        existing['duplicate'] = True
        return existing
    return _run("""
        INSERT INTO inquiries (customer_name, address, contact_person, department, phone, email,
                               machine_inquiry, remarks, status, source, source_detail, priority, is_read)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'New', %s, %s, 'Normal', FALSE)
        RETURNING id, reference_no;
    """, [customer_name, address, contact_person, department, phone, email, machine_inquiry, remarks,
          source, source_detail], fetch='one', commit=True)


CATEGORY_CASE_SQL = """
    CASE
        WHEN LOWER(machine_inquiry) LIKE '%%ultrasound%%' OR LOWER(machine_inquiry) LIKE '%%affiniti%%'
             OR LOWER(machine_inquiry) LIKE '%%epiq%%' OR LOWER(machine_inquiry) LIKE '%%lumify%%' THEN 'Ultrasound'
        WHEN LOWER(machine_inquiry) LIKE '%%c-arm%%' OR LOWER(machine_inquiry) LIKE '%%zenition%%' THEN 'C-Arm'
        WHEN LOWER(machine_inquiry) LIKE '%%x-ray%%' OR LOWER(machine_inquiry) LIKE '%%xray%%'
             OR LOWER(machine_inquiry) LIKE '%%digieye%%' OR LOWER(machine_inquiry) LIKE '%%mobieye%%' THEN 'X-Ray'
        WHEN LOWER(machine_inquiry) LIKE '%%cath%%' OR LOWER(machine_inquiry) LIKE '%%azurion%%' THEN 'Cath Lab'
        WHEN LOWER(machine_inquiry) LIKE '%%mri%%' THEN 'MRI'
        WHEN LOWER(machine_inquiry) LIKE '%%ct %%' OR LOWER(machine_inquiry) LIKE '%%ct scan%%'
             OR LOWER(machine_inquiry) LIKE '%%incisive%%' THEN 'CT Scan'
        WHEN LOWER(machine_inquiry) LIKE '%%mammo%%' THEN 'Mammography'
        WHEN LOWER(machine_inquiry) LIKE '%%ups%%' OR LOWER(machine_inquiry) LIKE '%%power%%'
             OR LOWER(machine_inquiry) LIKE '%%electrical%%' THEN 'Power & Electrical'
        WHEN LOWER(machine_inquiry) LIKE '%%repair%%' OR LOWER(machine_inquiry) LIKE '%%maintenance%%'
             OR LOWER(machine_inquiry) LIKE '%%install%%' OR LOWER(machine_inquiry) LIKE '%%service%%' THEN 'Equipment Service'
        ELSE 'Other / Supplies'
    END
"""


_PERIOD_SQL = {
    'today': f"i.created_at >= {SQL_PH_TODAY_START}",     # Philippine day (UAT D-15)
    '7d': "i.created_at >= NOW() - INTERVAL '7 days'",
    '30d': "i.created_at >= NOW() - INTERVAL '30 days'",
    '90d': "i.created_at >= NOW() - INTERVAL '90 days'",
    'year': f"i.created_at >= {SQL_PH_YEAR_START}",
}

# Every sort ends with the id, so inquiries received at the same moment always come back in the same order
# (the inbox's Previous / Next and "3 of 22" rely on a stable order, Dec 8 item 08).
_SORT_SQL = {
    'newest': "i.created_at DESC, i.id DESC",
    'oldest': "i.created_at ASC, i.id ASC",
    'updated': "COALESCE(i.updated_at, i.created_at) DESC, i.id DESC",
    'customer': "LOWER(i.customer_name) ASC, i.created_at DESC, i.id DESC",
    'priority': "CASE i.priority WHEN 'High' THEN 0 WHEN 'Normal' THEN 1 ELSE 2 END, i.created_at DESC, i.id DESC",
    'status': "CASE i.status WHEN 'Urgent' THEN 0 WHEN 'New' THEN 1 WHEN 'In Progress' THEN 2 ELSE 3 END, i.created_at DESC, i.id DESC",
}

_NOT_ARCHIVED = "COALESCE(i.is_archived, FALSE) = FALSE"


def _folder_clause(folder, me_id):
    if folder == 'unread':
        return f"{_NOT_ARCHIVED} AND COALESCE(i.is_read, FALSE) = FALSE", []
    if folder == 'starred':
        return "COALESCE(i.is_starred, FALSE) = TRUE", []
    if folder == 'mine':
        return f"{_NOT_ARCHIVED} AND i.assigned_to = %s", [me_id or -1]
    if folder == 'archived':
        return "COALESCE(i.is_archived, FALSE) = TRUE", []
    if folder in INQUIRY_STATUSES:
        return f"{_NOT_ARCHIVED} AND i.status = %s", [folder]
    if folder and folder.startswith('source:'):
        return f"{_NOT_ARCHIVED} AND COALESCE(i.source, 'Contact Us') = %s", [folder[7:]]
    if folder and folder.startswith('label:'):
        return "(',' || COALESCE(i.labels, '') || ',') ILIKE %s", [f"%,{folder[6:]},%"]
    return _NOT_ARCHIVED, []   # inbox


def _inquiry_where(folder='inbox', search=None, source=None, priority=None, assignee=None, period=None, me_id=None):
    """The WHERE clause of an inquiry folder with the list's filters. D18-04: the folder list and its count in the
    sidebar are both built from this one function, so a count always equals the length of the list it opens."""
    where, params = _folder_clause(folder, me_id)
    where = [where]

    if search and search.strip():
        term = f"%{search.strip()}%"
        where.append("""(i.customer_name ILIKE %s OR i.email ILIKE %s OR i.contact_person ILIKE %s
                         OR i.machine_inquiry ILIKE %s OR i.remarks ILIKE %s OR i.phone ILIKE %s
                         OR i.department ILIKE %s OR i.reference_no ILIKE %s OR i.source_detail ILIKE %s)""")
        params += [term] * 9
    if source:
        where.append("COALESCE(i.source, 'Contact Us') = %s")
        params.append(source)
    if priority:
        where.append("i.priority = %s")
        params.append(priority)
    if assignee == 'unassigned':
        where.append("i.assigned_to IS NULL")
    elif assignee:
        where.append("i.assigned_to = %s")
        params.append(int(assignee))
    if period in _PERIOD_SQL:
        where.append(_PERIOD_SQL[period])
    return '(' + ' AND '.join(where) + ')', params


def count_inquiry_folders(folders, search=None, source=None, priority=None, assignee=None, period=None, me_id=None):
    """{folder: number of inquiries its list shows} for the Inquiries sidebar, with the same filters as the list
    (D18-04). One query; every count uses _inquiry_where, exactly like search_inquiries."""
    folders = [f for f in folders if f]
    if not folders:
        return {}
    parts, params = [], []
    for n, f in enumerate(folders):
        w, p = _inquiry_where(f, search, source, priority, assignee, period, me_id)
        parts.append(f"COUNT(*) FILTER (WHERE {w}) AS c{n}")
        params += p
    row = _run(f"SELECT {', '.join(parts)} FROM inquiries i;", params, fetch='one') or {}
    return {f: int(row.get(f"c{n}") or 0) for n, f in enumerate(folders)}


def search_inquiries(folder='inbox', search=None, source=None, priority=None, assignee=None,
                     period=None, sort='newest', me_id=None, limit=500):
    """Inbox list query. All filters are optional. Search also matches the reference number.
    The rows only carry the first 300 characters of the client's message (the list and the Dashboard show its first
    line) and no remarks; the open inquiry reads the full text with get_inquiry_detail. Search still looks through
    the whole text. (Code optimization, Dec 9: less data held per list refresh.)"""
    where, params = _inquiry_where(folder, search, source, priority, assignee, period, me_id)

    sql = f"""
        SELECT i.id, i.reference_no, i.customer_name, i.contact_person, i.email, i.phone,
               LEFT(i.machine_inquiry, 300) AS machine_inquiry,
               i.status, COALESCE(i.priority, 'Normal') AS priority, COALESCE(i.source, 'Contact Us') AS source,
               i.source_detail,
               COALESCE(i.is_read, FALSE) AS is_read, COALESCE(i.is_starred, FALSE) AS is_starred,
               COALESCE(i.is_archived, FALSE) AS is_archived, i.assigned_to, a.name AS assignee_name,
               COALESCE(i.labels, '') AS labels, i.created_at, i.updated_at,
               (SELECT COUNT(*) FROM inquiry_messages m WHERE m.inquiry_id = i.id AND m.kind = 'reply') AS reply_count,
               (SELECT COUNT(*) FROM inquiry_messages m WHERE m.inquiry_id = i.id AND m.kind = 'note') AS note_count
        FROM inquiries i
        LEFT JOIN accounts a ON a.id = i.assigned_to
        WHERE {where}
        ORDER BY {_SORT_SQL.get(sort, _SORT_SQL['newest'])}
        LIMIT {int(limit)};
    """
    return _run(sql, params)


def create_staff_inquiry(source, customer_name, address, contact_person, department, phone, email, machine_inquiry,
                         remarks, source_detail=None, priority='Normal', assigned_to=None):
    """R4-08: an inquiry received by phone, email or walk-in, typed in by staff (Admin › Inquiries › New inquiry).
    It is the same kind of record as a website inquiry, so it gets its ALR reference number from the same database
    trigger and can be assigned, replied to and quoted the same way. It starts as read (staff typed it in).
    Returns {'id', 'reference_no'} or None."""
    if source not in OFFLINE_SOURCES:
        return None
    return _run("""
        INSERT INTO inquiries (customer_name, address, contact_person, department, phone, email,
                               machine_inquiry, remarks, status, source, source_detail, priority, is_read, assigned_to)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'New', %s, %s, %s, TRUE, %s)
        RETURNING id, reference_no;
    """, [customer_name, address, contact_person, department, phone, email, machine_inquiry, remarks,
          source, source_detail, priority if priority in INQUIRY_PRIORITIES else 'Normal', assigned_to],
        fetch='one', commit=True)


# One count per channel folder (website forms and, R4-08, phone / email / walk-in); the names are fixed in this file
_SOURCE_COUNTS = "\n            ".join(
    f"""COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND COALESCE(i.source, 'Contact Us') = '{s}') AS "source:{s}","""
    for s in INQUIRY_SOURCES)


def get_inquiry_folder_counts(me_id=None):
    row = _run(f"""
        SELECT
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND COALESCE(i.is_read, FALSE) = FALSE) AS inbox,
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND COALESCE(i.is_read, FALSE) = FALSE) AS unread,
            COUNT(*) FILTER (WHERE COALESCE(i.is_starred, FALSE)) AS starred,
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND i.assigned_to = %s AND i.status <> 'Resolved') AS mine,
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND i.status = 'New') AS "New",
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND i.status = 'Urgent') AS "Urgent",
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND i.status = 'In Progress') AS "In Progress",
            COUNT(*) FILTER (WHERE {_NOT_ARCHIVED} AND i.status = 'Resolved') AS "Resolved",
            {_SOURCE_COUNTS}
            COUNT(*) FILTER (WHERE COALESCE(i.is_archived, FALSE)) AS archived,
            COUNT(*) FILTER (WHERE i.created_at >= {SQL_PH_TODAY_START}) AS today
        FROM inquiries i;
    """, [me_id or -1], fetch='one') or {}
    return {k: int(v or 0) for k, v in row.items()}


def get_inquiry_detail(inquiry_id):
    return _run("""
        SELECT i.*, COALESCE(i.priority, 'Normal') AS priority_v, COALESCE(i.source, 'Contact Us') AS source_v,
               a.name AS assignee_name, a.email AS assignee_email
        FROM inquiries i LEFT JOIN accounts a ON a.id = i.assigned_to
        WHERE i.id = %s;
    """, [inquiry_id], fetch='one')


def get_inquiry_messages(inquiry_id):
    return _run("""
        SELECT id, kind, author, author_email, subject, body, sent_ok, created_at
        FROM inquiry_messages WHERE inquiry_id = %s ORDER BY created_at ASC, id ASC;
    """, [inquiry_id])


def get_inquiries_by_ids(ids):
    if not ids:
        return []
    return _run("""
        SELECT i.reference_no, i.id, i.created_at, i.customer_name, i.contact_person, i.department, i.address,
               i.email, i.phone, i.source, i.source_detail, i.status, i.priority, a.name AS assigned_to, i.labels,
               i.machine_inquiry, i.remarks, i.first_response_at, i.resolved_at
        FROM inquiries i LEFT JOIN accounts a ON a.id = i.assigned_to
        WHERE i.id = ANY(%s) ORDER BY i.created_at DESC;
    """, [list(ids)])


_UPDATABLE = {'status', 'priority', 'assigned_to', 'labels', 'is_read', 'is_starred', 'is_archived'}


def bulk_update_inquiries(ids, **fields):
    """Updates whitelisted fields on one or more inquiries. Keeps resolved_at in sync with status."""
    ids = [int(i) for i in (ids or [])]
    fields = {k: v for k, v in fields.items() if k in _UPDATABLE}
    if not ids or not fields:
        return False
    sets, params = [], []
    for k, v in fields.items():
        sets.append(f"{k} = %s")
        params.append(v)
    if 'status' in fields:
        sets.append("resolved_at = COALESCE(resolved_at, NOW())" if fields['status'] == 'Resolved' else "resolved_at = NULL")
    if set(fields) & {'status', 'priority', 'assigned_to', 'labels'}:
        sets.append("updated_at = NOW()")
    params.append(ids)
    return _run(f"UPDATE inquiries SET {', '.join(sets)} WHERE id = ANY(%s);", params, fetch='none', commit=True)


def update_inquiry_fields(inquiry_id, **fields):
    return bulk_update_inquiries([inquiry_id], **fields)


def add_inquiry_message(inquiry_id, kind, body, author=None, author_email=None, subject=None, sent_ok=True):
    """kind: 'reply' (email sent to client), 'note' (internal), 'event' (activity log line), 'customer' (the
    customer's answer by email, D19-05).
    Returns the new message's id (None if it couldn't be saved)."""
    ok = _run("""
        INSERT INTO inquiry_messages (inquiry_id, kind, author, author_email, subject, body, sent_ok)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id;
    """, [inquiry_id, kind, author, author_email, subject, body, sent_ok], fetch='scalar', commit=True)
    if ok and kind == 'reply' and sent_ok:
        _run("UPDATE inquiries SET first_response_at = COALESCE(first_response_at, NOW()), updated_at = NOW() WHERE id = %s;",
             [inquiry_id], fetch='none', commit=True)
    elif ok and kind == 'note':
        _run("UPDATE inquiries SET updated_at = NOW() WHERE id = %s;", [inquiry_id], fetch='none', commit=True)
    return ok


def get_inquiry_message(message_id):
    return _run("""SELECT id, inquiry_id, kind, author, subject, body, sent_ok FROM inquiry_messages WHERE id = %s;""",
                [message_id], fetch='one')


# R4-09: files attached to email replies
ATTACHMENT_COLS = "id, inquiry_id, message_id, filename, mime_type, size_bytes, source, created_at, created_by, quotation_id"


def add_inquiry_attachment(inquiry_id, filename, mime_type, data, created_by=None, source='upload', quotation_id=None):
    """Saves a file chosen for a reply (not sent yet). Returns its id or None.
    quotation_id (D19-02): the file is that quotation's PDF, so sending the reply marks the quotation as sent."""
    import psycopg2
    return _run("""INSERT INTO inquiry_attachments (inquiry_id, filename, mime_type, size_bytes, data, source, created_by,
                                                     quotation_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;""",
                [inquiry_id, filename, mime_type, len(data), psycopg2.Binary(data), source, created_by, quotation_id],
                fetch='scalar', commit=True)


def get_inquiry_attachments(ids=None, message_ids=None):
    """File details (no contents) for the given attachment ids, or for the given replies."""
    if ids:
        return _run(f"SELECT {ATTACHMENT_COLS} FROM inquiry_attachments WHERE id = ANY(%s) ORDER BY id;", [list(ids)]) or []
    if message_ids:
        return _run(f"SELECT {ATTACHMENT_COLS} FROM inquiry_attachments WHERE message_id = ANY(%s) ORDER BY id;",
                    [list(message_ids)]) or []
    return []


def get_inquiry_attachment_data(att_id):
    return _run(f"SELECT {ATTACHMENT_COLS}, data FROM inquiry_attachments WHERE id = %s;", [att_id], fetch='one')


def attach_to_message(ids, message_id, inquiry_id):
    """Links the chosen files to the reply that was saved (only files of this inquiry that aren't linked yet)."""
    if not ids:
        return
    _run("""UPDATE inquiry_attachments SET message_id = %s
            WHERE id = ANY(%s) AND inquiry_id = %s AND message_id IS NULL;""",
         [message_id, list(ids), inquiry_id], fetch='none', commit=True)


def delete_pending_attachment(att_id, inquiry_id):
    """Removes a chosen file before the reply is sent (a sent file stays in the history)."""
    return _run("DELETE FROM inquiry_attachments WHERE id = %s AND inquiry_id = %s AND message_id IS NULL;",
                [att_id, inquiry_id], fetch='none', commit=True)


def mark_reply_sent(message_id):
    """A reply that failed to send and was sent with Try again (D15-02)."""
    inquiry_id = _run("UPDATE inquiry_messages SET sent_ok = TRUE WHERE id = %s RETURNING inquiry_id;",
                      [message_id], fetch='scalar', commit=True)
    if inquiry_id:
        _run("UPDATE inquiries SET first_response_at = COALESCE(first_response_at, NOW()), updated_at = NOW() WHERE id = %s;",
             [inquiry_id], fetch='none', commit=True)
    return bool(inquiry_id)


# ---------------------------------------------------------------- email record (D15-02, Dec 16)
EMAIL_KINDS = {'inquiry_ack': "Inquiry received (to customer)", 'inquiry_reply': "Reply to customer",
               'inquiry_notice': "New inquiry notice (to Allura)",
               'account_invite': "Account invite", 'account_credentials': "Temporary password",
               'password_reset': "Password reset link", 'password_changed': "Password changed notice"}


def log_email(kind, recipient, subject, ok, error=None, inquiry_id=None, account_id=None, reference_no=None, sent_by=None):
    return _run("""INSERT INTO email_log (kind, recipient, subject, ok, error, inquiry_id, account_id, reference_no, sent_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);""",
                [kind, recipient, subject, bool(ok), (error or '')[:500] or None, inquiry_id, account_id, reference_no,
                 sent_by], fetch='none', commit=True)


def email_history(inquiry_id=None, account_id=None, limit=20):
    """Newest first. One of inquiry_id / account_id."""
    col, val = ('inquiry_id', inquiry_id) if inquiry_id else ('account_id', account_id)
    if not val:
        return []
    return _run(f"""SELECT sent_at, kind, recipient, subject, ok, error, sent_by FROM email_log
                    WHERE {col} = %s ORDER BY sent_at DESC, id DESC LIMIT %s;""", [val, limit], fetch='all') or []


# =====================================================================
#  Accounts, permissions & authentication
# =====================================================================
# D19-03 (Dec 19): "Admin role" says what the person does with quotations; it is general on purpose, so a new
# employee can take a role without a title change (the Job title stays free text). What a person may change in the
# admin site is still decided by the account powers (Can manage accounts, Can grant access, ...).
ACCOUNT_ROLES = ['Administrator', 'Quotation Preparer', 'Quotation Checker']
ROLE_HELP = {
    'Administrator': "Doesn't sign quotations. What any account can change in the admin site (accounts, "
                     "settings, content) comes from the access switches on this form, not from the Admin role.",
    'Quotation Preparer': "Sales or Service: reads inquiries, prepares quotations, signs “Prepared by” and sends "
                          "them to the customer.",
    'Quotation Checker': "Checks quotations before they are sent and signs “Checked by” (today the Operations "
                         "Manager). Can also prepare quotations.",
}
PREPARER_ROLES = ('Quotation Preparer', 'Quotation Checker')     # may be "Prepared by"
CHECKER_ROLES = ('Quotation Checker',)                            # may be "Checked by"

_ACCOUNT_COLS = """id, name, email, personal_email, contact_number, role, status, created_at, job_title,
                   last_login, must_change_password, password_changed_at,
                   COALESCE(can_manage_accounts, FALSE) AS can_manage_accounts,
                   COALESCE(can_grant_access, FALSE) AS can_grant_access,
                   COALESCE(can_edit_admin_content, FALSE) AS can_edit_admin_content,
                   COALESCE(can_manage_news, FALSE) AS can_manage_news,
                   COALESCE(can_edit_drive_links, FALSE) AS can_edit_drive_links,
                   COALESCE(gets_inquiry_alerts, FALSE) AS gets_inquiry_alerts"""


def get_all_accounts():
    """Fetches all registered admin/staff user accounts"""
    return _run(f"SELECT {_ACCOUNT_COLS} FROM accounts ORDER BY id ASC;")


def get_account_by_id(account_id):
    return _run(f"SELECT {_ACCOUNT_COLS}, password_hash FROM accounts WHERE id = %s;", [account_id], fetch='one')


def get_account_by_email(email):
    if not email:
        return None
    return _run(f"SELECT {_ACCOUNT_COLS}, password_hash FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;",
                [email.strip()], fetch='one')


def allura_email_exists(email, exclude_id=None):
    n = _run("SELECT COUNT(*) FROM accounts WHERE LOWER(email) = LOWER(%s) AND id <> %s;",
             [email.strip(), exclude_id or -1], fetch='scalar')
    return bool(n)


def create_account(name, email, personal_email, contact_number, role, status, password_hash,
                   can_manage_accounts=False, can_grant_access=False, can_edit_admin_content=False,
                   can_manage_news=False, job_title=None, can_edit_drive_links=False, gets_inquiry_alerts=False):
    """Creates a login-enabled account flagged to change its temporary password. Returns the new id or None."""
    return _run("""
        INSERT INTO accounts (name, email, personal_email, contact_number, role, status, password_hash,
                              must_change_password, password_changed_at, can_manage_accounts, can_grant_access,
                              can_edit_admin_content, can_manage_news, job_title, can_edit_drive_links,
                              gets_inquiry_alerts)
        VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE, NOW(), %s, %s, %s, %s, %s, %s, %s) RETURNING id;
    """, [name, email.strip().lower(), personal_email, contact_number, role, status, password_hash,
          bool(can_manage_accounts), bool(can_grant_access), bool(can_edit_admin_content), bool(can_manage_news),
          _job_title(job_title), bool(can_edit_drive_links), bool(gets_inquiry_alerts)],
        fetch='scalar', commit=True)


def _job_title(text):
    """R4-04: job title as typed (e.g. "Sales Officer"), trimmed to 80 characters; empty becomes None."""
    text = ' '.join(str(text or '').split())[:80]
    return text or None


def update_account_admin_fields(account_id, role, status, personal_email=None, contact_number=None, job_title=None):
    return _run("""
        UPDATE accounts SET role = %s, status = %s,
               personal_email = COALESCE(%s, personal_email), contact_number = COALESCE(%s, contact_number),
               job_title = %s
        WHERE id = %s;
    """, [role, status, personal_email, contact_number, _job_title(job_title), account_id], fetch='none', commit=True)


def set_account_permissions(account_id, can_manage_accounts, can_grant_access, can_edit_admin_content=None,
                            can_manage_news=None, can_edit_drive_links=None, gets_inquiry_alerts=None):
    """can_edit_admin_content / can_manage_news / can_edit_drive_links / gets_inquiry_alerts = None leave that
    setting as it is."""
    opt = lambda v: None if v is None else bool(v)
    return _run("""UPDATE accounts SET can_manage_accounts = %s, can_grant_access = %s,
                           can_edit_admin_content = COALESCE(%s, can_edit_admin_content),
                           can_manage_news = COALESCE(%s, can_manage_news),
                           can_edit_drive_links = COALESCE(%s, can_edit_drive_links),
                           gets_inquiry_alerts = COALESCE(%s, gets_inquiry_alerts) WHERE id = %s;""",
                [bool(can_manage_accounts), bool(can_grant_access), opt(can_edit_admin_content),
                 opt(can_manage_news), opt(can_edit_drive_links), opt(gets_inquiry_alerts), account_id],
                fetch='none', commit=True)


def get_report_prefs(email):
    """The account's last "Customize report" choice on Reports & Analytics (Dec 8 item 10), or None."""
    if not email:
        return None
    v = _run("SELECT report_prefs FROM accounts WHERE LOWER(email) = LOWER(%s) ORDER BY id LIMIT 1;", [email], fetch='scalar')
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            v = None
    return v if isinstance(v, dict) else None


def set_report_prefs(email, prefs):
    if not email:
        return False
    return _run("UPDATE accounts SET report_prefs = %s::jsonb WHERE LOWER(email) = LOWER(%s);",
                [json.dumps(prefs), email], fetch='none', commit=True)


def get_content_editors(column='can_edit_admin_content'):
    """Names of the active accounts that can edit SOPs and manuals (Dec 8 item 09), or with
    column='can_edit_drive_links' the Drive and Brand Library links (Dec 17), for the "ask … to change this" note
    shown to everyone else."""
    if column not in ('can_edit_admin_content', 'can_edit_drive_links'):
        return []
    rows = _run(f"""SELECT name, email FROM accounts WHERE COALESCE({column}, FALSE)
                     AND COALESCE(status, 'Active') = 'Active' ORDER BY name;""") or []
    return [r.get('name') or r.get('email') for r in rows]


def get_inquiry_alert_emails():
    """Dec 17 (E-05): sign-in emails of the active accounts with "Gets new-inquiry emails" switched on."""
    rows = _run("""SELECT email FROM accounts WHERE COALESCE(gets_inquiry_alerts, FALSE)
                     AND COALESCE(status, 'Active') = 'Active' AND COALESCE(email, '') <> '' ORDER BY id;""") or []
    return [r['email'] for r in rows]


def count_access_granters(exclude_id=None):
    """Active accounts that can give/remove account powers (there must always be at least one)."""
    return int(_run("""SELECT COUNT(*) FROM accounts WHERE COALESCE(can_grant_access, FALSE)
                       AND COALESCE(status, 'Active') = 'Active' AND id <> %s;""",
                    [exclude_id or -1], fetch='scalar') or 0)


def delete_account(account_id):
    """Removes an account. Their inquiries become unassigned; the legacy admin_users login is removed too."""
    acc = get_account_by_id(account_id)
    if not acc:
        return False
    _run("UPDATE inquiries SET assigned_to = NULL WHERE assigned_to = %s;", [account_id], fetch='none', commit=True)
    _run("DELETE FROM password_resets WHERE account_id = %s;", [account_id], fetch='none', commit=True)
    # Without this, authenticate() would re-create the account from the old table on their next login
    _run("DELETE FROM admin_users WHERE LOWER(email) = LOWER(%s);", [acc['email']], fetch='none', commit=True)
    return _run("DELETE FROM accounts WHERE id = %s;", [account_id], fetch='none', commit=True)


def update_account_profile(account_id, name, personal_email, contact_number, job_title=None):
    return _run("UPDATE accounts SET name = %s, personal_email = %s, contact_number = %s, job_title = %s WHERE id = %s;",
                [name, personal_email, contact_number, _job_title(job_title), account_id], fetch='none', commit=True)


def set_account_password(account_id, password_hash, must_change=False):
    ok = _run("""
        UPDATE accounts SET password_hash = %s, must_change_password = %s, password_changed_at = NOW(),
                            failed_logins = 0, locked_until = NULL
        WHERE id = %s;
    """, [password_hash, must_change, account_id], fetch='none', commit=True)
    # Keep the legacy login table in sync so old logins can't use a stale password
    acc = get_account_by_id(account_id)
    if ok and acc:
        _run("UPDATE admin_users SET password_hash = %s WHERE LOWER(email) = LOWER(%s);",
             [password_hash, acc['email']], fetch='none', commit=True)
    return ok


def record_login(account_id):
    _run("UPDATE accounts SET last_login = NOW() WHERE id = %s;", [account_id], fetch='none', commit=True)


def authenticate(email, password):
    """
    Returns (account_dict, error_message).
    Checks `accounts` first; falls back to the legacy `admin_users` table and copies that
    login into `accounts` so every admin ends up managed in one place.
    """
    from utils.security import check_password  # local import keeps db_handler importable without bcrypt

    from utils.auth import LOCK_MINUTES, MAX_FAILED_LOGINS, lock_message

    email = (email or '').strip()
    acc = get_account_by_email(email)
    if acc and acc.get('password_hash'):
        # Login lockout (C-01): refuse while the account is locked, even with the right password
        mins_left = _run("""SELECT EXTRACT(EPOCH FROM (locked_until - NOW())) / 60.0 FROM accounts
                            WHERE id = %s AND locked_until IS NOT NULL AND locked_until > NOW();""",
                         [acc['id']], fetch='scalar')
        if mins_left:
            return None, lock_message(float(mins_left))
        if not check_password(password, acc['password_hash']):
            fails = _run("""UPDATE accounts SET failed_logins = COALESCE(failed_logins, 0) + 1,
                                   locked_until = CASE WHEN COALESCE(failed_logins, 0) + 1 >= %s
                                                       THEN NOW() + (%s || ' minutes')::interval ELSE locked_until END
                            WHERE id = %s RETURNING failed_logins;""",
                         [MAX_FAILED_LOGINS, str(LOCK_MINUTES), acc['id']], fetch='scalar', commit=True)
            if fails and fails >= MAX_FAILED_LOGINS:
                return None, lock_message(LOCK_MINUTES)
            return None, "Incorrect email or password."
        if (acc.get('status') or 'Active') != 'Active':
            return None, "This account is inactive. Please contact an administrator."
        _run("UPDATE accounts SET failed_logins = 0, locked_until = NULL WHERE id = %s;", [acc['id']],
             fetch='none', commit=True)
        record_login(acc['id'])
        return acc, None

    legacy = _run("SELECT email, password_hash, first_name FROM admin_users WHERE LOWER(email) = LOWER(%s);",
                  [email], fetch='one')
    if not legacy or not check_password(password, legacy.get('password_hash')):
        return None, "Incorrect email or password."

    if acc:   # account row exists but had no password yet
        _run("UPDATE accounts SET password_hash = %s WHERE id = %s;", [legacy['password_hash'], acc['id']],
             fetch='none', commit=True)
        if (acc.get('status') or 'Active') != 'Active':
            return None, "This account is inactive. Please contact an administrator."
    else:
        _run("""INSERT INTO accounts (name, email, role, status, password_hash, must_change_password)
                VALUES (%s, %s, 'Administrator', 'Active', %s, FALSE);""",
             [legacy.get('first_name') or email.split('@')[0], legacy['email'], legacy['password_hash']],
             fetch='none', commit=True)
    # If nobody can manage accounts yet (e.g. a database that predates the Accounts page),
    # the first admin who signs in becomes the one who can.
    _run("""UPDATE accounts SET can_manage_accounts = TRUE, can_grant_access = TRUE, can_edit_admin_content = TRUE,
                   can_manage_news = TRUE, can_edit_drive_links = TRUE,
                   role = COALESCE(role, 'Administrator')
            WHERE LOWER(email) = LOWER(%s)
              AND NOT EXISTS (SELECT 1 FROM accounts WHERE COALESCE(can_grant_access, FALSE)
                                                       AND COALESCE(status, 'Active') = 'Active');""",
         [email], fetch='none', commit=True)
    acc = get_account_by_email(email)
    if acc:
        record_login(acc['id'])
    return acc, None


# ---------------------------------------------------------------------
# Forgot password (one-time reset links)
# ---------------------------------------------------------------------
def find_account_for_recovery(email):
    """Active account whose login email OR personal email matches."""
    if not email:
        return None
    return _run(f"""
        SELECT {_ACCOUNT_COLS} FROM accounts
        WHERE (LOWER(email) = LOWER(%s) OR LOWER(COALESCE(personal_email, '')) = LOWER(%s))
          AND COALESCE(status, 'Active') = 'Active'
        ORDER BY (LOWER(email) = LOWER(%s)) DESC, id LIMIT 1;
    """, [email.strip()] * 3, fetch='one')


def create_password_reset(account_id, token_hash, sent_to, minutes=60):
    # Older links for this account stop working as soon as a new one is requested
    _run("UPDATE password_resets SET used_at = NOW() WHERE account_id = %s AND used_at IS NULL;",
         [account_id], fetch='none', commit=True)
    return _run("""INSERT INTO password_resets (account_id, token_hash, sent_to, expires_at)
                   VALUES (%s, %s, %s, NOW() + (%s || ' minutes')::interval);""",
                [account_id, token_hash, sent_to, str(int(minutes))], fetch='none', commit=True)


def get_valid_password_reset(token_hash):
    return _run("""
        SELECT r.id, r.account_id, r.expires_at, a.name, a.email, a.personal_email
        FROM password_resets r JOIN accounts a ON a.id = r.account_id
        WHERE r.token_hash = %s AND r.used_at IS NULL AND r.expires_at > NOW()
          AND COALESCE(a.status, 'Active') = 'Active';
    """, [token_hash], fetch='one')


def mark_password_reset_used(reset_id):
    return _run("UPDATE password_resets SET used_at = NOW() WHERE id = %s;", [reset_id], fetch='none', commit=True)


# =====================================================================
#  Analytics report
# =====================================================================
PERIOD_LABELS = {
    '7d': 'Last 7 days', '30d': 'Last 30 days', 'month': 'This month',
    'quarter': 'This quarter', 'year': 'This year', 'all': 'All time',
}


def period_bounds(period, now=None):
    """Returns (start, end, prev_start, prev_end, comparison_label). start=None means all time.
    All in Philippine time (months, quarters and years start at midnight in Manila); convert with
    ph_to_utc() before comparing with stored times."""
    now = now or now_ph()
    end = now
    if period == '7d':
        start = now - timedelta(days=7); prev = (start - timedelta(days=7), start); lbl = 'vs previous 7 days'
    elif period == '30d':
        start = now - timedelta(days=30); prev = (start - timedelta(days=30), start); lbl = 'vs previous 30 days'
    elif period == 'month':
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        p_start = (start - timedelta(days=1)).replace(day=1)
        prev = (p_start, start); lbl = 'vs last month'
    elif period == 'quarter':
        q_month = 3 * ((now.month - 1) // 3) + 1
        start = now.replace(month=q_month, day=1, hour=0, minute=0, second=0, microsecond=0)
        pm = q_month - 3
        p_start = start.replace(year=start.year - 1, month=pm + 12) if pm < 1 else start.replace(month=pm)
        prev = (p_start, start); lbl = 'vs last quarter'
    elif period == 'year':
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        prev = (start.replace(year=start.year - 1), start); lbl = 'vs last year'
    else:
        return None, end, None, None, ''
    return start, end, prev[0], prev[1], lbl


def get_analytics_report(period='30d'):
    start, end, prev_start, prev_end, cmp_label = period_bounds(period)     # Philippine time
    u_start, u_end = ph_to_utc(start), ph_to_utc(end)                       # stored times are UTC
    if start is None:
        win, wp = "TRUE", []
        first = to_ph(_run("SELECT MIN(created_at) FROM inquiries;", fetch='scalar'))
        start_for_series = first or now_ph() - timedelta(days=30)
    else:
        win, wp = "i.created_at >= %s AND i.created_at < %s", [u_start, u_end]
        start_for_series = start

    span_days = max(1, (end - start_for_series).days)
    granularity = 'day' if span_days <= 45 else ('week' if span_days <= 200 else 'month')

    kpi = _run(f"""
        SELECT COUNT(*) AS total,
               COUNT(*) FILTER (WHERE i.status = 'New') AS new_count,
               COUNT(*) FILTER (WHERE i.status = 'Urgent') AS urgent,
               COUNT(*) FILTER (WHERE i.status = 'In Progress') AS in_progress,
               COUNT(*) FILTER (WHERE i.status = 'Resolved') AS resolved,
               COUNT(*) FILTER (WHERE i.status <> 'Resolved' AND i.assigned_to IS NULL) AS unassigned_open,
               COUNT(*) FILTER (WHERE COALESCE(i.priority,'Normal') = 'High') AS high_priority,
               COUNT(DISTINCT LOWER(i.customer_name)) AS institutions,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (i.first_response_at - i.created_at)) / 3600.0)
                   FILTER (WHERE i.first_response_at IS NOT NULL) AS median_response_hrs,
               COUNT(*) FILTER (WHERE i.first_response_at IS NOT NULL) AS responded,
               AVG(EXTRACT(EPOCH FROM (i.resolved_at - i.created_at)) / 86400.0)
                   FILTER (WHERE i.resolved_at IS NOT NULL) AS avg_resolve_days
        FROM inquiries i WHERE {win};
    """, wp, fetch='one') or {}

    prev_total = None
    if prev_start is not None:
        prev_total = _run("SELECT COUNT(*) FROM inquiries i WHERE i.created_at >= %s AND i.created_at < %s;",
                          [ph_to_utc(prev_start), ph_to_utc(prev_end)], fetch='scalar') or 0

    open_now = _run("SELECT COUNT(*) FROM inquiries WHERE status <> 'Resolved' AND COALESCE(is_archived, FALSE) = FALSE;",
                    fetch='scalar') or 0
    oldest_open_days = _run("""SELECT EXTRACT(DAY FROM NOW() - MIN(created_at)) FROM inquiries
                               WHERE status <> 'Resolved' AND COALESCE(is_archived, FALSE) = FALSE;""", fetch='scalar')

    series = _run(f"""
        SELECT date_trunc('{granularity}', {sql_ph('i.created_at')}) AS bucket,      -- Philippine days
               COUNT(*) AS received,
               COUNT(*) FILTER (WHERE i.status = 'Resolved') AS resolved
        FROM inquiries i WHERE {win}
        GROUP BY bucket ORDER BY bucket;
    """, wp)

    categories = _run(f"""
        SELECT {CATEGORY_CASE_SQL} AS category, COUNT(*) AS count
        FROM inquiries i WHERE {win} GROUP BY category ORDER BY count DESC;
    """, wp)

    sources = _run(f"""
        SELECT COALESCE(i.source, 'Contact Us') AS source, COUNT(*) AS count
        FROM inquiries i WHERE {win} GROUP BY 1 ORDER BY count DESC;
    """, wp)

    top_clients = _run(f"""
        SELECT MIN(i.customer_name) AS customer_name, COUNT(*) AS inquiry_count,
               COUNT(*) FILTER (WHERE i.status <> 'Resolved') AS open_count, MAX(i.created_at) AS last_inquiry
        FROM inquiries i WHERE {win}
        GROUP BY LOWER(TRIM(i.customer_name)) ORDER BY inquiry_count DESC, last_inquiry DESC LIMIT 6;
    """, wp)

    workload = _run(f"""
        SELECT a.name,
               COUNT(i.id) AS assigned,
               COUNT(i.id) FILTER (WHERE i.status <> 'Resolved') AS open,
               COUNT(i.id) FILTER (WHERE i.status = 'Resolved') AS resolved,
               (SELECT COUNT(*) FROM inquiry_messages m
                 WHERE m.kind = 'reply' AND LOWER(m.author_email) = LOWER(a.email)
                 {"AND m.created_at >= %s AND m.created_at < %s" if start else ""}) AS replies
        FROM accounts a
        LEFT JOIN inquiries i ON i.assigned_to = a.id AND {win}
        WHERE a.status = 'Active'
        GROUP BY a.id, a.name, a.email
        HAVING COUNT(i.id) > 0
            OR (SELECT COUNT(*) FROM inquiry_messages m WHERE m.kind = 'reply' AND LOWER(m.author_email) = LOWER(a.email)) > 0
        ORDER BY assigned DESC, a.name LIMIT 6;
    """, ([u_start, u_end] if start else []) + wp)

    catalog_items = _run("SELECT COUNT(*) FROM items WHERE COALESCE(is_active, TRUE);", fetch='scalar') or 0
    active_accounts = _run("SELECT COUNT(*) FROM accounts WHERE status = 'Active';", fetch='scalar') or 0

    return {
        'period': period, 'period_label': PERIOD_LABELS.get(period, 'All time'), 'compare_label': cmp_label,
        'start': start, 'end': end, 'granularity': granularity,
        'kpi': {k: (float(v) if isinstance(v, (int, float)) or hasattr(v, 'as_integer_ratio') else v)
                for k, v in kpi.items()} if kpi else {},
        'prev_total': prev_total, 'open_now': open_now,
        'oldest_open_days': int(oldest_open_days) if oldest_open_days is not None else None,
        'series': series, 'categories': categories, 'sources': sources,
        'top_clients': top_clients, 'workload': workload,
        'catalog_items': catalog_items, 'active_accounts': active_accounts,
    }


# =====================================================================
#  Items (admin) + uploaded photos
# =====================================================================
DEFAULT_ITEM_IMAGE = '/assets/icons/product_icon.svg'


def save_uploaded_image(filename, mime_type, data, width=None, height=None):
    """Stores a photo in the database and returns its id (served at /media/<id>)."""
    import psycopg2
    return _run("""
        INSERT INTO uploaded_images (filename, mime_type, data, width, height, size_bytes)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;
    """, [filename, mime_type, psycopg2.Binary(data), width, height, len(data)], fetch='scalar', commit=True)


def get_uploaded_image(image_id):
    return _run("SELECT id, mime_type, data FROM uploaded_images WHERE id = %s;", [image_id], fetch='one')


def _media_id(image_url):
    s = str(image_url or '').strip().lstrip('/')
    if s.startswith('media/'):
        try:
            return int(s.split('/', 1)[1].split('?')[0])
        except ValueError:
            return None
    return None


def delete_image_if_unused(image_url):
    """Removes an uploaded photo when no item points at it any more (old files in /assets are left alone)."""
    mid = _media_id(image_url)
    if not mid:
        return
    in_use = _run("SELECT COUNT(*) FROM items WHERE TRIM(LEADING '/' FROM image_url) = %s;",
                  [f"media/{mid}"], fetch='scalar')
    # Thumbnails of social media templates (C-15) are kept too
    if not in_use:
        in_use = _run("SELECT COUNT(*) FROM social_templates WHERE thumbnail = %s;", [f"/media/{mid}"], fetch='scalar')
    # Photos used on the website pages (Admin › Website Content) are kept too
    if not in_use:
        in_use = _run("""SELECT (SELECT COUNT(*) FROM site_content WHERE value::text LIKE %s)
                              + (SELECT COUNT(*) FROM site_content_history WHERE value::text LIKE %s);""",
                      [f'%"/media/{mid}"%', f'%"/media/{mid}"%'], fetch='scalar')
    # News cover photos (A3, Dec 16)
    if not in_use:
        in_use = _run("""SELECT COUNT(*) FROM news_articles
                          WHERE TRIM(LEADING '/' FROM COALESCE(cover_image, '')) = %s OR body LIKE %s;""",
                      [f"media/{mid}", f'%/media/{mid})%'], fetch='scalar')
    if not in_use:
        _run("DELETE FROM uploaded_images WHERE id = %s;", [mid], fetch='none', commit=True)


def find_item_by_name(name, modality_id, exclude_id=None):
    """An item with the same name (any letter case) in the same modality, or None."""
    return _run("""SELECT id, name, description FROM items
                   WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s)) AND modality_id = %s AND id <> COALESCE(%s, -1)
                   ORDER BY id LIMIT 1;""", [name, modality_id, exclude_id], fetch='one')


def create_item(name, modality_id, description, image_url, is_active=True, is_featured=False):
    return _run("""
        INSERT INTO items (name, modality_id, description, image_url, is_active, is_featured)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;
    """, [name, modality_id, description, image_url or DEFAULT_ITEM_IMAGE, is_active, is_featured],
        fetch='scalar', commit=True)


def update_item_full(item_id, name, modality_id, description, image_url, is_active=True, is_featured=False):
    old = get_item_by_id(item_id)
    ok = _run("""
        UPDATE items SET name = %s, modality_id = %s, description = %s, image_url = %s,
                         is_active = %s, is_featured = %s
        WHERE id = %s;
    """, [name, modality_id, description, image_url or DEFAULT_ITEM_IMAGE, is_active, is_featured, item_id],
        fetch='none', commit=True)
    if ok and old and old.get('image_url') != (image_url or DEFAULT_ITEM_IMAGE):
        delete_image_if_unused(old.get('image_url'))
    return ok


# ---------------------------------------------------------------- datasheets (A5, Dec 16)
# A PDF per product, kept in uploaded_files (like photos, because Render's disk is wiped on deploy) and served
# at /files/<id>/<file name> (utils/media.py). items.datasheet_file_id points at it; empty = no Download button.
def save_uploaded_file(filename, mime_type, data, created_by=None):
    import psycopg2
    return _run("""INSERT INTO uploaded_files (filename, mime_type, data, size_bytes, created_by)
                   VALUES (%s, %s, %s, %s, %s) RETURNING id;""",
                [filename, mime_type, psycopg2.Binary(data), len(data), created_by], fetch='scalar', commit=True)


def get_uploaded_file(file_id):
    return _run("SELECT id, filename, mime_type, data FROM uploaded_files WHERE id = %s;", [file_id], fetch='one')


def get_file_info(file_id):
    return _run("SELECT id, filename, size_bytes FROM uploaded_files WHERE id = %s;", [file_id], fetch='one')


def public_file_allowed(file_id):
    """A file may be downloaded by anyone only while it is the datasheet of an item shown on the website."""
    return bool(_run("""SELECT COUNT(*) FROM items WHERE datasheet_file_id = %s AND COALESCE(is_active, TRUE);""",
                     [file_id], fetch='scalar'))


def delete_file_if_unused(file_id):
    if file_id and not _run("SELECT COUNT(*) FROM items WHERE datasheet_file_id = %s;", [file_id], fetch='scalar'):
        _run("DELETE FROM uploaded_files WHERE id = %s;", [file_id], fetch='none', commit=True)


def set_item_datasheet(item_id, file_id):
    """Links (or with None unlinks) the item's datasheet; the old file is removed when nothing else uses it."""
    old = _run("SELECT datasheet_file_id FROM items WHERE id = %s;", [item_id], fetch='scalar')
    ok = _run("UPDATE items SET datasheet_file_id = %s WHERE id = %s;", [file_id, item_id], fetch='none', commit=True)
    if ok and old and old != file_id:
        delete_file_if_unused(old)
    return ok


def related_items(item, limit=4):
    """Up to `limit` other items shown on the website: same modality first, then the same category (A5)."""
    rows = _run("""
        SELECT i.id, i.name, i.description, i.image_url, m.name AS modality_name, c.name AS category_name
        FROM items i
        JOIN modalities m ON m.id = i.modality_id
        LEFT JOIN categories c ON c.id = m.category_id
        WHERE i.id <> %s AND COALESCE(i.is_active, TRUE)
          AND (i.modality_id = %s OR m.category_id = %s)
        ORDER BY (i.modality_id = %s) DESC, COALESCE(i.is_featured, FALSE) DESC, i.name
        LIMIT %s;""", [item['id'], item.get('modality_id'), item.get('category_id'), item.get('modality_id'), limit],
        fetch='all')
    return rows or []


def set_item_active(item_id, active):
    return _run("UPDATE items SET is_active = %s WHERE id = %s;", [bool(active), item_id], fetch='none', commit=True)


def delete_item(item_id):
    """
    Deletes an item permanently. Returns (ok, message).
    Rows in other tables that point at the item are unlinked first (their link is cleared) when the
    database allows it; if a link can't be cleared, nothing is deleted and the message says where
    the item is still used (UAT D-03).
    """
    import psycopg2
    old = get_item_by_id(item_id)
    if not old:
        return False, "This item no longer exists. It may already have been deleted."
    db = None
    try:
        db = getdblocation()
        cur = db.cursor()
        # Every column in another table that references items.id
        cur.execute("""
            SELECT c.conrelid::regclass::text AS tbl, a.attname AS col, NOT a.attnotnull AS nullable
            FROM pg_constraint c
            JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
            WHERE c.contype = 'f' AND c.confrelid = 'items'::regclass;
        """)
        for tbl, col, nullable in cur.fetchall():
            if nullable:
                cur.execute(f'UPDATE {tbl} SET "{col}" = NULL WHERE "{col}" = %s;', [item_id])
        cur.execute("DELETE FROM items WHERE id = %s;", [item_id])
        deleted = cur.rowcount
        db.commit()
    except psycopg2.errors.ForeignKeyViolation as e:
        if db:
            db.rollback()
        table = getattr(getattr(e, 'diag', None), 'table_name', None) or 'another table'
        print(f"[db] delete_item({item_id}) blocked: {e}")
        return False, (f"“{old['name']}” couldn't be deleted because it is still used in {table}. "
                       "Hide it instead, or ask the developer to remove that link.")
    except Exception as e:
        if db:
            db.rollback()
        print(f"[db] delete_item({item_id}) failed: {e}")
        return False, f"“{old['name']}” couldn't be deleted (database error). Please try again."
    finally:
        if db:
            db.close()
    if not deleted:
        return False, "This item no longer exists. It may already have been deleted."
    delete_image_if_unused(old.get('image_url'))
    delete_file_if_unused(old.get('datasheet_file_id'))   # its datasheet PDF too, unless another item uses it (D16-05)
    return True, f"Deleted “{old['name']}”."


def get_item_counts():
    return _run("""
        SELECT COUNT(*) AS total,
               COUNT(*) FILTER (WHERE COALESCE(is_active, TRUE)) AS visible,
               COUNT(*) FILTER (WHERE NOT COALESCE(is_active, TRUE)) AS hidden,
               COUNT(*) FILTER (WHERE COALESCE(is_featured, FALSE)) AS featured
        FROM items;
    """, fetch='one') or {'total': 0, 'visible': 0, 'hidden': 0, 'featured': 0}


# =====================================================================
#  Categories & modalities (Admin › Catalog › Categories & Modalities, UAT D-20)
#  Product categories only (types.name = 'Products'); service categories are not managed here.
#  Every function returns (ok, message) so the page can show the result in a pop-up.
# =====================================================================
NAME_MAX = 100


def get_catalog_tree():
    """Product categories, each with its modalities and how many items use each modality."""
    cats = _run("""
        SELECT c.id, c.name, COALESCE(c.description, '') AS description, c.icon
        FROM categories c JOIN types t ON t.id = c.type_id
        WHERE LOWER(t.name) = 'products'
        ORDER BY c.id;
    """)
    mods = _run("""
        SELECT m.id, m.name, COALESCE(m.description, '') AS description, m.category_id, m.icon,
               COUNT(i.id) AS item_count,
               COUNT(i.id) FILTER (WHERE COALESCE(i.is_active, TRUE)) AS visible_count
        FROM modalities m LEFT JOIN items i ON i.modality_id = m.id
        GROUP BY m.id
        ORDER BY m.id;
    """)
    by_cat = {}
    for m in mods:
        by_cat.setdefault(m['category_id'], []).append(m)
    for c in cats:
        c['modalities'] = by_cat.get(c['id'], [])
    return cats


def _clean_name(name):
    name = ' '.join((name or '').split())
    if not name:
        return None, "Enter a name."
    if len(name) > NAME_MAX:
        return None, f"Keep the name under {NAME_MAX} characters."
    return name, None


def create_category(name, description=None, icon=None):
    name, err = _clean_name(name)
    if err:
        return False, err
    same = _run("SELECT name FROM categories WHERE LOWER(name) = LOWER(%s);", [name], fetch='one')
    if same:
        return False, f"A category named “{same['name']}” already exists."
    type_id = _run("SELECT id FROM types WHERE LOWER(name) = 'products';", fetch='scalar')
    new_id = _run("INSERT INTO categories (type_id, name, description, icon) VALUES (%s, %s, %s, %s) RETURNING id;",
                  [type_id, name, (description or '').strip() or None, icon or None], fetch='scalar', commit=True)
    return (True, f"Category “{name}” added.") if new_id else (False, "The category couldn't be saved. Please try again.")


def update_category(category_id, name, description=None, icon=None):
    name, err = _clean_name(name)
    if err:
        return False, err
    same = _run("SELECT name FROM categories WHERE LOWER(name) = LOWER(%s) AND id <> %s;", [name, category_id], fetch='one')
    if same:
        return False, f"A category named “{same['name']}” already exists."
    ok = _run("UPDATE categories SET name = %s, description = %s, icon = %s WHERE id = %s;",
              [name, (description or '').strip() or None, icon or None, category_id], fetch='none', commit=True)
    return (True, f"Category “{name}” saved.") if ok else (False, "The category couldn't be saved. Please try again.")


def delete_category(category_id):
    cat = _run("SELECT name FROM categories WHERE id = %s;", [category_id], fetch='one')
    if not cat:
        return False, "That category no longer exists."
    n = _run("SELECT COUNT(*) FROM modalities WHERE category_id = %s;", [category_id], fetch='scalar') or 0
    if n:
        return False, (f"“{cat['name']}” still has {n} modalit{'y' if n == 1 else 'ies'}. Move them to another "
                       "category (Edit › Category) or delete them first, then delete the category.")
    ok = _run("DELETE FROM categories WHERE id = %s;", [category_id], fetch='none', commit=True)
    return (True, f"Category “{cat['name']}” deleted.") if ok else (False, "The category couldn't be deleted. Please try again.")


def create_modality(category_id, name, description=None, icon=None):
    name, err = _clean_name(name)
    if err:
        return False, err
    if not category_id:
        return False, "Choose a category."
    same = _run("SELECT name FROM modalities WHERE category_id = %s AND LOWER(name) = LOWER(%s);",
                [category_id, name], fetch='one')
    if same:
        return False, f"This category already has a modality named “{same['name']}”."
    new_id = _run("INSERT INTO modalities (category_id, name, description, icon) VALUES (%s, %s, %s, %s) RETURNING id;",
                  [category_id, name, (description or '').strip() or None, icon or None], fetch='scalar', commit=True)
    return (True, f"Modality “{name}” added.") if new_id else (False, "The modality couldn't be saved. Please try again.")


def update_modality(modality_id, name, description=None, category_id=None, icon=None):
    name, err = _clean_name(name)
    if err:
        return False, err
    if not category_id:
        return False, "Choose a category."
    same = _run("SELECT name FROM modalities WHERE category_id = %s AND LOWER(name) = LOWER(%s) AND id <> %s;",
                [category_id, name, modality_id], fetch='one')
    if same:
        return False, f"That category already has a modality named “{same['name']}”."
    ok = _run("UPDATE modalities SET name = %s, description = %s, category_id = %s, icon = %s WHERE id = %s;",
              [name, (description or '').strip() or None, category_id, icon or None, modality_id], fetch='none', commit=True)
    return (True, f"Modality “{name}” saved.") if ok else (False, "The modality couldn't be saved. Please try again.")


def delete_modality(modality_id):
    mod = _run("SELECT name FROM modalities WHERE id = %s;", [modality_id], fetch='one')
    if not mod:
        return False, "That modality no longer exists."
    n = _run("SELECT COUNT(*) FROM items WHERE modality_id = %s;", [modality_id], fetch='scalar') or 0
    if n:
        return False, (f"{n} item{'s' if n != 1 else ''} (including hidden ones) still use “{mod['name']}”. "
                       "Move them to another modality (Items › Edit item) or delete them first.")
    ok = _run("DELETE FROM modalities WHERE id = %s;", [modality_id], fetch='none', commit=True)
    return (True, f"Modality “{mod['name']}” deleted.") if ok else (False, "The modality couldn't be deleted. Please try again.")



# =====================================================================
#  Icons bank uploads (Admin › Icons bank, C-13). The SVG is cleaned by utils/icons.clean_svg before saving.
# =====================================================================
def list_uploaded_icons():
    return _run("SELECT id, name, created_at, created_by FROM uploaded_icons ORDER BY name;")


def get_uploaded_icon_svg(icon_id):
    return _run("SELECT svg FROM uploaded_icons WHERE id = %s;", [icon_id], fetch='scalar')


def save_uploaded_icon(name, svg, created_by=None):
    """Returns the new id, or None."""
    return _run("INSERT INTO uploaded_icons (name, svg, created_by) VALUES (%s, %s, %s) RETURNING id;",
                [name, svg, created_by], fetch='scalar', commit=True)


def icon_usage(key):
    """Names of the categories and modalities that use an icon key (once they have an icon column, C-09)."""
    used = []
    for table in ('categories', 'modalities'):
        has_col = _run("""SELECT 1 FROM information_schema.columns
                          WHERE table_name = %s AND column_name = 'icon';""", [table], fetch='scalar')
        if has_col:
            used += [r['name'] for r in _run(f"SELECT name FROM {table} WHERE icon = %s ORDER BY name;", [key])]
    return used


def delete_uploaded_icon(icon_id):
    """(ok, message). Refused while a category or modality uses the icon."""
    row = _run("SELECT name FROM uploaded_icons WHERE id = %s;", [icon_id], fetch='one')
    if not row:
        return False, "That icon no longer exists."
    used = icon_usage(f"upload:{icon_id}")
    if used:
        return False, (f"“{row['name']}” is used by {', '.join(used)}. Choose another icon for "
                       f"{'it' if len(used) == 1 else 'them'} first (Categories & Modalities › Edit).")
    ok = _run("DELETE FROM uploaded_icons WHERE id = %s;", [icon_id], fetch='none', commit=True)
    return (True, f"Icon “{row['name']}” deleted.") if ok else (False, "The icon couldn't be deleted. Please try again.")


# ---------------------------------------------------------------------
# Social media post templates (C-15, Admin › Social Media & Drive)
# ---------------------------------------------------------------------
_TPL_COLS = "id, key, name, grp, channels, size_px, kind, open_url, thumbnail, captions, sort"


def list_social_templates():
    """Every template, launch posts first, in posting order."""
    return _run(f"SELECT {_TPL_COLS} FROM social_templates ORDER BY (grp <> 'launch'), sort, id;", fetch='all') or []


def get_social_template(template_id):
    return _run(f"SELECT {_TPL_COLS} FROM social_templates WHERE id = %s;", [template_id], fetch='one')


def find_social_template_by_name(name):
    return _run("SELECT id, name FROM social_templates WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s)) LIMIT 1;",
                [name], fetch='one')


def create_social_template(name, open_url, grp, channels, size_px, kind, thumbnail, captions, created_by=None):
    """captions: {"Facebook": {"caption": "..."}, ...}. Returns the new id, or None."""
    return _run("""
        INSERT INTO social_templates (name, grp, channels, size_px, kind, open_url, thumbnail, captions, sort, created_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb,
                (SELECT COALESCE(MAX(sort), 0) + 10 FROM social_templates), %s)
        RETURNING id;""", [name, grp, channels or None, size_px or None, kind or None, open_url, thumbnail or None,
                          json.dumps(captions or {}, ensure_ascii=False), created_by], fetch='scalar', commit=True)


def delete_social_template(template_id):
    """Removes a template and its uploaded thumbnail (when nothing else uses it). Returns (ok, message)."""
    row = get_social_template(template_id)
    if not row:
        return False, "That template no longer exists."
    ok = _run("DELETE FROM social_templates WHERE id = %s;", [template_id], fetch='none', commit=True)
    if ok is False:
        return False, "The template couldn't be deleted. Please try again."
    delete_image_if_unused(row.get('thumbnail'))
    return True, f"Template “{row['name']}” deleted."
