# B8 · Design reconciliation: Nov 13 vs Dec 17

| | Before | After |
|---|---|---|
| Code | Commit `509eaaf` (Nov 13, 2026, "website contents editting addition") | Live site after the Dec 17 deploy (`8fdd897`) |
| Environment | **test copy**: run locally (port 8070) against `allura_design`, a copy of the local test database | **live production** (https://alluraenterpriseph.com) |
| Browser | Chromium (Playwright), 1440 px and 390 px, full page, after scrolling through the page so scroll-in sections show | same |
| Files | `design/before_nov13_test_copy_<width>_<page>.jpg` | `design/after_dec17_live_<width>_<page>.jpg` |

Pages: Home, Products, a product page (EPIQ CVx, `/product-details?id=145`), About Us, Services, Contact Us,
admin sign-in: 7 pages × 2 widths × 2 versions = 28 screenshots.

**Read with care:** "before" shows the test database's text and settings, "after" shows the live database. Differences
in wording, the top-bar address or category names (e.g. "Imaging & Radiology" vs "Diagnostic Imaging") come
from the data, not from the design. The comparison below is about layout, type and components.

## Fonts (measured with the browser's computed style)

| | Nov 13 | Dec 17 live | Brand Bible v2.5 (Dec 17) | Matches? |
|---|---|---|---|---|
| Headings (h1/h2) | League Spartan | Public Sans | League Spartan | **No, by decision:** Public Sans kept (Developer decision Dec 17, 2026: Public Sans everywhere, no League Spartan). |
| Body text | League Spartan | Public Sans | Public Sans | Yes |
| Quotation PDF | (did not exist) | Public Sans headings and body (League Spartan removed Dec 17) | League Spartan headings | **No, by decision** |

The site moved fully to Public Sans in the Brand Bible v2.3 period (League Spartan was then retired); v2.5
brings League Spartan back for headings. The Developer decided on Dec 17 to keep Public Sans everywhere; League
Spartan was also taken out of the quotation PDF.

## What changed, page by page

| Area | Nov 13 | Dec 17 live | Brand rule / request |
|---|---|---|---|
| Top bar | Address, phone, email | Same items; in Safari/iPhone the icons drew as white blocks until B7-01 (fixed Dec 17, deploy pending) | D-18, B7-01 |
| Main menu | Home, About Us, Products, Services, Contact Us; account and AlluBot icons | Adds **News** and a Products drop-down; adds **Search**; Allura Bot icon | C-requests (News, Search), "Allura Bot" naming |
| Buttons | Text only, mixed Title Case ("View All Products", "Submit", "LOGIN") | Every button has a left icon from the Allura set; sentence case ("View all products", "Send inquiry", "Sign in") | BRAND_RULES.md (icon left, 18 px, 8 px gap) |
| Home | Hero, About, three service cards, featured carousel, why-Allura, four steps, CTA banners, "Meet AlluBot" | Same structure and order; card lists use bullets; "Meet Allura Bot"; footer adds News and the full Head Office address | Naming rule; content edits |
| Products | Banner with "View all products" in the page header and in the hero card | Header button removed (one call to action); otherwise same | – |
| Product page | Details card; "Back to Product List" | Same card; "Back to products"; **Related products** section | – |
| Services | Hero, three service cards with check-mark lists, four steps | Same; lists use bullets | – |
| Contact Us | Contact info lists the Main office only; "Submit" button; "Our offices" with one map | Head office **and** Main office in Contact info; "Send inquiry" with icon; "Our offices" with two maps | Offices rule (Head office BGC, Main office Legazpi); D-18 |
| Admin sign-in | A "Account Login" pop-up over the Home page | A dedicated page `/admin/login` (Admin sign-in card, show-password, Forgot password, Back to the website) | D-14, sign-in UAT |
| 390 px (phone) | Same content stacked | Same content stacked; the top bar keeps the phone number only; no page wider than the screen (B7 matrix) | Responsive check |

Colours (Allura Green `#006400` family, light green page background, dark green cards) and the overall page
structure are unchanged between the two versions.

## Open points
1. **League Spartan on website headings** (Brand Bible v2.5): not applied. Developer decision Dec 17, 2026: Public Sans everywhere, no League Spartan (website and quotation PDF).
2. B7-01 (top-bar icons in Safari) is fixed on the test copy; check on live after the next deploy.
