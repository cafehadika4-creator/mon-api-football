# The 20 points in detail

Each section: why it matters, what "done" looks like, how to fix it. Snippets are starting points; adapt names, URLs and colours to the site.

## Contents
1. Privacy policy · 2. Mentions légales / CGU · 3. Secrets · 4. HTTPS · 5. Cookie consent
6. Title + description · 7. Open Graph · 8. Favicon / lang / canonical · 9. robots + sitemap
10. Alt text · 11. Media weight · 12. Speed · 13. Contrast · 14. Mobile · 15. 404
16. Links + placeholders · 17. Form validation · 18. Anti-spam · 19. Analytics · 20. One main CTA

---

## 1. Privacy policy (loi 09-08 / RGPD)

**Why:** In Morocco, loi 09-08 applies as soon as the site collects personal data (a name, e-mail or phone in a form counts). The CNDP expects visitors to be told who collects what, why, and how to exercise their rights. If visitors are in the EU, the RGPD applies too.

**Done when:** a dedicated page, linked in the footer and next to every form.

**Outline (fill with the owner's real details, mark unknowns `[À compléter]`):**
- Responsable du traitement : raison sociale, adresse, e-mail de contact
- Données collectées : (ex. nom, e-mail, marque, message du formulaire)
- Finalité : répondre aux demandes de devis, prise de contact
- Base : consentement de la personne / mesures précontractuelles
- Destinataires : l'équipe ; prestataires techniques (hébergeur, service d'e-mail) avec leur pays
- Durée de conservation : (ex. 3 ans après le dernier contact)
- Droits : accès, rectification, opposition (loi 09-08, art. 7-9), et comment les exercer (e-mail)
- Déclaration / autorisation CNDP : numéro `[À compléter]`
- Cookies : lesquels, pourquoi, comment refuser (voir point 5)
- Date de mise à jour

Under each form, one line: « Vos données servent uniquement à répondre à votre demande. Voir notre politique de confidentialité. » with the link.

Always tell the owner a lawyer or cndp.ma should confirm the final text.

## 2. Mentions légales / CGU

**Why:** visitors and partners must be able to identify the business; for a Moroccan company this means its legal identity.

**Done when:** a page linked in the footer with: raison sociale, forme juridique, ICE, RC, IF, adresse du siège, e-mail / téléphone, directeur de publication, hébergeur (nom, adresse). Add CGU (conditions of use) if the site sells, has accounts, or user content; CGV if it sells online.

## 3. No secret key in browser code

**Why:** anything sent to the browser is public (F12 → Sources). A leaked OpenAI, Stripe secret or Google key gets abused within hours.

**Fix:** move the call to a server or serverless function (Netlify / Vercel / Cloudflare Functions), read the key from an environment variable, and **revoke the leaked key**. Public keys meant for the browser (Stripe `pk_live_`, Supabase anon key with row-level security, Google Maps key restricted by domain) are fine.

## 4. HTTPS everywhere

**Done when:** padlock on every page, `http://` redirects (301) to `https://`, no mixed content (images, scripts, iframes loaded over http). Most hosts (Netlify, Vercel, Cloudflare, cPanel AutoSSL) give a free Let's Encrypt certificate.

## 5. Cookie consent (CNDP / RGPD)

**Why:** advertising and analytics trackers (Meta Pixel, TikTok Pixel, Google Analytics / Tag Manager, Hotjar, Clarity) store cookies; they must load only after the visitor accepts.

**Done when:** a banner with **Accepter**, **Refuser** (as visible as Accepter) and **Personnaliser**; trackers load only after consent; the choice is remembered and can be changed (footer link « Gérer les cookies »).

**Simplest path:** no trackers → no banner. Use Plausible / Umami for stats (point 19). If ads need the Pixel, use a consent tool (tarteaucitron.js is free and French-made) or load the pixel in a function called on « Accepter ».

## 6. Title + meta description

**Done when:** each page has a unique `<title>` (30-60 characters: brand + offer + place) and a `<meta name="description">` (120-160 characters, written to make people click).

```html
<title>Haute Vibe · Pubs TikTok et sites pour marques au Maroc</title>
<meta name="description" content="Pubs TikTok et Reels, motion design et sites web pour les marques au Maroc. Devis sous 24 h, première pub en 48 h.">
```

## 7. Open Graph (WhatsApp / Facebook / LinkedIn preview)

**Why:** in Morocco most links are shared on WhatsApp; without these tags the preview is a bare URL.

```html
<meta property="og:type" content="website">
<meta property="og:title" content="Haute Vibe · Pubs TikTok et sites">
<meta property="og:description" content="Une seconde pour arrêter le pouce. On la fabrique.">
<meta property="og:image" content="https://www.example.ma/og.jpg">   <!-- absolute URL, 1200×630, < 300 KB -->
<meta property="og:url" content="https://www.example.ma/">
<meta property="og:locale" content="fr_MA">
<meta name="twitter:card" content="summary_large_image">
```

Test with the Facebook Sharing Debugger or by sending the link to yourself on WhatsApp.

## 8. Favicon, lang, canonical

```html
<html lang="fr">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">   <!-- 180×180 -->
<link rel="canonical" href="https://www.example.ma/">
<!-- bilingual site -->
<link rel="alternate" hreflang="fr" href="https://www.example.ma/">
<link rel="alternate" hreflang="en" href="https://www.example.ma/en/">
```

If the language is switched by JavaScript on one URL, Google sees only the default language: separate URLs are needed for the English version to be indexed.

## 9. robots.txt + sitemap.xml

```
# robots.txt
User-agent: *
Allow: /
Sitemap: https://www.example.ma/sitemap.xml
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://www.example.ma/</loc></url>
  <url><loc>https://www.example.ma/confidentialite.html</loc></url>
</urlset>
```

Then add the site to Google Search Console and submit the sitemap. Watch for a leftover `Disallow: /` from staging.

## 10. Alt text and labels

Meaningful image → `alt` that says what it shows. Decorative → `alt=""`. Icon-only buttons and links → `aria-label`. Decorative SVG → `aria-hidden="true"`. Every form field has a `<label>`.

## 11. Media weight

Images: WebP or AVIF, ≤ 200 KB, sized to their display size, `loading="lazy"` below the fold, `width`/`height` set to avoid layout shift. Squoosh (squoosh.app) for one-offs.

Videos: ≤ 1-2 MB per loop, `muted playsinline preload="none"` plus a `poster`, start them only when visible (IntersectionObserver).

```bash
ffmpeg -i in.mp4 -vf "scale=540:-2,fps=30" -c:v libx264 -crf 28 -preset slow -an -movflags +faststart out.mp4
```

## 12. Speed

Measure on pagespeed.web.dev, mobile tab. Targets: score 90+, LCP < 2.5 s, CLS < 0.1, INP < 200 ms. Common fixes: `defer` on scripts, preload the hero font/image, fewer fonts and weights, lazy media, remove unused libraries, avoid huge WebGL scenes on mobile.

## 13. Contrast

Normal text 4.5:1, large text (≥ 24 px, or 19 px bold) 3:1. Check pairs at webaim.org/resources/contrastchecker or with Lighthouse > Accessibility. Light grey on white and white on lime/yellow are the usual failures.

## 14. Mobile

`<meta name="viewport" content="width=device-width, initial-scale=1">` without blocking zoom. On a 390 px screen: no sideways scroll, tap targets ≥ 44 px, body text ≥ 16 px, the main button visible without scrolling, forms usable with the keyboard open.

## 15. Custom 404

A `404.html` with the brand, one friendly sentence and a button home. The server must still return status 404 (Netlify, Vercel, GitHub Pages pick up `404.html` automatically).

## 16. Links and placeholders

Every `#anchor` has a target, no `href="#"` left, no missing files, external links work. Replace all placeholders: phone `00 00 00 00`, `wa.me/2126…` with zeros, `example.com`, lorem ipsum, « à remplacer ». WhatsApp link format: `https://wa.me/2126XXXXXXXX` (country code, no `+`, no leading 0).

## 17. Form validation

Browser side: `required`, `type="email"` / `type="tel"`, `autocomplete="name|email|tel|organization"`, clear error messages. Server side: validate again (length, format, allowed values) because the browser check is bypassed in two clicks. A static site with no server can use Formspree, Netlify Forms, Web3Forms or a serverless function.

## 18. Anti-spam

Cheapest: a honeypot field real people never see.

```html
<p hidden><label>Ne pas remplir <input name="website" tabindex="-1" autocomplete="off"></label></p>
```
Reject the submission on the server if `website` is filled. Netlify Forms: `netlify-honeypot="website"`. Stronger: Cloudflare Turnstile (free, no puzzle). Add rate limiting per IP on the server.

## 19. Analytics

Without numbers you can't tell which ad or post brings clients. Plausible or Umami: no cookies, so no consent banner needed.

```html
<script defer data-domain="example.ma" src="https://plausible.io/js/script.js"></script>
```
Track the main button and form submission as goals. If Meta / TikTok ads are planned, their pixels need consent (point 5).

## 20. One main call to action

Each page asks for one thing, with the same words everywhere (« Démarrer un projet »), styled as the strongest button, visible without scrolling on mobile. Secondary actions (« Voir les démos ») look clearly secondary. Too many equal buttons split attention.
