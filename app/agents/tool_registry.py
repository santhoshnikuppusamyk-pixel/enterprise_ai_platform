from dataclasses import dataclass

from enum import Enum

from typing import Any, Awaitable, Callable

class ToolRisk(str, Enum):

    READ = "READ"

    WRITE = "WRITE"

    DELETE = "DELETE"

@dataclass

class ToolDefinition:

    name: str

    description: str

    risk: ToolRisk

    handler: Callable[..., Awaitable[Any]]

    allowed_roles: tuple[str, ...] = ("admin", "user")

class ToolPermissionError(Exception):

    pass

class ToolRegistry:

    def __init__(self):

        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:

        if tool.name in self._tools:

            raise ValueError(f"Tool already registered: {tool.name}")

        self._tools[tool.name] = tool

    def describe_tools(self) -> list[dict[str, str]]:

        return [

            {

                "name": tool.name,

                "description": tool.description,

                "risk": tool.risk.value,

            }

            for tool in self._tools.values()

        ]

    async def execute(

        self,

        name: str,

        *,

        role: str,

        approved: bool = False,

        **kwargs: Any,

    ) -> Any:

        tool = self._tools.get(name)

        if tool is None:

            raise KeyError(f"Unknown tool: {name}")

        if role not in tool.allowed_roles:

            raise ToolPermissionError("Role is not allowed to use this tool")

        if tool.risk in (ToolRisk.WRITE, ToolRisk.DELETE) and not approved:

            raise ToolPermissionError(

                f"{tool.risk.value} operation requires human approval"

            )

        return await tool.handler(**kwargs)




