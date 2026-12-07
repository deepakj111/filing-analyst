"""An agent as one eval run configures it, and the final agent the service runs (D-037).

The eval runner and the API both build the agent with `run_setup`, so the service runs
the configuration that was tested. A test checks `FINAL` against the analyst test
split's committed `final` run.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from filing_analyst.agent.critic import criticise
from filing_analyst.agent.loop import AgentResult, run_agent
from filing_analyst.agent.orchestrator import run_orchestrator
from filing_analyst.agent.toolset import Tool
from filing_analyst.config import get_settings
from filing_analyst.generate.answer import Answer


@dataclass(frozen=True)
class AgentSetup:
    tools: str = "all"
    step_limit: int = 12
    verify: bool = False
    orchestrate: bool = False
    critic: bool = False
    model: str | None = None  # None: the configured generation model
    thinking_budget: int | None = None

    @classmethod
    def from_run(cls, run: dict[str, Any]) -> AgentSetup:
        """The agent of an eval config's `[[run]]` with `context = "agent"`."""
        return cls(
            tools=str(run["tools"]),
            step_limit=int(run.get("step_limit", 12)),
            verify=bool(run.get("verify")),
            orchestrate=bool(run.get("orchestrate")),
            critic=bool(run.get("critic")),
            model=run.get("model"),
            thinking_budget=run.get("thinking_budget"),
        )


# The frozen final agent (D-037): one worker per company, a combiner, the verifier, and
# the critic whose revision the verifier checks; xbrl_facts, search_filing, calculator.
FINAL = AgentSetup(tools="no_sections", step_limit=6, verify=True, orchestrate=True, critic=True)


def run_setup(
    setup: AgentSetup,
    llm: Any,
    question: str,
    tools: list[Tool],
    check: Callable[[Answer], list[str]] | None,
) -> AgentResult:
    """Run the agent `setup` describes. `check` is the verifier; it is used only when
    `setup.verify` is on."""
    model = setup.model or get_settings().generation_model
    check = check if setup.verify else None
    loop = run_orchestrator if setup.orchestrate else run_agent
    result = loop(
        llm,
        question,
        tools,
        model=model,
        step_limit=setup.step_limit,
        thinking_budget=setup.thinking_budget,
        check=check,
    )
    if setup.critic:
        result = criticise(
            llm, question, result, model=model, thinking_budget=setup.thinking_budget, check=check
        )
    return result
