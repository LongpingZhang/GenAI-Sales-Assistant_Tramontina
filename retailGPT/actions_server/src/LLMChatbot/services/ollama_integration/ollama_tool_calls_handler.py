from copy import deepcopy
import json
from LLMChatbot.services.ollama_integration.snowflake_id_generator import SnowflakeIDGenerator
from ollama import ChatResponse


class ToolCallHandler:

    @staticmethod
    def _process_response(response: ChatResponse) -> dict:
        message = deepcopy(response["message"])
        
        # Check if the response contains any function calls
        if "tool_calls" in message and message["tool_calls"]:
            tool_calls_json = []
            # Generate a unique call_id for each function call
            for tool_call in message["tool_calls"]:

                # Format Ollama tool_call into OpenAI format
                tool_call_json = {
                    "id": str(SnowflakeIDGenerator._generate_id()),
                    "function": {
                        "name": tool_call.get("function").get("name"),
                        "arguments": json.dumps(
                            tool_call.get("function").get("arguments")
                        )
                    },
                    # "function": tool_call.get("function"),
                    "type": "function"
                }

                tool_calls_json.append(tool_call_json)
            
            message["tool_calls"] = tool_calls_json

        return message.__dict__
