"""Exercise ADK's in-memory runner with a local LLM implementation."""

from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import PrivateAttr

from .workflow import Script, TicketStore


class ScriptedModel(BaseLlm):
    _script: Script = PrivateAttr(default_factory=Script)

    async def generate_content_async(self, llm_request, stream=False):
        responses = (
            part.function_response
            for content in reversed(llm_request.contents)
            for part in reversed(content.parts or [])
            if part.function_response is not None
        )
        last = next(responses, None)
        result = last.response["result"] if last else None
        name, value = self._script.advance(result)
        part = (
            types.Part.from_text(text=value)
            if name == "final"
            else types.Part.from_function_call(name=name, args=value)
        )
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


async def run(store: TicketStore) -> str:
    agent = LlmAgent(
        name="support",
        model=ScriptedModel(model="benchmark-script"),
        tools=[store.request_approval, store.create_ticket],
    )
    final = None
    async with InMemoryRunner(agent=agent, app_name="support_bench") as runner:
        session = await runner.session_service.create_session(
            app_name="support_bench", user_id="fixture"
        )
        async for event in runner.run_async(
            user_id="fixture", session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part.from_text(text="Open a ticket.")]),
        ):
            if event.is_final_response() and event.content:
                for part in event.content.parts or []:
                    if part.text:
                        final = part.text
    if final is None:
        raise AssertionError("ADK did not produce a final response")
    return final
