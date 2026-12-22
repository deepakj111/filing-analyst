"""Streamlit pages over the API: ask a question, compare peers, screen companies.

    uv run --extra ui streamlit run src/filing_analyst/ui.py

Each answer shows its status, the cited pages (with a link to the filing on EDGAR), the
XBRL facts, the calculations, what the verifier and the critic found, and the agent's
trace. The page talks to the API over HTTP (FILING_ANALYST_API_URL, default
http://localhost:8000) and holds no state beyond the session's last answers.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
import streamlit as st

from filing_analyst.display import answer_markdown

API_URL = os.environ.get("FILING_ANALYST_API_URL", "http://localhost:8000")
TIMEOUT = 600.0  # seconds; a live comparison of many companies can take minutes
# The most companies /compare and /screen accept: the most the orchestrator splits
# (agent.orchestrator.MAX_COMPANIES; a test keeps the two equal).
MAX_COMPANIES = 12
REPO = "https://github.com/deepakj111/filing-analyst"
# Shown as buttons when the API lists them: one of each kind of answer.
STARTERS = {
    "A ratio, with its arithmetic": "analyst_ratio_010",
    "A reason from the filing's text": "analyst_narrative_012",
    "A question with a false premise": "analyst_false_premise_002",
    "Something the filing doesn't report": "analyst_unanswerable_003",
}
DISCLAIMER = (
    "Answers are written by an AI model from public SEC filings and can be wrong: check each "
    "figure against the filing it cites. Not investment advice, and not affiliated with the SEC "
    "or the companies shown."
)
LINKS = {"source": st.column_config.LinkColumn("source", display_text="EDGAR")}


@st.cache_data(ttl=60, show_spinner=False)
def fetch(path: str) -> Any:
    r = httpx.get(f"{API_URL}{path}", timeout=10.0)
    r.raise_for_status()
    return r.json()


def get(path: str) -> Any:
    try:
        return fetch(path)  # a failure raises, so it isn't cached and the next run asks again
    except httpx.HTTPError:
        return None


def post(path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    r = httpx.post(f"{API_URL}{path}", json=body, timeout=TIMEOUT)
    try:
        return r.status_code, r.json()
    except ValueError:  # not JSON, such as a server's plain-text "Internal Server Error"
        status = r.status_code if r.is_error else 502
        return status, {"detail": f"HTTP {r.status_code}: {r.text[:200] or 'no response body'}"}


def show_answer(body: dict[str, Any]) -> None:
    if body["status"] == "no_answer":
        st.error(body["answer"])
    elif body["status"] == "declined":
        st.warning("The filings don't support a full answer; see what is missing.")
        st.markdown(answer_markdown(body["answer"]))
    else:
        st.markdown(answer_markdown(body["answer"]))

    usage = body["usage"]
    split = (
        f" · split by company: {', '.join(body['companies'])}" if len(body["companies"]) > 1 else ""
    )
    st.caption(
        f"{body['steps']} steps, {body['tool_calls']} tool calls, "
        f"stopped: {body['stopped']}{split} · "
        f"{usage['input_tokens']:,} tokens in, {usage['output_tokens']:,} out · "
        f"~${usage['cost_usd']:.3f} · model time {usage['model_seconds']:.0f} s · {body['model']}"
        + (" · replayed from the cache" if body["replay"] else "")
    )

    verifier = body["verifier"]
    if verifier["figures"]:
        found = verifier["figures"] - len(verifier["unconfirmed"])
        st.info(answer_markdown(
            f"Verifier: {found} of {verifier['figures']} figures found in what the answer cites."
            + (
                f" Not found: {', '.join(verifier['unconfirmed'])}. A figure computed from "
                "cited inputs is not counted as found; see the calculations."
                if verifier["unconfirmed"]
                else ""
            )
            + (
                f" Too round to check by matching: {', '.join(verifier['too_round'])}."
                if verifier.get("too_round")
                else ""
            )
        ))  # fmt: skip
    critic = body["critic"]
    if critic and critic["revised"]:
        st.caption(f"The critic revised the answer: {answer_markdown(critic['problem'])}")
    elif critic and critic["verdict"] == "ok":
        st.caption("The critic accepted the answer.")

    if body["citations"]:
        st.subheader("Cited pages")
    for c in body["citations"]:
        with st.expander(
            f"{c['company'] or c['filing']} · {c['filing'].replace('_', ' ')} · page {c['page']}"
        ):
            if c["url"]:
                st.markdown(f"[The filing on EDGAR]({c['url']})")
            st.text(c["text"] or "(not in the corpus)")
    show_facts(body["facts"])
    if body["calculations"]:
        st.subheader("Calculations")
        st.dataframe([
            {"company": c["worker"] or "", "expression": c["expression"],
             "inputs": ", ".join(f"{k} = {v:,.6g}" for k, v in c["inputs"].items()),
             "result": "" if c["result"] is None else f"{c['result']:,.6g}",
             "error": c["error"] or ""}
            for c in body["calculations"]
        ], hide_index=True, width="stretch")  # fmt: skip
    with st.expander("Trace"):
        st.json(body["trace"], expanded=False)


def amount(value: float, unit: str) -> str:
    if unit == "percent":
        return f"{value:.1f}%"
    if unit == "USD":
        return f"{'-' if value < 0 else ''}${abs(value) / 1e6:,.1f}M"
    return f"{value:,.2f} {unit}"


def show_facts(facts: list[dict[str, Any]]) -> None:
    """The cited facts as the XBRL store reports them, then the ones it has no row for."""
    rows = list({
        (f["filing"], r["concept"], r["unit"], r["period_end"]): {
            "filing": f["filing"], "concept": r["concept"], "fiscal year": str(r["fiscal_year"]),
            "period end": r["period_end"], "value": amount(r["value"], r["unit"]),
            "source": r["url"],
        }
        for f in facts for r in f["reported"]
    }.values())  # fmt: skip
    if rows:
        st.subheader("XBRL facts cited, as reported")
        st.dataframe(rows, hide_index=True, width="stretch", column_config=LINKS)
    loose = [f for f in facts if not f["reported"]]
    if loose:
        st.caption(
            "Cited as facts, but matching no tagged XBRL value: "
            + "; ".join(f"{f['fact']} ({f['filing']})" for f in loose).replace("$", r"\$")
        )


def show_ratios(body: dict[str, Any]) -> None:
    """The no-model table for a comparison or a screen (D-050)."""
    if body["year_ends_apart_days"]:
        st.warning(
            "These companies' fiscal years with the same label end up to "
            f"{round(body['year_ends_apart_days'] / 30.4)} months apart. The ranking follows each "
            "company's own label, not the calendar."
        )
    rows = []
    for c in body["cells"]:
        inputs = {i["metric"].replace("_", " "): amount(i["value"], "USD") for i in c["inputs"]}
        rows.append({
            "company": c["company"], "fiscal year": str(c["fiscal_year"]),
            "year end": c["inputs"][0]["period_end"] if c["inputs"] else "",
            "ratio": amount(c["value"], body["unit"]) if c["value"] is not None else c["missing"],
            **inputs, "source": c["inputs"][0]["url"] if c["inputs"] else None,
        })  # fmt: skip
    st.dataframe(rows, hide_index=True, width="stretch", column_config=LINKS)
    st.caption(
        "Computed from SEC's XBRL facts with no model, from the latest 10-K that reports each "
        "year. Hover over the table to download it as CSV."
    )


def run(path: str, request: dict[str, Any], key: str) -> None:
    with st.spinner("The agent is reading the filings…"):
        try:
            status, body = post(path, request)
        except httpx.HTTPError as exc:
            st.session_state[key] = {"error": f"Request failed: {exc}"}
            return
    if status == 200:
        st.session_state[key] = body
    else:
        detail = body.get("detail", f"HTTP {status}")
        st.session_state[key] = {"error": detail if isinstance(detail, str) else str(detail)}


def show_result(key: str) -> None:
    body = st.session_state.get(key)
    if body is None:
        return
    if "error" in body:
        st.error(body["error"])
    else:
        if body["question"]:
            st.caption(answer_markdown(f"Asked: {body['question']}"))
        show_answer(body)


def pick(examples: list[dict[str, Any]], endpoint: str, prefix: str) -> None:
    """A selectbox of the evaluated questions for one endpoint. Choosing one fills the
    form below it, through the form widgets' session-state keys."""
    mine = {e["question"]: e["request"] for e in examples if e["endpoint"] == endpoint}
    if not mine:
        return

    def fill() -> None:
        request = mine.get(st.session_state[f"{prefix}_example"])
        if request is None:
            return
        if endpoint == "/ask":
            st.session_state["ask_question"] = request["question"]
            return
        st.session_state[f"{prefix}_tickers"] = list(request["tickers"])
        st.session_state[f"{prefix}_ratio"] = request["ratio"]
        if endpoint == "/compare":
            st.session_state["compare_year"] = int(request["fiscal_year"])
            st.session_state["compare_which"] = "highest" if request["highest"] else "lowest"
        else:
            st.session_state["screen_year"] = int(request["to_year"])

    st.selectbox(
        f"Evaluated questions ({len(mine)})", ["", *mine], key=f"{prefix}_example",
        on_change=fill, format_func=lambda q: q or "Choose one, or write your own below",
    )  # fmt: skip


def ask_page(examples: list[dict[str, Any]], ready: bool, replay: bool) -> None:
    st.write(
        "Pick a question. This demo replays the answers that were evaluated; the Compare and "
        "Screen tabs work for any covered company."
        if replay
        else "Any question about the covered companies' filings and XBRL figures."
    )
    by_id = {e["id"]: e["question"] for e in examples if e["endpoint"] == "/ask"}
    starters = {label: by_id[i] for label, i in STARTERS.items() if i in by_id}
    chosen = None
    for column, (label, text) in zip(st.columns(max(len(starters), 1)), starters.items(),
                                     strict=False):  # fmt: skip
        if column.button(label, width="stretch", disabled=not ready):
            chosen = st.session_state["ask_question"] = text
    pick(examples, "/ask", "ask")
    question = st.text_area(
        "Question",
        key="ask_question",
        height=100,
        max_chars=1000,
        help="Don't enter personal or confidential information.",
    ).strip()
    unknown = replay and bool(question) and question not in by_id.values()
    if unknown:
        st.caption("Not one of the evaluated questions, so this demo has no answer to replay.")
    clicked = st.button("Ask", type="primary", disabled=not ready or len(question) < 3 or unknown)
    if clicked or chosen:
        run("/ask", {"question": chosen or question}, "ask_result")
    show_result("ask_result")


def form_defaults(prefix: str, metrics: list[dict[str, Any]], year: int) -> None:
    st.session_state.setdefault(f"{prefix}_tickers", [])
    st.session_state.setdefault(f"{prefix}_ratio", metrics[0]["key"] if metrics else "")
    st.session_state.setdefault(f"{prefix}_year", year)


def company_options(companies: list[dict[str, Any]]) -> dict[str, str]:
    return {c["ticker"]: f"{c['name']} ({c['ticker']})" for c in companies}


def table_then_agent(
    prefix: str, table: dict[str, Any], agent: tuple[str, dict[str, Any]],
    examples: list[dict[str, Any]], replay: bool,
) -> None:  # fmt: skip
    """The look-up's table for the form as it stands, then the agent's answer on request.
    In replay the agent has answers only for the evaluated selections."""
    path, request = agent
    status, body = post("/ratios", table)
    if status != 200:
        st.error(str(body.get("detail", f"HTTP {status}")))
        return
    show_ratios(body)
    known = any(e["endpoint"] == path and e["request"] == request for e in examples)
    if replay and not known:
        st.caption(
            "The agent's written answer is replayed for the evaluated selections only: choose one "
            "from the list above to see it."
        )
        return
    key = f"{prefix}_result"
    if st.button("Ask the agent for a cited answer", key=f"{prefix}_agent"):
        run(path, request, key)
        st.session_state[f"{key}_for"] = request
    if st.session_state.get(f"{key}_for") == request:
        show_result(key)


def compare_page(
    examples: list[dict[str, Any]], companies: list[dict[str, Any]],
    metrics: list[dict[str, Any]], ready: bool, replay: bool,
) -> None:  # fmt: skip
    st.write(
        "Which of a few companies had the highest or lowest value of a ratio in a fiscal year."
    )
    pick(examples, "/compare", "compare")
    form_defaults("compare", metrics, 2025)
    st.session_state.setdefault("compare_which", "highest")
    options = company_options(companies)
    labels = {m["key"]: m["label"] for m in metrics}
    tickers = st.multiselect(
        "Companies",
        list(options),
        key="compare_tickers",
        format_func=lambda t: options.get(t, t),
        max_selections=MAX_COMPANIES,
    )
    ratio = st.selectbox(
        "Ratio", list(labels), key="compare_ratio", format_func=lambda k: labels.get(k, k)
    )
    year = st.number_input("Fiscal year (each company's own label)", 2023, 2026,
                           key="compare_year")  # fmt: skip
    which = st.radio("Which", ["highest", "lowest"], key="compare_which", horizontal=True)
    if ready and len(tickers) >= 2:
        body = {"tickers": tickers, "ratio": ratio, "fiscal_year": int(year),
                "highest": which == "highest"}  # fmt: skip
        table = {"tickers": tickers, "ratio": ratio, "fiscal_years": [int(year)]}
        table_then_agent("compare", table, ("/compare", body), examples, replay)


def screen_page(
    examples: list[dict[str, Any]], companies: list[dict[str, Any]],
    metrics: list[dict[str, Any]], ready: bool, replay: bool,
) -> None:  # fmt: skip
    st.write(
        f"Which of up to {MAX_COMPANIES} companies saw a ratio fall from one year to the next."
    )
    pick(examples, "/screen", "screen")
    form_defaults("screen", metrics, 2025)
    options = company_options(companies)
    labels = {m["key"]: m["label"] for m in metrics}
    tickers = st.multiselect(
        "Companies",
        list(options),
        key="screen_tickers",
        format_func=lambda t: options.get(t, t),
        max_selections=MAX_COMPANIES,
    )
    ratio = st.selectbox(
        "Ratio", list(labels), key="screen_ratio", format_func=lambda k: labels.get(k, k)
    )
    y1 = st.number_input("Fiscal year", 2024, 2026, key="screen_year")
    st.caption(f"Compared with fiscal {int(y1) - 1}.")
    if ready and len(tickers) >= 2:
        body = {"tickers": tickers, "ratio": ratio, "from_year": int(y1) - 1, "to_year": int(y1)}
        years = [int(y1) - 1, int(y1)]
        table = {"tickers": tickers, "ratio": ratio, "fiscal_years": years}
        table_then_agent("screen", table, ("/screen", body), examples, replay)


def main() -> None:
    st.set_page_config(page_title="filing-analyst", page_icon="📄", layout="centered")
    st.title("filing-analyst")
    st.write(
        "Answers questions across companies' SEC filings, shows the sources and the arithmetic, "
        "and lists the amounts it could not confirm."
    )
    st.caption(DISCLAIMER)

    health = get("/health")
    companies = get("/companies") or []
    metrics = get("/metrics") or []
    examples = get("/examples") or []
    with st.sidebar:
        if health is None:
            st.error("The service is not reachable. Reload the page in a moment.")
        else:
            st.success(f"{health['companies']} companies · {health['filings']} filings")
            if health["replay"]:
                st.info(
                    "Replay mode: the agent's answers are the ones scored in the evaluation, "
                    "served from a cache with no model call. The ratio tables are computed live."
                )
        st.markdown(
            "An agent queries XBRL figures, searches the 10-Ks and computes with a "
            "calculator. A question about several companies gets one worker per company. "
            "A verifier checks each amount against what the answer cites (not percentages or "
            "fiscal periods), and a critic reviews the answer before it is returned."
        )
        st.markdown(f"[Code, evaluation and limits]({REPO})")
        if companies:
            with st.expander("Covered companies"):
                st.write(", ".join(f"{c['name']} ({c['ticker']})" for c in companies))

    ready = health is not None
    replay = bool(health and health["replay"])
    ask_tab, compare_tab, screen_tab = st.tabs(["Ask", "Compare", "Screen"])
    with ask_tab:
        ask_page(examples, ready, replay)
    with compare_tab:
        compare_page(examples, companies, metrics, ready, replay)
    with screen_tab:
        screen_page(examples, companies, metrics, ready, replay)


main()
