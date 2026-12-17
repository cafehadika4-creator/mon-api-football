---
name: site-launch-checklist
description: Audit a website before launch against a 20-point checklist (Moroccan law 09-08 / CNDP / RGPD, security, SEO, accessibility, speed, UX, analytics), report what passes and what is missing, then fix it. Use this whenever someone is about to launch, publish, deploy or hand over a site or landing page, asks "is my site ready?", wants a pre-launch / go-live check, an SEO or accessibility check, asks about privacy policy, mentions légales, CGU, cookie banner, CNDP or loi 09-08, Open Graph previews on WhatsApp, 404 page, sitemap, or says "راجع الموقع" / "vérifie mon site" / "check my site" — even if they don't say "checklist". Works on an HTML file, a site folder, or a live URL.
---

# Site launch checklist

A site that looks finished often isn't ready: no privacy page (illegal in Morocco once you collect a name or e-mail), a WhatsApp preview with no image, a contact button with a fake number, a form any bot can spam. This skill runs the same 20 checks every time so nothing is forgotten, and separates what a script can prove from what a human must look at.

## The 20 points

| # | Category | Point |
|---|---|---|
| 1 | Légal | Privacy policy page (loi 09-08 / RGPD) |
| 2 | Légal | Mentions légales / CGU |
| 3 | Sécurité | No secret key in browser code |
| 4 | Sécurité | HTTPS everywhere |
| 5 | Légal | Cookie consent banner if trackers are used (CNDP) |
| 6 | SEO | Title + meta description |
| 7 | SEO | Open Graph tags and image (WhatsApp / Facebook preview) |
| 8 | SEO | Favicon, `lang`, canonical |
| 9 | SEO | robots.txt + sitemap.xml |
| 10 | Accessibilité | Alt text and labelled buttons |
| 11 | Vitesse | Compressed images and videos |
| 12 | Vitesse | PageSpeed (render-blocking scripts, lazy loading, weight) |
| 13 | Accessibilité | Colour contrast 4.5:1 |
| 14 | UX | Works on mobile |
| 15 | UX | Custom 404 page |
| 16 | UX | Links work, no placeholder content |
| 17 | Sécurité | Form validation (browser and server) |
| 18 | Sécurité | Anti-spam on forms |
| 19 | Mesure | Analytics installed |
| 20 | UX | One main call to action per page |

`references/checklist.md` explains each point: why it matters, how to fix it, and ready-to-adapt snippets (meta tags, honeypot, Plausible, 404 page, privacy page outline). Read the section for a point when you need to fix it.

## Workflow

1. **Find the target.** A local `index.html`, a folder (static site, build output like `dist/`), or a live URL. For a framework project, build it first or audit the deployed URL; auditing raw `.jsx` files misses what the browser actually gets.

2. **Run the script.**
   ```bash
   python3 <skill-dir>/scripts/audit.py <file | folder | https://url>
   python3 <skill-dir>/scripts/audit.py <target> --json   # machine-readable
   ```
   Standard library only. It prints a Markdown report: score, a table of the 20 points, and a to-do list sorted ❌ → ⚠️ → 👀.

   If the URL cannot be fetched (network rules, login wall), say so and ask for the files or the HTML instead of guessing.

3. **Do the 👀 checks yourself when you can.** The script cannot judge rendered contrast, real mobile layout, or which button is the main one. If a browser is available (Playwright, Chrome), open the page at 390 px and 1440 px, look for sideways scroll, small tap targets and low-contrast text, and update those rows. If not, leave them as "à vérifier" and tell the user exactly what to look at. Never mark a point ✅ that nobody checked.

4. **Read the results with judgment.** The script uses heuristics. Before reporting, sanity-check surprising rows: a link to a privacy page in a JS-rendered footer will not be seen in URL mode; an artifact or preview host (claude.ai, Netlify preview, localhost) makes HTTPS, robots, sitemap and 404 depend on the final host, so mark them "après mise en ligne" instead of failures.

5. **Report to the user** in their language (if they write in Darija, answer in Darija). Lead with the score and the 3-5 things that matter most before launch, then the full table. Group into:
   - **Now, in the page:** things you can fix in the code today.
   - **At deploy time:** HTTPS, robots/sitemap, 404 status, analytics account, real form backend.
   - **Needs the owner:** legal name, ICE/RC, address, CNDP declaration number, real phone and e-mail, analytics account.

6. **Offer to fix**, then fix. Most ❌ in the page are mechanical (meta tags, favicon, `required`, honeypot, 404.html, footer links). Use the snippets in the reference. Re-run the script after fixing and show the new score.

## Things to be careful about

- **Legal pages:** you can draft a privacy policy and mentions légales from the outline in the reference, but they need the owner's real company details, and a lawyer or the CNDP site should confirm them. Say this plainly; never present a draft as legally compliant.
- **Placeholders:** never invent a phone number, e-mail, ICE or CNDP number to make a check pass. Leave a clear `[À compléter]` and list it under "Needs the owner".
- **Secrets:** if check 3 finds a key, tell the user to revoke it now: moving it out of the code is not enough once it has been public.
- **Trackers and consent:** Meta Pixel, TikTok Pixel and Google Analytics set cookies, so they need consent first. Plausible or Umami don't, which is why they are the default suggestion for check 19.
