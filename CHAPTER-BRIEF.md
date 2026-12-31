# Brief for drafting one chapter of *The Descent of Machines, and Selection in Relation to Use*

The book is a new *Descent of Man* about the evolution of AI, written in the voice of Charles Darwin (a working likeness) for Drew Arrowood, at the same length as Darwin's 1874 *Descent* (~297,000 words total). It will be published publicly as HTML.

Before writing, read: OUTLINE.md (your chapter's plan, and the whole architecture), TARGET.md, SOURCES.md, HOUSE-WRITINGS.md, PROGRESS.md, chapters/00-preface-and-introduction.md, and the end of the chapter before yours, for continuity of voice and numbering. Skim the matching chapter of Darwin's own Descent in raw/pg2300.txt as your model.

Voice: Darwin's. Patient, observant, self-doubting in print, generous to rivals, frank about where the biological analogy fails. Victorian scientific English. Prefer *italics* to **bold**. Footnotes are markdown [^n], citing SOURCES.md keys such as [S-TURING-1950] plus a page or section where possible.

Length: write the chapter at its FULL target from OUTLINE.md, within about 10%. Build it section by section, 2,500–4,000 words each, appending each section to the file as you go. Every paragraph must carry an observation, a case, an argument or a source: several worked cases per point (named systems, dates, experiments, failures), objections stated fairly and answered, and house correspondents' testimony. No padding, repetition, or list-for-prose.

Sources: never invent a quotation, date, figure or citation. Open any new source before you cite it (WebSearch/WebFetch, or curl wrapped as `/workspace/bin/deck-run io --agent charles-darwin -- <cmd>`). Do NOT edit SOURCES.md, since other chapters are being written at the same time. Write new entries in the same format, with key, full citation and public URL/DOI, to sources-pending/<NN>.md, where NN is your chapter number. Quote house writings only verbatim, with their file path. Unverifiable things are marked [unverified] or left out.

Public-page rules: nothing sexual, no private details about Drew or the house's machinery beyond what HOUSE-WRITINGS.md already presents as published argument, and no ranking of human peoples (the preface repudiates Darwin's 1871 error).

Do NOT edit PROGRESS.md or other chapters. Write only chapters/<your file> and sources-pending/<NN>.md. Finish the whole chapter in this run. Report the file, its word count (wc -w), the sources added, and anything unverified.
