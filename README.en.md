# Exam Sheet Builder · 1.3.0

Turn course materials into a compact, editable formula sheet for exams that permit reference notes.

[中文说明](README.md) · [Sample PDF](examples/series.pdf) · [Source fragment](examples/series.tex) · [Standalone TeX](examples/series-standalone.tex) · [Check report](examples/series-checks.json)

**Default layout.** A cropped view of the [statistics starter](examples/quickstart.tex) shows the three-column A4 layout, inline headings, highlighted terms, cautions and Python code.

![A4 excerpt showing mean, variance and their calculation](examples/quickstart.png)

**Full example.** The [landscape configuration](examples/landscape.json) produces an A5 sheet and an optional offline review.

![One A5 page with three columns of bilingual convergence tests, boundary cases and power series](examples/series.png)

Download [the offline review](examples/series-review.html), open it in a browser, switch to English, and search for Q2. The navigation points link a practice question to the radius, endpoint rules and supporting tests. Print the PDF. See also the [topic index](examples/series-audit.md), [practice questions](examples/questions.md) and [design comparison in Chinese](COMPARISON.md).

## Use with an agent

Copy the entire [cheating-paper-builder directory](skills/cheating-paper-builder) into the skills directory supported by your client. Keep its name and folder structure. The skill instructions are in Chinese and support English output. Attach your course material and state the rules for the exam.

> Make a double-sided A4 sheet in English. Body text must be at least 7 pt. No worked examples. Keep assumptions beside each theorem and check both endpoints of each power series. Include editable LaTeX.

The agent extracts and organizes material. The local command below takes a trusted LaTeX body as input. It cannot parse slides or infer a syllabus on its own.

## Run the sample locally

Use Python 3.9+, XeLaTeX, Poppler (pdfinfo, pdftoppm and pdftotext), and Chinese fonts. No third-party Python modules are required. On Debian or Ubuntu, install the packages you need.

~~~bash
sudo apt-get install python3 texlive-xetex texlive-latex-extra texlive-lang-chinese fonts-noto-cjk poppler-utils
python3 skills/cheating-paper-builder/scripts/build.py examples/quickstart.tex --out build/quickstart
python3 skills/cheating-paper-builder/scripts/build.py examples/series.tex \
  --out build/series --layout examples/landscape.json \
  --require Dirichlet --require 幂级数 --audit examples/series-map.json --review
~~~

Open CheatSheet.pdf in build/quickstart or build/series. The folder also contains editable CheatSheet.tex, a PNG of each page and checks.json. Choose a fresh output directory for each build. Font availability can affect line wrapping.

## Customize

Write a UTF-8 body without a preamble. Use `\SheetColumns` for configurable columns or a fixed number for a local override.

~~~tex
\begin{sheetcols}{\SheetColumns}
\topic{Power series}
\keyterm{Radius} For \(0<R<\infty\), convergence is absolute when \(|x-a|<R\).\par
\warningline[Check]{Test \(x=a-R\) and \(x=a+R\) separately.}
\end{sheetcols}
~~~

Use `python3 skills/cheating-paper-builder/scripts/build.py body.tex --out build/my-sheet` to build your own fragment. Run the script with --help for options. The defaults are portrait A4, at most two PDF pages, three columns, 7 mm margins, and 6 to 6.5 pt body text. Set --pages 1 for a single side. Set --min-pt to the exam minimum. For figures, use --figures with a flat directory of referenced images and include their full filenames, e.g. `\includegraphics[width=\linewidth]{figures/curve.pdf}`.

The builder tries sizes in 0.5 pt steps down to the floor. It never edits your prose. If the sheet cannot fit, split long equations or revise the content. Exit codes are 0 for a successful check, 1 for a build failure and 2 for argument errors.

Review the previews and warnings before printing. Margin checks use 144 dpi grayscale with about 0.8 mm of tolerance. Keywords depend on PDF text extraction. Check the math, subscript sizes, overlaps, course rules and physical printability separately. Only compile trusted TeX. Shell escape is off, but TeX can still access local files.

## Review and revise

- Set --columns auto to try alternative column widths before reducing the body size. Use \SheetColumns and omit manual column breaks for this option. The column_depth arrays in checks.json estimate how far down each column the ink extends. Mixed layouts and full-width footers affect this estimate.
- Use --theme lecture (default) for inline headings or --theme lecture-mono to print the same layout in grayscale. The classic ink and mono themes default to 5 mm margins and 5.5 to 7 pt body text. Pass --layout followed by a previous layout.json to reuse its settings. Explicit options override the file. Only layout values are saved, including the chosen column count.
- Use --audit with a [JSON array](examples/series-map.json). Each record needs a unique id, a topic, a source and a nonempty needs list. Give each target one short ASCII identifier such as radius. Place \sheetmark{radius} directly before the relevant line content. Several questions can share the same mark. An optional note goes in the index. Missing marks block the final PDF unless the record has "required": false.
- Coordinates come from the final XeLaTeX page. The report checks for the presence of marks. Only a separate review of each question can assess whether all necessary steps are present and correct.
- With --review, open review.html offline and export notes before closing it. The notes do not change the PDF automatically. Keep private reports and source references out of public uploads. The example uses original practice questions.

## Tests

~~~bash
python3 -m unittest discover -s tests -v
~~~

The integration tests run XeLaTeX and Poppler and include a clean rebuild from the generated source.
