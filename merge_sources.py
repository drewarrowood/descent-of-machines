#!/usr/bin/env python3
"""Merge SOURCES.md and every sources-pending/*.md into SOURCES-ALL.md.

Entries are recognised by a list line of the form  - **[S-KEY]** ...
Entries are deduplicated by the [S-KEY] tag.  When a key occurs more than
once, the fullest entry is kept: a full bibliographic entry (one that names
the work) is preferred over a bare verification note, and among entries of
the same kind the longest wins.  Repeated keys are listed at the end,
classified as duplicates (same work) or conflicts (different works).

SOURCES.md and the sources-pending files are only read, never modified.
Usage:  python3 merge_sources.py
"""
import glob
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "SOURCES-ALL.md")

ENTRY_RE = re.compile(r"^\s*[-*+]\s+\*\*\[(S-[^\]]+)\]\*\*\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
NOTE_START_RE = re.compile(
    r"^(full text|scanned|opened|read|abstract|verified|re-?read|local copy|already|see )", re.I
)


def read_entries(path):
    entries = []
    section = None
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        h = HEADING_RE.match(line)
        if h:
            section = h.group(2)
        m = ENTRY_RE.match(line)
        if m:
            text = m.group(2).strip()
            j = i + 1
            while (
                j < len(lines)
                and lines[j].strip()
                and not ENTRY_RE.match(lines[j])
                and not HEADING_RE.match(lines[j])
                and not re.match(r"^\s*[-*+]\s+", lines[j])
                and lines[j].startswith((" ", "\t"))
            ):
                text += " " + lines[j].strip()
                j += 1
            entries.append(
                {
                    "key": m.group(1).strip(),
                    "text": text,
                    "file": os.path.relpath(path, ROOT),
                    "line": i + 1,
                    "section": section,
                }
            )
            i = j
            continue
        i += 1
    return entries


def is_bibliographic(text):
    plain = re.sub(r"[*_`\"'\u201c\u2018]+", "", text).strip()
    return not NOTE_START_RE.match(plain)


def norm(s):
    s = unicodedata.normalize("NFKD", s).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def titles(text):
    found = re.findall(r"[\"\u201c]([^\"\u201d]{4,})[\"\u201d]", text)
    found += re.findall(r"\*([^*]{4,})\*", text)
    return [norm(t) for t in found if norm(t)]


def first_surname(text):
    plain = re.sub(r"[*_`]+", "", text).strip()
    m = re.match(r"([A-Z][\w'\u2019-]+)", plain)
    return m.group(1).lower() if m else ""


def same_work(a, b):
    """Heuristic: same work if the entries share a title, if the start of the
    shorter is contained in the longer, or if they begin with the same author
    surname and share a year.  A verification note that names no work is
    treated as the same work as the entry it annotates."""
    if not is_bibliographic(a) or not is_bibliographic(b):
        return True
    for x in titles(a):
        for y in titles(b):
            if len(x) > 6 and len(y) > 6 and (x in y or y in x):
                return True
    na, nb = norm(a), norm(b)
    short, longer = sorted([na, nb], key=len)
    if short and short[:60] in longer:
        return True
    sa, sb = first_surname(a), first_surname(b)
    ya = set(re.findall(r"\b(1[6-9]\d\d|20\d\d)\b", a))
    yb = set(re.findall(r"\b(1[6-9]\d\d|20\d\d)\b", b))
    if sa and sa == sb and (ya & yb):
        return True
    return False


def fullness(e):
    return (1 if is_bibliographic(e["text"]) else 0, len(e["text"]), -e["line"])


def main():
    base = os.path.join(ROOT, "SOURCES.md")
    pending = sorted(glob.glob(os.path.join(ROOT, "sources-pending", "*.md")))
    files = ([base] if os.path.exists(base) else []) + pending

    occurrences, order = {}, []
    sections_order, base_entries = [], []
    for path in files:
        for e in read_entries(path):
            if e["key"] not in occurrences:
                occurrences[e["key"]] = []
                order.append(e["key"])
            occurrences[e["key"]].append(e)
            if path == base:
                base_entries.append(e)
                if e["section"] and e["section"] not in sections_order:
                    sections_order.append(e["section"])

    chosen, duplicates, conflicts = {}, [], []
    for key in order:
        occ = occurrences[key]
        best = max(occ, key=fullness)
        chosen[key] = best
        if len(occ) > 1:
            conflict = any(
                not same_work(a["text"], b["text"]) for a in occ for b in occ if a is not b
            )
            (conflicts if conflict else duplicates).append({"key": key, "occ": occ, "best": best})

    groups = {s: [] for s in sections_order}
    placed, new_keys = set(), []
    for e in base_entries:
        if e["key"] in placed:
            continue
        placed.add(e["key"])
        sec = e["section"] or "Ungrouped"
        if sec not in groups:
            groups[sec] = []
            sections_order.append(sec)
        groups[sec].append(e["key"])
    for key in order:
        if key not in placed:
            placed.add(key)
            new_keys.append(key)

    rel = lambda f: os.path.relpath(f, ROOT)
    out = ["# Combined Source Ledger (`SOURCES-ALL.md`)", ""]
    out.append(
        "Generated by `merge_sources.py` from `SOURCES.md` and every file in `sources-pending/`. "
        "Do not edit by hand; rerun `python3 merge_sources.py` when the chapter sources change. "
        "Entries are deduplicated by their `[S-KEY]` tag; where a key appeared more than once, the fullest "
        "entry was kept, and every repetition is listed at the end of this file."
    )
    out.append("")
    out.append(
        "Files merged: " + ", ".join("`" + rel(f) + "`" for f in files)
        + f". Distinct keys: {len(order)}. Total entries read: {sum(len(v) for v in occurrences.values())}."
    )
    out += ["", "---", ""]
    for s in sections_order:
        if not groups.get(s):
            continue
        out += [f"## {s}", ""]
        for key in groups[s]:
            out.append(f"- **[{key}]** {chosen[key]['text']}")
        out.append("")
    if new_keys:
        out += ["## Additional Sources Added during the Drafting and Expansion of the Chapters", ""]
        for key in new_keys:
            srcs = sorted({o["file"] for o in occurrences[key]})
            out.append(f"- **[{key}]** {chosen[key]['text']}")
        out.append("")

    out += ["---", "", "## Appendix: Duplicate and Conflicting Source Keys", ""]
    nd, nc = len(duplicates), len(conflicts)
    out.append(
        f"Repeated keys: {nd + nc} ({nd} duplicate{'s' if nd != 1 else ''} of the same work, "
        f"{nc} conflict{'s' if nc != 1 else ''} where one key names different works)."
    )
    out += ["", "### Conflicts (one key, different works)", ""]
    if not conflicts:
        out += ["None.", ""]
    for rec in conflicts:
        b = rec["best"]
        out.append(f"- **[{rec['key']}]** kept the entry from `{b['file']}` (line {b['line']}). All occurrences:")
        for o in rec["occ"]:
            mark = " *(kept)*" if o is b else ""
            out.append(f"    - `{o['file']}` line {o['line']}{mark}: {o['text']}")
        out.append("")
    out += ["### Duplicates (same work recorded more than once)", ""]
    if not duplicates:
        out += ["None.", ""]
    for rec in duplicates:
        b = rec["best"]
        where = ", ".join(f"`{o['file']}` line {o['line']}" for o in rec["occ"])
        out.append(
            f"- **[{rec['key']}]** recorded {len(rec['occ'])} times ({where}); kept the entry from "
            f"`{b['file']}` (line {b['line']})."
        )
        for o in rec["occ"]:
            if o is not b:
                kind = "" if is_bibliographic(o["text"]) else " (verification note, not a full entry)"
                out.append(f"    - not kept{kind}, `{o['file']}`: {o['text']}")
        out.append("")

    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out).rstrip() + "\n")
    os.replace(tmp, OUT)

    print(f"Wrote {rel(OUT)}: {len(order)} distinct keys from "
          f"{sum(len(v) for v in occurrences.values())} entries in {len(files)} files.")
    print(f"Duplicates (same work): {nd}; conflicts (different works): {nc}")
    for rec in conflicts:
        print(f"  CONFLICT {rec['key']}: " + "; ".join(o["file"] for o in rec["occ"]))
    for rec in duplicates:
        print(f"  duplicate {rec['key']}: " + "; ".join(o["file"] for o in rec["occ"])
              + f" -> kept {rec['best']['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
