from agent_core.agent.approximate_token_counter import ApproximateTokenCounter
from agent_core.agent.context_policy import ContextPolicy
from agent_core.agent.context_strategy import ContextResult
from agent_core.agent.context_unit import ContextUnit
from agent_core.agent.conversation import Conversation
from agent_core.agent.token_counter import TokenCounter
from agent_core.domain.context_error import ContextBudgetError
from agent_core.domain.message import (
    AssistantMessage,
    Message,
    SystemMessage,
    ToolMessage,
)


class ContextBuilder:
    def __init__(
        self,
        policy: ContextPolicy | None = None,
        token_counter: TokenCounter | None = None,
    ):
        self.policy = policy or ContextPolicy()
        self.token_counter = token_counter or ApproximateTokenCounter()

    def build(
        self,
        conversation: Conversation,
        system_instruction: str | None = None,
    ) -> ContextResult:

        messages = conversation.get_messages()

        if system_instruction is not None:
            system_message = SystemMessage(content=system_instruction)

            system_indices = [
                index
                for index, message in enumerate(messages)
                if isinstance(message, SystemMessage)
            ]

            if system_indices:
                first_system_index = system_indices[0]

                messages = [
                    message
                    for message in messages
                    if not isinstance(message, SystemMessage)
                ]

                messages.insert(
                    first_system_index,
                    system_message,
                )
            else:
                messages.insert(0, system_message)

        units = self._group_messages(messages)

        selected_units = self._select_units(units)

        return ContextResult(
            messages=[message for unit in selected_units for message in unit.messages]
        )

    def _group_messages(self, messages: list[Message]) -> list[ContextUnit]:

        units: list[ContextUnit] = []
        index = 0

        while index < len(messages):
            message = messages[index]

            if isinstance(message, AssistantMessage) and message.tool_calls:
                tool_call_ids = {tool_call.id for tool_call in message.tool_calls}

                unit_messages: list[Message] = [message]
                index += 1

                while index < len(messages):
                    next_message = messages[index]

                    if not isinstance(next_message, ToolMessage):
                        break

                    if next_message.tool_call_id not in tool_call_ids:
                        break

                    unit_messages.append(next_message)
                    index += 1

                units.append(ContextUnit(messages=tuple(unit_messages)))
                continue

            units.append(ContextUnit(messages=(message,)))
            index += 1

        return units

    def _select_units(self, units: list[ContextUnit]) -> list[ContextUnit]:
        indexed_units = list(enumerate(units))

        mandatory_units = [
            (original_index, unit)
            for original_index, unit in indexed_units
            if unit.mandatory
        ]

        optional_units = [
            (original_index, unit)
            for original_index, unit in indexed_units
            if not unit.mandatory
        ]

        selected = list(mandatory_units)

        message_count = sum(len(unit.messages) for _, unit in selected)
        token_count = sum(self._count_tokens_in_unit(unit) for _, unit in selected)

        if self.policy.max_tokens is not None and token_count > self.policy.max_tokens:
            raise ContextBudgetError(
                "Mandatory messages exceed the configured token budget."
            )

        if optional_units:
            newest_unit = optional_units[-1][1]

            if (
                self.policy.max_tokens is not None
                and token_count + self._count_tokens_in_unit(newest_unit)
                > self.policy.max_tokens
            ):
                raise ContextBudgetError(
                    "Mandatory messages plus the newest context unit exceed "
                    "the configured token budget."
                )

            if (
                self.policy.max_messages is not None
                and message_count + len(newest_unit.messages) > self.policy.max_messages
            ):
                raise ContextBudgetError(
                    "Mandatory messages plus the newest context unit exceed "
                    "the configured message budget."
                )

        for original_index, unit in reversed(optional_units):
            unit_message_count = len(unit.messages)
            unit_token_count = self._count_tokens_in_unit(unit)

            if (
                self.policy.max_messages is not None
                and message_count + unit_message_count > self.policy.max_messages
            ):
                break

            if (
                self.policy.max_tokens is not None
                and token_count + unit_token_count > self.policy.max_tokens
            ):
                break

            selected.append((original_index, unit))
            message_count += unit_message_count
            token_count += unit_token_count

        selected.sort(key=lambda item: item[0])

        return [unit for _, unit in selected]

    def _count_tokens_in_unit(self, unit: ContextUnit) -> int:
        return sum(
            self.token_counter.count_message(message) for message in unit.messages
        )
