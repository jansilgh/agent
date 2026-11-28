import re
from collections.abc import Callable
from typing import Protocol

from agent_core.domain.agent_run_result import AgentRunResult, AgentRunStatus
from agent_core.domain.tool import Tool

_NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")

DEFAULT_SUB_AGENT_TIMEOUT_SECONDS = 120.0


class SubAgent(Protocol):
    """Anything that can run one self-contained task and report how it went.

    AgentApplication satisfies this protocol.
    """

    def run(self, text: str) -> AgentRunResult: ...


class SubAgentError(Exception):
    """Raised inside the tool when a delegated run does not complete."""


def create_sub_agent_tool(
    agent: SubAgent,
    *,
    name: str,
    description: str,
    timeout_seconds: float = DEFAULT_SUB_AGENT_TIMEOUT_SECONDS,
    max_output_chars: int = 10**4,
    requires_approval: bool = False,
    on_result: Callable[[AgentRunResult], None] | None = None,
) -> Tool:
    """Expose an agent to another agent as a tool.

    Each call runs the sub-agent on a fresh conversation containing only the
    given task, so the task must be self-contained. The sub-agent's final
    response is returned to the parent. If the run does not complete, the tool
    fails and the parent model sees the reason.

    description: required. The parent model decides when to delegate based on it.
    timeout_seconds: should cover the sub-agent's whole run (all its steps).
        On timeout the parent stops waiting, but the sub-agent keeps running
        in the background.
    requires_approval: gate the delegation itself with the parent's
        ApprovalHandler.
    on_result: called with the sub-agent's AgentRunResult, including failed
        runs, from the tool's worker thread to collect usage.
    """
    if not isinstance(name, str) or not _NAME_PATTERN.fullmatch(name):
        raise ValueError(
            "name must be 1-64 characters: letters, digits, hyphens, underscores."
        )

    if not isinstance(description, str) or not description.strip():
        raise ValueError("description must be a non-empty string.")

    def delegate(task: str) -> str:
        if not task.strip():
            raise ValueError("task must not be empty.")

        result = agent.run(text=task)

        if on_result is not None:
            on_result(result)

        if result.status != AgentRunStatus.COMPLETED:
            reason = f"status={result.status.value}"

            if result.error_code is not None:
                reason += f", error_code={result.error_code.value}"

            raise SubAgentError(
                f"Sub-agent '{name}' did not complete ({reason}): "
                f"{result.error or 'no error reported'}"
            )

        return result.response or ""

    return Tool(
        name=name,
        function=delegate,
        description=description,
        parameters_schema={
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": (
                        "The complete task for the sub-agent. It cannot see "
                        "this conversation, so include all the information it needs."
                    ),
                }
            },
            "required": ["task"],
            "additionalProperties": False,
        },
        max_output_chars=max_output_chars,
        timeout_seconds=timeout_seconds,
        requires_approval=requires_approval,
    )
