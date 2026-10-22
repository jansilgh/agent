from operator import index

from agent.conversation import Conversation
from agent.context_policy import ContextPolicy
from agent.context_unit import ContextUnit
from agent.approximate_token_counter import ApproximateTokenCounter
from agent.token_counter import TokenCounter
from domain.message import (
    SystemMessage,
    AssistantMessage,
    ToolMessage,
    Message
)

class ContextBuilder:
    def __init__(
            self,
            policy: ContextPolicy | None = None,
            token_counter: TokenCounter | None = None
    ):
        self.policy = policy or ContextPolicy()
        self.token_counter = (
                token_counter
                or ApproximateTokenCounter()
        )

    def build(
            self,
            conversation: Conversation,
            system_instruction: str | None = None,
    ) -> list[Message]:

        messages = conversation.get_messages()

        if system_instruction is not None:
            system_message = SystemMessage(
                content=system_instruction
            )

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
                messages.insert(
                    0,
                    system_message
                )

        units = self._group_messages(
            messages
        )

        selected_units = self._select_units(
            units
        )

        return [
            message
            for unit in selected_units
            for message in unit.messages
            ]

    def _group_messages(
            self,
            messages: list[Message]
    ) -> list[ContextUnit]:

        units = []
        index = 0

        while index < len(messages):

            message = messages[index]

            if (
                    isinstance(message, AssistantMessage)
                    and message.tool_calls
            ):
                tool_call_ids = {
                    tool_call.id
                    for tool_call in message.tool_calls
                }

                unit_messages = [message]
                index += 1

                while (
                        index < len(messages)
                        and isinstance(
                            messages[index],
                            ToolMessage
                        )
                        and messages[index].tool_call_id
                        in tool_call_ids
                ):
                    unit_messages.append(
                        messages[index]
                    )
                    index += 1

                units.append(
                    ContextUnit(
                        messages=tuple(unit_messages)
                    )
                )

                continue

            units.append(
                ContextUnit(
                    messages=(message,)
                )
            )

            index += 1

        return units


    def _select_units(
            self,
            units: list[ContextUnit]
    ) -> list[ContextUnit]:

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

        message_count = sum(
            len(unit.messages)
            for _, unit in selected
        )

        token_count = sum(
            self._count_tokens_in_unit(unit)
            for _, unit in selected
        )

        if (
            self.policy.max_tokens is not None
            and token_count > self.policy.max_tokens
        ):
            raise ValueError(
                'Mandatory messages exceed the configured token budget.'
            )

        for original_index, unit in reversed(optional_units):
            unit_message_count = len(unit.messages)

            if (
                self.policy.max_messages is not None
                and (
                    message_count + unit_message_count
                    > self.policy.max_messages
                )
            ):
                continue

            unit_token_count = self._count_tokens_in_unit(unit)

            if (
                self.policy.max_tokens is not None
                and (
                    token_count + unit_token_count
                    > self.policy.max_tokens
                )
            ):
                continue

            selected.append((original_index, unit))
            message_count += unit_message_count
            token_count += unit_token_count

        selected.sort(key=lambda item: item[0])

        return [
            unit
            for _, unit in selected
        ]


    def _count_tokens_in_unit(
            self,
            unit: ContextUnit
    ) -> int:
        return sum(
            self.token_counter.count_message(message)
            for message in unit.messages
        )