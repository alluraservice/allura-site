# 13\. News, site search and product datasheets

This chapter covers three things added in December 2026: the **News** page and how to post on it, the **search** on the public website, and the **datasheet** (PDF) you can attach to a product.

## 13.1 News: what visitors see

* **News** in the website's top bar opens the list of posts (newest first), with filters for Announcement, Project / Installation, Milestone and Event. Each card opens the full post at its own address (for example /news/ct-installation-at-…).
* The **News** link appears only while at least one post is on the website. With no posts, it is hidden by itself.
* The Home page shows a **Latest news** row only when the newest post is recent: by default within the last 6 months. Change the number in Admin › Website Content › Settings › “Show Latest news on Home for (months)” (1 to 36).
* Under the list there is a “Follow us for daily updates” band with the Facebook and LinkedIn buttons. Their links come from Website Content › Settings.

## 13.2 Who can post news

Only accounts with **Can manage news** can add, edit, hide or delete posts. Everyone else can open Admin › News and read the list; the page tells them whom to ask. The power is given on the Accounts page (Add or Manage) by someone who can grant access ([chapter 6](/admin/guides/manual-6)).

## 13.3 Posting a news item

| Step | What to do |
| :---- | :---- |
| 1 | Open **Admin › News** (sidebar, under Website) and choose **Add news post**. |
| 2 | Fill in the **Title** and choose a **Category**. |
| 3 | **Publish date**: the post appears on the website from this date (Philippine time). A future date schedules it. |
| 4 | **Status**: leave **Draft** while you write. Choose **Published** when it is ready. |
| 5 | **Summary** (optional): one or two sentences for the cards and search results. If empty, the start of the text is used. |
| 6 | **Cover photo** (optional): click or drop a JPG, PNG, WEBP or GIF up to 8 MB. Landscape photos look best. **Remove photo** takes it off again. |
| 7 | Write the text in the white box, as in Word or Google Docs. Use the buttons above it for headings, bold, lists and links. |
| 8 | Choose **Create post** (or **Save changes**). A green note confirms it and says whether it is on the website now, scheduled, or still a draft. |

If something is missing (title, text, date), a window lists what to fix; nothing is saved until you fix it. Photos of people, patients or hospital sites need written consent before they are posted ([SOP-16](/admin/guides/sop-16)).

## 13.4 Hiding, showing and deleting

The Admin › News list shows each post's state: **On the website**, **Scheduled** (published, date still to come), **Draft** or **Hidden**.

| Button | What it does |
| :---- | :---- |
| **Edit** | Opens the post to change it. The address of a published post doesn't change when you edit its title. |
| **Hide** | Takes the post off the website at once. Nothing is deleted; **Show** puts it back. |
| **Delete** (bin) | Asks for confirmation, then removes the post and its cover photo permanently. To take a post down for now, use Hide instead. |

## 13.5 Site search

* The magnifying glass in the website's top bar (or the search box on phones, in the menu) searches the whole site: products, services, site pages and news.
* Results open at /search?q=… and are grouped into **Products**, **Services**, **Site pages** and **News**. Every word typed must appear (for example “ct 128” finds products with both words). The words found are highlighted.
* Hidden products and hidden or draft news never appear in the results.
* When nothing is found, the page suggests browsing all products or using Contact Us. Allura Bot's “Find a product” answer also points visitors to the search.
* To make a product easier to find, use clear words in its name and description (Admin › Items › Edit).

## 13.6 Product datasheets (PDF)

| Step | What to do |
| :---- | :---- |
| 1 | Open the item in **Admin › Items** and choose **Edit item**. |
| 2 | In the **Datasheet** card, choose **Choose PDF** and pick the file (PDF only, up to 10 MB). Its name and size appear; click the name to check it. |
| 3 | Choose **Save item**. The public product page now shows **Download datasheet** next to Contact Sales. |
| 4 | To change it, choose **Replace PDF**; to take it off, choose **Remove datasheet**. Then **Save item** again. |

* A wrong file (not a PDF, or too large) opens a window saying what is wrong; nothing changes.
* The item's details page (Admin › Items › the item) shows which datasheet is attached.
* A datasheet can be downloaded by visitors only while the item is shown on the website.
* Use the manufacturer's current datasheet and check it is allowed to be shared publicly.

## 13.7 Related products

Each product page now ends with **Related products**: up to four other products shown on the website, from the same modality first, then the same category. Nothing needs to be set; it follows the categories and modalities in Admin › Items.
