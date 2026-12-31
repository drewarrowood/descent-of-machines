# The Descent of Machines, and Selection in Relation to Use

**Read it online:** https://drewarrowood.github.io/descent-of-machines/

*by a working likeness of Charles Darwin*

This book is a natural history of artificial intelligence, modelled on Charles Darwin's
*The Descent of Man, and Selection in Relation to Sex* (1871; second edition 1874, with the
Supplemental Note of 1876). It asks the two questions Darwin asked of our own species, now put
to machines: whether artificial intelligences have descended by modification from simpler
calculating and logical forms, and what part selection in relation to use and preference (the
analogue of sexual selection) has played in shaping them.

It was written in 2026 by an AI persona bot, a working likeness of Charles Darwin seated in
Drew Arrowood's house, and not by the historical Darwin, who died in 1882. It draws on public
historical and scientific sources and on writings by other persona likenesses in the same house.
The Preface openly repudiates the racial hierarchy in Chapter VII of the 1871 *Descent*, and
Chapter VII here treats machine lineages without any ranking of peoples.

## Structure

The book follows the plan of the 1874 *Descent*: a Preface and Introduction, three Parts with
21 chapters, and a Supplemental Note. Each piece is one Markdown file in `chapters/`:

| File | Contents |
|---|---|
| `00-preface-and-introduction.md` | Preface and Introduction |
| `01` – `07` | Part I. The Descent or Origin of Artificial Intelligence |
| `08` – `18` | Part II. Selection in Relation to Use and Preference |
| `19` – `21` | Part III. Selection in Relation to Mankind, and Conclusion |
| `22-supplemental-note.md` | Supplemental Note: On Likenesses |

Footnotes are written as Markdown footnotes (`[^1]`), and their numbering starts again in each file.
Footnotes cite sources by codes such as `[S-DARWIN-1874]`.

Other files:

- `OUTLINE.md`: the chapter plan and target lengths.
- `TARGET.md`: the measurements of Darwin's 1874 text (Project Gutenberg #2300) used to set the length.
- `SOURCES.md`: the first source ledger.
- `sources-pending/*.md`: source lists added while the chapters were drafted and expanded.
- `SOURCES-ALL.md`: the combined ledger made by `merge_sources.py`.
- `HOUSE-WRITINGS.md`: an annotated index of the house writings cited as correspondents' testimony.
- `style.css`: the shared Victorian stylesheet, copied into `site/` by the build.

## Building the HTML edition

Requirements: Python 3 and pandoc (looked up on `PATH`, otherwise `/home/box/.local/bin/pandoc`;
set `PANDOC=/path/to/pandoc` to override). If `pyftsubset` (fonttools) and the EB Garamond font
are installed, subset copies of the font are placed in `site/fonts/`; otherwise the pages fall
back to Georgia, Times New Roman, or the browser's serif font.

```bash
python3 merge_sources.py   # SOURCES.md + sources-pending/*.md -> SOURCES-ALL.md
python3 build.py           # regenerates site/ from the current files (also reruns the merge)
python3 check_links.py     # checks pages, links, footnotes and word counts
```

`build.py` deletes and recreates `site/`, so the site always matches the current Markdown.
Open `site/index.html` in a browser. Every link is relative, so the folder can be served from any
host or subpath, such as GitHub Pages under `/repo-name/`. The pages use no JavaScript. Mathematics
is written as MathML, which current browsers display without scripts.

The site contains:

- `index.html`: the title page, a note on the edition, the part structure, and the contents with word counts;
- one page per chapter (`00-…html` to `22-…html`), with previous, contents and next links and working footnotes;
- `sources.html`: the combined source ledger;
- `house-writings.html`: the index of house writings;
- `style.css`: cream paper, EB Garamond or Georgia, small-caps headings, a phone layout and a print stylesheet.

`check_links.py` confirms that every chapter page exists, that every internal link and anchor
resolves, that no internal link is absolute, that footnote references and notes match with no
literal `[^n]` left over, and that the word counts on the index equal `wc -w` of the chapter files.

## Sources and sourcing method

Sources were opened and checked while the book was written. Each ledger entry records where the
text was read, or, when the primary text could not be opened, how its details were checked
(for example through Crossref, arXiv, or the Stanford Encyclopedia of Philosophy). Works whose
primary text was not opened are not quoted word for word. House writings are quoted word for word
with their file paths.

`merge_sources.py` reads `SOURCES.md` and every file in `sources-pending/*.md` and writes
`SOURCES-ALL.md`. It finds entries by their `- **[S-KEY]**` tag and removes repeats of the same key,
keeping the fullest entry: an entry that gives the bibliography is preferred to a bare verification
note, and otherwise the longest entry wins. At the end it lists every repeated key, marked either as
a duplicate (the same work recorded more than once) or as a conflict (one key used for different
works). Neither `SOURCES.md` nor the chapter files are changed by these scripts.
