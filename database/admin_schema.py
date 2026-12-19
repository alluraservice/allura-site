"""
Idempotent schema upgrade for the admin pages (inbox, accounts, my account, analytics, password reset).

Every step is safe to repeat, so this runs on every app start (index.py calls ensure_admin_schema()).
After the schema steps, ONE_TIME_UPDATES (data changes) are applied once per database.
Each step runs and commits on its own: if one fails (e.g. an older PostgreSQL), the rest still apply
and the error is printed.
"""
import json
import os

from database.dbconnect import getdblocation

ADMIN_SCHEMA_STEPS = [
    # ---------- Base tables: created only if missing (an older live database may not have them) ----------
    """
    CREATE TABLE IF NOT EXISTS accounts (
        id          SERIAL PRIMARY KEY,
        name        VARCHAR(255),
        email       VARCHAR(255) UNIQUE,
        role        VARCHAR(100),
        status      VARCHAR(50) DEFAULT 'Active',
        created_at  TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS inquiries (
        id               SERIAL PRIMARY KEY,
        customer_name    VARCHAR(255),
        address          TEXT,
        contact_person   VARCHAR(255),
        department       VARCHAR(255),
        phone            VARCHAR(50),
        email            VARCHAR(255),
        machine_inquiry  TEXT,
        remarks          TEXT,
        status           VARCHAR(50) DEFAULT 'New',
        created_at       TIMESTAMP DEFAULT NOW()
    );
    CREATE TABLE IF NOT EXISTS admin_users (
        id             SERIAL PRIMARY KEY,
        email          VARCHAR(255) UNIQUE,
        password_hash  VARCHAR(255),
        first_name     VARCHAR(100),
        last_name      VARCHAR(100),
        role           VARCHAR(50),
        is_active      BOOLEAN DEFAULT TRUE,
        created_at     TIMESTAMP DEFAULT NOW(),
        last_login     TIMESTAMP
    );
    ALTER TABLE modalities ADD COLUMN IF NOT EXISTS description TEXT;
    ALTER TABLE modalities ADD COLUMN IF NOT EXISTS image_url   TEXT;
    ALTER TABLE items      ADD COLUMN IF NOT EXISTS image_url   TEXT;
    ALTER TABLE items      ADD COLUMN IF NOT EXISTS description TEXT;
    ALTER TABLE items      ADD COLUMN IF NOT EXISTS is_active   BOOLEAN DEFAULT TRUE;
    ALTER TABLE items      ADD COLUMN IF NOT EXISTS is_featured BOOLEAN DEFAULT FALSE;
    """,

    # ---------- Repair id counters ----------
    # If rows were ever imported with their ids, a table's id counter can lag behind, and the next
    # insert fails with "duplicate key". This moves each counter past the highest existing id.
    """
    DO $$
    DECLARE t TEXT; seq TEXT;
    BEGIN
        FOREACH t IN ARRAY ARRAY['types','categories','modalities','items','inquiries','accounts','admin_users']
        LOOP
            IF to_regclass(t) IS NOT NULL THEN
                seq := pg_get_serial_sequence(t, 'id');
                IF seq IS NOT NULL THEN
                    EXECUTE format('SELECT setval(%L, COALESCE((SELECT MAX(id) FROM %I), 0) + 1, false)', seq, t);
                END IF;
            END IF;
        END LOOP;
    END
    $$;
    """,
    # ---------- Inquiries: inbox organisation fields ----------
    """
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS source             VARCHAR(40)  DEFAULT 'Contact Us';
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS source_detail      TEXT;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS reference_no       VARCHAR(24);
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS priority           VARCHAR(10)  DEFAULT 'Normal';
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS is_read            BOOLEAN      DEFAULT FALSE;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS is_starred         BOOLEAN      DEFAULT FALSE;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS is_archived        BOOLEAN      DEFAULT FALSE;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS assigned_to        INTEGER;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS labels             TEXT         DEFAULT '';
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS updated_at         TIMESTAMP    DEFAULT NOW();
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS first_response_at  TIMESTAMP;
    ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS resolved_at        TIMESTAMP;
    """,
    # D18-10: a phone or walk-in inquiry may have no email (New inquiry asks for a contact no. OR an email); the
    # original table required one, so such an inquiry couldn't be saved. Safe to run again.
    "ALTER TABLE inquiries ALTER COLUMN email DROP NOT NULL;",

    # ---------- Inquiry channels: one name per website form ----------
    #   Product Page = "Contact Sales" on a product · Service Page = Services page form · Contact Us = Contact Us page
    """
    UPDATE inquiries SET source = 'Product Page' WHERE source IN ('Product Quote', 'Product', 'Contact Sales');
    UPDATE inquiries SET source = 'Service Page' WHERE source IN ('Service Inquiry', 'Service', 'Services');
    UPDATE inquiries SET source = 'Contact Us'   WHERE source IS NULL OR source = '';
    """,

    # ---------- Reference numbers: ALR-YYMM-00042, given to every inquiry automatically ----------
    """
    CREATE OR REPLACE FUNCTION allura_set_inquiry_ref() RETURNS trigger AS $fn$
    BEGIN
        IF NEW.reference_no IS NULL OR NEW.reference_no = '' THEN
            -- Year and month in Philippine time (created_at is stored in UTC, UAT D-15)
            NEW.reference_no := 'ALR-' || to_char(COALESCE(NEW.created_at AT TIME ZONE 'UTC', NOW()) AT TIME ZONE 'Asia/Manila', 'YYMM')
                                || '-' || lpad(NEW.id::text, 5, '0');
        END IF;
        RETURN NEW;
    END
    $fn$ LANGUAGE plpgsql;
    """,
    """
    DO $do$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'trg_inquiry_reference_no') THEN
            CREATE TRIGGER trg_inquiry_reference_no BEFORE INSERT ON inquiries
                FOR EACH ROW EXECUTE FUNCTION allura_set_inquiry_ref();
        END IF;
    END
    $do$;
    """,
    """
    UPDATE inquiries
       SET reference_no = 'ALR-' || to_char(COALESCE(created_at, NOW()), 'YYMM') || '-' || lpad(id::text, 5, '0')
     WHERE reference_no IS NULL OR reference_no = '';
    CREATE UNIQUE INDEX IF NOT EXISTS idx_inquiries_reference_no ON inquiries(reference_no);
    """,

    # ---------- Conversation thread: replies sent + internal notes ----------
    """
    CREATE TABLE IF NOT EXISTS inquiry_messages (
        id          SERIAL PRIMARY KEY,
        inquiry_id  INTEGER NOT NULL REFERENCES inquiries(id) ON DELETE CASCADE,
        kind        VARCHAR(12) NOT NULL,           -- 'reply' | 'note' | 'event'
        author      TEXT,
        author_email TEXT,
        subject     TEXT,
        body        TEXT NOT NULL,
        sent_ok     BOOLEAN DEFAULT TRUE,
        created_at  TIMESTAMP DEFAULT NOW()
    );
    CREATE INDEX IF NOT EXISTS idx_inquiry_messages_inquiry ON inquiry_messages(inquiry_id);
    """,

    # ---------- Accounts: login credentials, profile and account-management powers ----------
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS personal_email        TEXT;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS contact_number        TEXT;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS password_hash         TEXT;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS must_change_password  BOOLEAN   DEFAULT FALSE;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS password_changed_at   TIMESTAMP;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS last_login            TIMESTAMP;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS can_manage_accounts   BOOLEAN   DEFAULT FALSE;   -- add / edit / delete accounts
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS can_grant_access      BOOLEAN   DEFAULT FALSE;   -- give / remove these two powers
    """,
    # Someone must always hold the "grant access" power. On first run it goes to the System Administrators
    # (or, if there are none, the oldest active account). After that, admins manage it on the Accounts page.
    """
    UPDATE accounts SET can_manage_accounts = TRUE, can_grant_access = TRUE
     WHERE role IN ('Administrator', 'System Administrator') AND COALESCE(status, 'Active') = 'Active'
       AND NOT EXISTS (SELECT 1 FROM accounts WHERE can_grant_access);
    UPDATE accounts SET can_manage_accounts = TRUE, can_grant_access = TRUE
     WHERE id = (SELECT MIN(id) FROM accounts WHERE COALESCE(status, 'Active') = 'Active')
       AND NOT EXISTS (SELECT 1 FROM accounts WHERE can_grant_access);
    """,

    # ---------- Forgot password: one-time reset links ----------
    """
    CREATE TABLE IF NOT EXISTS password_resets (
        id          SERIAL PRIMARY KEY,
        account_id  INTEGER NOT NULL,
        token_hash  TEXT NOT NULL UNIQUE,      -- only a SHA-256 of the emailed token is stored
        sent_to     TEXT,
        expires_at  TIMESTAMP NOT NULL,
        used_at     TIMESTAMP,
        created_at  TIMESTAMP DEFAULT NOW()
    );
    CREATE INDEX IF NOT EXISTS idx_password_resets_account ON password_resets(account_id);
    """,

    # ---------- Uploaded photos (stored in the database so they survive redeploys) ----------
    """
    CREATE TABLE IF NOT EXISTS uploaded_images (
        id          SERIAL PRIMARY KEY,
        filename    TEXT,
        mime_type   TEXT NOT NULL,
        data        BYTEA NOT NULL,
        width       INTEGER,
        height      INTEGER,
        size_bytes  INTEGER,
        created_at  TIMESTAMP DEFAULT NOW()
    );
    """,
    # ---------- Icons bank uploads (C-13): cleaned SVG text, served at /icons/<id>.svg ----------
    """
    CREATE TABLE IF NOT EXISTS uploaded_icons (
        id          SERIAL PRIMARY KEY,
        name        VARCHAR(80) NOT NULL,
        svg         TEXT NOT NULL,
        created_at  TIMESTAMP DEFAULT NOW(),
        created_by  VARCHAR(255)
    );
    """,

    # ---------- Login lockout (C-01): counts wrong passwords in a row, locks for 1 minute after 5 (R4-05; was 15)
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS failed_logins INTEGER DEFAULT 0;
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS locked_until TIMESTAMP;
    """,

    # ---------- Website Content editor (Admin › Website Content, utils/site_content.py) ----------
    # One row per section (settings, home, about, services, allubot). A section with no row shows the
    # original content written in utils/site_content.py, so nothing changes until someone saves.
    """
    CREATE TABLE IF NOT EXISTS site_content (
        key         TEXT PRIMARY KEY,
        value       JSONB NOT NULL,
        updated_at  TIMESTAMP DEFAULT NOW(),
        updated_by  TEXT
    );
    CREATE TABLE IF NOT EXISTS site_content_history (
        id          SERIAL PRIMARY KEY,
        key         TEXT NOT NULL,
        value       JSONB NOT NULL,
        saved_by    TEXT,
        saved_at    TIMESTAMP DEFAULT NOW()
    );
    CREATE INDEX IF NOT EXISTS idx_site_content_history_key ON site_content_history(key);
    """,
    # ---------- Chosen icon for categories and modalities (C-09): "file:<name>" or "upload:<id>" (utils/icons.py).
    # Empty = pick the icon from the name, as before. ----------
    """
    ALTER TABLE categories ADD COLUMN IF NOT EXISTS icon TEXT;
    ALTER TABLE modalities ADD COLUMN IF NOT EXISTS icon TEXT;
    """,
    # ---------- Social media post templates (C-15): Admin › Social Media & Drive › Create post.
    # open_url = the Google Slides file; thumbnail = '/assets/pictures/social/<key>.jpg' or an upload '/media/<id>';
    # captions = {"Facebook": {"caption": ..., "schedule": ..., "link": ..., "notes": ...}, "LinkedIn": {...}} ----------
    """
    CREATE TABLE IF NOT EXISTS social_templates (
        id          SERIAL PRIMARY KEY,
        key         VARCHAR(80) UNIQUE,
        name        VARCHAR(160) NOT NULL,
        grp         VARCHAR(20) NOT NULL DEFAULT 'reusable',
        channels    VARCHAR(120),
        size_px     VARCHAR(60),
        kind        VARCHAR(60),
        open_url    TEXT NOT NULL,
        thumbnail   TEXT,
        captions    JSONB NOT NULL DEFAULT '{}'::jsonb,
        sort        INT NOT NULL DEFAULT 1000,
        created_at  TIMESTAMP DEFAULT NOW(),
        created_by  TEXT
    );
    """,
    # ---------- Dec 8 item 09: editable SOPs, User Manual and admin links ----------
    # can_edit_admin_content: may edit the Guides (SOPs, User Manual, Start Here, Social Media Plan) and the
    # Google Drive / Brand Library links. Given and removed on the Accounts page by someone who can grant access.
    # admin_docs: one row per guide (utils/admin_docs.py). Filled from public_site/guides/ (next step); after that
    # the database is the master copy and edits are made in Admin › Guides › Edit.
    # admin_docs_history: a copy of every saved version, so an edit can be undone or an older version restored.
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS can_edit_admin_content BOOLEAN DEFAULT FALSE;
    CREATE TABLE IF NOT EXISTS admin_docs (
        slug        VARCHAR(80) PRIMARY KEY,
        grp         VARCHAR(20) NOT NULL,                 -- 'sop', 'manual' or 'other'
        title       TEXT NOT NULL,
        number      TEXT,                                 -- 'SOP-03', 'Chapter 4'
        owner       TEXT,
        often       TEXT,
        summary     TEXT,
        body        TEXT NOT NULL DEFAULT '',             -- the guide text (Markdown)
        position    INT NOT NULL DEFAULT 1000,
        hidden      BOOLEAN NOT NULL DEFAULT FALSE,
        created_at  TIMESTAMP DEFAULT NOW(),
        updated_at  TIMESTAMP,
        updated_by  TEXT
    );
    CREATE TABLE IF NOT EXISTS admin_docs_history (
        id          SERIAL PRIMARY KEY,
        slug        VARCHAR(80) NOT NULL,
        action      VARCHAR(20) NOT NULL DEFAULT 'edit',  -- edit, create, hide, show, restore
        title       TEXT,
        number      TEXT,
        owner       TEXT,
        often       TEXT,
        summary     TEXT,
        body        TEXT,
        hidden      BOOLEAN,
        saved_by    TEXT,
        saved_at    TIMESTAMP DEFAULT NOW()
    );
    CREATE INDEX IF NOT EXISTS idx_admin_docs_history_slug ON admin_docs_history(slug);
    """,
    # ---------- Dec 8 item 10: each account's last "Customize report" choice on Reports & Analytics
    # ({"sections": [...], "figures": [...]}; NULL = the default report) ----------
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS report_prefs JSONB;
    """,
    # ---------- Dec 16 A3: News (Admin › News, public /news). The table is called news_articles because an
    # older, unused news_posts table (different columns) may still exist in some databases; it is left alone.
    # status: draft (only admins see it), published (on the website from publish_date), hidden (taken down).
    # can_manage_news: may add, edit, hide and delete news posts (given on the Accounts page). ----------
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS can_manage_news BOOLEAN DEFAULT FALSE;
    -- Dec 17: can_edit_drive_links: may edit the Brand Library links, Social media files and Google Drive folder
    -- links (Admin › Social Media & Drive › Edit links, Website Content › Admin links). Split from
    -- can_edit_admin_content, which is now for the SOPs and manuals only.
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS can_edit_drive_links BOOLEAN DEFAULT FALSE;
    -- Dec 17: gets_inquiry_alerts: this account's email gets the "New inquiry" notice (E-05) when a website form
    -- is sent. Off for everyone at first: while nobody has it, the notice goes to the site email as before.
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS gets_inquiry_alerts BOOLEAN DEFAULT FALSE;
    CREATE TABLE IF NOT EXISTS news_articles (
        id            SERIAL PRIMARY KEY,
        slug          VARCHAR(120) NOT NULL UNIQUE,          -- the address: /news/<slug>
        title         TEXT NOT NULL,
        category      VARCHAR(40) NOT NULL DEFAULT 'Announcement',
        cover_image   TEXT,                                  -- media/<id> (uploaded_images)
        summary       TEXT,
        body          TEXT NOT NULL DEFAULT '',              -- Markdown, written in the word-processor editor
        publish_date  DATE NOT NULL DEFAULT CURRENT_DATE,
        status        VARCHAR(12) NOT NULL DEFAULT 'draft',
        created_at    TIMESTAMP DEFAULT NOW(),
        created_by    TEXT,
        updated_at    TIMESTAMP,
        updated_by    TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_news_articles_public ON news_articles(status, publish_date DESC);
    """,
    # ---------- Dec 17 (developer's request): a post appears in Home's "Latest news" only when "Show on Home page" is
    # ticked in Admin › News (off by default); the News page still lists every published post. ----------
    """
    ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS show_on_home BOOLEAN NOT NULL DEFAULT FALSE;
    """,
    # ---------- R4-12 (Dec 17): quotations of an inquiry. quotation_no is typed by staff (e.g. "2026-026 rev.01") and is
    # separate from the inquiry's ALR number. Saving under the same number updates that revision; a new number adds
    # one, so the inquiry keeps its quotation history. doc: everything typed in the form (JSON); the PDF is made from
    # it whenever it is opened (utils/quotation_pdf.py), so nothing else is stored. ----------
    """
    CREATE TABLE IF NOT EXISTS inquiry_quotations (
        id            SERIAL PRIMARY KEY,
        inquiry_id    INT NOT NULL,
        quotation_no  TEXT NOT NULL,
        doc           JSONB NOT NULL,
        total         NUMERIC(16, 2),
        created_at    TIMESTAMP DEFAULT NOW(),
        created_by    TEXT,
        updated_at    TIMESTAMP,
        updated_by    TEXT,
        UNIQUE (inquiry_id, quotation_no)
    );
    """,
    # ---------- Dec 16 A5: product datasheets. Files (PDF) are stored in the database like the photos, so they
    # survive redeploys, and served at /files/<id>/<name>. items.datasheet_file_id: the item's datasheet, if any. ----------
    """
    CREATE TABLE IF NOT EXISTS uploaded_files (
        id          SERIAL PRIMARY KEY,
        filename    TEXT NOT NULL,
        mime_type   TEXT NOT NULL,
        data        BYTEA NOT NULL,
        size_bytes  INTEGER,
        created_at  TIMESTAMP DEFAULT NOW(),
        created_by  TEXT
    );
    ALTER TABLE items ADD COLUMN IF NOT EXISTS datasheet_file_id INTEGER;
    """,
    # Datasheets chosen in Add / Edit Item but never saved to an item: cleared a day later (each app start)
    """
    DELETE FROM uploaded_files f WHERE f.created_at < NOW() - INTERVAL '1 day'
       AND NOT EXISTS (SELECT 1 FROM items i WHERE i.datasheet_file_id = f.id);
    """,
    # ---------- Dec 16 D15-02: a record of every email the website tried to send (shown in the inquiry and
    # account history). kind: inquiry_ack, inquiry_reply, inquiry_notice, account_invite, password_reset, ... ----------
    """
    CREATE TABLE IF NOT EXISTS email_log (
        id            SERIAL PRIMARY KEY,
        sent_at       TIMESTAMP DEFAULT NOW(),
        kind          VARCHAR(40) NOT NULL,
        recipient     TEXT,
        subject       TEXT,
        ok            BOOLEAN NOT NULL,
        error         TEXT,
        inquiry_id    INTEGER,
        account_id    INTEGER,
        reference_no  VARCHAR(24),
        sent_by       TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_email_log_inquiry ON email_log(inquiry_id);
    CREATE INDEX IF NOT EXISTS idx_email_log_account ON email_log(account_id);
    """,
    # ---------- R4-04 (Dec 16 Round 4 UAT): a free-text job title per account, e.g. "Sales Officer".
    # Only a label: it gives no access (account powers stay as they are). ----------
    """
    ALTER TABLE accounts ADD COLUMN IF NOT EXISTS job_title VARCHAR(80);
    """,
    # ---------- R4-09 (Dec 16 Round 4 UAT): files attached to email replies (PDF, pictures, Word, Excel; 10 MB in
    # total per reply). Kept with the reply (message_id) so the inquiry's history shows what was sent. A file chosen
    # but never sent (message_id empty) is removed a day later, on the next app start. Its own table, so the
    # datasheet clean-up (uploaded_files) never touches it. ----------
    """
    CREATE TABLE IF NOT EXISTS inquiry_attachments (
        id          SERIAL PRIMARY KEY,
        inquiry_id  INTEGER NOT NULL,
        message_id  INTEGER,
        filename    TEXT NOT NULL,
        mime_type   TEXT NOT NULL,
        size_bytes  INTEGER NOT NULL,
        data        BYTEA NOT NULL,
        source      VARCHAR(20) NOT NULL DEFAULT 'upload',     -- 'upload' or 'quotation'
        created_at  TIMESTAMP DEFAULT NOW(),
        created_by  TEXT
    );
    CREATE INDEX IF NOT EXISTS idx_inquiry_attachments_inquiry ON inquiry_attachments(inquiry_id);
    CREATE INDEX IF NOT EXISTS idx_inquiry_attachments_message ON inquiry_attachments(message_id);
    DELETE FROM inquiry_attachments WHERE message_id IS NULL AND created_at < NOW() - INTERVAL '1 day';
    """,
    # ---------- D18-06 (Dec 18): optional signature images on quotations (utils/signatures.py). Staff-only: served at
    # /signature-img/<id> to signed-in admins only, never from the repository. account_id set = that person's saved
    # signature from My Account (one per account; deleted with the account or when they remove it). account_id empty =
    # an image used in a quotation: kept while a saved quotation (any revision) names it in doc.signatories.*.image_id;
    # one that no saved quotation uses is removed a day later, on the next app start. ----------
    """
    CREATE TABLE IF NOT EXISTS signature_images (
        id          SERIAL PRIMARY KEY,
        account_id  INTEGER REFERENCES accounts(id) ON DELETE CASCADE,
        mime_type   TEXT NOT NULL,
        data        BYTEA NOT NULL,
        width       INTEGER,
        height      INTEGER,
        created_at  TIMESTAMP DEFAULT NOW(),
        created_by  TEXT
    );
    CREATE UNIQUE INDEX IF NOT EXISTS idx_signature_images_account ON signature_images(account_id)
        WHERE account_id IS NOT NULL;
    DELETE FROM signature_images s WHERE s.account_id IS NULL AND s.created_at < NOW() - INTERVAL '1 day'
       AND NOT EXISTS (SELECT 1 FROM inquiry_quotations q, jsonb_each(COALESCE(q.doc->'signatories', '{}'::jsonb)) p
                       WHERE p.value->>'image_id' = s.id::text);
    """,
]


def _admin_docs_seed():
    """Item 09: adds every guide in public_site/guides/ that the admin_docs table doesn't have yet (ON CONFLICT DO
    NOTHING), so guides edited or hidden in the admin site are never overwritten and a new guide added by
    scripts/build_guides.py still appears. Runs on every start; it is cheap once the rows exist."""
    root = os.path.join(os.path.dirname(__file__), '..', 'public_site', 'guides')
    try:
        pages = json.load(open(os.path.join(root, 'pages.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return "SELECT 1;"

    def q(v):
        return "NULL" if v in (None, '') else "'" + str(v).replace("'", "''") + "'"
    values = []
    for n, p in enumerate(pages):
        try:
            body = open(os.path.join(root, 'content', f"{p['slug']}.md"), encoding='utf-8').read()
        except OSError:
            continue
        values.append(f"({q(p['slug'])}, {q(p['group'])}, {q(p['title'])}, {q(p.get('number'))}, {q(p.get('owner'))}, "
                      f"{q(p.get('often'))}, {q(p.get('summary'))}, {q(body)}, {p.get('position') or (n + 1) * 10}, 'system')")
    if not values:
        return "SELECT 1;"
    return ("INSERT INTO admin_docs (slug, grp, title, number, owner, often, summary, body, position, updated_by)\n"
            "VALUES " + ",\n       ".join(values) + "\nON CONFLICT (slug) DO NOTHING;")


ADMIN_SCHEMA_STEPS.append(_admin_docs_seed())


# ---------------------------------------------------------------------
# One-time data updates. Each runs ONCE per database (local or live), the first time the app starts
# after it's added here, and is then recorded in the schema_migrations table so it never repeats.
# This lets the live database be updated just by deploying, without logging into the database.
# To add a new one later: append ("a_new_unique_name", """ SQL """) to this list.
# ---------------------------------------------------------------------
ONE_TIME_UPDATES = [
    ("2026_10_15_unfeature_all_items", """
UPDATE items SET is_featured = FALSE WHERE COALESCE(is_featured, FALSE);
"""),
    ("2026_10_15_add_supplies_and_clinic_products", """

DO $$
DECLARE
    cat_clinic   INTEGER;
    cat_supplies INTEGER;
    mod_imaging  INTEGER;
    mod_infect   INTEGER;
    mod_monitor  INTEGER;
    mod_radprot  INTEGER;
    no_photo     CONSTANT TEXT := '/assets/icons/product_icon.svg';
BEGIN
    -- 1. Find the two existing product categories
    SELECT id INTO cat_clinic   FROM categories WHERE name ILIKE '%clinic%' ORDER BY id LIMIT 1;
    SELECT id INTO cat_supplies FROM categories WHERE name ILIKE '%suppl%'  ORDER BY id LIMIT 1;
    IF cat_clinic IS NULL OR cat_supplies IS NULL THEN
        RAISE EXCEPTION 'Could not find the "Clinic Equipment" and/or "Supplies" category. Check the names in the categories table.';
    END IF;

    -- 2. Sub-groups (modalities): reuse if a same-named one already exists in that category
    SELECT id INTO mod_imaging FROM modalities WHERE category_id = cat_supplies AND LOWER(name) = 'imaging consumables';
    IF mod_imaging IS NULL THEN
        INSERT INTO modalities (name, description, image_url, category_id)
        VALUES ('Imaging Consumables',
                'Films, cassettes, contrast media and injector syringes used every day in radiology departments.',
                'assets/pictures/products/supplies/supplies_cover.png', cat_supplies)
        RETURNING id INTO mod_imaging;
    END IF;

    SELECT id INTO mod_infect FROM modalities WHERE category_id = cat_supplies AND LOWER(name) = 'infection control';
    IF mod_infect IS NULL THEN
        INSERT INTO modalities (name, description, image_url, category_id)
        VALUES ('Infection Control',
                'Sanitizing products that help keep patient areas, clinics and waiting rooms clean.',
                'assets/pictures/products/supplies/supplies_cover.png', cat_supplies)
        RETURNING id INTO mod_infect;
    END IF;

    SELECT id INTO mod_monitor FROM modalities WHERE category_id = cat_clinic AND LOWER(name) = 'patient monitoring accessories';
    IF mod_monitor IS NULL THEN
        INSERT INTO modalities (name, description, image_url, category_id)
        VALUES ('Patient Monitoring Accessories',
                'Cables, sensors, probes and cuffs that connect patients to bedside and transport monitors.',
                'assets/pictures/products/clinic_equipment/clinic_equipment_cover.webp', cat_clinic)
        RETURNING id INTO mod_monitor;
    END IF;

    SELECT id INTO mod_radprot FROM modalities WHERE category_id = cat_clinic AND LOWER(name) = 'radiation protection';
    IF mod_radprot IS NULL THEN
        INSERT INTO modalities (name, description, image_url, category_id)
        VALUES ('Radiation Protection',
                'Lead shielding that protects patients and staff during X-ray, CT and fluoroscopy procedures.',
                'assets/pictures/products/clinic_equipment/clinic_equipment_cover.webp', cat_clinic)
        RETURNING id INTO mod_radprot;
    END IF;

    -- 3. Items (skipped if an item with the same name already exists)
    INSERT INTO items (modality_id, name, image_url, is_active, is_featured, description)
    SELECT v.modality_id, v.name, no_photo, TRUE, FALSE, v.description
    FROM (VALUES
        (mod_imaging, 'Medical Dry Imaging Film',
         'Dry laser imaging film for printing diagnostic images from X-ray, mammography, CT and MRI systems. '
         'Produces sharp, consistent prints without wet chemical processing, and is available in standard sizes for '
         'general radiography and mammography.'),
        (mod_imaging, 'X-Ray Cassette',
         'Radiographic cassette fitted with an intensifying screen, which converts X-rays into light to expose the film '
         'at a lower radiation dose. Available in common film sizes for general radiography.'),
        (mod_imaging, 'Contrast Media',
         'Radiocontrast agents that make blood vessels, organs and tissues stand out on X-ray, CT and angiography '
         'images, helping clinicians see structures that would otherwise be hard to distinguish.'),
        (mod_imaging, 'Contrast Injector Syringe',
         'Syringes for power injectors that deliver contrast media at a controlled rate and volume during CT, MRI and '
         'angiography procedures.'),
        (mod_infect, 'Hand and Air Sanitizer',
         'Sanitizers made from 100% plant extract, for hands and for treating the air in clinics, waiting areas and '
         'patient rooms. Available in a range of product lines and sizes.'),
        (mod_monitor, 'ECG Lead Wire and Trunk Cable',
         'ECG lead wires and trunk cables that connect electrodes to the patient monitor or ECG machine, available in '
         'configurations for common monitor brands.'),
        (mod_monitor, 'SpO2 Sensor',
         'SpO2 probes and extension cables for continuous pulse oximetry, measuring blood oxygen saturation and pulse '
         'rate.'),
        (mod_monitor, 'NIBP Cuff',
         'Blood pressure cuffs for non-invasive blood pressure (NIBP) monitoring, available in neonatal, child, adult '
         'and large adult sizes.'),
        (mod_monitor, 'Temperature Probe',
         'Skin and body-cavity temperature probes for continuous patient temperature monitoring.'),
        (mod_monitor, 'EEG Lead Wire',
         'EEG lead wires that connect scalp electrodes to the EEG machine for recording brain activity.'),
        (mod_monitor, 'IBP Cable',
         'Interface cables for invasive blood pressure (IBP) monitoring, connecting the pressure transducer to the '
         'patient monitor.'),
        (mod_radprot, 'Radiation Lead Shield',
         'Lead protective wear and shields, such as aprons, thyroid collars and gonad shields, that reduce radiation '
         'exposure for patients and staff during imaging procedures.')
    ) AS v(modality_id, name, description)
    WHERE NOT EXISTS (SELECT 1 FROM items i WHERE LOWER(i.name) = LOWER(v.name));
END
$$;
"""),
    # UAT Nov 17 (T1.5, T3.1): offices are now Head office (BGC) and Main office (Legazpi), the satellite
    # office is removed, and the chat helper is called "Allura Bot". Saved Website Content is updated to match.
    ("2026_11_20_uat_offices_and_allura_bot", """
UPDATE site_content
   SET value = value || '{"satellite_office": "", "satellite_office_label": "", "satellite_map_url": ""}'::jsonb
 WHERE key = 'settings';
UPDATE site_content SET value = replace(value::text, 'AlluBot', 'Allura Bot')::jsonb
 WHERE value::text LIKE '%AlluBot%';
"""),
    # D-19: the Google Drive links for Admin › Social Media Files and Guides (from the Drive export README,
    # Nov 27). Filled once and only where still empty; after that they are edited in Website Content › Site settings.
    ("2026_11_27_guides_drive_links", """
INSERT INTO site_content (key, value, updated_at, updated_by) VALUES ('settings', '{}'::jsonb, NOW(), 'system')
ON CONFLICT (key) DO NOTHING;
UPDATE site_content
   SET value = value
       || CASE WHEN COALESCE(value->>'drive_social_url', '') = '' THEN '{"drive_social_url": "https://drive.google.com/drive/folders/1hvo2qUI9-QZnNCIYf5WvA6Brkzh7423a"}'::jsonb ELSE '{}'::jsonb END
       || CASE WHEN COALESCE(value->>'drive_sops_url', '') = '' THEN '{"drive_sops_url": "https://drive.google.com/drive/folders/1kr5TI5e0Y9XnV6cqDjwbTxwIe7J5X_2D"}'::jsonb ELSE '{}'::jsonb END
       || CASE WHEN jsonb_typeof(value->'social_files') = 'array' AND jsonb_array_length(value->'social_files') > 0
               THEN '{}'::jsonb
               ELSE '{"social_files": [{"label": "02 Social Media folder", "url": "https://drive.google.com/drive/folders/1hvo2qUI9-QZnNCIYf5WvA6Brkzh7423a"}, {"label": "Launch Posts + Captions (sheet)", "url": "https://docs.google.com/spreadsheets/d/1Y7qYqjZBbuWsJA05EziCWZDDaCvFsLsCrRlTuLB5A5g/edit"}, {"label": "Social Media Plan v1.0 (doc)", "url": "https://docs.google.com/document/d/1uQIqhudve2DQqIy_hCBVQNf6ZLlQrKb6g29P4xivJ4c/edit"}, {"label": "Profile Texts and Templates (sheet)", "url": "https://docs.google.com/spreadsheets/d/13qk2_YqKXTM2jhkumfLvKuW_sQhC1MPydKWH-4-sxnA/edit"}, {"label": "01 Facebook Cover 1640×924", "url": "https://docs.google.com/presentation/d/1-SNr2NdId4NkJfuhvSfH0aptsxFS1ZCW1OVbYD1OM5U/edit"}, {"label": "02 LinkedIn Cover 1128×191", "url": "https://docs.google.com/presentation/d/15OmGoZWRBXWf75MmjgEl2Ei9d6eBjjwBwq8vlTZY-mY/edit"}, {"label": "03 Website post", "url": "https://docs.google.com/presentation/d/1hrmkezX3zZmxXM7ue5amde78dUj6DVKAaNA2kVLRjUQ/edit"}, {"label": "04 About Us post", "url": "https://docs.google.com/presentation/d/1VBIlgrxrU0nqZCFL1PzYouRggNnQkEHETZLPEppRDUY/edit"}, {"label": "05 Products post", "url": "https://docs.google.com/presentation/d/1MmJuSYvNHUYreu2ZVYspC_WXz-iKNW-3cwGXhhtxIms/edit"}, {"label": "06 Services post", "url": "https://docs.google.com/presentation/d/1j8gLR7YHsB0wU-qZlBhOw_3C-qUyxjItM5-8SGxcLV4/edit"}, {"label": "07 Social media mockups (PDF)", "url": "https://drive.google.com/file/d/1llutXPbqMj4DziHdfkVfLYkNMJGSUvQw/view"}]}'::jsonb END,
       updated_at = NOW()
 WHERE key = 'settings';
"""),
]


def _brand_library_seed():
    """C-14: the Brand Library links from database/seed/brand_library.json, added to Site settings once (only when
    the list is still empty, so links edited in Website Content are never overwritten). The folder link fills
    the "03 Brand Library folder" setting when that is empty."""
    path = os.path.join(os.path.dirname(__file__), 'seed', 'brand_library.json')
    try:
        data = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return "SELECT 1;"
    rows = [{'section': sec['title'], 'label': it['name'], 'url': it['url']}
            for sec in data.get('sections', []) for it in sec.get('items', [])]

    def lit(obj):        # a JSON value as a SQL literal
        return "'" + json.dumps(obj, ensure_ascii=False).replace("'", "''") + "'::jsonb"
    return f"""
INSERT INTO site_content (key, value, updated_at, updated_by) VALUES ('settings', '{{}}'::jsonb, NOW(), 'system')
ON CONFLICT (key) DO NOTHING;
UPDATE site_content
   SET value = value
       || CASE WHEN COALESCE(value->>'drive_brand_url', '') = ''
               THEN {lit({'drive_brand_url': data.get('brand_library_folder', '')})} ELSE '{{}}'::jsonb END
       || CASE WHEN jsonb_typeof(value->'brand_library') = 'array' AND jsonb_array_length(value->'brand_library') > 0
               THEN '{{}}'::jsonb ELSE {lit({'brand_library': rows})} END,
       updated_at = NOW()
 WHERE key = 'settings';
"""


ONE_TIME_UPDATES.append(("2026_11_28_brand_library", _brand_library_seed()))


def _social_templates_seed():
    """C-15: the 9 post templates from database/seed/social_templates.json, added once (a template deleted in the
    admin site does not come back). Thumbnails are in assets/pictures/social/<key>.jpg."""
    path = os.path.join(os.path.dirname(__file__), 'seed', 'social_templates.json')
    try:
        data = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return "SELECT 1;"

    def q(v):            # a text value as a SQL literal
        return "NULL" if v is None else "'" + str(v).replace("'", "''") + "'"
    values = []
    for n, t in enumerate(data.get('templates', [])):
        captions = json.dumps(t.get('captions') or {}, ensure_ascii=False)
        values.append(f"({q(t['key'])}, {q(t['name'])}, {q(t.get('group') or 'reusable')}, {q(t.get('channels'))}, "
                      f"{q(t.get('size_px'))}, {q(t.get('type'))}, {q(t['open_url'])}, "
                      f"{q('/assets/pictures/social/' + t['key'] + '.jpg')}, {q(captions)}::jsonb, {(n + 1) * 10}, 'system')")
    if not values:
        return "SELECT 1;"
    return ("INSERT INTO social_templates (key, name, grp, channels, size_px, kind, open_url, thumbnail, captions, sort, created_by)\n"
            "VALUES " + ",\n       ".join(values) + "\nON CONFLICT (key) DO NOTHING;")


ONE_TIME_UPDATES.append(("2026_11_28_social_templates", _social_templates_seed()))

# Item 09: someone has the new "Can edit SOPs, manuals and links" power from day one: everyone who can grant access.
ONE_TIME_UPDATES.append(("2026_12_08_admin_content_permission", """
UPDATE accounts SET can_edit_admin_content = TRUE WHERE COALESCE(can_grant_access, FALSE);
"""))

# Item 09: the Google Drive folder links, Social media files and Brand Library links move from Site settings to
# their own Website Content section, 'admin_links', which only accounts with can_edit_admin_content can save.
# utils/site_content.settings() still returns them, so the pages that show them don't change.
ONE_TIME_UPDATES.append(("2026_12_08_admin_links_section", """
INSERT INTO site_content (key, value, updated_at, updated_by)
SELECT 'admin_links',
       jsonb_strip_nulls(jsonb_build_object(
           'drive_files_url', value->'drive_files_url', 'drive_sops_url', value->'drive_sops_url',
           'drive_social_url', value->'drive_social_url', 'drive_brand_url', value->'drive_brand_url',
           'social_files', value->'social_files', 'brand_library', value->'brand_library')),
       NOW(), 'system'
  FROM site_content WHERE key = 'settings'
ON CONFLICT (key) DO NOTHING;
UPDATE site_content
   SET value = value - 'drive_files_url' - 'drive_sops_url' - 'drive_social_url' - 'drive_brand_url'
                     - 'social_files' - 'brand_library'
 WHERE key = 'settings';
"""))

# Dec 16 A3: the new "Can manage news" power starts with everyone who can grant access (as item 09 did).
ONE_TIME_UPDATES.append(("2026_12_16_news_permission", """
UPDATE accounts SET can_manage_news = TRUE WHERE COALESCE(can_grant_access, FALSE);
"""))

# Dec 17: the links get their own power ("Can edit Drive and Brand Library links"). Everyone who could edit them
# until now (can_edit_admin_content) keeps that ability, so nobody loses access on the day of the change.
ONE_TIME_UPDATES.append(("2026_12_17_drive_links_permission", """
UPDATE accounts SET can_edit_drive_links = TRUE WHERE COALESCE(can_edit_admin_content, FALSE);
"""))

# Dec 8 feedback: the Brand Bible link is called just "Brand Bible" (it was "Brand Bible v2.2 (Slides)").
# Only renames that exact label, so a name changed in the admin site is left alone.
ONE_TIME_UPDATES.append(("2026_12_08_brand_bible_label", """
UPDATE site_content
   SET value = jsonb_set(value, '{brand_library}', (
           SELECT jsonb_agg(CASE WHEN e->>'label' = 'Brand Bible v2.2 (Slides)'
                                 THEN jsonb_set(e, '{label}', '"Brand Bible"') ELSE e END ORDER BY n)
             FROM jsonb_array_elements(value->'brand_library') WITH ORDINALITY AS t(e, n))),
       updated_at = NOW()
 WHERE key = 'admin_links' AND value->'brand_library' @> '[{"label": "Brand Bible v2.2 (Slides)"}]'::jsonb;
"""))


# ---------------------------------------------------------------------
# R4-01 / R4-17 (Dec 17): bring the updated guide texts (SOP-01, SOP-03 rewritten step by step, User Manual
# chapters 2, 4, 6 and 12) into the admin_docs table, which is the master copy (the files only seed NEW guides).
# Safe for staff edits: a guide is replaced only if its text in the database is still exactly one of the versions
# shipped in this repository (fingerprints below), i.e. nobody has edited it in Admin › Guides. Its old text is
# first copied to the guide's History, so Admin › Guides › History › Restore brings it back. A guide that staff
# edited is left alone (check its History: no "system: Round 4 guide update" entry); update it by hand in
# Admin › Guides › Edit.
# ---------------------------------------------------------------------
_GUIDE_OLD_VERSIONS = {
    'sop-01': ['30533072537c2d62326e19aef1293893', '680cf44f2b4abb610fa3da296ab9c980', '8ff8a83a5ac3b698106986c1df479c51', '91822acf55e8caa7a8384e47d62f0251', 'f331db421850d0e1256b0995a7e3400d'],
    'sop-03': ['2ac3b7b5800c842e7a7adeace9fdd6b5', '7a43524cdd9807c2c9304d266b3a883a', 'a2d435b0cf202e22019245b974e077fa', 'b8e3d6d22a111f1d6630d8d697860744'],
    'manual-2': ['9f42f5d6edb0c95bf5f1fe7cd46ed319', 'cf65d1001e59b2b74ac722dc1aaea4fd', 'ddddb592e8db6e00736a86cc4230a787'],
    'manual-4': ['3cbd911587dddb6699d8e140e2df8f9f', '806bc4fddc66e8911609d154186c41ae', 'fa41103c6a0d27c62fbbe296eae129d9'],
    'manual-6': ['77a40b777be4e148d0a58bcd810dfa7f', '8e8725d31b0fa2204b62a73f6c811f65', 'b3cc2fd9180d7cd039592dd2d3562ffc'],
    'manual-12': ['105648b08fdfeb2a1d20b9d073271488', '1d533c7a03dc8e3f82c42326bdf1fb4c', '5374b67dd0c3d90843516d715fc5d24e', 'f4b175d134df33f8af259785a0135e85'],
}


def _guide_refresh(slugs, tag, versions=None):
    """versions: {slug: [md5 of each shipped text that may be replaced]}; default _GUIDE_OLD_VERSIONS."""
    versions = _GUIDE_OLD_VERSIONS if versions is None else versions
    root = os.path.join(os.path.dirname(__file__), '..', 'public_site', 'guides', 'content')

    def q(v):
        return "'" + str(v).replace("'", "''") + "'"
    steps = []
    for slug in slugs:
        try:
            body = open(os.path.join(root, f"{slug}.md"), encoding='utf-8').read()
        except OSError:
            continue
        old = ", ".join(q(h) for h in versions.get(slug, [])) or "''"
        match = f"slug = {q(slug)} AND md5(body) IN ({old})"
        steps.append(f"""
INSERT INTO admin_docs_history (slug, action, title, number, owner, often, summary, body, hidden, saved_by)
SELECT slug, 'edit', title, number, owner, often, summary, body, hidden, {q('system: before ' + tag)}
  FROM admin_docs WHERE {match};
UPDATE admin_docs SET body = {q(body)}, updated_at = NOW(), updated_by = {q('system: ' + tag)} WHERE {match};
INSERT INTO admin_docs_history (slug, action, title, number, owner, often, summary, body, hidden, saved_by)
SELECT slug, 'edit', title, number, owner, often, summary, body, hidden, {q('system: ' + tag)}
  FROM admin_docs WHERE slug = {q(slug)} AND updated_by = {q('system: ' + tag)} AND md5(body) = md5({q(body)})
   AND NOT EXISTS (SELECT 1 FROM admin_docs_history h WHERE h.slug = {q(slug)} AND h.saved_by = {q('system: ' + tag)});""")
    return "\n".join(steps) or "SELECT 1;"


ONE_TIME_UPDATES.append(("2026_12_17_guides_round4",
                         _guide_refresh(list(_GUIDE_OLD_VERSIONS), "Round 4 guide update (R4-17)")))

# R4-05 revised (Dec 17): the sign-in pause is 5 minutes. SOP-01 and User Manual chapter 12 get the new wording, again
# only where the guide still has a text shipped here (the earlier versions plus the Round 4 one).
ONE_TIME_UPDATES.append(("2026_12_17_guides_lockout_5min", _guide_refresh(
    ['sop-01', 'manual-12'], "Lockout 5 minutes (R4-05)",
    {'sop-01': _GUIDE_OLD_VERSIONS['sop-01'] + ['680cf44f2b4abb610fa3da296ab9c980'],
     'manual-12': _GUIDE_OLD_VERSIONS['manual-12'] + ['f3b82244d56b7c5e4a15980f66adf21e']})))
# Part E quotations (R4-10 to R4-12, Dec 17): User Manual 4.4 and SOP-03 part F describe the new quotation form
# (Quotation No., offer summary cards, Save and make PDF, revisions, Attach to the reply); SOP-03's flowchart now
# starts from a website form OR a phone / email / walk-in inquiry. Only guides still on a shipped text are replaced.
ONE_TIME_UPDATES.append(("2026_12_17_guides_quotations", _guide_refresh(
    ['sop-03', 'manual-4'], "Quotations in Allura's format (R4-10 to R4-12)",
    {'sop-03': _GUIDE_OLD_VERSIONS['sop-03'] + ['2a38457c73d2b57c4bfc3eb98fc24330'],
     'manual-4': _GUIDE_OLD_VERSIONS['manual-4'] + ['b28e1e520a19d26f417d9f1eba37ede7']})))

# B6 / D16-12 (Dec 17): the weekly backup job is active (GitHub secrets set Dec 17). SOP-11 part C now describes
# the automatic Monday 02:00 backup, the monthly copy to Drive and the manual fallback.
ONE_TIME_UPDATES.append(("2026_12_17_guides_backup_active", _guide_refresh(
    ['sop-11'], "Weekly backup active (D16-12)",
    {'sop-11': ['12640c525857560cb12b328e1050915c', '4708d832c9a35ef9d5e8967719dc7868',
                '820d631c371825eea2b404d7b54c9549', 'b5e0c08cbe1c54cf5fc05c27806e20a2']})))


# ---------------------------------------------------------------------
# Dec 17 (developer's request): a first News post, about Allura's official Facebook and LinkedIn pages (purposes as
# in the Social Media Plan guide). Added as a DRAFT: following SOP-16, someone with "Can manage news" reads it and
# publishes it in Admin › News (Edit › Status: Published). Added once; if it is deleted it does not come back.
# The page addresses are the official ones (also in Website Content › Settings).
# ---------------------------------------------------------------------
_SOCIAL_NEWS_BODY = """You can now follow us on two official pages, each with its own purpose: our **Facebook page** and our **LinkedIn company page**. Follow either one (or both) to keep up with our work, our news and our team.

## Facebook: our work across the region

Our Facebook page is our main hub for hospitals, clinics, LGU partners and the local technical community. Follow it for:

* Installations, repairs and deliveries, shortly after they are done
* Company news, events and conventions
* Job openings at Allura

[Visit our Facebook page](https://www.facebook.com/profile.php?id=61589813960476)

## LinkedIn: our company profile

Our LinkedIn page is our corporate profile for healthcare leaders, biomedical engineers and industry partners. Follow it for:

* Company milestones and partnerships
* Projects and technical updates
* Career opportunities

[Follow us on LinkedIn](https://www.linkedin.com/company/allura-enterprise/)

## Why we are on social media

We want clients and partners to see the work our team does every day, to hear our news first, and to find and reach us easily.

## Official pages only

These are Allura Enterprise's only official social media pages; they are also linked at the bottom of every page of this website. For quotations and service requests, please use [Contact Us](/contact-us) or the inquiry forms on this website, so your request gets a reference number and reaches the right person.
"""

ONE_TIME_UPDATES.append(("2026_12_17_news_social_media", f"""
INSERT INTO news_articles (slug, title, category, summary, body, publish_date, status, created_by, updated_by)
VALUES ('allura-on-facebook-and-linkedin', 'Follow Allura Enterprise on Facebook and LinkedIn', 'Announcement',
        'Allura Enterprise now has official Facebook and LinkedIn pages. Here is what you will find on each.',
        '{_SOCIAL_NEWS_BODY.replace("'", "''")}', (NOW() AT TIME ZONE 'Asia/Manila')::date, 'draft', 'system', 'system')
ON CONFLICT (slug) DO NOTHING;
"""))


def _apply_one_time_updates(db):
    cur = db.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                       name TEXT PRIMARY KEY, applied_at TIMESTAMP DEFAULT NOW());""")
    db.commit()
    for name, sql in ONE_TIME_UPDATES:
        cur.execute("SELECT 1 FROM schema_migrations WHERE name = %s;", (name,))
        if cur.fetchone():
            continue
        try:
            cur.execute(sql)
            cur.execute("INSERT INTO schema_migrations (name) VALUES (%s);", (name,))
            db.commit()
            print(f"[admin_schema] Applied one-time update: {name}")
        except Exception as e:
            db.rollback()
            print(f"[admin_schema] One-time update {name} failed (will retry next start): {e}")
    cur.close()


def ensure_admin_schema():
    """Applies every step. Never raises: a failing step is printed and the app keeps running."""
    ok = True
    db = None
    try:
        db = getdblocation()
    except Exception as e:
        print(f"[admin_schema] Could not connect to the database: {e}")
        return False
    try:
        for i, step in enumerate(ADMIN_SCHEMA_STEPS, start=1):
            try:
                cur = db.cursor()
                cur.execute(step)
                db.commit()
                cur.close()
            except Exception as e:
                db.rollback()
                ok = False
                print(f"[admin_schema] Step {i} failed: {e}")
        _apply_one_time_updates(db)
        return ok
    finally:
        db.close()

# D18-09 and the Dec 18 guide update (D18-01 to D18-08). New guide SOP-00 "Website Team, Roles and SOP Owners" (added
# by the guide seed above, placed before SOP-01): the three staffing tiers, the responsibilities matrix, which position
# holds each SOP role and owns each SOP; no staff names (Management records them in the Access Register, SOP-14).
# Replaced only where a guide still has a text shipped here (old text kept in History):
# - About these SOPs: SOP-00 and SOP-16 in the table of contents, 16 SOPs, revision 1.1;
# - every SOP's Owner row points to SOP-00; SOP-14 links SOP-00 and names the folder 05 Website Team (Org Structure)
#   (as in Start Here and Drive; it said 08 Org Structure), as does User Manual 10.1;
# - User Manual 6 links SOP-00 and 6.3 the "Send another recovery email" wording (D18-08);
# - User Manual 2.3 and SOP-01 D: the recovery button wording (D18-08); 2.4: the saved signature (D18-06);
# - User Manual 4.4 and SOP-03 F: signature images, Save as Word (.docx), boxes to fix shown in red (D18-02/06/07).
_D18_SHIPPED = {
    'manual-10': 'e77db2ea57c6809b1cfdfd1aa9c9d65c', 'manual-2': '4edd435da0ebd05590a82925bf2b4275',
    'manual-4': '5b37b67098b6fa8a97606d56aad41940', 'manual-6': 'b4db04089477f5a81f21bd9849d478a1',
    'sop-01': '4008c2208d01b6894eae7ce271ee58c5', 'sop-02': 'b840b14a01cc1b74a57b597a0cdece23',
    'sop-03': 'be3d1fd01e6d948149f68c88954a9493', 'sop-04': 'e93984ff55da447ba3fc621c1d701733',
    'sop-05': '64d8064baf0f67622c21bb89c8a90f70', 'sop-06': '791b1397788342fc2f8e16cca3ba5800',
    'sop-07': '8df9f5cbb45e40bbe42f7914216952e6', 'sop-08': '96e6b32f57313554d8842273a012603c',
    'sop-09': 'aed958aee34391c7176a52bf5293e50f', 'sop-10': '12e96f2b3ea0257428292c4872e1946c',
    'sop-11': 'c163958613eb2a1c63a5b5364b8c556f', 'sop-12': '2bc6b3e63e162628b8d2c1801158843a',
    'sop-13': '6b0b594ea4f5d39228209879c2c78fc3', 'sop-14': '3391f27e10ef1a37d54a9cf771cedb10',
    'sop-15': 'ec5ca91427e700da72163ea9b174862d', 'sop-16': '46897c7f907ec520128ffcc71e9677e7',
    'sops-about': 'da3a5de220b88776b927f80495a55e57',
}
_D18_EARLIER = {'sop-01': ['680cf44f2b4abb610fa3da296ab9c980'], 'sop-03': ['2a38457c73d2b57c4bfc3eb98fc24330'],
                'manual-4': ['b28e1e520a19d26f417d9f1eba37ede7'],
                'sop-11': ['12640c525857560cb12b328e1050915c', '4708d832c9a35ef9d5e8967719dc7868',
                           '820d631c371825eea2b404d7b54c9549', 'b5e0c08cbe1c54cf5fc05c27806e20a2']}
ONE_TIME_UPDATES.append(("2026_12_18_guides_team_and_d18", _guide_refresh(
    list(_D18_SHIPPED), "Website team SOP-00 and Dec 18 changes (D18-09)",
    {slug: _GUIDE_OLD_VERSIONS.get(slug, []) + _D18_EARLIER.get(slug, []) + [h] for slug, h in _D18_SHIPPED.items()})))

# Dec 18 (developer's decision): Public Sans is the only font in every material. SOP-07, SOP-09, User Manual 10.4
# and the User Manual contents now name Public Sans (10.4 "Adding the Public Sans font"). Same rule as above: replaced
# only where the guide still has a shipped text; the old text stays in History.
_FONT_SHIPPED = {'sop-07': ['1a9f3370a0f1668028f4bfafa4b97515'], 'sop-09': ['4dba5b9fda94d184853e991f1f7f3b17'],
                 'manual-10': ['7efddd4f05abd85fae3edf404b75d604'], 'manual-about': ['24615a3c3c5b04d984e431e4ab6d3274']}
ONE_TIME_UPDATES.append(("2026_12_18_guides_public_sans_only", _guide_refresh(
    list(_FONT_SHIPPED), "Public Sans the only font (Dec 18)",
    {slug: _GUIDE_OLD_VERSIONS.get(slug, []) + ([_D18_SHIPPED[slug]] if slug in _D18_SHIPPED else []) + h
     for slug, h in _FONT_SHIPPED.items()})))

# D19-03 (Dec 19): new Admin roles (Administrator, Quotation Preparer, Quotation Checker; db_handler.ACCOUNT_ROLES).
# Existing accounts: Operations Director -> Quotation Checker (checks quotations today); Project Manager ->
# Quotation Preparer; the other old roles -> Administrator. Anyone can be moved to Quotation Preparer on the Accounts page. Account powers don't change.
ONE_TIME_UPDATES.append(("2026_12_19_admin_roles", """
UPDATE accounts SET role = 'Quotation Checker' WHERE role = 'Operations Director';
UPDATE accounts SET role = 'Quotation Preparer' WHERE role = 'Project Manager';
UPDATE accounts SET role = 'Administrator'
 WHERE role IS NULL OR role NOT IN ('Administrator', 'Quotation Preparer', 'Quotation Checker');
"""))

# D19-02 (Dec 19): quotation signing. Who signs is kept in the quotation itself (doc.signatories.<who>: on,
# account_id, name, title, image_id, signed_at); the time it was sent to the customer is kept here so lists and the
# Dashboard can find quotations still waiting. inquiry_attachments.quotation_id: the PDF attached to a reply is that
# quotation, so sending the reply marks the quotation as sent.
ADMIN_SCHEMA_STEPS.append("""
ALTER TABLE inquiry_quotations ADD COLUMN IF NOT EXISTS sent_at  TIMESTAMP;
ALTER TABLE inquiry_quotations ADD COLUMN IF NOT EXISTS sent_by  TEXT;
ALTER TABLE inquiry_attachments ADD COLUMN IF NOT EXISTS quotation_id INT;
""")

# D19-05 (Dec 19): customer emails already read from the website's mailbox (utils/inbound_mail.py), so each is added
# to its inquiry once. inquiry_messages.kind 'customer' = a reply from the customer by email.
ADMIN_SCHEMA_STEPS.append("""
CREATE TABLE IF NOT EXISTS inbound_emails (
    message_id   TEXT PRIMARY KEY,
    inquiry_id   INT,
    sender       TEXT,
    read_at      TIMESTAMP DEFAULT NOW()
);
""")

# Dec 19 (D19-01 to D19-07): User Manual 1.3 (Dashboard), 2.4 (signature), 4.2 to 4.4 (notes, customer replies,
# signing and sending), 6 (Admin role), 7 (no Quick access) and SOP-03 part F. Replaced only where the guide still
# has a shipped text; the old text stays in History.
_D19_SHIPPED = {'manual-1': ['f61ec1b153cfa233c1e6287cdd233b7c'], 'manual-2': ['97a7d4ed0ed359d051164599f189cd29'],
                'manual-4': ['55e9c33e92a96058aff1bd6e5e1eca00'], 'manual-6': ['f31916e87cd0b7d314d2153e4da20d35'],
                'manual-7': ['e439b009aaf41a262cf58ae92432c782'], 'sop-03': ['b49366ae1bd4222fe3e66fb1a2ec7c60']}
ONE_TIME_UPDATES.append(("2026_12_19_guides_quotation_signing", _guide_refresh(
    list(_D19_SHIPPED), "Quotation signing, notifications and Dashboard (Dec 19)",
    {slug: _GUIDE_OLD_VERSIONS.get(slug, []) + ([_D18_SHIPPED[slug]] if slug in _D18_SHIPPED else [])
     + _FONT_SHIPPED.get(slug, []) + h for slug, h in _D19_SHIPPED.items()})))

# D19-10 / D19-11 (Dec 19): User Manual 4.4 and SOP-03 part F describe the equipment quotation (Principal, Name of the
# offer, Main photo, Summary layout, Offer details, terms order and bold) and that quotations are PDF only (no Word).
# Replaced only where the guide still has the text shipped by D19-09; the old text stays in History.
_D1910_SHIPPED = {'manual-4': ['820d71fc07ca8902e67ab868cf07991a'], 'sop-03': ['86d3fd01a1126f387839bbbc517f4549']}
ONE_TIME_UPDATES.append(("2026_12_19_guides_quotation_offer", _guide_refresh(
    list(_D1910_SHIPPED), "Equipment quotation and PDF only (Dec 19)", _D1910_SHIPPED)))
