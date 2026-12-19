# Changelog: Dec 19

Source: the Dec 19 list from Allura (D19-01 to D19-09, see `docs/defect_register.md`), the fixes after it, and the
D19-10 brief (Allura's equipment quotation). Everything was checked on the local test copy (`allura_test`) with
made-up data; nothing was added to the live database. Evidence: `docs/evidence/dec19/`.

## D19-10 · Equipment quotation: Offer details and fields from Allura's second sample

| Change | Status |
|---|---|
| **Principal** and **Name of the offer** on the quotation form. With both filled, the default opening reads "On behalf of our principal, …, we are pleased to submit our price offer for the … for your perusal." An opening typed by hand is never changed. | Done |
| **Main photo** (optional, product photo or upload), printed centred under the opening, about 6.3 cm wide. | Done |
| **Summary layout**: Detailed (today's Offer Summary, the default) or **Price summary** (Description \| Unit Price; "Unit Price (VAT Inc)" when VAT inclusive; the first item's description is the Name of the offer; VAT and total rows as before). | Done |
| **Offer details (optional)**: one card per component with Qty, Free item, Included and, side by side, the **Offer overview** and the **Offer description** (free text pasted from the supplier). Move up / down, remove, **Paste rows** from Excel or Word, **Copy offer details from another quotation**. | Done |
| Printed after the signatories on new pages, headed by the Name of the offer: **OFFER OVERVIEW** (Pos. \| Qty. \| Description \| Included, green header, ● when included, then "Free Items:") and **OFFER DESCRIPTIONS** (Pos. \| Qty. \| Descriptions; the overview text and an "Art.Nr" first line in bold, then the description with paragraphs, bullets and **bold**). Pos. numbers: paid components first, then free items. Long descriptions continue over pages with the column titles repeated; short ones stay on one page. | Done |
| Terms: new **Machine Origin**; labels "Delivery Lead Time" and "Price Validity" (quotations saved before keep "Delivery Leadtime" and "Validity"); order changed per quotation with arrows; line breaks kept; \*\*two stars\*\* print bold. | Done |
| Signatory blocks checked against the sample: same captions, names and positions. Our blocks keep the signature line and Designation line (D18-05). | Checked, not changed |
| Quotations saved before print exactly as before (10 PDF pages compared pixel by pixel). | Checked |
| User Manual 4.4 (3 new screenshots) and SOP-03 part F updated; a one-time update brings them to live, keeping the old text in History. | Done |

## D19-10 follow-up · Two or more machines in one quotation

| Change | Status |
|---|---|
| Offer details: **Add another machine**. Each machine has its own Offer Overview and Offer Descriptions pages (Overview 1, Overview 2, …, then Descriptions 1, Descriptions 2, …), headed by its name (or the title of its line in the Offer summary). Pos. numbers run on through all machines (machine 1: 1–5, machine 2: 6–8). | Done |
| Offer summary: a line can be **Part of the item above (one price)**: in the Price Summary it shares one row and one price with the item above (no "Php 0.00" row); its Offer details stay separate. | Done |
| **Free Items:** red, bold and italic as in the sample, with its own table after the last machine's Overview and Descriptions (no new page, no big heading); numbered after every paid component. | Done |

## D19-11 · Quotations are PDF only

| Change | Status |
|---|---|
| "Save as Word (.docx)" and the Word buttons (saved window, Quotations card) removed, with the Word file maker and its link. **Open PDF** is unchanged. The guides' "Download as Word" is separate and stays. | Done |

## Fixes the same day

| Change | Status |
|---|---|
| Fix D19-03: the Administrator role's description no longer suggests the role gives admin powers. | Done |
| Fix D19-02: a Quotation Checker who starts a quotation is its Checked by (it was quietly given to another checker). | Done |
| Fix D19-02: signing without a saved signature says so instead of closing the window silently. | Done |
