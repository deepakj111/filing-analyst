"""Answer text as Markdown the pages can show.

Streamlit reads `$...$` and `$$...$$` as LaTeX. The agent writes dollar amounts and LaTeX
in the same answer ("$281,724 million ($281,724,000,000)" next to
"$$\\frac{\\$128,528}{\\$281,724} \\approx 45.62\\%$$"), so an amount's `$` opened a
formula that ran to the next amount, and a formula with "MD&A" in it failed to render.
Here a span between dollar signs stays a formula only when it holds a LaTeX command;
every other `$` is shown as a dollar sign, and a dollar sign inside a formula is written
without the character. A bare `&` in a formula is escaped unless the formula opens an
environment (`\\begin{aligned}`), where `&` marks the alignment. The API returns the text
unchanged.
"""

from __future__ import annotations

import re

_INLINE = re.compile(r"\$((?:\\.|[^$\\\n])+)\$")  # up to the next unescaped `$`, one line
_COMMAND = re.compile(r"\\[A-Za-z%]")  # \frac, \approx, \text, \%


def _formula(body: str) -> str:
    if "\\begin{" not in body:  # outside an environment, a bare & is text ("MD&A")
        body = re.sub(r"(?<!\\)&", r"\\&", body)
    # The Markdown parser ends an inline formula at any "$", escaped or not.
    return body.replace("\\$", r"\text{\textdollar}")


def answer_markdown(text: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(text):
        if text.startswith("$$", i):
            end = text.find("$$", i + 2)
            if end != -1 and _COMMAND.search(text, i + 2, end):
                out.append(f"$${_formula(text[i + 2 : end])}$$")
                i = end + 2
            else:
                out.append(r"\$\$")
                i += 2
        elif text.startswith("\\$", i):  # already escaped
            out.append(r"\$")
            i += 2
        elif text[i] == "$":
            m = _INLINE.match(text, i)
            if m and _COMMAND.search(m[1]):
                out.append(f"${_formula(m[1])}$")
                i = m.end()
            else:
                out.append(r"\$")
                i += 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)
