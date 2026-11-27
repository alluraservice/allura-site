# Allura brand rules for the website code (from Brand Bible v2.3)

Source: Allura Brand Bible v2.3 (Google Slides, updated Nov 27 2026) and the Brand Bible
quick-reference sheet. v2.3 changes the brand font from League Spartan to **Public Sans**, and
(from the Nov 27 change list) asks for an icon on every button. Page numbers below are Bible pages.

The website's design tokens live in `assets/css/00_base.css`. The Bible (p. 69) says the site
already matches the brand through these tokens, so: **use the existing tokens, never hard-code
new colours, fonts, radii or shadows.** If a needed value has no token, add one to 00_base.css.

## 1. Colour (pp. 26–28)

| Name | Hex | Token | Use |
|---|---|---|---|
| Allura Green | #006400 | `--green` | Main brand colour: primary buttons, links, header bars, key headings |
| Dark Green | #084008 | `--dark-green` | Headings, table headers, dark text |
| White | #FFFFFF | | Backgrounds, text on green |
| Light Green | #EEF3E4 | `--light-green` | Soft panels and cards |
| Off-White | #F2F2F2 | `--off-white` | Neutral surfaces |
| Muted Green | #99A899 | `--placeholder` | Placeholders, dividers, decorative fills only. **Never text** (2.5:1 contrast) |

- Headers and home hero: one gradient everywhere, #084008 → #006400. Retired greens: #0B6E0B, #004000 (never use).
- Interface (functional) colours, admin and forms only, never marketing: page background #F5F7F1, surface #FFFFFF, divider #E2E9D8, body text #1F2E1F, secondary text #66766A, icon tile / selected / row hover #E8F1DC (`--a-*` tokens).
- Status colours (`--st-*` tokens): New, Urgent (errors, destructive actions), In progress (pending, warnings), Resolved (success), Neutral (archived, inactive, **disabled**). Always pair a status colour with a word or icon.
- Contrast: WCAG 2.1 AA minimum (4.5:1 normal text, 3:1 large text). Text is dark green, green or white only.

## 2. Typography (pp. 29–30)

- One family: **Public Sans** (`--font-brand`, self-hosted variable font in assets/fonts, fallback system-ui). No other fonts, except Arial in emails. League Spartan, Glacial Indifference and Didact Gothic are retired; the logo artwork itself is unchanged.
- Weights: Bold 700 for headings, Semi-bold 600 for buttons, labels and navigation, Regular 400 for body text. Large headings (H2 and up) may use letter-spacing −0.01em.
- Public Sans has normal line metrics: no special padding or metric overrides for buttons and pills.
- Scale: Display 44–56 px Bold · H1 35 px Bold (`--title-size: 2.2rem`) · H2 26–28 px Bold (section heads) · H3 20–22 px Bold (card/table headings) · Body 16 px Regular, line-height 1.5 (`--body-size: 1rem`) · Caption 12–14 px.
- Never body text below 16 px on screens. Left-align body text; centre only short headings. No underlines except links.
- Case: website headlines in Title Case; **eyebrows, labels and buttons in sentence case** ("Browse our catalog", "Read our story"). "Contact Sales" and "Service Inquiry" keep their capitals as shown in the Bible.

## 3. Buttons (pp. 35, 40; quick reference › Website)

- **Shape: fully round pill** (border-radius 999px). Never square or slightly rounded buttons.
- **Three styles only:**
  1. **Primary:** Allura Green #006400 fill, white text. **One primary button per section.**
  2. **Outline:** white or transparent fill, Allura Green border and text. Use for secondary actions next to a primary.
  3. **White pill on photos / green areas:** white fill, Allura Green text.
- Destructive actions (delete, deactivate) use the Urgent status colour and always say what they do in words (e.g. "Delete item"), with a confirmation pop-up.
- Disabled: Neutral status styling plus `disabled` attribute; while saving, the label changes ("Saving…", "Sending…").
- **Labels: verbs, sentence case, 1–4 words** ("Browse our catalog", "Read our story", "Save changes", "Send reply"). Exceptions: the fixed product action "Contact Sales".
- **Every button has an icon on the left** (18 px, 8 px gap), from the Allura icon set (`assets/icons`, see CHANGES.md C-19 for the mapping), e.g. headset on Contact Sales, arrow_left on Back. Icon-only buttons need an accessible name.
- Weight 600 (semi-bold); size around H2 scale on public pages, smaller in admin tables but still readable.
- Hover (not specified in the Bible; suggested, using brand colours only): darken toward Dark Green #084008 (primary) or fill with #E8F1DC (outline). No 3D bevels, no hard black shadows.
- Destructive-button and disabled styling above are likewise derived from the status colours (p. 27), not drawn in the Bible.
- **Visible keyboard focus outline on every button and link** (accessibility, p. 42).
- Touch targets at least **44 × 44 px**; on phones (below 768 px) main buttons go full width (p. 41).
- Product pages: exactly one button, "Contact Sales" (headset icon). No public prices.

## 4. Shapes, cards and icons (pp. 33–35, 40)

- Radius: **16 px for cards** (`--border-radius: 16px`), 10–14 px for small items, fully round for buttons and tags.
- Shadow: soft, `0 8px 20px` at 15% black (`--shadow`). Never hard black shadows or bevels.
- Category & modality cards: white card, 80–88 px icon tile, title and "view products ›"; on hover the card turns Allura Green and the icon white.
- Product cards: white card, product cut-out, sub-group eyebrow, official model name, "View details ›". Products without a photo show the Products icon.
- Icons: only the Allura Icon Set (37 outline icons, `assets/icons/*.svg`, `catalog_icon()` in site_ui.py). 24×24 grid, 1.8 px stroke, one colour. Tiles: radius 25%, glyph ~55%; green glyph on #E8F1DC tile on light pages, white glyph on a 16% white tile on green/photos. Every icon has a visible label or accessible name.
- Heartbeat line (from the logo): at most once per layout, as a divider or accent.
- Avoid: sharp-cornered boxes, non-brand decorative shapes, bevels.

## 5. Layout, forms and accessibility (pp. 40–42)

- Global: green top strip with contact details, sticky white navigation (logo left), white footer; page headers use the gradient.
- Forms: labels above fields; only essential fields required; error message in text next to the field (not colour alone); summary pop-up for several problems (tester's favourite feature from UAT).
- Mobile below 768 px: menu icon, products two per row, modalities swipe sideways, full-width buttons, 44 px tap targets.
- Page titles: "Page – Allura Enterprise". Alt text on meaningful images. Everything works by keyboard with visible focus.
- Images: product images under 300 KB, heroes under 400 KB; WebP for photos, SVG for icons.

## 6. Writing on screens (pp. 18–24)

- Tone: assured, helpful, plain English; short sentences.
- Name the chat helper "Allura Bot". Offices: Head office BGC, Taguig; Main office Legazpi City.
- No public prices, no reply-time promises, no privacy-policy notice until a policy is published.
