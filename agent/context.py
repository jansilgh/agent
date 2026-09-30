from agent.conversation import Conversation
from agent.context_policy import ContextPolicy
from agent.context_unit import ContextUnit
from domain.message import (
    SystemMessage,
    AssistantMessage,
    ToolMessage,
    Message
)

class ContextBuilder:
    def __init__(
            self,
            policy: ContextPolicy | None = None
    ):
        self.policy = policy or ContextPolicy()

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

        if self.policy.max_messages is None:
            return units

        selected = []
        message_count = 0

        for unit in reversed(units):

            unit_size = len(unit.messages)

            if (
                    message_count + unit_size
                    > self.policy.max_messages
            ):
                break

            selected.append(unit)
            message_count += unit_size

        selected.reverse()

        return selected

    def build(
            self,
            conversation: Conversation
    ) -> list[Message]:

        messages = conversation.get_messages()

        if self.policy.max_messages is None:
            return messages

        system_messages = [
            message for message in messages
            if isinstance(message, SystemMessage)
        ]

        non_system_messages = [
            message for message in messages
            if not isinstance(message, SystemMessage)
        ]

        units = self._group_messages(
            non_system_messages
        )

        selected_units = self._select_units(
            units
        )

        return (
            system_messages
            + [
            message
            for unit in selected_units
            for message in unit.messages
            ]
        )