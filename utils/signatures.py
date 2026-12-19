"""
Signature images on quotations (D18-06, Dec 18).

Optional, per signatory (Prepared by, Checked by): a PNG or JPG of up to 1 MB, printed
above that person's line on the quotation (at most about 18 mm high). With no image the blank line stays.

Where they are kept: the `signature_images` table (database/admin_schema.py), never in the project folder or the
repository. They are staff-only: /signature-img/<id> answers only signed-in admins (404 otherwise).

Two kinds of row:
- a person's saved signature (account_id set): uploaded once in My Account; one per account; deleted when they remove
  it or when the account is deleted.
- an image used in a quotation (account_id empty): a copy of the saved signature, made when the person signs the
  quotation (D19-02; signing replaced the uploads in the quotation form). Its id is kept in the saved quotation (doc.signatories.<who>.image_id), so every
  revision prints with the images it was saved with, even if the person later changes or removes their saved one.
  An image no saved quotation uses is removed a day later (admin_schema.py).

Only test with a made-up squiggle, never a real signature.
"""
import base64
import io

from database.db_handler import _run

MAX_BYTES = 1024 * 1024                 # 1 MB, as uploaded
MAX_SIDE = 900                          # stored at most 900 px wide (enough for 64 mm at about 350 dpi)
ALLOWED = {'image/png': 'PNG', 'image/jpeg': 'JPEG', 'image/jpg': 'JPEG'}
# D19-01: "Reviewed and recommended by" is signed by the client on paper, so it has no image here
WHO = (('prepared', "Prepared by"), ('checked', "Checked by"))


def check(contents, filename):
    """dcc.Upload contents -> (png bytes, width, height, None) or (None, None, None, problem)."""
    name = filename or "the file"
    try:
        header, b64 = contents.split(',', 1)
        mime = header.split(':', 1)[-1].split(';', 1)[0].lower()
        data = base64.b64decode(b64)
    except Exception:
        return None, None, None, f"“{name}” couldn't be read. Try another file."
    if mime not in ALLOWED:
        return None, None, None, f"“{name}” isn't a PNG or JPG picture."
    if len(data) > MAX_BYTES:
        return None, None, None, f"“{name}” is {len(data) / 1048576:.1f} MB. The limit is 1 MB."
    try:
        from PIL import Image, ImageOps
        img = Image.open(io.BytesIO(data))
        if img.format not in ('PNG', 'JPEG'):
            return None, None, None, f"“{name}” isn't a PNG or JPG picture."
        img = ImageOps.exif_transpose(img)
        img = img.convert('RGBA' if ('A' in img.getbands() or img.mode == 'P') else 'RGB')
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        img.save(out, format='PNG', optimize=True)          # PNG keeps a transparent background
        return out.getvalue(), img.width, img.height, None
    except Exception:
        return None, None, None, f"“{name}” doesn't look like a valid picture."
    finally:
        del data


def save(data, width, height, by, account_id=None):
    """Stores an image; returns its id. With account_id it becomes (replaces) that person's saved signature."""
    if account_id:
        _run("DELETE FROM signature_images WHERE account_id = %s;", [account_id], fetch='none', commit=True)
    return _run("""INSERT INTO signature_images (account_id, mime_type, data, width, height, created_by)
                   VALUES (%s, 'image/png', %s, %s, %s, %s) RETURNING id;""",
                [account_id, data, width, height, by], fetch='scalar', commit=True)


def get(image_id):
    try:
        image_id = int(image_id)
    except (TypeError, ValueError):
        return None
    return _run("SELECT id, account_id, mime_type, data, width, height FROM signature_images WHERE id = %s;",
                [image_id], fetch='one')


def saved_id(account_id):
    """The id of this person's saved signature, or None."""
    if not account_id:
        return None
    return _run("SELECT id FROM signature_images WHERE account_id = %s;", [account_id], fetch='scalar')


def remove_saved(account_id):
    """My Account › Remove: deletes the saved signature (quotations keep their own copies)."""
    return _run("DELETE FROM signature_images WHERE account_id = %s;", [account_id], fetch='none', commit=True)


def copy_saved(account_id, by):
    """Signing a quotation (D19-02): a copy for the quotation, so it keeps the signature if the saved one changes."""
    if not account_id:
        return None
    return _run("""INSERT INTO signature_images (account_id, mime_type, data, width, height, created_by)
                   SELECT NULL, mime_type, data, width, height, %s FROM signature_images WHERE account_id = %s
                   RETURNING id;""", [by, account_id], fetch='scalar', commit=True)


def discard(image_id):
    """Remove in the quotation form: deletes an image no saved quotation uses (a saved revision keeps its own)."""
    try:
        image_id = int(image_id)
    except (TypeError, ValueError):
        return
    _run("""DELETE FROM signature_images s WHERE s.id = %s AND s.account_id IS NULL
            AND NOT EXISTS (SELECT 1 FROM inquiry_quotations q, jsonb_each(COALESCE(q.doc->'signatories', '{}'::jsonb)) p
                            WHERE p.value->>'image_id' = s.id::text);""", [image_id], fetch='none', commit=True)


def url(image_id):
    return f"/signature-img/{int(image_id)}" if image_id else None
