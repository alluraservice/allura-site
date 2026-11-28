
# Allura Website SOPs

Standard operating procedures for the website, admin site, website content, social media, brand materials and system upkeep

| Version | 0.2 · Tentative draft for the Milestone 5 review |
| :---- | :---- |
| **Date** | November 13, 2026 (final version due November 20, 2026\) |
| **Prepared by** | Lorenz Miguel Gerolaga, Lead Systems Developer & Project Consultant |
| **Companion document** | [Allura Website User Manual (v0.2) ↗](/admin/guides/manual-about): the screen-by-screen guide. Each SOP links to the exact section that shows how. |

## Summary

These 15 SOPs say **what** Allura staff do to run the website after turnover (December 18, 2026), **who** does it and **when**. The how-to for each screen is in the User Manual; wherever a step needs it, the SOP links to the right section (marked ↗). Flowcharts show the decisions in the longer procedures. Three SOPs are new in this version ([SOP-13](/admin/guides/sop-13) to 15), and [SOP-06](/admin/guides/sop-06) and [SOP-12](/admin/guides/sop-12) now use the new Admin › Website Content page instead of code changes for everyday text, contact details and photos.

## Table of contents

| SOP | Title | Owner | How often | User test |
| :---- | :---- | :---- | :---- | :---- |
| [SOP-01](/admin/guides/sop-01) | [Admin Site: Signing In and Account Security](/admin/guides/sop-01) | Website Administrator | Every sign-in | Yes |
| [SOP-02](/admin/guides/sop-02) | [Admin Site: Managing Products (Items)](/admin/guides/sop-02) | Website Administrator | As needed; quarterly catalog review | Yes |
| [SOP-03](/admin/guides/sop-03) | [Admin Site: Handling Inquiries and Quotations](/admin/guides/sop-03) | Website Administrator | Every working day | Yes |
| [SOP-04](/admin/guides/sop-04) | [Admin Site: Dashboard and Monthly Inquiry Report](/admin/guides/sop-04) | Website Administrator | Daily; monthly report | Yes |
| [SOP-05](/admin/guides/sop-05) | [Admin Site: Managing Admin Accounts](/admin/guides/sop-05) | Admin with “Can manage accounts” | Joiners, movers, leavers; quarterly review | — |
| [SOP-06](/admin/guides/sop-06) | [Website Content Updates (Site Settings, Home, About Us, Services)](/admin/guides/sop-06) | Brand Custodian | As needed; quarterly page review | Yes (new) |
| [SOP-07](/admin/guides/sop-07) | [Social Media Posting and Page Care (Facebook and LinkedIn)](/admin/guides/sop-07) | Social Media Point Person | Per post; comments daily | Yes |
| [SOP-08](/admin/guides/sop-08) | [Website Folder Management (Google Drive)](/admin/guides/sop-08) | Brand Custodian | Every file; quarterly review | — |
| [SOP-09](/admin/guides/sop-09) | [Making New Materials with the Brand Bible](/admin/guides/sop-09) | Brand Custodian | Every new material | — |
| [SOP-10](/admin/guides/sop-10) | [Website Code: Maintenance and Publishing Updates](/admin/guides/sop-10) | Technical Maintainer | As needed; quarterly check | — |
| [SOP-11](/admin/guides/sop-11) | [Hosting, Domain and Database Upkeep](/admin/guides/sop-11) | Render & Domain Account Holder | Daily alerts; weekly backup; yearly renewal | — |
| [SOP-12](/admin/guides/sop-12) | [Allura Bot: Keeping Answers Correct](/admin/guides/sop-12) | Brand Custodian (wording) / Technical Maintainer (new questions) | When products, services or contacts change; quarterly | — |
| [SOP-13](/admin/guides/sop-13) | [Reporting and Fixing Website Problems](/admin/guides/sop-13) | Technical Maintainer | Whenever something is wrong | — (new) |
| [SOP-14](/admin/guides/sop-14) | [Access Register and Turnover of Accounts](/admin/guides/sop-14) | Allura Management | When people change; quarterly; at turnover | — (new) |
| [SOP-15](/admin/guides/sop-15) | [Content Planning and Website–Social Media Sync](/admin/guides/sop-15) | Brand Custodian | Monthly plan; per website change | — (new) |

Also in this document: [About these SOPs](/admin/guides/sops-about#h-about-these-sops) · [Roles](/admin/guides/sops-about#h-roles-used-in-these-sops) · [Key links](/admin/guides/sops-about#h-key-links) · [How the SOPs fit together](/admin/guides/sops-about#h-how-the-sops-fit-together) · [Revision history](/admin/guides/sops-about#h-revision-history)

# About these SOPs

### How to use an SOP

| Step | Action |
| :---- | :---- |
| 1 | Read the Purpose and Scope to check you have the right SOP. |
| 2 | Check “Before you start” so you have what you need. |
| 3 | Follow the procedure steps in order. Words in quotation marks or bold are the exact labels on the screen; the “How” column links to the User Manual section with screenshots. |
| 4 | Use “Checks” to confirm the work is done correctly, and “Troubleshooting” if something goes wrong (all screen messages are listed in [User Manual 12 ↗](/admin/guides/manual-12)). |
| 5 | Yellow \[To confirm\] notes are open points for the final version (November 20, 2026). |

### Draft status and user testing

SOPs marked “Yes” under User test cover tasks Allura staff do on the live system. They are validated in the User Acceptance Test and usability session with Allura's website person-in-charge on Tuesday, November 17, 2026 (Allura Website UAT and Usability Test Script, in this folder): the tester performs each procedure on the live system, results are recorded as pass or fail, defects are fixed and retested, and the SOPs are finalized from the findings. SOPs that do not involve staff tasks on the live system ([SOP-05](/admin/guides/sop-05), 08 to 11, 13 to 15\) were completed first and are validated through review and the orientation session.

## Roles used in these SOPs

Names are assigned by Allura Management (tracker items C-09 and D7) and recorded in the access register ([SOP-14](/admin/guides/sop-14)). Until then, each SOP refers to roles.

| Role | Responsibility |
| :---- | :---- |
| Website Administrator | The Allura employee in charge of the admin site: products, inquiries, reports and admin accounts ([SOP-01](/admin/guides/sop-01) to 05). |
| Brand Custodian | Approves content and materials; owns Website Content, the folder structure, the Brand Bible and the content plan ([SOP-06](/admin/guides/sop-06), 08, 09, 12, 15). |
| Social Media Point Person | Posts on Facebook and LinkedIn, updates covers, answers comments ([SOP-07](/admin/guides/sop-07)). |
| Technical Maintainer | Changes and publishes code, runs backups, fixes problems ([SOP-10](/admin/guides/sop-10) to 13). The developer until turnover on December 18, 2026; then the person Allura assigns. |
| Render & Domain Account Holder | The Allura employee who holds the hosting and domain accounts and pays renewals ([SOP-11](/admin/guides/sop-11), 14). |
| Allura Management | Approves products, posts, content, access and plan decisions; keeps the access register ([SOP-14](/admin/guides/sop-14)). |

## Key links

| Item | Where |
| :---- | :---- |
| Public website | [alluraenterpriseph.com](https://alluraenterpriseph.com) |
| Admin site | Sign in from the person icon at the top right of the website ([User Manual 1.2 ↗](/admin/guides/manual-1#s-1-2)) |
| Project files | Google Drive › Allura Website Files |
| Brand Bible | Allura Website Files › 03 Brand Library › Allura\_Brand\_Bible\_v2.2\_Slides |
| Code | GitHub › alluraservice/allura-site (branch main) |
| Facebook page | [facebook.com/profile.php?id=61589813960476](https://www.facebook.com/profile.php?id=61589813960476) |
| LinkedIn page | [linkedin.com/company/allura-enterprise](https://www.linkedin.com/company/allura-enterprise/) |

## How the SOPs fit together

![About these SOPs: flowchart](/guides-img/sops/00-sop-overview.svg)

*Figure 1\. Who owns which SOPs, and the systems each role works in*

# Revision history

| Version | Date | Changes | By |
| :---- | :---- | :---- | :---- |
| 0.1 | Nov 13, 2026 | Tentative draft of [SOP-01](/admin/guides/sop-01) to [SOP-12](/admin/guides/sop-12) (SOPs and manual in one document) | Lorenz Miguel Gerolaga |
| 0.2 | Nov 13, 2026 | SOPs and User Manual split into two documents; summary and table of contents; draw.io flowcharts; links to the User Manual; [SOP-06](/admin/guides/sop-06) and [SOP-12](/admin/guides/sop-12) use the new Website Content page; new [SOP-13](/admin/guides/sop-13) (problems), [SOP-14](/admin/guides/sop-14) (access register and turnover), [SOP-15](/admin/guides/sop-15) (content planning and sync) | Lorenz Miguel Gerolaga |
| 1.0 | Nov 20, 2026 (planned) | Final version after the user test and review |  |

# **Comprehensive guide: Allura Website SOPs**

## **Related SOPs and User Manual sections**

Read these first. Each link opens the exact SOP or User Manual section that applies to this file; the note beside it says what you will find there.

* [**User Manual ch. 1 (Getting started)**](/admin/guides/manual-1): To see the public website, sign-in and admin menu used by [SOP-01](/admin/guides/sop-01).  
* [**User Manual ch. 3 (Items and the product catalog)**](/admin/guides/manual-3): For the screens behind [SOP-02](/admin/guides/sop-02) (items).  
* [**User Manual ch. 4 (Inquiries and quotations)**](/admin/guides/manual-4): For the screens behind [SOP-03](/admin/guides/sop-03) (inquiries and quotations).  
* [**User Manual ch. 5 (Reports & Analytics)**](/admin/guides/manual-5): For the screens behind [SOP-04](/admin/guides/sop-04) (dashboard and monthly report).  
* [**User Manual ch. 6 (Accounts)**](/admin/guides/manual-6): For the screens behind [SOP-05](/admin/guides/sop-05) and [SOP-14](/admin/guides/sop-14) (accounts and access).  
* [**User Manual ch. 7 (Website Content)**](/admin/guides/manual-7): For the screens behind [SOP-06](/admin/guides/sop-06) and [SOP-12](/admin/guides/sop-12) (Website Content and Allura Bot wording).  
* [**User Manual ch. 9 (Facebook and LinkedIn pages)**](/admin/guides/manual-9): For the platform steps behind [SOP-07](/admin/guides/sop-07) and [SOP-15](/admin/guides/sop-15) (Facebook and LinkedIn).  
* [**User Manual ch. 10 (Google Drive and brand templates)**](/admin/guides/manual-10): For the Drive folders and templates behind [SOP-08](/admin/guides/sop-08) and [SOP-09](/admin/guides/sop-09).  
* [**User Manual ch. 11 (Technical reference)**](/admin/guides/manual-11): For the commands and settings behind [SOP-10](/admin/guides/sop-10), [SOP-11](/admin/guides/sop-11) and [SOP-13](/admin/guides/sop-13).  
* [**User Manual ch. 12 (On-screen messages and what to do)**](/admin/guides/manual-12): To look up any message an SOP's troubleshooting table refers to.

## **About this file**

The SOPs say what Allura staff do to run the website after turnover (December 18, 2026), who does it and when. There are 15 SOPs covering the admin site, website content, social media, Google Drive, the Brand Bible, code, hosting, Allura Bot, problem reports, access and content planning.

Each SOP follows the same nine headings (purpose, scope, roles, before you start, procedure, checks, troubleshooting, records, open points). The how-to for each screen is in the User Manual; every step that needs it links to the right section.

## **What it contains**

* **About these SOPs**: how to use an SOP, draft status, roles, key links and how the SOPs fit together  
* **[SOP-01](/admin/guides/sop-01) to [SOP-05](/admin/guides/sop-05)**: admin site: sign-in, items, inquiries, dashboard and report, admin accounts  
* **[SOP-06](/admin/guides/sop-06) and [SOP-12](/admin/guides/sop-12)**: website content and Allura Bot wording  
* **[SOP-07](/admin/guides/sop-07) and [SOP-15](/admin/guides/sop-15)**: social media posting and content planning  
* **[SOP-08](/admin/guides/sop-08) and [SOP-09](/admin/guides/sop-09)**: Google Drive folders and the Brand Bible  
* **[SOP-10](/admin/guides/sop-10), [SOP-11](/admin/guides/sop-11) and [SOP-13](/admin/guides/sop-13)**: code, hosting and database, problem reports  
* **[SOP-14](/admin/guides/sop-14)**: access register and turnover of accounts  
* **Revision history**: versions and changes

## **How to use it**

1. Find your SOP in the table of contents by title or owner.  
2. Read "Before you start", then follow the procedure in order.  
3. Open the linked User Manual section whenever a step says how.  
4. Run the checks, and keep the record named in section 8 of the SOP.

## **Who keeps it current**

* **Owner**: Allura Management; each SOP names its own owner role  
* **Review**: quarterly, and whenever a screen or process changes  
* **Companion**: Allura Website User Manual

## **Where it fits in the project**

Deliverable of SOPs Development & Staff Training and Milestone 5: Usability Validation & SOPs Completion (Phase 5). Saved in 01 SOPs and User Manuals.
