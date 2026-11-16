from agent_core.domain.approval import ApprovalDecision, ApprovalRequest


class DenyAllHandler:
    """Denies every request. The default, so gated tools never run by accident."""

    def __init__(
        self,
        reason: str = (
            "This tool requires approval and no approval handler is configured."
        ),
    ):
        self.reason = reason

    def request_approval(self, request: ApprovalRequest) -> ApprovalDecision:
        return ApprovalDecision.deny(self.reason)


class AutoApproveHandler:
    """Approves every request."""

    def request_approval(self, request: ApprovalRequest) -> ApprovalDecision:
        return ApprovalDecision.approve()
