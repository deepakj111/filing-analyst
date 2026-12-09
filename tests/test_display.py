"""Answer text as Markdown for the pages: dollar amounts beside LaTeX."""

from __future__ import annotations

from filing_analyst.display import answer_markdown


def test_dollar_amounts_are_shown_as_dollar_signs() -> None:
    text = "Revenue: $281,724 million ($281,724,000,000)."
    assert answer_markdown(text) == r"Revenue: \$281,724 million (\$281,724,000,000)."


def test_a_display_formula_stays_a_formula() -> None:
    text = r"Margin: $$\frac{\$7,205}{\$37,895} \approx 19.01\%$$ and $5 million."
    assert answer_markdown(text) == (
        r"Margin: $$\frac{\text{\textdollar}7,205}{\text{\textdollar}37,895} \approx 19.01\%$$"
        r" and \$5 million."
    )


def test_an_inline_formula_after_an_amount_stays_a_formula() -> None:
    text = r"Up $3 million ($45.6\% - 30.8\% \approx 14.8\%$)."
    assert answer_markdown(text) == r"Up \$3 million ($45.6\% - 30.8\% \approx 14.8\%$)."


def test_an_ampersand_in_a_formula_is_escaped() -> None:
    text = r"$$30.80\% \quad (\text{ reported as } 31\%\text{ in MD&A})$$"
    assert answer_markdown(text) == r"$$30.80\% \quad (\text{ reported as } 31\%\text{ in MD\&A})$$"


def test_an_ampersand_that_aligns_lines_is_kept() -> None:
    text = r"$$\begin{aligned} \text{Total} &= \$45,183 + \$12,004 \\ &= \$57,187 \end{aligned}$$"
    assert answer_markdown(text) == (
        r"$$\begin{aligned} \text{Total} &= \text{\textdollar}45,183 + \text{\textdollar}12,004"
        r" \\ &= \text{\textdollar}57,187 \end{aligned}$$"
    )


def test_escaped_dollars_and_plain_text_are_unchanged() -> None:
    assert answer_markdown(r"Paid \$5 billion.") == r"Paid \$5 billion."
    assert answer_markdown("No figures here.") == "No figures here."
    assert answer_markdown("$$ $$") == r"\$\$ \$\$"


def test_a_dollar_sign_inside_an_inline_formula_does_not_end_it() -> None:
    text = r"Sum: $\$6,014\text{ million} + \$390\text{ million}$."
    assert answer_markdown(text) == (
        r"Sum: $\text{\textdollar}6,014\text{ million} + \text{\textdollar}390\text{ million}$."
    )
