# SOP-12  Allura Bot: Keeping Answers Correct

| SOP no. | SOP-12 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Brand Custodian (wording); Technical Maintainer (new questions) |
| **Used by** | Brand Custodian; Website Administrator; Technical Maintainer |
| **How often** | Whenever products, services or contact details change; review every quarter |
| **User test** | Not needed |
| **Related** | [SOP-06](/admin/guides/sop-06), [SOP-10](/admin/guides/sop-10) |

## 1\. Purpose

Keep Allura Bot's answers correct, so visitors are pointed to the right products, services and people.

## 2\. Scope

Allura Bot, the menu-based quick guide in the bottom-right corner of the website. It is **not** artificial intelligence and must not be described as an AI chatbot. Wording is changed in Admin › Website Content › Allura Bot; new questions or a new question order need code (public\_site/allubot.py).

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Brand Custodian | Approves and makes wording changes in Website Content. |
| Technical Maintainer | Adds new questions or changes how questions follow each other in the code. |

## 4\. Before you start

* The approved new wording.

* For new questions: write access to the repository ([SOP-10](/admin/guides/sop-10)).

## 5\. Procedure

### A. Change the wording (no code)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Admin › **Website** › **Allura Bot** tab; find the question (the code name shows which one). | [7.4 Allura Bot wording ↗](/admin/guides/manual-7#s-7-4) |
| 2 | Edit the question or answer. Write {phone}, {email}, {main\_office}, {satellite\_office} instead of typing contact details. | [7.4 Allura Bot wording ↗](/admin/guides/manual-7#s-7-4) |
| 3 | **Save changes**; to go back to the original wording of a field, clear it and save. | [7.5 Save and undo ↗](/admin/guides/manual-7#s-7-5) |

### B. Contact details

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Change them once in Site settings; Allura Bot's answers update automatically. | [7.2 Site settings ↗](/admin/guides/manual-7#s-7-2) |

### C. Add a new question (code)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | In public\_site/allubot.py, copy an entry in TREE, give it a new unique key, label and answer, and add the key to the “options” of the question(s) that lead to it. | [11.1 Code structure ↗](/admin/guides/manual-11#s-11-1) |
| 2 | Test locally, publish ([SOP-10](/admin/guides/sop-10)), then check the new question on the website. |  |

### D. Test after any change

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Open Allura Bot on the website and go through every changed question; check each link, Back and Main menu. | [User Manual 8 ↗](/admin/guides/manual-8) |

## 6\. Checks

* Answers are short, friendly and factual: no prices, no reply-time promises, no medical or legal advice.

* Every answer ends with a next step (a link or a follow-up question).

* Allura Bot is described as a quick guide, never as AI.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| The site fails after an Allura Bot code change | A missing comma, bracket or quote: revert ([SOP-10](/admin/guides/sop-10) E) and fix. |
| A new question can't be reached | Its key wasn't added to any question's “options”. |
| Wording change doesn't show | Wait a minute and hard-refresh; start Allura Bot over with ↺. |

## 8\. Records

Website Content keeps each save with date and name; code changes are in the change log ([SOP-10](/admin/guides/sop-10)).

## 9\. Open points for the final version

* Frequently asked questions from Allura staff that Allura Bot should answer.
