#!/usr/bin/env python3
"""
Pre-launch audit of a website against a 20-point checklist
(legal Morocco 09-08 / CNDP / RGPD, security, SEO, accessibility,
speed, UX, measurement).

Usage:
    python audit.py <index.html | site-folder | https://url> [--json] [--lang fr|en|ar]

Only the standard library is used. A folder is audited as a static site
(every .html file, plus robots.txt, sitemap.xml, 404.html and media sizes).
A URL is fetched once (page, robots.txt, sitemap.xml, a missing page for 404).

Each check returns one status:
    PASS    done
    WARN    partly done, or worth a look
    FAIL    missing
    MANUAL  cannot be decided from the files: a human or a browser must look
    N/A     does not apply here (for example no tracker, so no cookie banner)
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

ICON = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌", "MANUAL": "👀", "N/A": "➖"}

TRACKERS = {
    "Google Analytics / Tag Manager": r"googletagmanager\.com|google-analytics\.com|gtag\(",
    "Meta Pixel": r"connect\.facebook\.net|fbq\(",
    "TikTok Pixel": r"analytics\.tiktok\.com|ttq\.",
    "Hotjar": r"hotjar\.com",
    "Microsoft Clarity": r"clarity\.ms",
}
PRIVACY_ANALYTICS = {
    "Plausible": r"plausible\.io",
    "Umami": r"umami",
    "Fathom": r"usefathom\.com",
    "Simple Analytics": r"simpleanalytics",
    "Cloudflare Web Analytics": r"static\.cloudflareinsights\.com",
}
SECRET_PATTERNS = {
    "OpenAI / Anthropic key": r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{20,}",
    "Stripe secret key": r"\bsk_live_[A-Za-z0-9]{16,}",
    "Google API key": r"\bAIza[0-9A-Za-z_\-]{35}\b",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "Slack token": r"\bxox[baprs]-[A-Za-z0-9\-]{10,}",
    "Private key block": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
    "Hard-coded secret": r"""(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*['"][^'"\s]{12,}['"]""",
}
PLACEHOLDERS = [
    (r"00\s?00\s?00\s?00", "phone number made of zeros"),
    (r"wa\.me/(?:33|212)?6?0{6,}", "WhatsApp link with a placeholder number"),
    (r"(?i)lorem ipsum", "lorem ipsum text"),
    (r"(?i)@example\.(?:com|ma|fr)|example\.com", "example.com address"),
    (r"(?i)\bTODO\b|\bFIXME\b", "TODO / FIXME left in the page"),
    (r"(?i)à remplacer|to be replaced|\bcontenu provisoire\b", "text marked as a placeholder"),
]
PRIVACY_WORDS = r"(?i)confidentialit|privacy|vie priv[ée]e|donn[ée]es personnelles|09-08|politique de protection|سياسة الخصوصية"
LEGAL_WORDS = r"(?i)mentions l[ée]gales|conditions g[ée]n[ée]rales|\bCGU\b|\bCGV\b|terms of (?:use|service)|legal notice|الشروط"
CONSENT_WORDS = r"(?i)cookie|consentement|consent|tarteaucitron|cookiebot|axeptio|didomi|onetrust"
SPAM_WORDS = r"(?i)honeypot|recaptcha|hcaptcha|turnstile|friendlycaptcha|name=\"(?:_gotcha|website|url_hp|bot-field)\"|netlify-honeypot"


class Page(HTMLParser):
    """Collects what the checks need from one HTML document."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_lang = None
        self.title = ""
        self._in_title = False
        self.metas = {}
        self.links = []          # (rel, href)
        self.imgs = []           # attrs dict
        self.scripts = []        # attrs dict
        self.head_blocking = 0
        self._in_head = False
        self.anchors = []        # (href, text)
        self._a = None
        self.ids = set()
        self.forms = 0
        self.inputs = []         # attrs dict, tag
        self.buttons = []        # text
        self._btn = None
        self.h1 = 0
        self.text = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if "id" in a:
            self.ids.add(a["id"])
        if "name" in a and tag == "a":
            self.ids.add(a["name"])
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "head":
            self._in_head = True
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.metas[key] = a.get("content", "")
        elif tag == "link":
            self.links.append((a.get("rel", "").lower(), a.get("href", "")))
        elif tag == "img":
            self.imgs.append(a)
        elif tag == "script":
            self.scripts.append(a)
            self._skip += 1
            if self._in_head and a.get("src") and "defer" not in a and "async" not in a \
                    and a.get("type") != "module":
                self.head_blocking += 1
        elif tag == "style":
            self._skip += 1
        elif tag == "a":
            self._a = [a.get("href", ""), ""]
        elif tag == "form":
            self.forms += 1
        elif tag in ("input", "textarea", "select"):
            self.inputs.append((tag, a))
        elif tag == "button":
            # a button named by aria-label / title is labelled even with no text
            self._btn = None if (a.get("aria-label") or a.get("title") or a.get("aria-labelledby")) else ""
        elif tag == "h1":
            self.h1 += 1

    def handle_endtag(self, tag):
        if tag == "head":
            self._in_head = False
        elif tag == "title":
            self._in_title = False
        elif tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag == "a" and self._a is not None:
            self.anchors.append((self._a[0], self._a[1].strip()))
            self._a = None
        elif tag == "button" and self._btn is not None:
            self.buttons.append(self._btn.strip())
            self._btn = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._skip:
            return
        if self._a is not None:
            self._a[1] += data
        if self._btn is not None:
            self._btn += data
        self.text.append(data)


# ---------------------------------------------------------------- loading

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "site-launch-checklist/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl(), r.read()
    except urllib.error.HTTPError as e:
        return e.code, url, e.read() if hasattr(e, "read") else b""
    except Exception as e:  # network refused, DNS, TLS
        return None, url, str(e).encode()


def load(target):
    """Returns a dict describing the site, whatever the input kind."""
    site = {"kind": None, "pages": {}, "files": {}, "sizes": {}, "url": None,
            "robots": None, "sitemap": None, "has_404": None, "http_redirects": None, "notes": []}
    if re.match(r"https?://", target):
        site["kind"] = "url"
        site["url"] = target
        status, final, body = fetch(target)
        if status is None:
            sys.exit(f"Could not fetch {target}: {body.decode(errors='ignore')}")
        site["pages"][final] = body.decode("utf-8", errors="ignore")
        site["final_url"] = final
        base = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final))
        s, _, b = fetch(base + "/robots.txt")
        site["robots"] = b.decode(errors="ignore") if s == 200 else None
        s, _, b = fetch(base + "/sitemap.xml")
        site["sitemap"] = b.decode(errors="ignore") if s == 200 and b"<urlset" in b or b"<sitemapindex" in b else None
        s, _, b = fetch(base + "/page-qui-nexiste-pas-404-check")
        site["has_404"] = (s == 404, s, len(b))
        if final.startswith("https://"):
            s, f2, _ = fetch("http://" + final[len("https://"):])
            site["http_redirects"] = bool(f2 and f2.startswith("https://")) if s else None
        return site

    path = os.path.abspath(target)
    root = path if os.path.isdir(path) else os.path.dirname(path)
    site["kind"] = "folder" if os.path.isdir(path) else "file"
    site["root"] = root
    html_files = []
    if os.path.isdir(path):
        for d, dirs, files in os.walk(path):
            dirs[:] = [x for x in dirs if x not in ("node_modules", ".git", "lib", "vendor", "dist-cache")]
            for f in files:
                html_files.append(os.path.join(d, f)) if f.endswith((".html", ".htm")) else None
    else:
        html_files = [path]
    for f in html_files:
        with open(f, encoding="utf-8", errors="ignore") as fh:
            site["pages"][os.path.relpath(f, root)] = fh.read()
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("node_modules", ".git")]
        for f in files:
            p = os.path.join(d, f)
            site["sizes"][os.path.relpath(p, root)] = os.path.getsize(p)
            if f.endswith((".js", ".mjs", ".css")) and os.path.getsize(p) < 3_000_000:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    site["files"][os.path.relpath(p, root)] = fh.read()
    rp = os.path.join(root, "robots.txt")
    site["robots"] = open(rp, encoding="utf-8").read() if os.path.exists(rp) else None
    sp = os.path.join(root, "sitemap.xml")
    site["sitemap"] = open(sp, encoding="utf-8").read() if os.path.exists(sp) else None
    site["has_404"] = os.path.exists(os.path.join(root, "404.html"))
    return site


# ---------------------------------------------------------------- checks

def R(num, cat, name, status, detail, fix=""):
    return {"n": num, "category": cat, "check": name, "status": status, "detail": detail, "fix": fix}


def kb(n):
    return f"{n / 1024:.0f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


def audit(site):
    parsed = {}
    for name, html in site["pages"].items():
        p = Page()
        try:
            p.feed(html)
        except Exception as e:  # malformed html should not stop the audit
            site["notes"].append(f"{name}: HTML parse problem ({e})")
        parsed[name] = p
    all_html = "\n".join(site["pages"].values())
    all_code = all_html + "\n" + "\n".join(site["files"].values())
    all_text = " ".join(" ".join(p.text) for p in parsed.values())
    anchors = [(n, h, t) for n, p in parsed.items() for h, t in p.anchors]
    main = next(iter(parsed.values())) if parsed else Page()
    # the index page is the main one when there is one
    for n, p in parsed.items():
        if os.path.basename(n) in ("index.html", "index.htm") or site["kind"] == "url":
            main = p
            break
    out = []

    # 1 privacy policy
    priv_links = [h for _, h, t in anchors if re.search(PRIVACY_WORDS, t + " " + h)]
    priv_pages = [n for n in site["pages"] if re.search(r"(?i)confidential|privacy|vie-privee|donnees", n)]
    if priv_links or priv_pages:
        out.append(R(1, "Légal", "Politique de confidentialité (loi 09-08 / RGPD)", "PASS",
                     f"found: {', '.join((priv_pages + priv_links)[:3])}"))
    elif re.search(PRIVACY_WORDS, all_text):
        out.append(R(1, "Légal", "Politique de confidentialité (loi 09-08 / RGPD)", "WARN",
                     "privacy text is mentioned but no page or link to it was found",
                     "Give the policy its own page and link it from the footer."))
    else:
        out.append(R(1, "Légal", "Politique de confidentialité (loi 09-08 / RGPD)", "FAIL",
                     "no privacy policy page or link",
                     "Add a page: who collects data, which data, why, how long, rights of access/rectification "
                     "(loi 09-08), CNDP declaration number, contact. Link it in the footer and under every form."))

    # 2 terms / legal notice
    legal = [h for _, h, t in anchors if re.search(LEGAL_WORDS, t + " " + h)]
    legal_pages = [n for n in site["pages"] if re.search(r"(?i)mentions|cgu|cgv|conditions|terms|legal", n)]
    if legal or legal_pages:
        out.append(R(2, "Légal", "Mentions légales / CGU", "PASS", f"found: {', '.join((legal_pages + legal)[:3])}"))
    else:
        out.append(R(2, "Légal", "Mentions légales / CGU", "FAIL", "no legal notice or terms page",
                     "Add a page with the legal name, ICE / RC, address, contact, host, and the terms of use. "
                     "Link it in the footer."))

    # 3 secrets in client code
    leaks = []
    for label, rx in SECRET_PATTERNS.items():
        for m in re.finditer(rx, all_code):
            s = m.group(0)
            leaks.append(f"{label}: {s[:6]}…")
    if leaks:
        out.append(R(3, "Sécurité", "Aucune clé secrète dans le code du navigateur", "FAIL",
                     "; ".join(sorted(set(leaks))[:5]),
                     "Move the key to a server or serverless function, read it from an environment variable, "
                     "and revoke the exposed key now: anyone can read it with F12."))
    else:
        out.append(R(3, "Sécurité", "Aucune clé secrète dans le code du navigateur", "PASS",
                     "no key-like string in the HTML, JS or CSS"))

    # 4 HTTPS
    mixed = sorted(set(re.findall(r"""(?:src|href|action)\s*=\s*["'](http://[^"']+)""", all_html)))
    mixed = [m for m in mixed if not re.match(r"http://(?:localhost|127\.)", m)]
    if site["kind"] == "url":
        if not site["final_url"].startswith("https://"):
            out.append(R(4, "Sécurité", "HTTPS partout", "FAIL", "the site is served over http",
                         "Turn on a free certificate (Let's Encrypt, or the host's option) and redirect http to https."))
        elif mixed:
            out.append(R(4, "Sécurité", "HTTPS partout", "WARN", f"mixed content: {', '.join(mixed[:3])}",
                         "Load every resource over https."))
        elif site["http_redirects"] is False:
            out.append(R(4, "Sécurité", "HTTPS partout", "WARN", "http:// does not redirect to https://",
                         "Add a 301 redirect from http to https."))
        else:
            out.append(R(4, "Sécurité", "HTTPS partout", "PASS", "served over https"))
    else:
        if mixed:
            out.append(R(4, "Sécurité", "HTTPS partout", "WARN", f"http:// resources: {', '.join(mixed[:3])}",
                         "Use https:// for every resource, or the browser will block them."))
        else:
            out.append(R(4, "Sécurité", "HTTPS partout", "MANUAL",
                         "no http:// resource in the files; HTTPS itself depends on the host",
                         "After deploying, check the padlock and that http:// redirects to https://."))

    # 5 cookie consent
    found_trackers = [k for k, rx in TRACKERS.items() if re.search(rx, all_code)]
    consent = re.search(CONSENT_WORDS, all_html)
    if not found_trackers:
        out.append(R(5, "Légal", "Bannière cookies (CNDP / RGPD)", "N/A",
                     "no advertising or tracking script found, so no consent banner is required for them"))
    elif consent:
        out.append(R(5, "Légal", "Bannière cookies (CNDP / RGPD)", "MANUAL",
                     f"trackers: {', '.join(found_trackers)}; a consent mention exists",
                     "Check that the trackers load only after the visitor accepts, and that refusing is as easy as accepting."))
    else:
        out.append(R(5, "Légal", "Bannière cookies (CNDP / RGPD)", "FAIL",
                     f"trackers without consent: {', '.join(found_trackers)}",
                     "Add a consent banner (Accepter / Refuser / Personnaliser) and load the trackers only after consent."))

    # 6 title + description
    title = re.sub(r"\s+", " ", main.title).strip()
    desc = main.metas.get("description", "").strip()
    probs = []
    if not title:
        probs.append("no <title>")
    elif not 10 <= len(title) <= 65:
        probs.append(f"title is {len(title)} characters (aim for 30-60)")
    if not desc:
        probs.append("no meta description")
    elif not 50 <= len(desc) <= 165:
        probs.append(f"description is {len(desc)} characters (aim for 120-160)")
    if re.search(r"(?i)untitled|document|nouvelle version|new version|test|draft|copie", title):
        probs.append(f"title looks temporary: “{title}”")
    status = "PASS" if not probs else ("FAIL" if not title or not desc else "WARN")
    out.append(R(6, "SEO", "Title et meta description", status,
                 "; ".join(probs) if probs else f"“{title}” / {len(desc)} chars",
                 "One unique title per page (brand + what you offer + city), and a description that makes people click."))

    # 7 Open Graph
    og_need = ["og:title", "og:description", "og:image"]
    og_missing = [k for k in og_need if not main.metas.get(k)]
    tw = main.metas.get("twitter:card")
    if not og_missing:
        img = main.metas["og:image"]
        st = "PASS" if img.startswith("http") else "WARN"
        out.append(R(7, "SEO", "Image et balises Open Graph (aperçu WhatsApp / Facebook)", st,
                     f"og:image = {img}" + ("" if tw else "; no twitter:card"),
                     "" if st == "PASS" else "og:image must be an absolute https:// URL (1200×630 px)."))
    else:
        out.append(R(7, "SEO", "Image et balises Open Graph (aperçu WhatsApp / Facebook)", "FAIL",
                     f"missing: {', '.join(og_missing)}",
                     "Add og:title, og:description, og:image (absolute URL, 1200×630) and twitter:card=summary_large_image."))

    # 8 favicon, lang, canonical
    probs = []
    if not any("icon" in rel for rel, _ in main.links):
        probs.append("no favicon")
    if not main.html_lang:
        probs.append("no lang on <html>")
    if site["kind"] != "file" and not any(rel == "canonical" for rel, _ in main.links):
        probs.append("no canonical link")
    out.append(R(8, "SEO", "Favicon, langue, URL canonique", "PASS" if not probs else "WARN",
                 "; ".join(probs) if probs else f"lang={main.html_lang}",
                 "Add <link rel=icon>, <html lang=fr>, and <link rel=canonical> once the domain is known; "
                 "for a bilingual site add hreflang links."))

    # 9 robots + sitemap
    probs = []
    if not site["robots"]:
        probs.append("no robots.txt")
    elif re.search(r"(?im)^\s*Disallow:\s*/\s*$", site["robots"]):
        probs.append("robots.txt blocks the whole site (Disallow: /)")
    elif "sitemap" not in site["robots"].lower():
        probs.append("robots.txt does not point to the sitemap")
    if not site["sitemap"]:
        probs.append("no sitemap.xml")
    out.append(R(9, "SEO", "robots.txt et sitemap.xml", "PASS" if not probs else
                 ("FAIL" if "blocks" in " ".join(probs) else "WARN" if site["kind"] == "url" else "MANUAL"),
                 "; ".join(probs) if probs else "both present",
                 "Create both at the root, then submit the sitemap in Google Search Console."))

    # 10 alt text
    # 1x1 tracking pixels are not content images
    content_imgs = [i for p in parsed.values() for i in p.imgs
                    if not (i.get("width") == "1" or i.get("height") == "1" or re.search(r"facebook\.com/tr|/collect\?", i.get("src", "")))]
    no_alt = [i.get("src", "?") for i in content_imgs if "alt" not in i]
    total_img = len(content_imgs)
    icon_links = [h for _, h, t in anchors if not t and h]
    unlabeled_btn = sum(1 for p in parsed.values() for b in p.buttons if not b)
    probs = []
    if no_alt:
        probs.append(f"{len(no_alt)}/{total_img} images without alt: {', '.join(no_alt[:3])}")
    if unlabeled_btn:
        probs.append(f"{unlabeled_btn} buttons with no text (check they have aria-label)")
    out.append(R(10, "Accessibilité", "Texte alternatif (alt) et libellés", "PASS" if not probs else
                 ("FAIL" if no_alt else "WARN"),
                 "; ".join(probs) if probs else (f"{total_img} images, all with alt" if total_img else "no <img> on the page; buttons are labelled"),
                 "Describe each meaningful image in alt; use alt=\"\" for decoration; give icon buttons an aria-label."))

    # 11 media weight
    if site["kind"] == "url":
        out.append(R(11, "Vitesse", "Images et vidéos compressées", "MANUAL",
                     "media sizes are not downloaded in URL mode",
                     "Run PageSpeed Insights and check the 'Properly size images' and 'Efficient formats' items."))
    else:
        big_img = [(f, s) for f, s in site["sizes"].items()
                   if re.search(r"\.(png|jpe?g|gif|webp|avif|svg)$", f, re.I) and s > 300 * 1024]
        old_fmt = [f for f, s in site["sizes"].items() if re.search(r"\.(png|jpe?g|gif)$", f, re.I) and s > 100 * 1024]
        vids = [(f, s) for f, s in site["sizes"].items() if re.search(r"\.(mp4|webm|mov)$", f, re.I)]
        vid_total = sum(s for _, s in vids)
        big_vid = [(f, s) for f, s in vids if s > 2 * 1024 * 1024]
        probs = []
        if big_img:
            probs.append("images over 300 KB: " + ", ".join(f"{f} ({kb(s)})" for f, s in big_img[:3]))
        if old_fmt:
            probs.append(f"{len(old_fmt)} PNG/JPG over 100 KB could be WebP/AVIF")
        if big_vid:
            probs.append("videos over 2 MB: " + ", ".join(f"{f} ({kb(s)})" for f, s in big_vid[:3]))
        if vid_total > 5 * 1024 * 1024:
            probs.append(f"all videos together weigh {kb(vid_total)}: load them only when visible")
        out.append(R(11, "Vitesse", "Images et vidéos compressées", "PASS" if not probs else "WARN",
                     "; ".join(probs) if probs else "no heavy media file",
                     "Compress with Squoosh (WebP/AVIF, ≤200 KB), videos ≤1-2 MB with ffmpeg, add loading=lazy and preload=none."))

    # 12 speed signals
    total = len(all_html.encode())
    js_total = sum(s for f, s in site["sizes"].items() if f.endswith((".js", ".mjs")))
    probs = []
    if main.head_blocking:
        probs.append(f"{main.head_blocking} script(s) in <head> block rendering (add defer)")
    lazy = sum(1 for p in parsed.values() for i in p.imgs if i.get("loading") == "lazy")
    if total_img > 4 and not lazy:
        probs.append("no image uses loading=lazy")
    if js_total > 500 * 1024:
        probs.append(f"{kb(js_total)} of JavaScript")
    if total > 300 * 1024:
        probs.append(f"HTML weighs {kb(total)}")
    out.append(R(12, "Vitesse", "Vitesse (PageSpeed Insights)", "WARN" if probs else "MANUAL",
                 "; ".join(probs) if probs else f"no blocking script found; HTML {kb(total)}"
                 + (f", JS {kb(js_total)}" if js_total else ""),
                 "Measure on pagespeed.web.dev, mobile tab: aim for green (90+) and LCP under 2.5 s."))

    # 13 contrast
    out.append(R(13, "Accessibilité", "Contraste des couleurs (4.5:1)", "MANUAL",
                 "contrast depends on the rendered colours",
                 "Check text/background pairs on webaim.org/resources/contrastchecker, or run Lighthouse > Accessibility."))

    # 14 responsive
    vp = main.metas.get("viewport", "")
    if not vp:
        out.append(R(14, "UX", "Site adapté au mobile", "FAIL", "no viewport meta tag",
                     "Add <meta name=viewport content=\"width=device-width, initial-scale=1\">."))
    elif re.search(r"user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\.0)?\b", vp):
        out.append(R(14, "UX", "Site adapté au mobile", "WARN", f"viewport blocks zoom: {vp}",
                     "Let people zoom: remove user-scalable=no and maximum-scale=1."))
    else:
        media = len(re.findall(r"@media", all_code))
        out.append(R(14, "UX", "Site adapté au mobile", "MANUAL" if media else "WARN",
                     f"viewport ok, {media} media queries",
                     "Open the site on a real phone: no sideways scroll, buttons at least 44 px, text at least 16 px."))

    # 15 404
    if site["kind"] == "url":
        ok, code, size = site["has_404"]
        out.append(R(15, "UX", "Page 404 personnalisée", "PASS" if ok and size > 500 else "WARN",
                     f"missing page answers {code} ({size} bytes)",
                     "Return a real 404 status with a branded page and a link home."))
    else:
        out.append(R(15, "UX", "Page 404 personnalisée", "PASS" if site["has_404"] else "FAIL",
                     "404.html found" if site["has_404"] else "no 404.html",
                     "Add 404.html with the brand, one sentence and a button back to the home page."))

    # 16 links + placeholders
    all_ids = set().union(*[p.ids for p in parsed.values()]) if parsed else set()
    broken = sorted({h for _, h, _ in anchors if h.startswith("#") and len(h) > 1 and h[1:] not in all_ids})
    dead = [h for _, h, _ in anchors if h in ("#", "", "javascript:void(0)")]
    local_missing = []
    if site["kind"] != "url":
        for n, h, _ in anchors:
            if h and not re.match(r"(?i)(https?:|mailto:|tel:|#|javascript:|data:|sms:|//)", h):
                p = os.path.normpath(os.path.join(site["root"], os.path.dirname(n), h.split("#")[0].split("?")[0]))
                if not os.path.exists(p):
                    local_missing.append(h)
    ph = []
    for rx, label in PLACEHOLDERS:
        m = re.search(rx, all_html)
        if m:
            ph.append(f"{label} (“{m.group(0)[:40]}”)")
    probs = []
    if broken:
        probs.append("anchors with no target: " + ", ".join(broken[:5]))
    if local_missing:
        probs.append("links to missing files: " + ", ".join(sorted(set(local_missing))[:5]))
    if dead:
        probs.append(f"{len(dead)} link(s) with href=\"#\"")
    if ph:
        probs.append("placeholders: " + "; ".join(ph))
    ext = sorted({h for _, h, _ in anchors if h.startswith("http")})
    out.append(R(16, "UX", "Liens qui marchent, pas de contenu provisoire", "FAIL" if broken or local_missing or ph
                 else "WARN" if dead else "PASS",
                 "; ".join(probs) if probs else "internal links resolve"
                 + (f"; {len(ext)} external links to click once by hand" if ext else ""),
                 "Fix each link, replace every placeholder (phone, e-mail, WhatsApp) with the real one, "
                 "and check external links with validator.w3.org/checklink."))

    # 17 form validation
    fields = [(t, a) for p in parsed.values() for t, a in p.inputs
              if a.get("type") not in ("hidden", "submit", "button", "radio", "checkbox", "range")]
    has_forms = sum(p.forms for p in parsed.values()) or fields
    if not has_forms:
        out.append(R(17, "Sécurité", "Validation des formulaires", "N/A", "no form on the site"))
    else:
        req = [a for _, a in fields if "required" in a]
        email_typed = [a for _, a in fields if a.get("type") == "email"]
        email_like = [a for _, a in fields if re.search(r"(?i)mail", a.get("name", "") + a.get("id", ""))]
        probs = []
        if not req:
            probs.append("no field is marked required")
        if email_like and not email_typed:
            probs.append("e-mail field is not type=email")
        autoc = [a for _, a in fields if "autocomplete" in a]
        if not autoc:
            probs.append("no autocomplete attributes")
        out.append(R(17, "Sécurité", "Validation des formulaires", "WARN" if probs else "MANUAL",
                     ("; ".join(probs) + "; " if probs else "") + "server-side checks cannot be seen from here",
                     "Mark required fields, use type=email/tel, and validate again on the server: "
                     "the browser check can be bypassed in 2 clicks."))

    # 18 anti-spam
    if not has_forms:
        out.append(R(18, "Sécurité", "Anti-spam sur les formulaires", "N/A", "no form on the site"))
    elif re.search(SPAM_WORDS, all_html):
        out.append(R(18, "Sécurité", "Anti-spam sur les formulaires", "PASS", "honeypot or captcha found"))
    else:
        out.append(R(18, "Sécurité", "Anti-spam sur les formulaires", "WARN", "no honeypot or captcha found",
                     "Add a hidden honeypot field, or Cloudflare Turnstile, plus rate limiting on the server."))

    # 19 analytics
    priv = [k for k, rx in PRIVACY_ANALYTICS.items() if re.search(rx, all_code)]
    if priv:
        out.append(R(19, "Mesure", "Analytics installé", "PASS", f"{', '.join(priv)} (no cookie banner needed)"))
    elif found_trackers:
        out.append(R(19, "Mesure", "Analytics installé", "PASS",
                     f"{', '.join(found_trackers)} (needs consent, see check 5)"))
    else:
        out.append(R(19, "Mesure", "Analytics installé", "FAIL", "no analytics script",
                     "Add Plausible or Umami (no cookies, no banner needed) to see visits, sources and pages, "
                     "and track the main button as a goal."))

    # 20 one main call to action
    labels = [re.sub(r"\s+", " ", t).strip() for _, h, t in anchors if t] + [b for p in parsed.values() for b in p.buttons if b]
    counts = {}
    for l in labels:
        if 2 < len(l) < 40:
            counts[l] = counts.get(l, 0) + 1
    top = sorted(counts.items(), key=lambda x: -x[1])[:4]
    out.append(R(20, "UX", "Un seul bouton principal par page", "MANUAL",
                 "most repeated labels: " + ", ".join(f"“{l}” ×{c}" for l, c in top) if top else "no buttons found",
                 "One action per page, same words everywhere (e.g. “Démarrer un projet”), "
                 "visible without scrolling on mobile."))

    # extra notes
    if main.h1 != 1:
        site["notes"].append(f"main page has {main.h1} <h1> (one is best)")
    return out


# ---------------------------------------------------------------- report

def report(target, site, rows):
    score = {s: sum(1 for r in rows if r["status"] == s) for s in ICON}
    done = score["PASS"] + score["N/A"]
    lines = [f"# Audit avant lancement : {target}", "",
             f"**{done}/20 OK** · {ICON['FAIL']} {score['FAIL']} à corriger · {ICON['WARN']} {score['WARN']} à revoir · "
             f"{ICON['MANUAL']} {score['MANUAL']} à vérifier à la main", "",
             "| # | Catégorie | Point | Statut | Constat |", "|---|---|---|---|---|"]
    for r in rows:
        d = r["detail"].replace("|", "\\|")
        lines.append(f"| {r['n']} | {r['category']} | {r['check']} | {ICON[r['status']]} | {d} |")
    todo = [r for r in rows if r["status"] in ("FAIL", "WARN", "MANUAL") and r["fix"]]
    if todo:
        lines += ["", "## À faire", ""]
        for st in ("FAIL", "WARN", "MANUAL"):
            for r in todo:
                if r["status"] == st:
                    lines.append(f"- {ICON[st]} **{r['n']}. {r['check']}** : {r['fix']}")
    if site["notes"]:
        lines += ["", "## Notes", ""] + [f"- {n}" for n in site["notes"]]
    lines += ["", f"_{ICON['PASS']} fait · {ICON['WARN']} partiel · {ICON['FAIL']} manquant · "
              f"{ICON['MANUAL']} à vérifier dans un navigateur · {ICON['N/A']} ne s'applique pas_"]
    return "\n".join(lines)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    target = args[0]
    site = load(target)
    if not site["pages"]:
        sys.exit(f"No HTML page found in {target}")
    rows = audit(site)
    if "--json" in sys.argv:
        print(json.dumps({"target": target, "results": rows, "notes": site["notes"]}, ensure_ascii=False, indent=2))
    else:
        print(report(target, site, rows))


if __name__ == "__main__":
    main()
