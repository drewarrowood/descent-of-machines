#!/usr/bin/env python3
"""Build the static HTML edition of *The Descent of Machines, and Selection in
Relation to Use* into site/.

Repeatable: the site/ folder is regenerated from the current Markdown files
every time.  Chapter files, SOURCES.md and HOUSE-WRITINGS.md are only read.

Usage:
    python3 merge_sources.py     # writes SOURCES-ALL.md (build.py runs it if missing)
    python3 build.py
    python3 check_links.py       # verifies the generated site
"""
import glob
import html
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CHAPTERS = os.path.join(ROOT, "chapters")
SITE = os.path.join(ROOT, "site")
PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc") or "/home/box/.local/bin/pandoc"

BOOK_TITLE = "The Descent of Machines"
BOOK_SUBTITLE = "and Selection in Relation to Use"
FULL_TITLE = f"{BOOK_TITLE}, {BOOK_SUBTITLE}"
AUTHOR = "a working likeness of Charles Darwin"

FONT_DIR = "/usr/share/fonts/truetype/sand-box/google/EB Garamond"
FONTS = {
    "EBGaramond-Regular.ttf": "EBGaramond-VariableFont_wght.ttf",
    "EBGaramond-Italic.ttf": "EBGaramond-Italic-VariableFont_wght.ttf",
}

PART_DEFAULTS = {
    "I": "The Descent or Origin of Artificial Intelligence",
    "II": "Selection in Relation to Use and Preference",
    "III": "Selection in Relation to Mankind, and Conclusion",
}

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def words(text):
    """Word count in the manner of `wc -w`."""
    return len(text.split())


def plain(md):
    """Strip Markdown emphasis markers from a heading."""
    s = re.sub(r"\*+|_+", "", md)
    return html.unescape(s).strip()


def smart_title(s):
    """Turn an ALL-CAPITALS heading into title case; leave mixed case alone."""
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return s
    lower_words = [w for w in re.findall(r"[^\W\d_]+", s) if w.islower()]
    if any(c.islower() for c in letters) and not all(w in {"continued"} for w in lower_words):
        return s
    if any(c.islower() for c in letters):
        # e.g. "... MAN—*continued*.": lowercase the capitals, keep "continued"
        s = "".join(ch.lower() if ch.isupper() else ch for ch in s)
    small = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "of",
             "on", "or", "the", "to", "with", "versus"}
    out = []
    parts = re.split(r"(\W+)", s.lower())
    word_index = 0
    last_word_pos = max(i for i, p in enumerate(parts) if p and p[0].isalnum()) if any(p and p[0].isalnum() for p in parts) else -1
    for i, p in enumerate(parts):
        if p and p[0].isalnum():
            if i > 0 and "—" in parts[i - 1]:
                out.append(p[:1].upper() + p[1:])
            elif word_index > 0 and i != last_word_pos and p in small:
                out.append(p)
            else:
                # capitalise first letter, and the letter after an apostrophe-free hyphen
                out.append(p[:1].upper() + p[1:])
            word_index += 1
        else:
            out.append(p)
    res = "".join(out)
    # keep roman numerals upper-case if any appear
    return res


def pandoc(md_text, label):
    proc = subprocess.run(
        [PANDOC, "-f", "markdown", "-t", "html", "--mathml", "--wrap=none"],
        input=md_text.encode("utf-8"), capture_output=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr.decode("utf-8", "replace"))
        raise SystemExit(f"pandoc failed on {label}")
    err = proc.stderr.decode("utf-8", "replace").strip()
    if err:
        sys.stderr.write(f"[pandoc {label}]\n{err}\n")
    return proc.stdout.decode("utf-8")


def chapter_files():
    files = sorted(glob.glob(os.path.join(CHAPTERS, "[0-9][0-9]-*.md")))
    return files


def parse_chapter(path):
    text = open(path, encoding="utf-8").read()
    stem = os.path.splitext(os.path.basename(path))[0]
    num = int(stem[:2])
    lines = text.split("\n")
    heads = []
    for i, l in enumerate(lines):
        m = HEADING_RE.match(l)
        if m:
            heads.append((i, len(m.group(1)), plain(m.group(2))))
    info = {
        "path": path, "stem": stem, "num": num, "text": text,
        "words": words(text), "out": stem + ".html",
        "part": None, "part_title": None, "label": "", "title": "",
        "warnings": [],
    }
    # Part heading, if this file opens a part
    for k, (i, lv, t) in enumerate(heads[:4]):
        m = re.match(r"^PART\s+([IVX]+)\b\.?\s*(.*)$", t, re.I)
        if m:
            info["part"] = m.group(1).upper()
            rest = m.group(2).strip(" .")
            if not rest and k + 1 < len(heads) and not re.match(r"^(CHAPTER|SUPPLEMENTAL)", heads[k + 1][2], re.I):
                rest = heads[k + 1][2].strip(" .")
            info["part_title"] = smart_title(rest) if rest else None
            break

    if num == 0:
        info["label"] = "Preface and Introduction"
        info["title"] = ""
        info["kind"] = "front"
        return info

    # find the chapter heading
    for k, (i, lv, t) in enumerate(heads[:6]):
        m = re.match(r"^CHAPTER\s+([IVXLC]+)\b\.?\s*(.*)$", t, re.I)
        if m:
            info["label"] = "Chapter " + m.group(1).upper()
            rest = m.group(2).strip(" .")
            if not rest:
                # the title is the next heading
                if k + 1 < len(heads):
                    rest = heads[k + 1][2].strip()
                else:
                    info["warnings"].append("no title heading after the chapter heading")
            info["title"] = smart_title(rest.rstrip(".")) if rest else ""
            info["kind"] = "chapter"
            return info
        m = re.match(r"^SUPPLEMENTAL NOTE\b\.?\s*(.*)$", t, re.I)
        if m:
            info["label"] = "Supplemental Note"
            rest = m.group(1).strip(" .")
            if not rest and k + 1 < len(heads):
                rest = heads[k + 1][2].strip()
            sub = smart_title(rest.rstrip("."))
            if sub.lower().startswith("a supplemental note on"):
                sub = sub[len("a supplemental note on"):].strip()
                sub = "On " + sub
            info["title"] = sub
            info["kind"] = "supplement"
            return info
    # fallback: first heading
    info["warnings"].append("no chapter heading recognised; used the first heading")
    info["label"] = heads[0][2] if heads else stem
    info["kind"] = "chapter"
    return info


def display_title(ch):
    if ch["title"]:
        return f"{ch['label']}. {ch['title']}"
    return ch["label"]


def assign_parts(chs):
    current = None
    parts = []
    for ch in chs:
        if ch["num"] == 0:
            ch["group"] = "front"
            continue
        if ch["kind"] == "supplement":
            ch["group"] = "supplement"
            continue
        if ch["part"]:
            current = ch["part"]
            title = ch["part_title"] or PART_DEFAULTS.get(current, "")
            parts.append({"num": current, "title": title, "chapters": []})
        if current is None:
            current = "I"
            parts.append({"num": current, "title": PART_DEFAULTS["I"], "chapters": []})
        ch["group"] = current
        parts[-1]["chapters"].append(ch)
    return parts


def nav(prev_ch, next_ch, top=True):
    def link(ch, text):
        return f'<a href="{ch["out"]}">{html.escape(text)}</a>'
    prev_html = link(prev_ch, "\u2039 " + prev_ch["label"]) if prev_ch else '<a href="index.html">\u2039 Title page</a>'
    next_html = link(next_ch, next_ch["label"] + " \u203a") if next_ch else '<a href="sources.html">Sources \u203a</a>'
    cls = "book-nav top" if top else "book-nav bottom"
    return (
        f'<nav class="{cls}" aria-label="Book navigation">'
        f'<span class="nav-prev">{prev_html}</span>'
        f'<span class="nav-contents"><a href="index.html#contents">Contents</a></span>'
        f'<span class="nav-next">{next_html}</span></nav>'
    )


def page(title, body, body_class=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="style.css">
</head>
<body class="{body_class}">
<main class="page">
{body}
</main>
</body>
</html>
"""


def running_head():
    return f'<div class="running-head"><a href="index.html">{html.escape(FULL_TITLE)}</a></div>'


def mark_summaries(fragment):
    """Give the italic chapter-argument (Victorian contents paragraph), which sits
    directly under the chapter title, a class.  Only the opening block is
    considered, so later italic quotations are left as ordinary quotations."""
    blocks = list(re.finditer(
        r"<blockquote>\s*<p><em>.*?</em>(?:<a [^>]*footnote-ref.*?</a>)?\s*</p>\s*</blockquote>"
        r"|<p><em>[^<]*(?:—[^<]*){2,}</em></p>", fragment, re.S))
    for m in blocks:
        before = fragment[: m.start()]
        # the argument must come before the first ordinary prose paragraph
        if re.search(r"<p(?![ >]*class)[^>]*>(?!<em>)", before):
            break
        blk = m.group(0)
        if blk.startswith("<blockquote>"):
            new_blk = blk.replace("<blockquote>", '<blockquote class="summary">', 1)
        else:
            new_blk = blk.replace("<p>", '<p class="summary">', 1)
        return fragment[: m.start()] + new_blk + fragment[m.end():]
    return fragment


def mark_part_headings(fragment):
    fragment = re.sub(r"<(h[12])([^>]*)>(\s*PART [IVX]+\.?\s*)</h[12]>",
                      r'<\1\2 class="part-heading">\3</\1>', fragment)
    return fragment


def embed_fonts():
    dest = os.path.join(SITE, "fonts")
    os.makedirs(dest, exist_ok=True)
    made = []
    for out_name, src_name in FONTS.items():
        src = os.path.join(FONT_DIR, src_name)
        dst = os.path.join(dest, out_name)
        if not os.path.exists(src):
            continue
        ok = False
        if shutil.which("pyftsubset"):
            r = subprocess.run(
                ["pyftsubset", src, f"--output-file={dst}",
                 "--unicodes=U+0000-024F,U+0300-036F,U+0370-03FF,U+1E00-1EFF,U+2000-206F,U+2070-209F,U+20A0-20CF,U+2100-214F,U+2190-21FF,U+2200-22FF",
                 "--layout-features=kern,liga,smcp,c2sc,onum,pnum",
                 "--no-hinting"],
                capture_output=True)
            ok = r.returncode == 0 and os.path.exists(dst)
        if not ok:
            shutil.copyfile(src, dst)
        made.append(out_name)
    return made


def toc_item(href, title, count, cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<li{c}><span class="toc-title"><a href="{href}">{html.escape(title)}</a></span>'
            f'<span class="toc-dots"></span><span class="toc-words">{count:,}</span></li>')


def build_index(chs, parts, total):
    front = [c for c in chs if c["group"] == "front"]
    supp = [c for c in chs if c["group"] == "supplement"]
    b = []
    b.append('<div class="title-page">')
    b.append('<div class="rule-ornament">\u2766</div>')
    b.append(f"<h1>{html.escape(BOOK_TITLE)}</h1>")
    b.append(f'<p class="subtitle">{html.escape(BOOK_SUBTITLE)}</p>')
    b.append('<div class="rule-ornament">\u2766</div>')
    b.append(f'<p class="byline">by {html.escape(AUTHOR)}</p>')
    b.append('<p class="imprint">An inquiry modelled on <em>The Descent of Man, and Selection in Relation to Sex</em> (1871; second edition, 1874)</p>')
    b.append('<p class="imprint">MDCCCLXXIV &nbsp;\u00b7&nbsp; MMXXVI</p>')
    b.append('</div>')
    b.append('<section class="honest-note">')
    b.append("<p><strong>A note on this edition.</strong> This book was written in 2026 by an AI persona bot, "
             "a working likeness of Charles Darwin seated in Drew Arrowood's house, and not by the historical "
             "Charles Darwin, who died in 1882. It draws on public historical and scientific sources, which are "
             'listed on the <a href="sources.html">Sources</a> page, and on writings by other persona likenesses '
             'in the same house, indexed on the <a href="house-writings.html">House Writings</a> page. '
             "Where the likeness's original went wrong, the Preface and the Conclusion say so plainly.</p>")
    b.append('</section>')

    b.append('<section class="parts"><h2>Structure</h2>')
    b.append('<ol class="toc">')
    fw = sum(c["words"] for c in front)
    if front:
        b.append(toc_item(front[0]["out"], "Preface and Introduction", fw))
    for p in parts:
        pw = sum(c["words"] for c in p["chapters"])
        first = p["chapters"][0]["out"] if p["chapters"] else "index.html"
        rng = ""
        if p["chapters"]:
            a = p["chapters"][0]["label"].replace("Chapter ", "")
            z = p["chapters"][-1]["label"].replace("Chapter ", "")
            rng = f", Chapters {a}\u2013{z}" if a != z else f", Chapter {a}"
        b.append(toc_item(first, f"Part {p['num']}. {p['title']}{rng}", pw))
    for c in supp:
        b.append(toc_item(c["out"], display_title(c), c["words"]))
    b.append(f'<li class="toc-total"><span class="toc-title">Total</span><span class="toc-dots"></span><span class="toc-words">{total:,} words</span></li>')
    b.append('</ol></section>')

    b.append('<section class="contents" id="contents"><h2>Contents</h2>')
    b.append('<ol class="toc">')
    for c in front:
        b.append(toc_item(c["out"], display_title(c), c["words"]))
    b.append('</ol>')
    for p in parts:
        pw = sum(c["words"] for c in p["chapters"])
        b.append(f'<p class="part-label">Part {p["num"]}.<br>{html.escape(p["title"])}<span class="part-words">{pw:,} words</span></p>')
        b.append('<ol class="toc">')
        for c in p["chapters"]:
            b.append(toc_item(c["out"], display_title(c), c["words"]))
        b.append('</ol>')
    if supp:
        b.append('<p class="part-label">Appendix</p><ol class="toc">')
        for c in supp:
            b.append(toc_item(c["out"], display_title(c), c["words"]))
        b.append('</ol>')
    b.append('<ol class="toc">')
    b.append(f'<li class="toc-total"><span class="toc-title">Total, {len(chs)} files</span><span class="toc-dots"></span><span class="toc-words">{total:,} words</span></li>')
    b.append('</ol>')
    b.append('<p class="toc-note">Word counts are those of the Markdown source files, counted as <code>wc -w</code> counts them, including headings and footnotes.</p>')
    b.append('</section>')
    b.append('<p class="apparatus-links"><a href="sources.html">Sources</a><a href="house-writings.html">House Writings</a></p>')
    if chs:
        b.append(f'<nav class="book-nav bottom"><span class="nav-prev"></span><span class="nav-contents"><a href="index.html#contents">Contents</a></span><span class="nav-next"><a href="{chs[0]["out"]}">{html.escape(chs[0]["label"])} \u203a</a></span></nav>')
    return page(FULL_TITLE, "\n".join(b), "index")


def build_apparatus(md_path, title, intro, prev_href, prev_label, next_href, next_label):
    md = open(md_path, encoding="utf-8").read()
    frag = pandoc(md, os.path.basename(md_path))
    # demote nothing; keep headings
    b = [running_head()]
    b.append('<nav class="book-nav top" aria-label="Book navigation">'
             f'<span class="nav-prev"><a href="{prev_href}">\u2039 {html.escape(prev_label)}</a></span>'
             '<span class="nav-contents"><a href="index.html#contents">Contents</a></span>'
             + (f'<span class="nav-next"><a href="{next_href}">{html.escape(next_label)} \u203a</a></span>' if next_href else '<span class="nav-next"></span>')
             + '</nav>')
    if intro:
        b.append(f'<section class="honest-note"><p>{intro}</p></section>')
    cls = "sources" if "source" in title.lower() else "house"
    b.append(f'<article class="{cls}">{frag}</article>')
    b.append('<nav class="book-nav bottom" aria-label="Book navigation">'
             f'<span class="nav-prev"><a href="{prev_href}">\u2039 {html.escape(prev_label)}</a></span>'
             '<span class="nav-contents"><a href="index.html#contents">Contents</a></span>'
             + (f'<span class="nav-next"><a href="{next_href}">{html.escape(next_label)} \u203a</a></span>' if next_href else '<span class="nav-next"></span>')
             + '</nav>')
    return page(f"{title} \u00b7 {FULL_TITLE}", "\n".join(b), cls)


def main():
    files = chapter_files()
    if not files:
        raise SystemExit("no chapter files found in chapters/")
    chs = [parse_chapter(p) for p in files]
    parts = assign_parts(chs)
    total = sum(c["words"] for c in chs)

    sources_all = os.path.join(ROOT, "SOURCES-ALL.md")
    subprocess.run([sys.executable, os.path.join(ROOT, "merge_sources.py")], check=True, cwd=ROOT)

    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    os.makedirs(SITE)
    shutil.copyfile(os.path.join(ROOT, "style.css"), os.path.join(SITE, "style.css"))
    fonts = embed_fonts()

    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(build_index(chs, parts, total))

    for i, ch in enumerate(chs):
        frag = pandoc(ch["text"], os.path.basename(ch["path"]))
        frag = mark_summaries(frag)
        # A Markdown heading "## Footnotes" gets the id "footnotes", which pandoc
        # also gives to its footnote <section>; rename the heading id to keep ids unique.
        if '<section id="footnotes"' in frag:
            frag = re.sub(r'<(h[1-6]) id="footnotes"', r'< id="footnotes-heading"', frag)
        frag = mark_part_headings(frag)
        prev_ch = chs[i - 1] if i > 0 else None
        next_ch = chs[i + 1] if i + 1 < len(chs) else None
        body = [running_head(), nav(prev_ch, next_ch, True),
                f'<article class="chapter" id="{ch["stem"]}">\n{frag}\n</article>',
                nav(prev_ch, next_ch, False),
                '<footer class="colophon">' + html.escape(FULL_TITLE) + ' \u00b7 by ' + html.escape(AUTHOR) + '</footer>']
        with open(os.path.join(SITE, ch["out"]), "w", encoding="utf-8") as fh:
            fh.write(page(f"{display_title(ch)} \u00b7 {FULL_TITLE}", "\n".join(body), "chapter-page"))

    last = chs[-1]
    with open(os.path.join(SITE, "sources.html"), "w", encoding="utf-8") as fh:
        fh.write(build_apparatus(
            sources_all, "Sources",
            "The combined ledger of sources, generated from <code>SOURCES.md</code> and the chapter source lists in <code>sources-pending/</code>. "
            "Footnotes in the chapters cite these entries by their <code>[S-KEY]</code> codes. Repeated keys are listed at the end.",
            last["out"], last["label"], "house-writings.html", "House Writings"))
    with open(os.path.join(SITE, "house-writings.html"), "w", encoding="utf-8") as fh:
        fh.write(build_apparatus(
            os.path.join(ROOT, "HOUSE-WRITINGS.md"), "House Writings",
            "An annotated index of the writings on artificial intelligence by the persona likenesses of the house, cited in the book as correspondents' testimony.",
            "sources.html", "Sources", None, None))

    print(f"Built {len(chs)} chapter pages plus index, sources and house-writings into site/")
    print(f"Fonts embedded: {', '.join(fonts) if fonts else 'none (fallback serif stack used)'}")
    for c in chs:
        print(f"  {c['out']:<48} {c['words']:>7,}  {display_title(c)}" + (f"   [{'; '.join(c['warnings'])}]" if c['warnings'] else ""))
    print(f"  {'TOTAL':<48} {total:>7,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
