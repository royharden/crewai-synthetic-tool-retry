"""Exercise CrewAI's pinned retry path with a fixed warehouse lookup."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os


SKU = "SYN-4401"
SUCCESS_TOKEN = "BIN-17"
UNAVAILABLE = "synthetic bin service unavailable"
OFFLINE_SETTINGS = (
    "CREWAI_DISABLE_TELEMETRY",
    "CREWAI_DISABLE_TRACKING",
    "OTEL_SDK_DISABLED",
    "PYTHON_DOTENV_DISABLED",
)


@dataclass
class SyntheticBinLookup:
    """Fail a fixed number of times before returning the synthetic bin."""

    fail_times: int
    events: list[str] = field(default_factory=list, init=False)

    def invoke(self, sku: str) -> str:
        if sku != SKU:
            raise ValueError("expected the fixed synthetic SKU")
        if len(self.events) < self.fail_times:
            self.events.append("raise")
            raise RuntimeError(UNAVAILABLE)
        self.events.append("return")
        return f"{SUCCESS_TOKEN} aisle K sku {sku}"


def run_lookup(*, fail_times: int) -> tuple[str, tuple[str, ...]]:
    """Send one structured action through CrewAI's tool executor."""

    if any(os.environ.get(setting) != "true" for setting in OFFLINE_SETTINGS):
        raise RuntimeError("set the offline study environment before importing CrewAI")

    from crewai.agents.parser import AgentAction
    from crewai.agents.tools_handler import ToolsHandler
    from crewai.tools import BaseTool
    from crewai.utilities.tool_utils import execute_tool_and_check_finality

    lookup = SyntheticBinLookup(fail_times)

    class BinLookupTool(BaseTool):
        name: str = "lookup_bin"
        description: str = "Look up the fixed synthetic warehouse SKU."

        def _run(self, sku: str) -> str:
            return lookup.invoke(sku)

    tool = BinLookupTool()
    action_input = json.dumps({"sku": SKU})
    action = AgentAction(
        thought="Find the bin for the synthetic SKU",
        tool=tool.name,
        tool_input=action_input,
        text=f"Action: {tool.name}\nAction Input: {action_input}",
    )
    result = execute_tool_and_check_finality(
        agent_action=action,
        tools=[tool.to_structured_tool()],
        tools_handler=ToolsHandler(),
        function_calling_llm=None,
    )
    return result.result, tuple(lookup.events)
