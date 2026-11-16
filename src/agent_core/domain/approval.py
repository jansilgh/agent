from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ApprovalRequest:
    """A pending tool call that needs a decision before it can run.

    tool_call_id: id of the model's tool call.
    tool_name: name of the tool.
    arguments: a copy of the validated arguments. Changing it has no effect on
        what is executed.
    description: the tool's description, to help the person deciding.
    """

    tool_call_id: str
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    description: str = ""


@dataclass(frozen=True)
class ApprovalDecision:
    """The outcome of an approval request.

    reason: shown to the model when the call is denied. Ignored when approved.
    """

    approved: bool
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.approved, bool):
            raise ValueError("approved must be a bool.")

        if self.reason is not None and not isinstance(self.reason, str):
            raise ValueError("reason must be a string or None.")

    @classmethod
    def approve(cls) -> "ApprovalDecision":
        return cls(approved=True)

    @classmethod
    def deny(cls, reason: str | None = None) -> "ApprovalDecision":
        return cls(approved=False, reason=reason)


class ApprovalHandler(Protocol):
    """Decides whether a tool marked `requires_approval` may run.

    - Block until a decision is available. The call happens on the agent's
      thread and is not subject to the tool timeout.
    - Implement your own timeout and return a denial when it expires.
    - Raising aborts the whole run (the conversation is rolled back) and the
      tool is not executed.
    """

    def request_approval(self, request: ApprovalRequest) -> ApprovalDecision: ...
