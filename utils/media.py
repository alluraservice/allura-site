"""
Photo uploads for the admin item pages.

Uploaded photos are stored in the `uploaded_images` table (not in the project folder, because on
Render the project folder is wiped on every deploy) and served by the Flask route  /media/<id>.
An item's image_url is simply set to '/media/<id>', so every page that already does
src=f"/{image_url}" keeps working without changes.
"""
import base64
import re
import io

from flask import Response, abort, request

from database.db_handler import get_uploaded_image

MAX_UPLOAD_BYTES = 8 * 1024 * 1024          # what the admin may upload
MAX_DIMENSION = 1600                         # longest side after processing
ALLOWED_MIME = {'image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/avif'}


def decode_upload(contents):
    """dcc.Upload contents ('data:<mime>;base64,<data>') -> (mime, bytes)."""
    if not contents or ',' not in contents:
        raise ValueError("No file received.")
    header, b64 = contents.split(',', 1)
    mime = header.split(':', 1)[-1].split(';', 1)[0].lower()
    return mime, base64.b64decode(b64)


def validate_upload(contents, filename):
    """Returns an error message, or None if the file is an acceptable photo."""
    try:
        mime, data = decode_upload(contents)
    except Exception:
        return "That file couldn't be read. Please try another photo."
    if mime not in ALLOWED_MIME:
        return f"“{filename}” isn't a supported photo. Use JPG, PNG, WEBP or GIF."
    if len(data) > MAX_UPLOAD_BYTES:
        return f"“{filename}” is {len(data) / 1048576:.1f} MB. The limit is {MAX_UPLOAD_BYTES // 1048576} MB."
    try:
        from PIL import Image
        Image.open(io.BytesIO(data)).verify()
    except ImportError:
        pass
    except Exception:
        return f"“{filename}” doesn't look like a valid image file."
    return None


def process_upload(contents):
    """
    Shrinks large photos to MAX_DIMENSION and re-encodes them as WEBP (keeps transparency,
    much smaller than PNG). Returns (mime, bytes, width, height).
    Falls back to the original file if Pillow isn't installed.
    """
    mime, data = decode_upload(contents)
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return mime, data, None, None

    img = Image.open(io.BytesIO(data))
    # Code optimization (Dec 9): a large JPEG is decoded at 1/2, 1/4 or 1/8 size straight away (JPEG can do this
    # cheaply), as long as the longest side stays at least MAX_DIMENSION. A 4000×3000 phone photo then needs about
    # 9 MB while it's processed instead of 36 MB. The result is the same 1600 px photo.
    if img.format == 'JPEG' and max(img.size) > MAX_DIMENSION:
        ratio = MAX_DIMENSION / max(img.size)
        img.draft('RGB', (max(1, int(img.width * ratio)), max(1, int(img.height * ratio))))
    img = ImageOps.exif_transpose(img)            # respect phone camera rotation
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA' if 'A' in img.getbands() or img.mode == 'P' else 'RGB')
    img.thumbnail((MAX_DIMENSION, MAX_DIMENSION))
    out = io.BytesIO()
    # method=2 (encoder effort): about half the memory of method=4 with practically the same file size and quality
    # (measured Dec 9: 17 vs 34 MB while encoding a 1600 px photo, 986 vs 985 KB; code optimization)
    img.save(out, format='WEBP', quality=88, method=2)
    return 'image/webp', out.getvalue(), img.width, img.height


def release_memory():
    """After a big job (photo processing, a slide or Word download), ask the C memory allocator to hand freed
    memory back to the system. On Linux (Render) Python otherwise keeps it reserved for later, so the worker's memory
    stays high after one large upload. Does nothing on other systems. (Code optimization, Dec 9.)"""
    try:
        import ctypes
        import ctypes.util
        name = ctypes.util.find_library('c')
        if name and 'libc.so' in name:
            ctypes.CDLL(name).malloc_trim(0)
    except Exception:
        pass


def small_preview(contents):
    """Processes an upload right away (same as process_upload) and returns it as a small data URI, plus the size.
    Used by the item editor (Code optimization, Dec 9): the page then keeps and previews the ~100–300 KB processed
    photo instead of the original (up to 8 MB, about 11 MB as text), and Save stores it without processing again."""
    mime, data, w, h = process_upload(contents)
    uri = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    del data
    release_memory()
    return uri, w, h


def register_media_routes(server):
    """Call once with the Flask server (index.py)."""

    @server.route('/files/<int:file_id>/<path:name>')
    def serve_uploaded_file(file_id, name):
        """Product datasheets (A5, Dec 16): public while linked to an item on the website; signed-in admins can
        open any (e.g. to check one before showing the item)."""
        from database.db_handler import get_uploaded_file, public_file_allowed
        from utils.auth import current_email
        if not public_file_allowed(file_id) and not current_email():
            abort(404)
        f = get_uploaded_file(file_id)
        if not f:
            abort(404)
        resp = Response(bytes(f['data']), mimetype=f['mime_type'] or 'application/pdf')
        safe = re.sub(r'[^A-Za-z0-9._ -]', '_', f['filename'] or 'datasheet.pdf')
        resp.headers['Content-Disposition'] = f'inline; filename="{safe}"'
        resp.headers['Cache-Control'] = 'public, max-age=3600'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        return resp

    @server.route('/inquiry-files/<int:att_id>/<path:name>')
    def serve_inquiry_attachment(att_id, name):
        """R4-09: a file attached to an inquiry reply. Only signed-in admins can open it (it is a customer record)."""
        from database.db_handler import get_inquiry_attachment_data
        from utils.auth import current_email
        if not current_email():
            abort(404)
        f = get_inquiry_attachment_data(att_id)
        if not f:
            abort(404)
        resp = Response(bytes(f['data']), mimetype=f['mime_type'] or 'application/octet-stream')
        safe = re.sub(r'[^A-Za-z0-9._ -]', '_', f['filename'] or 'attachment')
        inline = (f['mime_type'] or '').startswith(('image/', 'application/pdf'))
        resp.headers['Content-Disposition'] = f'{"inline" if inline else "attachment"}; filename="{safe}"'
        resp.headers['Cache-Control'] = 'private, no-store'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        return resp

    @server.route('/quotation-pdf/<int:quotation_id>/<path:name>')
    def serve_quotation_pdf(quotation_id, name):
        """Part E: a saved quotation as a PDF, made when it is opened. Only signed-in admins (customer record)."""
        from utils.auth import current_email
        from utils import quotations
        if not current_email():
            abort(404)
        row = quotations.get(quotation_id)
        if not row:
            abort(404)
        from utils.quotation_pdf import make_pdf
        data = make_pdf(row['doc'])
        resp = Response(data, mimetype='application/pdf')
        safe = re.sub(r'[^A-Za-z0-9._ ()-]', '_', name or 'quotation.pdf')
        resp.headers['Content-Disposition'] = f'inline; filename="{safe}"'
        resp.headers['Cache-Control'] = 'private, no-store'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        del data
        release_memory()
        return resp

    @server.route('/quotation-docx/<int:quotation_id>/<path:name>')
    def serve_quotation_docx(quotation_id, name):
        """D18-07: a saved quotation as a Word file, made when it is downloaded. Signed-in admins only; each download
        is recorded in the inquiry's history."""
        from utils.auth import current_email
        from utils import quotations
        email = current_email()
        if not email:
            abort(404)
        row = quotations.get(quotation_id)
        if not row:
            abort(404)
        from utils.quotation_docx import make_docx, record_download
        data = make_docx(row['doc'])
        record_download(row, email)
        resp = Response(data, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        safe = re.sub(r'[^A-Za-z0-9._ ()-]', '_', name or 'quotation.docx')
        resp.headers['Content-Disposition'] = f'attachment; filename="{safe}"'
        resp.headers['Cache-Control'] = 'private, no-store'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        del data
        release_memory()
        return resp

    @server.route('/signature-img/<int:image_id>')
    def serve_signature_image(image_id):
        """D18-06: a signature image (quotation or My Account). Staff-only: 404 unless signed in; never cached."""
        from utils.auth import current_email
        from utils import signatures
        if not current_email():
            abort(404)
        img = signatures.get(image_id)
        if not img:
            abort(404)
        resp = Response(bytes(img['data']), mimetype=img['mime_type'] or 'image/png')
        resp.headers['Cache-Control'] = 'private, no-store'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        return resp

    @server.route('/media/<int:image_id>')
    def serve_uploaded_image(image_id):
        etag = f'"img-{image_id}"'
        if request.headers.get('If-None-Match') == etag:
            return Response(status=304)
        img = get_uploaded_image(image_id)
        if not img:
            abort(404)
        resp = Response(bytes(img['data']), mimetype=img['mime_type'])
        # An id never changes content (a new upload gets a new id), so browsers can cache it forever
        resp.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        resp.headers['ETag'] = etag
        return resp
