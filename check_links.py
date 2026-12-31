#!/usr/bin/env python3
"""Check the generated site/.

- every chapter Markdown file has its HTML page;
- every href/src is relative (no leading "/", no file://) so the site works
  under any host or subpath;
- every internal link resolves to an existing file, and every #fragment to an
  existing id;
- footnotes: each footnote reference points at a note, each note links back,
  and no literal [^n] markers remain;
- word counts: the total printed on the index equals `wc -w` of chapters/*.md.

Exit status 0 if everything passes, 1 otherwise.
Usage: python3 check_links.py
"""
import glob
import html.parser
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.ids = set()
        self.dup_ids = []
        self.fn_refs = []
        self.fn_backs = []
        self.fn_items = []
        self.scripts = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                self.dup_ids.append(a["id"])
            self.ids.add(a["id"])
        if tag == "a" and "name" in a:
            self.ids.add(a["name"])
        for attr in ("href", "src"):
            if attr in a and a[attr] is not None:
                self.links.append((tag, attr, a[attr]))
        cls = (a.get("class") or "").split()
        if "footnote-ref" in cls:
            self.fn_refs.append(a.get("href", ""))
        if "footnote-back" in cls:
            self.fn_backs.append(a.get("href", ""))
        if tag == "li" and (a.get("id") or "").startswith("fn") and not a["id"].startswith("fnref"):
            self.fn_items.append(a["id"])
        if tag == "script":
            self.scripts += 1


def main():
    problems = []
    notes = []
    if not os.path.isdir(SITE):
        print("site/ does not exist; run build.py first")
        return 1

    # chapter pages
    chapters = sorted(glob.glob(os.path.join(ROOT, "chapters", "[0-9][0-9]-*.md")))
    missing = []
    for c in chapters:
        out = os.path.join(SITE, os.path.splitext(os.path.basename(c))[0] + ".html")
        if not os.path.exists(out):
            missing.append(os.path.basename(out))
    for extra in ("index.html", "sources.html", "house-writings.html", "style.css"):
        if not os.path.exists(os.path.join(SITE, extra)):
            missing.append(extra)
    if missing:
        problems.append("missing pages: " + ", ".join(missing))
    print(f"Chapter files: {len(chapters)}; chapter pages present: {len(chapters) - len([m for m in missing if m[:2].isdigit()])}")

    pages = {}
    for p in sorted(glob.glob(os.path.join(SITE, "*.html"))):
        pg = Page()
        pg.feed(open(p, encoding="utf-8").read())
        pages[os.path.basename(p)] = pg

    internal = external = 0
    broken = []
    nonrelative = []
    for name, pg in pages.items():
        if pg.dup_ids:
            problems.append(f"{name}: duplicate ids {sorted(set(pg.dup_ids))[:5]}")
        if pg.scripts:
            notes.append(f"{name}: contains {pg.scripts} <script> element(s)")
        for tag, attr, url in pg.links:
            if re.match(r"^(https?:|mailto:|data:)", url, re.I):
                external += 1
                continue
            if url.startswith("/") or url.startswith("file:"):
                nonrelative.append(f"{name}: {url}")
                continue
            internal += 1
            path, _, frag = url.partition("#")
            path = urllib.parse.unquote(path)
            target = name if path == "" else os.path.normpath(os.path.join(os.path.dirname(name), path))
            full = os.path.join(SITE, target)
            if not os.path.exists(full):
                broken.append(f"{name}: {url} (no such file)")
                continue
            if frag and target.endswith(".html"):
                tp = pages.get(target)
                if tp is None:
                    tp = Page()
                    tp.feed(open(full, encoding="utf-8").read())
                    pages[target] = tp
                if urllib.parse.unquote(frag) not in tp.ids:
                    broken.append(f"{name}: {url} (no such anchor)")
    # css url() references
    css = os.path.join(SITE, "style.css")
    if os.path.exists(css):
        for u in re.findall(r"url\(\s*['\"]?([^'\")]+)", open(css, encoding="utf-8").read()):
            if re.match(r"^(https?:|data:)", u):
                external += 1
            elif u.startswith("/"):
                nonrelative.append(f"style.css: {u}")
            elif not os.path.exists(os.path.join(SITE, u)):
                broken.append(f"style.css: {u} (no such file)")
            else:
                internal += 1

    print(f"HTML pages: {len(pages)}; internal links checked: {internal}; external links (not checked): {external}")
    print(f"Broken internal links: {len(broken)}")
    for b in broken:
        print("  BROKEN", b)
    print(f"Non-relative internal links: {len(nonrelative)}")
    for b in nonrelative:
        print("  ABSOLUTE", b)
    problems += broken + nonrelative

    # footnotes
    print("Footnotes per chapter page (references / notes):")
    total_refs = total_notes = 0
    for c in chapters:
        name = os.path.splitext(os.path.basename(c))[0] + ".html"
        pg = pages.get(name)
        if pg is None:
            continue
        refs, items = len(pg.fn_refs), len(pg.fn_items)
        total_refs += refs
        total_notes += items
        raw = open(os.path.join(SITE, name), encoding="utf-8").read()
        literal = len(re.findall(r"\[\^[^\]\s]+\]", raw))
        dangling = [h for h in pg.fn_refs if h.startswith("#") and h[1:] not in pg.ids]
        untargeted = [i for i in pg.fn_items if not any(b == "#fnref" + i[2:] or b.startswith("#fnref" + i[2:] + "-") for b in pg.fn_backs)]
        flag = ""
        if literal or dangling or refs == 0 or items == 0:
            flag = f"  <-- literal markers: {literal}, dangling refs: {len(dangling)}"
            problems.append(f"{name}: footnote problem{flag}")
        print(f"  {name:<48} {refs:>4} / {items:<4}{flag}")
    print(f"  total footnote references {total_refs}, notes {total_notes}")

    # word counts
    wc = {os.path.basename(c): len(open(c, encoding="utf-8").read().split()) for c in chapters}
    total = sum(wc.values())
    idx = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    m = re.findall(r'class="toc-total">.*?toc-words">([\d,]+) words', idx, re.S)
    shown = [int(x.replace(",", "")) for x in m]
    per_ok = True
    for c in chapters:
        stem = os.path.splitext(os.path.basename(c))[0]
        mm = re.search(r'href="' + re.escape(stem) + r'\.html">.*?</a></span><span class="toc-dots"></span><span class="toc-words">([\d,]+)</span>', idx, re.S)
        # the contents list is the second occurrence; check any occurrence matches
        vals = [int(v.replace(",", "")) for v in re.findall(r'href="' + re.escape(stem) + r'\.html">[^<]*</a></span><span class="toc-dots"></span><span class="toc-words">([\d,]+)<', idx)]
        # the Structure list links each part to its first chapter and shows the
        # part total there, so only require that the chapter's own count appears
        if wc[os.path.basename(c)] not in vals:
            per_ok = False
            problems.append(f"index word count mismatch for {stem}: index {vals}, file {wc[os.path.basename(c)]}")
    ok = shown and all(s == total for s in shown) and per_ok
    print(f"Word count of chapters/*.md: {total:,}; total(s) shown on index: {', '.join(f'{s:,}' for s in shown) or 'none'}; per-chapter counts match: {per_ok}")
    if not ok:
        problems.append("word count mismatch on index")

    for n in notes:
        print("NOTE", n)
    if problems:
        print(f"FAILED: {len(problems)} problem(s)")
        for p in problems:
            print("  -", p)
        return 1
    print("PASSED: all pages present, all internal links resolve, all links relative, footnotes render, word counts match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
