import json

from agent_core.domain.tool import Tool


class ToolResultFormatter:

    def format(self, tool: Tool, result) -> str:
        serialized_result = json.dumps(
            result,
            ensure_ascii=False,
            default=str
        )

        if len(serialized_result) > tool.max_output_chars:
            serialized_result = json.dumps(
                {
                    'truncated': True,
                    'content': serialized_result[
                        :tool.max_output_chars
                    ]
                },
                ensure_ascii=False
            )

        return serialized_result