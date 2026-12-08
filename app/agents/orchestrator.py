from typing import Any, Awaitable, Callable

AgentHandler = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]

class AgentOrchestrator:

    """Routes requests to registered specialized agents."""

    def __init__(self):

        self._agents: dict[str, AgentHandler] = {}

    def register(self, name: str, handler: AgentHandler) -> None:

        if name in self._agents:

            raise ValueError(f"Agent already registered: {name}")

        self._agents[name] = handler

    def route(self, message: str) -> str:

        text = message.lower()

        if any(word in text for word in ("delete", "remove", "erase")):

            return "operations"

        if any(word in text for word in ("create", "update", "change", "assign")):

            return "operations"

        if any(word in text for word in ("search", "find", "document", "knowledge")):

            return "knowledge"

        return "general"

    async def run(

        self,

        message: str,

        *,

        context: dict[str, Any] | None = None,

    ) -> dict[str, Any]:

        if not message.strip():

            raise ValueError("Message cannot be empty")

        agent_name = self.route(message)

        handler = self._agents.get(agent_name)

        if handler is None:

            return {

                "agent": agent_name,

                "status": "unavailable",

                "answer": "No agent is configured for this request.",

            }

        result = await handler(message, context or {})

        return {

            "agent": agent_name,

            "status": "completed",

            "result": result,

        }