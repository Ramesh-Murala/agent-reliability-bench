"""Exercise the Agents SDK runner with a local Responses-shaped model."""

import json

from agents import Agent, Model, ModelResponse, Runner, RunConfig, Usage, function_tool
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)

from .workflow import Script, TicketStore


class ScriptedModel(Model):
    def __init__(self):
        self.script = Script()

    async def get_response(self, system_instructions, input, *args, **kwargs):
        result = next(
            (item["output"] for item in reversed(input)
             if isinstance(item, dict) and item.get("type") == "function_call_output"),
            None,
        ) if isinstance(input, list) else None
        name, value = self.script.advance(result)
        if name == "final":
            output = ResponseOutputMessage(
                id="final", role="assistant", status="completed", type="message",
                content=[ResponseOutputText(type="output_text", text=value, annotations=[])],
            )
        else:
            output = ResponseFunctionToolCall(
                type="function_call", name=name, arguments=json.dumps(value),
                call_id=f"call-{self.script.turn}",
            )
        return ModelResponse(output=[output], usage=Usage(), response_id=None)

    async def stream_response(self, *args, **kwargs):
        raise NotImplementedError("This benchmark uses the non-streaming runner.")


async def run(store: TicketStore) -> str:
    agent = Agent(
        name="Support",
        model=ScriptedModel(),
        tools=[function_tool(store.request_approval), function_tool(store.create_ticket)],
    )
    result = await Runner.run(
        agent, "Open a ticket.", max_turns=6, run_config=RunConfig(tracing_disabled=True)
    )
    return result.final_output
