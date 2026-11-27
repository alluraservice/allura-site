
# Allura Website User Manual

How to use the Allura admin site, website content, social media pages and project files

| Version | 0.2 · Tentative draft for the Milestone 5 review |
| :---- | :---- |
| **Date** | November 13, 2026 (final version due November 20, 2026\) |
| **Prepared by** | Lorenz Miguel Gerolaga, Lead Systems Developer & Project Consultant |
| **Companion document** | [Allura Website SOPs (v0.2)](/admin/guides/sops-about). The SOPs say what to do, who does it and when; this manual shows how, screen by screen. |
| **Status** | Draft. Items marked \[To confirm\] are checked in the user test or with Management. |

## Summary

This manual is the step-by-step guide to every screen Allura staff use to run the website. Each chapter starts with what the screen is for, then shows an annotated screenshot: the numbered orange marks on the picture match the numbered rows in the table under it. Use the table of contents below to jump to a chapter; every SOP links to the exact section of this manual that shows how to do its steps.

The screenshots were taken from a test copy of the website with sample data (sample hospitals, sample admin names), so names and numbers will differ from what you see on the live site. The buttons, labels and messages are the same.

## Table of contents

| Chapter | What it covers | Related SOPs |
| :---- | :---- | :---- |
| [1\. Getting started](/admin/guides/manual-1) | The public website, signing in, the admin menu and the Home dashboard | [SOP-01](/admin/guides/sop-01) |
| [2\. My Account and passwords](/admin/guides/manual-2) | Your profile, changing your password, recovering a forgotten password | [SOP-01](/admin/guides/sop-01) |
| [3\. Items (product catalog)](/admin/guides/manual-3) | Finding, adding, editing, hiding and deleting products | [SOP-02](/admin/guides/sop-02) |
| [4\. Inquiries and quotations](/admin/guides/manual-4) | The inbox, triage, replies and notes, printing records and quotations, exporting | [SOP-03](/admin/guides/sop-03) |
| [5\. Reports & Analytics](/admin/guides/manual-5) | The dashboard counters and the one-page monthly report | [SOP-04](/admin/guides/sop-04) |
| [6\. Accounts](/admin/guides/manual-6) | Inviting admins, roles and powers, resetting passwords, removing access | [SOP-05](/admin/guides/sop-05), [SOP-14](/admin/guides/sop-14) |
| [7\. Website Content](/admin/guides/manual-7) | Site settings, Home, About Us, Services and Allura Bot wording; undo and restore | [SOP-06](/admin/guides/sop-06), [SOP-12](/admin/guides/sop-12) |
| [8\. Allura Bot on the website](/admin/guides/manual-8) | What visitors see and how Allura Bot uses the saved contact details | [SOP-12](/admin/guides/sop-12) |
| [9\. Facebook and LinkedIn pages](/admin/guides/manual-9) | Posting, scheduling, pinning, covers, comments and page roles | [SOP-07](/admin/guides/sop-07), [SOP-15](/admin/guides/sop-15) |
| [10\. Google Drive and brand templates](/admin/guides/manual-10) | Folder map, file names, copying templates, the League Spartan font | [SOP-08](/admin/guides/sop-08), [SOP-09](/admin/guides/sop-09) |
| [11\. Technical reference](/admin/guides/manual-11) | Code structure, running locally, publishing, rollback, backups, settings | [SOP-10](/admin/guides/sop-10), [SOP-11](/admin/guides/sop-11), [SOP-13](/admin/guides/sop-13) |
| [12\. On-screen messages and what to do](/admin/guides/manual-12) | Every common message in one table | All |

# Revision history

| Version | Date | Changes | By |
| :---- | :---- | :---- | :---- |
| 0.1 | Nov 13, 2026 | SOPs and manual in one draft document | Lorenz Miguel Gerolaga |
| 0.2 | Nov 13, 2026 | User Manual split from the SOPs; annotated screenshots; chapter 7 (Website Content) and chapters 9 to 12 added | Lorenz Miguel Gerolaga |
| 1.0 | Nov 20, 2026 (planned) | Final version after the user test and review |  |

# **Comprehensive guide: Allura Website User Manual**

## **Related SOPs and User Manual sections**

Read these first. Each link opens the exact SOP or User Manual section that applies to this file; the note beside it says what you will find there.

* [**SOP-01 Admin Site: Signing In and Account Security**](/admin/guides/sop-01): Chapters 1 and 2 show the screens used in this SOP (signing in and passwords).  
* [**SOP-02 Admin Site: Managing Products (Items)**](/admin/guides/sop-02): Chapter 3 shows the screens used in this SOP (items).  
* [**SOP-03 Admin Site: Handling Inquiries and Quotations**](/admin/guides/sop-03): Chapter 4 shows the screens used in this SOP (inquiries and quotations).  
* [**SOP-04 Admin Site: Dashboard and Monthly Inquiry Report**](/admin/guides/sop-04): Chapter 5 shows the screens used in this SOP (reports).  
* [**SOP-05 Admin Site: Managing Admin Accounts**](/admin/guides/sop-05): Chapter 6 shows the screens used in this SOP (accounts).  
* [**SOP-06 Website Content Updates**](/admin/guides/sop-06): Chapter 7 shows the Website Content editor used in this SOP.  
* [**SOP-07 Social Media Posting and Page Care**](/admin/guides/sop-07): Chapter 9 shows the Facebook and LinkedIn steps used in this SOP.  
* [**SOP-08 Website Folder Management (Google Drive)**](/admin/guides/sop-08): Chapter 10 has the folder map and naming rules used in this SOP.  
* [**SOP-09 Making New Materials with the Brand Bible**](/admin/guides/sop-09): Chapter 10 shows how to copy a brand template, as this SOP requires.  
* [**SOP-10 Website Code: Maintenance and Publishing Updates**](/admin/guides/sop-10): Chapter 11 has the commands used in this SOP.  
* [**SOP-11 Hosting, Domain and Database Upkeep**](/admin/guides/sop-11): Chapter 11 has the backup, restore and settings steps used in this SOP.  
* [**SOP-12 Allura Bot: Keeping Answers Correct**](/admin/guides/sop-12): Chapters 7.4 and 8 cover the Allura Bot wording and what visitors see.  
* [**SOP-13 Reporting and Fixing Website Problems**](/admin/guides/sop-13): Chapter 12 lists the messages that usually start a problem report.  
* [**SOP-14 Access Register and Turnover of Accounts**](/admin/guides/sop-14): Chapter 6 and section 9.5 show where account and page access is managed.  
* [**SOP-15 Content Planning and Website–Social Media Sync**](/admin/guides/sop-15): Chapter 9 shows how planned posts are published.

## **About this file**

The User Manual is the screen-by-screen guide to everything Allura staff use to run the website: the admin site, Website Content, Allura Bot, the Facebook and LinkedIn pages, Google Drive and brand templates, and the technical reference.

Each chapter starts with what the screen is for, then an annotated screenshot whose numbered marks match the table under it. The SOPs say what to do and when; this manual shows how.

## **What it contains**

* **Chapters 1 and 2**: the public site, signing in, the admin menu, My Account and passwords  
* **Chapters 3 to 6**: Items, Inquiries and quotations, Reports & Analytics, Accounts  
* **Chapters 7 and 8**: Website Content and Allura Bot  
* **Chapter 9**: Facebook and LinkedIn pages  
* **Chapter 10**: Google Drive folders, file names and brand templates  
* **Chapter 11**: technical reference for the Technical Maintainer  
* **Chapter 12**: every common on-screen message and what to do

## **How to use it**

1. Open the chapter for the screen you are on from the table of contents.  
2. Match the numbered marks on the screenshot to the rows of the table under it.  
3. Use chapter 12 whenever a message appears.  
4. Screenshots use sample data, so names and numbers differ from the live site; buttons and messages are the same.

## **Who keeps it current**

* **Owner**: Technical Maintainer, with the Brand Custodian for chapters 7, 9 and 10  
* **Update when**: a screen, button or message changes  
* **Companion**: Allura Website SOPs

## **Where it fits in the project**

Deliverable of SOPs Development & Staff Training (Phase 5\) and Code Integration & Turnover (Phase 6, chapter 11). Saved in 01 SOPs and User Manuals.
