"""
Shared building blocks for the public site (the counterpart of admin_ui.py).
Styles: assets/css/20_layout.css (page hero) and 40_site.css.
"""
import re

from dash import dcc, html

FALLBACK_IMG = "/assets/icons/product_icon.svg"


def page_header(title, subtitle=None, crumbs=None, actions=None, variant=None):
    """Green page hero, same spacing as the admin one.
    crumbs: list of (label, href) tuples; the last one can have href=None.
    variant='feature': larger and centred (About Us)."""
    crumb_bits = []
    for i, (label, href) in enumerate(crumbs or []):
        if i:
            crumb_bits.append("  /  ")
        crumb_bits.append(dcc.Link(label, href=href) if href else html.Span(label))
    return html.Div(html.Div(html.Div([
        html.Div([
            html.Div(crumb_bits, className="crumbs") if crumb_bits else None,
            html.H1(title),
            html.P(subtitle) if subtitle else None,
        ]),
        html.Div(actions, className="header-actions") if actions else None,
    ], className="d-flex justify-content-between align-items-end gap-3 flex-wrap"),
        className="page-hero-inner"), className="page-hero is-site" + (f" hero-{variant}" if variant else ""))


def section_head(eyebrow, title, lead=None, center=False):
    return html.Div([
        html.P(eyebrow, className="site-eyebrow") if eyebrow else None,
        html.H2(title, className="site-h2"),
        html.P(lead, className="site-lead") if lead else None,
    ], className="site-section-head" + (" center" if center else ""))


def item_image_src(raw):
    raw = str(raw or "").strip()
    return f"/{raw.lstrip('/')}" if raw else FALLBACK_IMG


def photo_slot(src, alt="", cls=""):
    """Square product photo slot (Dec 8 items 01-02), used on the catalog cards, product details, admin item list,
    admin item details and the item editor. Styles: .photo-slot in assets/css/03_cards.css.
    - With a photo: white square, the photo scaled to fit with some padding (nothing cropped), so photos with a
      white background and cut-outs with a transparent background both blend in, with no off-white box.
    - Without a photo (no src, or the stored product_icon.svg placeholder): the Products icon, smaller and centred,
      on the light brand-green tile."""
    src = str(src or "").strip()
    empty = not src or src.endswith(FALLBACK_IMG.rsplit('/', 1)[-1])
    img = html.Img(src=FALLBACK_IMG if empty else src, alt=alt,
                   className="photo-slot-icon" if empty else "photo-slot-img")
    return html.Div(img, className=" ".join(filter(None, ["photo-slot", "is-empty" if empty else None, cls])))


def is_visible(item):
    """Items an admin has hidden never appear on the public site."""
    return item.get('is_active') is not False


def catalog_href(kind=None, target_id=None):
    """Link into the product list, pre-filtered to a category or modality."""
    if kind in ('category', 'modality') and target_id not in (None, '', 'none'):
        return f"/products/all?type={kind}&id={target_id}"
    return "/products/all"


# ---------------------------------------------------------------------
# Icons for product categories, modalities and services (assets/icons)
# Matched on the name stored in the database, so a renamed or new modality still gets the closest icon.
# Order matters: the first rule that matches wins.
# ---------------------------------------------------------------------
_ICON_RULES = [
    (r'\bct\b|computed tomograph', 'ct_scan.svg'),
    (r'\bmri\b|magnetic resonance', 'mri.svg'),
    (r'ultrasound|sonograph', 'ultrasound.svg'),
    (r'c[\s-]?arm', 'c-arm.svg'),
    (r'x[\s-]?ray|radiograph', 'x-ray.svg'),
    (r'cath|angiograph', 'cath_lab.svg'),
    (r'mammo', 'mammography.svg'),
    (r'monitor', 'patient_monitoring_accessories.svg'),
    (r'radiation|shield|lead apron', 'radiation_protection.svg'),
    (r'consumable|film', 'imaging_consumables.svg'),
    (r'infection|steril|disinfect', 'infection_control.svg'),
    (r'electric', 'electrical_services.svg'),
    (r'power|\bups\b', 'power_supply_services.svg'),
    (r'equipment service|maintenance|repair', 'equipment_services.svg'),
    (r'radiolog|imaging', 'radiology.svg'),
    (r'clinic', 'clinic_equipment.svg'),
    (r'suppl', 'supplies.svg'),
]


def catalog_icon(name, fallback='product_icon.svg'):
    """URL of the icon for a category / modality / service name, e.g. 'CT Scan' -> /assets/icons/ct_scan.svg."""
    text = str(name or '').lower()
    for pattern, icon in _ICON_RULES:
        if re.search(pattern, text):
            return f"/assets/icons/{icon}"
    return f"/assets/icons/{fallback}"


def entity_icon(icon_key, name, fallback='product_icon.svg'):
    """Icon URL for a category / modality: the icon chosen in Admin (C-09), else the one matched from its name."""
    if icon_key:
        from utils.icons import icon_src
        return icon_src(icon_key, default=catalog_icon(name, fallback))
    return catalog_icon(name, fallback)


def icon_img(src, alt="", class_name="ico-img"):
    """A decorative icon <img>. The site's icons are white SVGs; CSS tints them where needed."""
    return html.Img(src=src, alt=alt, className=class_name, **({'aria-hidden': 'true'} if not alt else {}))


# ---------------------------------------------------------------- button icons (C-19, docs/BRAND_RULES.md 3)
def icon(name, rotate=None, cls="btn-i"):
    """An Allura icon (assets/icons/<name>.svg) drawn in the current text colour with a CSS mask, so it is
    white on green buttons, green on outline / white ones, red on Delete and grey when disabled."""
    style = {'--i': f"url('/assets/icons/{name}.svg')"}
    if rotate:
        style['transform'] = f'rotate({rotate}deg)'
    return html.Span(className=cls, style=style, **{'aria-hidden': 'true'})


def ic(label, name, label_id=None, rotate=None):
    """Button content: icon on the left, then the label. Pass label_id when a callback changes the text
    (e.g. "Saving…"); the callback then updates <label_id> and the icon stays."""
    text = html.Span(label, id=label_id, className="btn-t") if label_id else html.Span(label, className="btn-t")
    return [icon(name, rotate=rotate), text]


def ic_after(label, name="chevron_right"):
    """Link content with a direction icon AFTER the label ("View products >", "Next guide ->"), Dec 8 item 03.
    Replaces the old typed "›" / "→" characters with the Allura chevron_right.svg, drawn in the text colour."""
    return [html.Span(label, className="btn-t"), icon(name, cls="btn-i btn-i-after")]


def select(id, options=None, value=None, className="", style=None, placeholder=None, disabled=False, **kwargs):
    """Allura-styled dropdown (Dec 8 item 07), used instead of dbc.Select everywhere.
    dbc.Select is the browser's own <select>: its open list is drawn by the operating system (grey menu, system ticks)
    and can't be styled. This is a dcc.Dropdown, which draws its own list, styled in 01_components.css (Allura font,
    colours, radius, chevron, hover / focus / disabled). Takes the same arguments the pages gave dbc.Select:
    - className: the old "a-input" is dropped; "form-select-sm" becomes the compact size "a-select-sm".
    - style: applies to the dropdown's outer box, so a width set here sizes the whole control.
    Values come back exactly as given in options (they are all strings in this site, as dbc.Select returned)."""
    cls = ["a-select"] + [{"form-select-sm": "a-select-sm"}.get(c, c) for c in str(className or "").split() if c != "a-input"]
    return dcc.Dropdown(id=id, options=options or [], value=value, placeholder=placeholder, disabled=disabled,
                        clearable=False, searchable=False, className=" ".join(cls), style=style,
                        maxHeight=kwargs.pop('maxHeight', 300), **kwargs)


def password_field(input_component):
    """A password box with an eye button at its right edge to show or hide what was typed (Dec 14 request).
    Wrap any password dbc.Input / dcc.Input with it; the button is handled in assets/js/site_helpers.js
    (no callback), so it works on the public Login pop-up, Sign in, Reset password and My account."""
    return html.Div([
        input_component,
        html.Button(icon("eye"), type="button", className="pw-toggle", tabIndex="0",
                    **{'title': "Show password", 'aria-label': "Show password", 'aria-pressed': "false",
                       'data-pw-toggle': "1"}),
    ], className="pw-wrap")


def named(label):
    """Keyword args for an icon-only button: the tooltip and the accessible name, e.g.
    html.Button(icon("trash"), className="a-btn a-btn-danger a-btn-sm a-btn-icon", **named("Delete category X"))."""
    return {'title': label, 'aria-label': label}
