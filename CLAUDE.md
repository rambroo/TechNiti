# wecanwewillfdn.org

This branch is the static website of We Can We Will Foundation (WCWW). It is edited by a GitHub Action from approved Website Change Requests in the ERP, and published to the live site file by file. A staff member checks your change in a preview before it goes live.

## What you may change
- Edit only `.html`, `.css` and `.js` files, and add or replace files under `images/`.
- Never edit PHP, `.htaccess`, `CLAUDE.md`, `.gitignore`, `.github/`, or anything to do with payments (Razorpay), email (PHPMailer), the newsletter or the database. If the request needs any of that, change nothing, and write in `.wcr-summary.md`: "This needs a human developer", and why.
- Never delete files. Never rename existing files.
- Don't change things the request did not ask for.

## How the site is built
- Plain HTML pages with Bootstrap and the theme CSS in `css/`. Keep the existing structure, classes and relative paths (`css/...`, `js/...`, `images/...`).
- The header, navigation and footer are copied into every page. A change to any of them must be made the same way on **every** `.html` page.
- New images go under `images/` with descriptive lowercase-hyphenated names (e.g. `images/team/priya-sharma.jpg`). Keep photos under about 300 KB: use `convert in.jpg -resize 1600x1600\> -quality 82 out.jpg` when larger. Always set a meaningful `alt` text.
- New pages copy the layout of an existing similar page, including the shared header and footer, and are linked from the navigation only if the request says so.

## Content rules
- When numbers or impact counters conflict between sources, the request itself wins, then the newsletter, then the Mission Book. Counters use the highest published number.
- Write in simple, warm English, matching the tone of the surrounding text.

## Finish
Write a short plain-language summary for the staff to `.wcr-summary.md`: what changed and on which pages. Do not commit or push.
