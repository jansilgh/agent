from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Usage:
    """Token usage and latency metrics for a model call or aggregate.

    Token counts are provider-reported and may be unavailable or partial.
    output_tokens includes reasoning tokens when reported by the provider.

    Aggregates sum known token counts and do not imply complete accounting.
    latency_seconds measures the full model-call duration, including retries
    and backoff, and excluding context construction and tool execution.

    Model calls performed during context construction are reported
    through AgentRunResult.context_usage.
    """

    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    latency_seconds: float | None = None

    def __post_init__(self) -> None:
        for name in ("input_tokens", "output_tokens", "reasoning_tokens"):
            value = getattr(self, name)

            if value is not None and (
                not isinstance(value, int) or isinstance(value, bool) or value < 0
            ):
                raise ValueError(f"{name} must be a non-negative integer or None.")

        latency = self.latency_seconds

        if latency is not None and (
            isinstance(latency, bool)
            or not isinstance(latency, (int, float))
            or latency < 0
        ):
            raise ValueError("latency_seconds must be a non-negative number or None.")

    @property
    def total_tokens(self) -> int | None:
        """Return the total only when both input and output token counts are known."""
        if self.input_tokens is None or self.output_tokens is None:
            return None
        return self.input_tokens + self.output_tokens

    @classmethod
    def aggregate(cls, usages: Iterable["Usage"]) -> "Usage":
        """Aggregate available token counts and measured latencies."""
        items = list(usages)

        def sum_tokens(values: list[int | None]) -> int | None:
            known = [value for value in values if value is not None]
            return sum(known) if known else None

        def sum_latencies(
            values: list[float | None],
        ) -> float | None:
            known = [value for value in values if value is not None]
            return sum(known) if known else None

        return cls(
            input_tokens=sum_tokens([usage.input_tokens for usage in items]),
            output_tokens=sum_tokens([usage.output_tokens for usage in items]),
            reasoning_tokens=sum_tokens([usage.reasoning_tokens for usage in items]),
            latency_seconds=sum_latencies([usage.latency_seconds for usage in items]),
        )


@dataclass(frozen=True)
class StepUsage:
    """Usage attributed to a particular agent step."""

    step: int
    usage: Usage

    def __post_init__(self) -> None:
        if self.step < 1:
            raise ValueError("step must be positive.")
