# SOP-02  Admin Site: Managing Products (Items)

| SOP no. | SOP-02 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Website Administrator (Allura) |
| **Used by** | Admins who maintain the catalog |
| **How often** | As needed (new, changed or discontinued product); full catalog review every quarter |
| **User test** | Yes, validated in the UAT on November 17, 2026 |
| **Related** | [SOP-09](/admin/guides/sop-09) (photos), [SOP-12](/admin/guides/sop-12) (Allura Bot), [SOP-15](/admin/guides/sop-15) (announce new products) |

## 1\. Purpose

Keep the public catalog accurate: correct names, descriptions, photos and visibility, so clients see only products Allura can supply.

## 2\. Scope

Adding, editing, hiding, showing and deleting items and their photos on Admin › Items. New categories or modalities are a code change requested from the Technical Maintainer ([SOP-10](/admin/guides/sop-10)).

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Website Administrator | Adds and updates items; checks each change on the public site; keeps the catalog change log. |
| Allura Management | Approves which products and manufacturer names may be shown (principal register, decision D5). |
| Technical Maintainer | Adds new categories or modalities. |

## 4\. Before you start

* The official product name exactly as the manufacturer writes it, and a short description (what it is, key features, typical use).

* A product photo: JPG, PNG, WEBP or GIF, up to 8 MB, ideally on a plain white or transparent background.

* Confirmation that the manufacturer allows Allura to show the product and its photo (decision D5).

## 5\. Procedure

![Admin Site: Managing Products (Items): flowchart](/guides-img/sops/sop-02-products.svg)

*Figure 3\. SOP-02 flow: from a product change to the catalog log*

### A. Find an item

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Admin › **Items**; filter by category or modality on the left, or search by name. | [3.1 Items page ↗](/admin/guides/manual-3#s-3-1) |

### B. Add a new item

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Click **\+ Add item** (or the Add item tile). | [3.1 Items page ↗](/admin/guides/manual-3#s-3-1) |
| 2 | Fill in Item name, Category, Modality and Description; add the photo; check the preview. | [3.2 Add/edit item ↗](/admin/guides/manual-3#s-3-2) |
| 3 | Leave **Show on website** on to publish now (off = save hidden). Turn on **Featured** only if Management asked. | [3.2 Add/edit item ↗](/admin/guides/manual-3#s-3-2) |
| 4 | **Save item**, then open “View on website ↗” and check the public page. | [3.2 Add/edit item ↗](/admin/guides/manual-3#s-3-2) |
| 5 | For a notable new product, tell the Brand Custodian so it can be announced ([SOP-15](/admin/guides/sop-15)). |  |

### C. Edit an item or replace its photo

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Click **Edit** on the tile, change the details or drop a new photo, **Save item**, check the public page. | [3.2 Add/edit item ↗](/admin/guides/manual-3#s-3-2) |

### D. Hide or show an item (temporary)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | For a product temporarily unavailable or under review, click **Hide** (or **Show** to bring it back). Details and photo are kept. | [3.3 Hide/delete ↗](/admin/guides/manual-3#s-3-3) |

### E. Delete an item (permanent)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Only for a discontinued product Management agreed to remove; when unsure, hide it. Click **Delete** › **Delete permanently**. | [3.3 Hide/delete ↗](/admin/guides/manual-3#s-3-3) |
| 2 | Record the deletion (product, date, reason, approver) in the catalog change log. |  |

## 6\. Checks

* Names match the manufacturer's spelling exactly.

* Every visible item has an approved photo, or Management accepted the standard icon (tracker item C-04).

* No prices on the website; prices go only in quotations ([SOP-03](/admin/guides/sop-03)).

* Only manufacturers on the approved principal register appear (D5).

* Allura Bot's product answers still match the catalog ([SOP-12](/admin/guides/sop-12)).

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| “The photo couldn't be saved…” / file too large | Use a JPG or PNG under 8 MB; re-save it from an image editor. |
| “Choose a category first” / “No modalities in this category” | Choose the category; ask the Technical Maintainer for a new modality. |
| “The item couldn't be saved. Check the database connection…” | Wait a minute and retry; if it repeats, report it ([SOP-13](/admin/guides/sop-13)). |

## 8\. Records

Catalog change log (date, item, change, approved by). \[To confirm\] Proposed: 04 Website Photos and Product Data › Master Database, new “Catalog Changes” tab.

## 9\. Open points for the final version

* Who approves new products before they go live.

* Where manufacturer photos are stored before upload (proposed: 04 Website Photos and Product Data › Products).
