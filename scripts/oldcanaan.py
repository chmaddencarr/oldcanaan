#!/usr/bin/env python3
"""Parse, check, and generate Old Canaan entry pages.

The site is hand-written HTML. Entries published on the current template
(the expanded page used since the later archive) can be reproduced from
structured data. Older entries are still indexed; new entries are rendered
with the current template only.
"""

from __future__ import annotations

import datetime as dt
import html as html_lib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = ROOT / "scripts" / "templates" / "entry.html"
CONTENT_DIR = ROOT / "content" / "entries"
INDEX_PATH = ROOT / "content" / "index.json"
SITE = "https://oldcanaan.com"
REFERENCE_PAGE = ROOT / "interior" / "wood-stove-hearths.html"

CATEGORIES = {
    "stone-gravel": "Stone & Gravel",
    "wood-exteriors": "Wood Exteriors",
    "metal-details": "Metal Details",
    "paints-finishes": "Paints & Finishes",
    "landscape": "Landscape",
    "roofing": "Roofing",
    "interior": "Interior",
}

# Names as published on /suppliers/. Matching is case-sensitive on purpose.
SUPPLIERS = [
    "Ring's End",
    "Portland Brownstone Quarry",
    "Swenson Granite",
    "Carlisle Wide Plank Floors",
    "Architectural Components Group",
    "E.G. Washburne & Co.",
    "E.G. Washburne",
    "Robinson Iron",
    "Rocky Mountain Hardware",
    "Vermont Structural Slate",
    "Camara Slate",
    "Fine Paints of Europe",
    "Allback",
    "Keim Mineral Paints",
    "Keim",
    "Cathedral Stone Products",
    "Cathedral Stone",
    "Native Plant Trust",
    "Broken Arrow Nursery",
    "Cummins Nursery",
]

SECTION_LABELS = {
    "character": "The Character",
    "whatItIs": "What It Is",
    "howItBehaves": "How It Behaves",
    "whyItsRight": "Why It's Right",
    "howToGetIt": "How To Get It",
}

ARTICLE_RE = re.compile(r'  <article class="article-body">.*?</article>', re.S)
FAQ_RE = re.compile(r'  <section class="faq-section">.*?</section>', re.S)
RELATED_RE = re.compile(
    r'  <section style="max-width:calc\(680px \+ \(clamp\(1\.5rem,5vw,5rem\) \* 2\)\);margin:0 auto;padding:0 clamp\(1\.5rem,5vw,5rem\) 4rem;">.*?</section>',
    re.S,
)
NAV_RE = re.compile(r'  <div class="article-footer-nav">.*?</div>\s*</div>', re.S)

CAT_STYLE = (
    "font-family:'Playfair Display',Georgia,serif;font-size:0.58rem;"
    "letter-spacing:0.2em;text-transform:uppercase;color:#7A5C3C;"
    "display:block;margin-bottom:0.4rem;"
)
TITLE_STYLE = (
    "font-family:'EB Garamond',Georgia,serif;font-size:1rem;color:#1A1814;font-style:italic;"
)
RELATED_LABEL_STYLE = (
    "font-family:'Playfair Display',Georgia,serif;font-size:0.6rem;"
    "letter-spacing:0.22em;text-transform:uppercase;color:#A89F94;"
    "display:block;margin-bottom:1.5rem;"
)

WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12,
    "sixteen": 16, "eighteen": 18, "twenty": 20, "twenty-four": 24,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "hundred": 100,
}


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;")


def unescape(text: str) -> str:
    return html_lib.unescape(text).strip()


def load_template() -> str:
    if not TEMPLATE_PATH.exists():
        raise SystemExit(f"Missing entry template at {TEMPLATE_PATH}. Run freeze_template().")
    return TEMPLATE_PATH.read_text(encoding="utf-8")


def fill(template: str, mapping: dict[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in mapping:
            raise KeyError(f"template token @@{key}@@ has no value")
        return mapping[key]

    rendered = re.sub(r"@@([A-Z0-9_]+)@@", repl, template)
    leftover = re.findall(r"@@[A-Z0-9_]+@@", rendered)
    if leftover:
        raise SystemExit(f"unfilled template tokens: {leftover}")
    return rendered


def json_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def article_json(entry: dict) -> str:
    lines = [
        "  {",
        '  "@context": "https://schema.org",',
        '  "@type": "Article",',
        f'  "headline": {json_string(entry["docTitle"])},',
        f'  "description": {json_string(entry["description"])},',
        f'  "image": {json_string(entry["imageUrl"])},',
        '  "author": {',
        '    "@type": "Person",',
        '    "name": "Chris Carr",',
        '    "url": "https://oldcanaan.com/about/"',
        "  },",
        '  "publisher": {',
        '    "@type": "Organization",',
        '    "name": "Old Canaan Building Materials",',
        '    "url": "https://oldcanaan.com"',
        "  },",
        f'  "datePublished": {json_string(entry["publishDate"])},',
        f'  "dateModified": {json_string(entry["dateModified"])},',
        '  "mainEntityOfPage": {',
        '    "@type": "WebPage",',
        f'    "@id": {json_string(entry["url"])}',
        "  }",
        "}",
    ]
    return "\n".join(lines)


def faq_json(faqs: list[dict]) -> str:
    lines = [
        "  {",
        '  "@context": "https://schema.org",',
        '  "@type": "FAQPage",',
        '  "mainEntity": [',
    ]
    blocks = []
    for faq in faqs:
        block = "\n".join([
            "    {",
            '      "@type": "Question",',
            f'      "name": {json_string(faq["question"])},',
            '      "acceptedAnswer": {',
            '        "@type": "Answer",',
            f'        "text": {json_string(faq["answer"])}',
            "      }",
            "    }",
        ])
        blocks.append(block)
    lines.append(",\n".join(blocks))
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines)


def render_article(entry: dict) -> str:
    lines = ['  <article class="article-body">']
    opening = entry["opening"]
    if isinstance(opening, str):
        opening = [opening]
    for index, paragraph in enumerate(opening):
        if index == 0:
            lines.append(f'    <p class="opening">{esc(paragraph)}</p>')
        else:
            lines.append(f"    <p>{esc(paragraph)}</p>")
    for section in entry["sections"]:
        lines.append("")
        lines.append('    <div class="article-section">')
        lines.append('      <div class="article-section-rule"></div>')
        lines.append(f'      <span class="article-section-label">{esc(section["label"])}</span>')
        lines.append("    </div>")
        for paragraph in section["paragraphs"]:
            lines.append(f"    <p>{esc(paragraph)}</p>")
    lines.append("")
    lines.append("    <!-- THE STANDARD -->")
    lines.append('    <div class="standard-callout">')
    lines.append('      <span class="standard-callout-label">The Old Canaan Standard</span>')
    lines.append(f'      <p>{esc(entry["standard"])}</p>')
    lines.append("    </div>")
    lines.append("")
    lines.append("    <!-- SUGGEST INLINE -->")
    lines.append('    <div class="suggest-inline">')
    lines.append("      <p>Something missing from the archive?</p>")
    lines.append(
        '      <a href="#" onclick="document.getElementById(\'suggest-modal\').classList.add(\'open\'); return false;">Suggest a material →</a>'
    )
    lines.append("    </div>")
    lines.append("")
    lines.append("  </article>")
    return "\n".join(lines)


def render_faq(faqs: list[dict]) -> str:
    lines = [
        '  <section class="faq-section">',
        '    <div class="faq-rule"></div>',
        '    <span class="faq-section-label">Common Questions</span>',
    ]
    for faq in faqs:
        lines.append('    <div class="faq-item">')
        lines.append(f'      <p class="faq-q">{esc(faq["question"])}</p>')
        lines.append(f'      <p class="faq-a">{esc(faq["answer"])}</p>')
        lines.append("    </div>")
    lines.append("  </section>")
    return "\n".join(lines)


def render_related(related: list[dict]) -> str:
    lines = [
        '  <section style="max-width:calc(680px + (clamp(1.5rem,5vw,5rem) * 2));margin:0 auto;padding:0 clamp(1.5rem,5vw,5rem) 4rem;">',
        '    <div style="width:100%;height:1px;background:#C8BFB0;margin-bottom:2rem;"></div>',
        f'    <span style="{RELATED_LABEL_STYLE}">Related Entries</span>',
        '    <div style="display:flex;gap:2rem;flex-wrap:wrap;">',
    ]
    for item in related:
        lines.append(f'      <a href="{item["href"]}" style="flex:1;min-width:160px;text-decoration:none;">')
        lines.append(f'        <span style="{CAT_STYLE}">{esc(item["category"])}</span>')
        lines.append(f'        <span style="{TITLE_STYLE}">{esc(item["title"])}</span>')
        lines.append("      </a>")
    lines.append("    </div>")
    lines.append("  </section>")
    return "\n".join(lines)


def render_nav(previous: dict, nxt: dict) -> str:
    return "\n".join([
        '  <div class="article-footer-nav">',
        f'    <a href="{previous["href"]}">← {esc(previous["title"])}</a>',
        '    <div class="next">',
        '      <span class="article-footer-nav next-label">Next Entry</span>',
        f'      <a href="{nxt["href"]}" class="next-title">{esc(nxt["title"])} →</a>',
        "    </div>",
        "  </div>",
    ])


def mapping_for(entry: dict) -> dict[str, str]:
    photo = entry["photo"]
    return {
        "DOC_TITLE": esc(entry["docTitle"]),
        "DESCRIPTION": esc(entry["description"]),
        "CANONICAL": entry["url"],
        "IMAGE_URL": entry["imageUrl"],
        "CATEGORY": esc(entry["categoryLabel"]),
        "ENTRY_LABEL": f"Entry {int(entry['number']):03d}",
        "TITLE": esc(entry["title"]),
        "SUBTITLE": esc(entry["subtitle"]),
        "PHOTO_SRC": photo["src"],
        "PHOTO_ALT": esc(photo["alt"]),
        "CAPTION": esc(photo["caption"]),
        "ARTICLE_JSON": article_json(entry),
        "FAQ_JSON": faq_json(entry["faqs"]),
        "ARTICLE": render_article(entry),
        "FAQ": render_faq(entry["faqs"]),
        "RELATED": render_related(entry["related"]),
        "NAV": render_nav(entry["previous"], entry["next"]),
    }


def render_entry(entry: dict, template: str | None = None) -> str:
    return fill(template or load_template(), mapping_for(entry))


def _ld_blocks(page: str) -> list[dict]:
    blocks = []
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        try:
            blocks.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return blocks


def _meta(page: str, name: str) -> str:
    match = re.search(rf'<meta name="{name}" content="(.*?)"', page)
    return unescape(match.group(1)) if match else ""


def _prop(page: str, name: str) -> str:
    match = re.search(rf'<meta property="{name}" content="(.*?)"', page)
    return unescape(match.group(1)) if match else ""


def parse_entry(page: str, rel: str) -> dict:
    """Read an entry page into the structured record the generator uses."""
    title_match = re.search(r'<h2 class="article-title">(.*?)</h2>', page, re.S)
    if not title_match:
        raise ValueError(f"{rel} has no article title")
    doc_title = unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1))
    number_match = re.search(r'class="specimen-number">\s*Entry\s+(\d+)\s*<', page)
    if not number_match:
        raise ValueError(f"{rel} has no entry number")
    category = rel.split("/")[0]
    label_match = re.search(r'class="breadcrumb-current">(.*?)</span>', page, re.S)
    category_label = unescape(label_match.group(1)) if label_match else CATEGORIES.get(category, category)

    article = ARTICLE_RE.search(page)
    if not article:
        raise ValueError(f"{rel} has no article body")
    body = article.group(0)
    opening = [unescape(p) for p in re.findall(r'<p class="opening">(.*?)</p>', body, re.S)]
    labels = [unescape(p) for p in re.findall(r'class="article-section-label">(.*?)</span>', body, re.S)]
    pieces = re.split(r'<span class="article-section-label">.*?</span>\s*</div>', body, flags=re.S)
    sections = []
    for label, piece in zip(labels, pieces[1:]):
        piece = piece.split("<!-- THE STANDARD -->")[0]
        paragraphs = [unescape(p) for p in re.findall(r"<p>(.*?)</p>", piece, re.S)]
        sections.append({"label": label, "paragraphs": paragraphs})
    standard_match = re.search(r'class="standard-callout">.*?<p>(.*?)</p>', body, re.S)
    standard = unescape(standard_match.group(1)) if standard_match else ""

    faqs = [
        {"question": unescape(q), "answer": unescape(a)}
        for q, a in zip(
            re.findall(r'class="faq-q">(.*?)</p>', page, re.S),
            re.findall(r'class="faq-a">(.*?)</p>', page, re.S),
        )
    ]

    related = []
    related_match = RELATED_RE.search(page)
    if related_match:
        for href, cat, rel_title in re.findall(
            r'<a href="([^"]+)"[^>]*>\s*<span[^>]*>(.*?)</span>\s*<span[^>]*>(.*?)</span>',
            related_match.group(0),
            re.S,
        ):
            related.append({
                "href": href,
                "category": unescape(cat),
                "title": unescape(rel_title),
            })

    previous = None
    nxt = None
    nav_match = NAV_RE.search(page)
    if nav_match:
        nav_html = nav_match.group(0)
        prev_match = re.search(r'<a href="([^"]+)">← (.*?)</a>', nav_html)
        next_match = re.search(r'<a href="([^"]+)" class="next-title">(.*?) →</a>', nav_html)
        if prev_match:
            previous = {"href": prev_match.group(1), "title": unescape(prev_match.group(2))}
        if next_match:
            nxt = {"href": next_match.group(1), "title": unescape(next_match.group(2))}

    photo_src = ""
    photo_alt = ""
    caption = ""
    lead = re.search(r'<div class="article-lead">(.*?)</div>\s*<p class="article-lead-caption">(.*?)</p>', page, re.S)
    has_photo = False
    if lead:
        img = re.search(r'<img[^>]*src="([^"]+)"[^>]*alt="([^"]*)"', lead.group(1))
        if img:
            photo_src = img.group(1)
            photo_alt = unescape(img.group(2))
            has_photo = True
        caption = unescape(lead.group(2))

    canonical = ""
    canonical_match = re.search(r'<link rel="canonical" href="([^"]+)"', page)
    if canonical_match:
        canonical = canonical_match.group(1)
    else:
        canonical = f"{SITE}/{rel}"

    publish = ""
    modified = ""
    image_url = _prop(page, "og:image")
    for block in _ld_blocks(page):
        if block.get("@type") == "Article":
            publish = block.get("datePublished") or publish
            modified = block.get("dateModified") or modified
            if not image_url:
                image_url = block.get("image") or ""
    if not image_url and photo_src:
        image_url = photo_src if photo_src.startswith("http") else SITE + photo_src
    if photo_src and not image_url:
        image_url = SITE + photo_src

    plain = unescape(re.sub(r"<[^>]+>", " ", page))
    suppliers = []
    for name in SUPPLIERS:
        if name in plain and name not in suppliers:
            # Skip the short alias when the longer name is already recorded.
            longer = [other for other in suppliers if name in other or other in name]
            if any(name != other and name in other for other in suppliers):
                continue
            suppliers = [other for other in suppliers if other not in name]
            suppliers.append(name)

    slug = Path(rel).stem
    return {
        "number": int(number_match.group(1)),
        "title": unescape(title_match.group(1)),
        "archiveTitle": "",
        "navTitle": "",
        "slug": slug,
        "category": category,
        "categoryLabel": category_label,
        "publishDate": publish,
        "dateModified": modified or publish,
        "subtitle": unescape(re.search(r'class="article-subtitle">(.*?)</p>', page, re.S).group(1)),
        "description": _meta(page, "description"),
        "docTitle": doc_title,
        "url": canonical,
        "path": rel,
        "imageUrl": image_url,
        "photo": {
            "src": photo_src,
            "alt": photo_alt,
            "caption": caption,
        },
        "hasPhoto": has_photo,
        "opening": opening,
        "sections": sections,
        "standard": standard,
        "faqs": faqs,
        "related": related,
        "previous": previous,
        "next": nxt,
        "suppliers": suppliers,
    }


def style_fingerprint(page: str) -> str:
    match = re.search(r"<style>(.*?)</style>", page, re.S)
    import hashlib
    if not match:
        return ""
    return hashlib.md5(match.group(1).encode()).hexdigest()


def is_current_template(page: str, reference_fp: str) -> bool:
    return (
        style_fingerprint(page) == reference_fp
        and '<div class="article-lead">' in page
        and 'class="faq-section"' in page
    )


def stamp_template(page: str) -> str:
    page = ARTICLE_RE.sub("@@ARTICLE@@", page, count=1)
    page = FAQ_RE.sub("@@FAQ@@", page, count=1)
    page = RELATED_RE.sub("@@RELATED@@", page, count=1)
    page = NAV_RE.sub("@@NAV@@", page, count=1)
    page = _stamp_json(page)
    replacements = [
        (r"(<title>)(.*?)(</title>)", r"\1@@DOC_TITLE@@\3"),
        (r'(<meta name="description" content=")(.*?)(")', r"\1@@DESCRIPTION@@\3"),
        (r'(<link rel="canonical" href=")(.*?)(")', r"\1@@CANONICAL@@\3"),
        (r'(<meta property="og:title" content=")(.*?)(")', r"\1@@DOC_TITLE@@\3"),
        (r'(<meta property="og:description" content=")(.*?)(")', r"\1@@DESCRIPTION@@\3"),
        (r'(<meta property="og:url" content=")(.*?)(")', r"\1@@CANONICAL@@\3"),
        (r'(<meta property="og:image" content=")(.*?)(")', r"\1@@IMAGE_URL@@\3"),
        (r'(<meta name="twitter:title" content=")(.*?)(")', r"\1@@DOC_TITLE@@\3"),
        (r'(<meta name="twitter:description" content=")(.*?)(")', r"\1@@DESCRIPTION@@\3"),
        (r'(<meta name="twitter:image" content=")(.*?)(")', r"\1@@IMAGE_URL@@\3"),
        (r'(<span class="breadcrumb-current">)(.*?)(</span>)', r"\1@@CATEGORY@@\3"),
        (r'(<span class="specimen-category">)(.*?)(</span>)', r"\1@@CATEGORY@@\3"),
        (r'(<span class="specimen-number">)(.*?)(</span>)', r"\1@@ENTRY_LABEL@@\3"),
        (r'(<h2 class="article-title">)(.*?)(</h2>)', r"\1@@TITLE@@\3"),
        (r'(<p class="article-subtitle">)(.*?)(</p>)', r"\1@@SUBTITLE@@\3"),
        (
            r'(<img src=")(.*?)(" alt=")(.*?)(" style="width:100%;height:100%;object-fit:cover;" />)',
            r"\1@@PHOTO_SRC@@\3@@PHOTO_ALT@@\5",
        ),
        (r'(<p class="article-lead-caption">)(.*?)(</p>)', r"\1@@CAPTION@@\3"),
    ]
    for pattern, repl in replacements:
        page, count = re.subn(pattern, repl, page, count=1)
        if count != 1:
            raise SystemExit(f"template stamp missed pattern: {pattern}")
    return page


def _stamp_json(page: str) -> str:
    tokens = {"Article": "@@ARTICLE_JSON@@", "FAQPage": "@@FAQ_JSON@@"}
    needle = '<script type="application/ld+json">'
    out = []
    pos = 0
    while True:
        start = page.find(needle, pos)
        if start < 0:
            out.append(page[pos:])
            break
        out.append(page[pos:start])
        end = page.find("</script>", start)
        block = page[start:end]
        type_match = re.search(r'"@type": "([^"]+)"', block)
        token = tokens.get(type_match.group(1) if type_match else "")
        if token:
            out.append(needle + "\n" + token + "\n  ")
        else:
            out.append(page[start:end])
        pos = end
    return "".join(out)


def freeze_template() -> None:
    page = REFERENCE_PAGE.read_text(encoding="utf-8")
    entry = parse_entry(page, "interior/wood-stove-hearths.html")
    template = stamp_template(page)
    rendered = fill(template, mapping_for(entry))
    if rendered != page:
        _show_diff(page, rendered)
        raise SystemExit("freeze_template: reference page did not round-trip")
    TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TEMPLATE_PATH.write_text(template, encoding="utf-8")
    print(f"wrote {TEMPLATE_PATH.relative_to(ROOT)}")


def _show_diff(expected: str, actual: str) -> None:
    import difflib
    diff = difflib.unified_diff(
        expected.splitlines(),
        actual.splitlines(),
        fromfile="expected",
        tofile="actual",
        lineterm="",
    )
    sys.stdout.write("\n".join(list(diff)[:160]) + "\n")


def iter_entry_pages() -> list[Path]:
    pages = []
    for category in CATEGORIES:
        directory = ROOT / category
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.html")):
            pages.append(path)
    return pages


def load_archive_meta() -> dict[str, dict]:
    page = (ROOT / "archive" / "index.html").read_text(encoding="utf-8")
    found = {}
    for href, number, title in re.findall(
        r'<a href="([^"]+)" class="archive-entry"><span class="entry-num">(\d+)</span><span class="entry-title">(.*?)</span>',
        page,
    ):
        found[href] = {"number": int(number), "title": unescape(title)}
    return found


def extract_entries(write: bool = True) -> list[dict]:
    archive = load_archive_meta()
    entries = []
    for path in iter_entry_pages():
        rel = str(path.relative_to(ROOT))
        page = path.read_text(encoding="utf-8")
        if "article-title" not in page:
            continue
        entry = parse_entry(page, rel)
        meta = archive.get("/" + rel) or archive.get(entry["url"].replace(SITE, ""))
        if meta:
            entry["archiveTitle"] = meta["title"]
            if meta["number"] != entry["number"]:
                entry["archiveNumber"] = meta["number"]
        else:
            entry["archiveTitle"] = entry["title"]
        entries.append(entry)

    incoming: dict[str, str] = {}
    for entry in entries:
        nxt = entry.get("next") or {}
        prev = entry.get("previous") or {}
        if nxt.get("href", "").endswith(".html"):
            incoming[nxt["href"]] = nxt["title"]
        if prev.get("href", "").endswith(".html"):
            incoming.setdefault(prev["href"], prev["title"])
    for entry in entries:
        href = "/" + entry["path"]
        entry["navTitle"] = incoming.get(href) or entry["archiveTitle"] or entry["title"]

    entries.sort(key=lambda item: (item["publishDate"], item["path"]))
    if write:
        for entry in entries:
            dest = CONTENT_DIR / entry["category"] / f"{entry['slug']}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_index(entries)
        print(f"wrote {len(entries)} entries to {CONTENT_DIR.relative_to(ROOT)}")
    return entries


def index_record(entry: dict) -> dict:
    photo = entry.get("photo") or {}
    return {
        "number": entry["number"],
        "title": entry["title"],
        "archiveTitle": entry.get("archiveTitle") or entry["title"],
        "navTitle": entry.get("navTitle") or entry.get("archiveTitle") or entry["title"],
        "slug": entry["slug"],
        "category": entry["category"],
        "categoryLabel": entry.get("categoryLabel") or CATEGORIES.get(entry["category"], ""),
        "publishDate": entry["publishDate"],
        "photo": photo.get("src") or "",
        "hasPhoto": bool(entry.get("hasPhoto")),
        "url": entry["url"],
        "path": entry["path"],
    }


def write_index(entries: list[dict]) -> None:
    payload = {
        "count": len(entries),
        "entries": [index_record(entry) for entry in entries],
    }
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_index() -> list[dict]:
    if not INDEX_PATH.exists():
        raise SystemExit("content/index.json is missing. Run: python3 scripts/extract_entries.py")
    return json.loads(INDEX_PATH.read_text(encoding="utf-8"))["entries"]


def count_label(count: int, suffix: str = "") -> str:
    word = "entry" if count == 1 else "entries"
    return f"{count} {word}{suffix}"


def insert_archive_row(page: str, entry: dict) -> str:
    category = entry["category"]
    marker = f'id="{category}"'
    start = page.find(marker)
    if start < 0:
        raise SystemExit(f"archive has no category {category}")
    start = page.rfind('<div class="archive-category"', 0, start)
    nxt = page.find('<div class="archive-category"', start + 10)
    end = nxt if nxt > 0 else page.find("<footer", start)
    segment = page[start:end]
    close = segment.rfind("    </div>")
    if close < 0:
        raise SystemExit(f"could not find the end of the {category} archive list")
    row = (
        f'      <a href="/{category}/{entry["slug"]}.html" class="archive-entry">'
        f'<span class="entry-num">{int(entry["number"]):03d}</span>'
        f'<span class="entry-title">{esc(entry.get("archiveTitle") or entry["title"])}</span>'
        f'<span class="entry-arrow">→</span></a>\n'
    )
    count_match = re.search(r'archive-category-count">(\d+) entr', segment)
    if not count_match:
        raise SystemExit(f"could not read the {category} archive count")
    new_count = int(count_match.group(1)) + 1
    segment = segment[:close] + row + segment[close:]
    segment = re.sub(
        r'(<span class="archive-category-count">)\d+ entr(?:y|ies)',
        rf"\g<1>{count_label(new_count)}",
        segment,
        count=1,
    )
    return page[:start] + segment + page[end:]


def update_standard_count(page: str, category: str) -> str:
    pattern = re.compile(
        rf'(<span class="standard-category-count">)(\d+) (?:entry|entries)'
        rf'( in the archive · <a href="/archive/#{re.escape(category)}")'
    )
    match = pattern.search(page)
    if not match:
        raise SystemExit(f"standard page has no count for {category}")
    new_count = int(match.group(2)) + 1
    return pattern.sub(rf"\g<1>{count_label(new_count)}\3", page, count=1)


def update_home_count(page: str) -> str:
    match = re.search(r"Browse all (\d+) entries", page)
    if not match:
        raise SystemExit("home page is missing the archive count")
    new_count = int(match.group(1)) + 1
    return re.sub(r"Browse all \d+ entries", f"Browse all {new_count} entries", page, count=1)


def prepend_home_recent(page: str, entry: dict) -> str:
    item = (
        f'      <a href="/{entry["category"]}/{entry["slug"]}.html" class="recent-item">\n'
        f'        <span class="recent-cat">{esc(entry["categoryLabel"])}</span>\n'
        f'        <span class="recent-title">{esc(entry.get("archiveTitle") or entry["title"])}</span>\n'
        f'        <span class="recent-arrow">→</span>\n'
        f"      </a>\n"
    )
    marker = '<div class="recent-list">'
    start = page.find(marker)
    if start < 0:
        raise SystemExit("home page has no recent list")
    insert_at = start + len(marker) + 1
    page = page[:insert_at] + item + page[insert_at:]
    items = list(re.finditer(r'      <a href="[^"]+" class="recent-item">.*?</a>\n', page, re.S))
    if len(items) > 8:
        last = items[-1]
        page = page[:last.start()] + page[last.end():]
    return page


def update_sitemap(page: str, entry: dict) -> str:
    loc = entry["url"]
    if loc in page:
        return page
    line = f'  <url><loc>{loc}</loc><changefreq>monthly</changefreq><priority>0.9</priority></url>\n'
    if "</urlset>" not in page:
        raise SystemExit("sitemap.xml has no urlset close")
    return page.replace("</urlset>", line + "</urlset>", 1)


def retarget_next(page: str, href: str, title: str) -> str:
    pattern = re.compile(r'(<a href=")[^"]*(" class="next-title">).*?( →</a>)')

    def repl(match: re.Match[str]) -> str:
        return f"{match.group(1)}{href}{match.group(2)}{esc(title)}{match.group(3)}"

    updated, count = pattern.subn(repl, page, count=1)
    if count != 1:
        raise SystemExit("could not update the previous entry's next link")
    return updated


def _paragraphs(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    return [str(item).strip() for item in value if str(item).strip()]


def normalize_draft(draft: dict, index: list[dict]) -> dict:
    if draft.get("example") is True:
        raise SystemExit("This file is the example schema. Copy it to drafts/<slug>.json and remove \"example\".")
    category = draft.get("category", "")
    if category not in CATEGORIES:
        raise SystemExit(f"category must be one of: {', '.join(CATEGORIES)}")
    slug = draft.get("slug", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug or ""):
        raise SystemExit("slug must be lowercase words separated by hyphens")
    title = (draft.get("title") or "").strip()
    if not title:
        raise SystemExit("title is required")
    publish = draft.get("publishDate") or ""
    try:
        published = dt.date.fromisoformat(publish)
    except ValueError:
        raise SystemExit("publishDate must be YYYY-MM-DD")
    if published.weekday() != 0:
        print(f"note: {publish} is a {published.strftime('%A')}. The archive has used Mondays.", file=sys.stderr)

    dated = [item for item in index if item.get("publishDate")]
    dated.sort(key=lambda item: item["publishDate"])
    if dated and publish <= dated[-1]["publishDate"]:
        raise SystemExit(
            f"publishDate {publish} is not after the latest entry ({dated[-1]['publishDate']} {dated[-1]['path']}). "
            "The builder appends the next entry; it does not insert into the middle of the chronology."
        )
    if any(item["slug"] == slug and item["category"] == category for item in index):
        raise SystemExit(f"{category}/{slug} is already in the index")

    same_category = [item for item in index if item["category"] == category]
    number = draft.get("number")
    if number is None:
        number = max((int(item["number"]) for item in same_category), default=0) + 1
    number = int(number)

    sections = draft.get("sections")
    if isinstance(sections, dict):
        why_label = draft.get("whyLabel") or SECTION_LABELS["whyItsRight"]
        ordered = []
        for key in ("character", "whatItIs", "howItBehaves", "whyItsRight", "howToGetIt"):
            label = why_label if key == "whyItsRight" else SECTION_LABELS[key]
            paragraphs = _paragraphs(sections.get(key))
            if not paragraphs:
                raise SystemExit(f"sections.{key} is empty")
            ordered.append({"label": label, "paragraphs": paragraphs})
        sections = ordered
    elif isinstance(sections, list):
        if len(sections) < 3:
            raise SystemExit("sections needs the five entry sections")
    else:
        raise SystemExit("sections must be an object with character, whatItIs, howItBehaves, whyItsRight, howToGetIt")

    opening = _paragraphs(draft.get("opening"))
    if not opening:
        raise SystemExit("opening is required")
    standard = (draft.get("standard") or "").strip()
    if not standard:
        raise SystemExit("standard is required")
    faqs = []
    for item in draft.get("faqs") or []:
        question = (item.get("question") or item.get("q") or "").strip()
        answer = (item.get("answer") or item.get("a") or "").strip()
        if question and answer:
            faqs.append({"question": question, "answer": answer})
    if len(faqs) != 3:
        raise SystemExit("faqs must contain exactly 3 question and answer pairs")

    photo = draft.get("photo") or {}
    if isinstance(photo, str):
        photo = {"src": photo, "alt": "", "caption": ""}
    src = (photo.get("src") or "").strip()
    if not src.startswith("/images/"):
        raise SystemExit('photo.src must be a site path such as "/images/example.jpg"')
    alt = (photo.get("alt") or f"{title} — Old Canaan Building Materials").strip()
    caption = (photo.get("caption") or "").strip()
    if not caption:
        raise SystemExit("photo.caption is required")

    description = (draft.get("description") or "").strip()
    subtitle = (draft.get("subtitle") or "").strip()
    if not description or not subtitle:
        raise SystemExit("description and subtitle are required")

    doc_title = (draft.get("docTitle") or f"{title} — Old Canaan Building Materials").strip()
    archive_title = (draft.get("archiveTitle") or title).strip()
    nav_title = (draft.get("navTitle") or archive_title.split(" — ")[0].strip()).strip()
    url = f"{SITE}/{category}/{slug}.html"
    image_url = src if src.startswith("http") else SITE + src

    previous_row = dated[-1]
    previous = {
        "href": "/" + previous_row["path"],
        "title": previous_row.get("navTitle") or previous_row.get("archiveTitle") or previous_row["title"],
    }
    nxt = {"href": "/archive/", "title": "The Archive"}

    related = draft.get("related")
    if not related:
        siblings = [item for item in same_category if item["slug"] != slug]
        siblings.sort(key=lambda item: int(item["number"]), reverse=True)
        related = []
        for item in siblings[:3]:
            related.append({
                "href": "/" + item["path"],
                "category": item.get("categoryLabel") or CATEGORIES[category],
                "title": item.get("navTitle") or item.get("archiveTitle") or item["title"],
            })
        if len(related) < 3:
            filler = [item for item in reversed(dated) if item["category"] != category]
            for item in filler:
                if len(related) >= 3:
                    break
                related.append({
                    "href": "/" + item["path"],
                    "category": item.get("categoryLabel") or CATEGORIES[item["category"]],
                    "title": item.get("navTitle") or item["title"],
                })
        print("related entries chosen from the category (edit the draft to override):")
        for item in related:
            print(f"  {item['href']}  {item['title']}")

    suppliers = draft.get("suppliers") or []
    if isinstance(suppliers, str):
        suppliers = [suppliers]

    return {
        "number": number,
        "title": title,
        "archiveTitle": archive_title,
        "navTitle": nav_title,
        "slug": slug,
        "category": category,
        "categoryLabel": CATEGORIES[category],
        "publishDate": publish,
        "dateModified": draft.get("dateModified") or publish,
        "subtitle": subtitle,
        "description": description,
        "docTitle": doc_title,
        "url": url,
        "path": f"{category}/{slug}.html",
        "imageUrl": image_url,
        "photo": {"src": src, "alt": alt, "caption": caption},
        "hasPhoto": True,
        "opening": opening,
        "sections": sections,
        "standard": standard,
        "faqs": faqs,
        "related": related,
        "previous": previous,
        "next": nxt,
        "suppliers": suppliers,
        "showOnHome": bool(draft.get("showOnHome")),
    }


def build_entry(draft_path: Path, dry_run: bool = False, force: bool = False) -> dict:
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    index = load_index()
    entry = normalize_draft(draft, index)
    dest = ROOT / entry["path"]
    photo_file = ROOT / entry["photo"]["src"].lstrip("/")
    if not photo_file.exists():
        raise SystemExit(f"photo not found: {entry['photo']['src']}")
    if dest.exists() and not force:
        raise SystemExit(f"{entry['path']} already exists. Pass --force to overwrite it.")

    previous = entry["previous"]
    previous_path = ROOT / previous["href"].lstrip("/")
    actions = [
        f"write {entry['path']}",
        f"point {previous['href']} next link at /{entry['path']}",
        f"add archive row {entry['category']} {entry['number']:03d}",
        "update the archive count on the home page and The Standard",
        f"add {entry['url']} to sitemap.xml",
        "leave llms.txt unchanged (it lists a short set of key entries, not the whole archive)",
    ]
    if entry.get("showOnHome"):
        actions.append("prepend the entry to the home page recent list")
    else:
        actions.append("leave the curated home-page selection in place; only the entry count changes")
    print("\n".join(actions))
    if dry_run:
        return entry

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_entry(entry), encoding="utf-8")

    previous_html = previous_path.read_text(encoding="utf-8")
    previous_path.write_text(
        retarget_next(previous_html, "/" + entry["path"], entry["navTitle"]),
        encoding="utf-8",
    )
    prev_rel = previous["href"].lstrip("/")
    previous_json = CONTENT_DIR / prev_rel.replace(".html", ".json")
    if previous_json.exists():
        prev_data = json.loads(previous_json.read_text(encoding="utf-8"))
        prev_data["next"] = {"href": "/" + entry["path"], "title": entry["navTitle"]}
        previous_json.write_text(json.dumps(prev_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    archive_path = ROOT / "archive" / "index.html"
    archive_path.write_text(insert_archive_row(archive_path.read_text(encoding="utf-8"), entry), encoding="utf-8")
    standard_path = ROOT / "standard" / "index.html"
    standard_path.write_text(update_standard_count(standard_path.read_text(encoding="utf-8"), entry["category"]), encoding="utf-8")
    home_path = ROOT / "index.html"
    home = update_home_count(home_path.read_text(encoding="utf-8"))
    if entry.get("showOnHome"):
        home = prepend_home_recent(home, entry)
    home_path.write_text(home, encoding="utf-8")
    sitemap_path = ROOT / "sitemap.xml"
    sitemap_path.write_text(update_sitemap(sitemap_path.read_text(encoding="utf-8"), entry), encoding="utf-8")

    record_path = CONTENT_DIR / entry["category"] / f"{entry['slug']}.json"
    record_path.parent.mkdir(parents=True, exist_ok=True)
    stored = dict(entry)
    stored.pop("showOnHome", None)
    record_path.write_text(json.dumps(stored, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index.append(index_record(stored))
    index.sort(key=lambda item: item["publishDate"])
    write_index_records(index)
    print(f"published draft to {entry['path']}")
    return entry


def write_index_records(records: list[dict]) -> None:
    payload = {"count": len(records), "entries": records}
    INDEX_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Spec:
    def __init__(self, unit: str, low: float, high: float, label: str):
        self.unit = unit
        self.low = low
        self.high = high
        self.label = label

    def supported_by(self, pool: list[Spec]) -> bool:
        for other in pool:
            if other.unit != self.unit:
                continue
            if other.low - 1e-9 <= self.low and self.high <= other.high + 1e-9:
                return True
        return False


def _number(token: str) -> float:
    token = token.lower().strip()
    if token in WORD_NUMBERS:
        return float(WORD_NUMBERS[token])
    if "/" in token:
        left, right = token.split("/", 1)
        return float(left) / float(right)
    return float(token)


def _add_spec(found: list[Spec], unit: str, low: float, high: float, label: str) -> None:
    found.append(Spec(unit, low, high, label))


def _record_match(found: list[Spec], spans: list[tuple[int, int]], unit: str, match: re.Match[str], low: float, high: float) -> None:
    if low > high:
        low, high = high, low
    _add_spec(found, unit, low, high, re.sub(r"\s+", " ", match.group(0)))
    spans.append(match.span())


def extract_specs(text: str) -> list[Spec]:
    """Pull measurements out of prose.

    Mixed numbers such as 1-1/2 are one value. A hyphen is a range only when
    it stands between two whole numbers (6-8 inches), not inside 1-1/2.
    """
    found: list[Spec] = []
    spans: list[tuple[int, int]] = []
    num = r"(?:twenty-four|sixteen|eighteen|twenty|twelve|\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)"
    # Mixed numbers first: 1-1/2 inch, 2-1/2-inch, 5 1/2 inches.
    for match in re.finditer(
        r"(\d+)\s*-\s*(\d+)\s*/\s*(\d+)\s*-?\s*(?:inches|inch)\b",
        text,
        re.I,
    ):
        value = float(match.group(1)) + (float(match.group(2)) / float(match.group(3)))
        _record_match(found, spans, "inch", match, value, value)
    for match in re.finditer(
        r"(\d+)\s+(\d+)\s*/\s*(\d+)\s*-?\s*(?:inches|inch)\b",
        text,
        re.I,
    ):
        if _SpanSet(spans).covers(match.span()):
            continue
        value = float(match.group(1)) + (float(match.group(2)) / float(match.group(3)))
        _record_match(found, spans, "inch", match, value, value)

    range_patterns = [
        ("inch", rf"({num})\s*(?:to|–|—)\s*({num})\s*-?\s*(?:inches|inch)\b"),
        ("inch", r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*-?\s*(?:inches|inch)\b"),
        ("ounce", rf"({num})\s*-?\s*(?:to|–|—)\s*({num})\s*-?\s*ounces?\b"),
        ("foot", rf"({num})\s*(?:to|–|—|-)\s*({num})\s*-?\s*(?:feet|foot)\b"),
        ("year", r"(\d+)\s*(?:to|–|—|-)\s*(\d+)\s+years?\b"),
        ("percent", r"(\d+(?:\.\d+)?)\s*(?:to|–|—|-)\s*(\d+(?:\.\d+)?)\s*(?:%|percent)\b"),
    ]
    for unit, pattern in range_patterns:
        for match in re.finditer(pattern, text, re.I):
            if _SpanSet(spans).covers(match.span()):
                continue
            left = match.group(1).split()[-1]
            right = match.group(2).split()[-1]
            _record_match(found, spans, unit, match, _number(left), _number(right))

    singles = [
        ("inch", rf"({num})\s*-?\s*(?:inches|inch)\b"),
        ("inch", r"(\d+/\d+|\d+(?:\.\d+)?)\s*\""),
        ("ounce", rf"({num})\s*-?\s*ounces?\b"),
        ("ounce", r"(\d+)\s*-?\s*oz\b"),
        ("foot", rf"({num})\s*-?\s*(?:feet|foot)\b"),
        ("year", r"(\d+)\s*-?\s*years?\b"),
        ("percent", r"(\d+(?:\.\d+)?)\s*(?:%|percent)\b"),
        ("gauge", r"(\d+)\s*-?\s*gauge\b"),
        ("pound", rf"({num})\s*-?\s*(?:pounds|pound|lbs?)\b"),
    ]
    occupied = _SpanSet(spans)
    for unit, pattern in singles:
        for match in re.finditer(pattern, text, re.I):
            if occupied.covers(match.span()):
                continue
            token = match.group(1).split()[-1]
            value = _number(token)
            _add_spec(found, unit, value, value, re.sub(r"\s+", " ", match.group(0)))
            spans.append(match.span())
            occupied = _SpanSet(spans)
    for match in re.finditer(r"\bType\s+([NOSM])\b", text):
        letter = match.group(1)
        value = {"N": 1, "S": 2, "O": 3, "M": 4}[letter]
        _add_spec(found, "mortar-type", value, value, match.group(0))
    return found


class _SpanSet:
    def __init__(self, spans: list[tuple[int, int]]):
        self.spans = spans

    def covers(self, span: tuple[int, int]) -> bool:
        start, end = span
        return any(outer_start <= start and end <= outer_end for outer_start, outer_end in self.spans)


def spec_conflicts(body: str, standard: str, faqs: str) -> list[str]:
    regions = {"body": extract_specs(body), "standard": extract_specs(standard), "faqs": extract_specs(faqs)}
    issues = []
    pairs = (("standard", "body"), ("faqs", "body"), ("faqs", "standard"))
    for source_name, other_name in pairs:
        source = regions[source_name]
        other = regions[other_name]
        units_in_other = {spec.unit for spec in other}
        reported = set()
        for spec in source:
            if spec.unit not in units_in_other:
                continue
            if spec.supported_by(other):
                continue
            key = (source_name, other_name, spec.unit, spec.label)
            if key in reported:
                continue
            reported.add(key)
            others = ", ".join(sorted({item.label for item in other if item.unit == spec.unit}))
            issues.append(
                f"{source_name} has {spec.label.strip()} ({spec.unit}); {other_name} has {others}"
            )
    return issues


def regions_from_html(page: str) -> tuple[str, str, str]:
    article = ARTICLE_RE.search(page)
    body_html = article.group(0) if article else ""
    body_html = re.sub(r'<div class="suggest-inline">.*?</div>', "", body_html, flags=re.S)
    standard_match = re.search(r'<div class="standard-callout">.*?<p>(.*?)</p>', body_html, re.S)
    standard = unescape(re.sub(r"<[^>]+>", " ", standard_match.group(1))) if standard_match else ""
    prose_html = re.sub(r'<div class="standard-callout">.*?</div>', "", body_html, flags=re.S)
    prose = unescape(re.sub(r"<[^>]+>", " ", prose_html))
    faq_bits = re.findall(r'class="faq-[qa]">(.*?)</p>', page, re.S)
    faqs = unescape(re.sub(r"<[^>]+>", " ", " ".join(faq_bits)))
    return prose, standard, faqs


def resolve_href(href: str) -> str | None:
    if href.startswith(("mailto:", "tel:", "http:", "https:", "javascript:")):
        return None
    href = href.split("#", 1)[0].split("?", 1)[0]
    if href == "" or href == "/":
        return "index.html"
    if href.startswith("/"):
        href = href[1:]
    if href.endswith("/"):
        return href + "index.html"
    return href


def link_issues(page: str, rel: str) -> list[str]:
    issues = []
    for tag in re.findall(r"<a\b[^>]*>", page, re.I):
        href_match = re.search(r'href="([^"]*)"', tag)
        if not href_match:
            continue
        href = href_match.group(1)
        if href in ("#", "") and "onclick=" in tag:
            continue
        target = resolve_href(href)
        if target is None:
            continue
        candidate = ROOT / target
        alt = None
        if not candidate.exists() and not target.endswith(".html"):
            alt = ROOT / target / "index.html"
            if not alt.exists():
                alt = ROOT / (target + ".html")
        if candidate.exists() or (alt is not None and alt.exists()):
            continue
        issues.append(f"{rel} links to {href}, which is not a file in the site")
    for src in re.findall(r'\ssrc="([^"]+)"', page):
        if src.startswith(("http:", "https:", "data:")):
            continue
        target = src[1:] if src.startswith("/") else src
        if not (ROOT / target).exists():
            issues.append(f"{rel} uses image {src}, which is not in the site")
    return issues


def check_site() -> list[str]:
    issues: list[str] = []
    photos: dict[str, list[str]] = {}
    for path in iter_entry_pages():
        rel = str(path.relative_to(ROOT))
        page = path.read_text(encoding="utf-8")
        if "article-title" not in page:
            continue
        lead = re.search(r'<div class="article-lead">.*?<img[^>]*\ssrc="([^"]+)"', page, re.S)
        if not lead:
            issues.append(f"no photo: {rel}")
        else:
            photos.setdefault(lead.group(1), []).append(rel)
        prose, standard, faqs = regions_from_html(page)
        for conflict in spec_conflicts(prose, standard, faqs):
            issues.append(f"spec: {rel}: {conflict}")
        issues.extend(link_issues(page, rel))
    for src, pages in sorted(photos.items()):
        if len(pages) > 1:
            listed = ", ".join(pages)
            issues.append(f"photo reused {src} ({len(pages)}): {listed}")
    # Section pages and the home page, not only entries.
    extras = [
        ROOT / "index.html",
        ROOT / "archive" / "index.html",
        ROOT / "about" / "index.html",
        ROOT / "standard" / "index.html",
        ROOT / "suppliers" / "index.html",
        ROOT / "404.html",
        ROOT / "thank-you.html",
    ]
    seen = {str(path.relative_to(ROOT)) for path in iter_entry_pages()}
    for path in extras:
        rel = str(path.relative_to(ROOT))
        if rel in seen:
            continue
        issues.extend(link_issues(path.read_text(encoding="utf-8"), rel))
    return issues


def check_draft(path: Path) -> list[str]:
    """Check one unpublished draft for spec conflicts and a missing photograph."""
    draft = json.loads(path.read_text(encoding="utf-8"))
    opening = " ".join(_paragraphs(draft.get("opening")))
    sections = draft.get("sections") or {}
    if isinstance(sections, dict):
        section_text = " ".join(" ".join(_paragraphs(sections.get(key))) for key in sections)
    elif isinstance(sections, list):
        section_text = " ".join(
            " ".join(_paragraphs(section.get("paragraphs")))
            for section in sections
            if isinstance(section, dict)
        )
    else:
        section_text = ""
    faqs = draft.get("faqs") or []
    faq_text = " ".join(
        f"{item.get('question') or item.get('q') or ''} {item.get('answer') or item.get('a') or ''}"
        for item in faqs
        if isinstance(item, dict)
    )
    issues = [
        f"spec: {path}: {conflict}"
        for conflict in spec_conflicts(f"{opening} {section_text}", draft.get("standard") or "", faq_text)
    ]
    photo = draft.get("photo") or {}
    src = photo if isinstance(photo, str) else (photo.get("src") or "")
    if src.startswith("/images/") and not (ROOT / src.lstrip("/")).exists():
        issues.append(f"no photo: {path} references {src}, which is not in the site")
    elif not src:
        issues.append(f"no photo: {path}")
    return issues


def format_check_report(issues: list[str]) -> str:
    if not issues:
        return "No spec conflicts, reused photos, missing photos, or broken internal links.\n"
    photos = [item for item in issues if item.startswith("photo reused")]
    missing = [item for item in issues if item.startswith("no photo:")]
    specs = [item for item in issues if item.startswith("spec:")]
    links = [item for item in issues if item not in photos and item not in missing and item not in specs]
    lines = [f"{len(issues)} findings", ""]
    if specs:
        lines.append(f"Spec numbers that differ ({len(specs)})")
        lines.extend(f"  {item[6:]}" for item in specs)
        lines.append("")
    if photos:
        lines.append(f"Photos used on more than one entry ({len(photos)})")
        lines.extend(f"  {item}" for item in photos)
        lines.append("")
    if missing:
        lines.append(f"Entries with no lead photo ({len(missing)})")
        lines.extend(f"  {item[10:]}" for item in missing)
        lines.append("")
    if links:
        lines.append(f"Broken internal links ({len(links)})")
        lines.extend(f"  {item}" for item in links)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
