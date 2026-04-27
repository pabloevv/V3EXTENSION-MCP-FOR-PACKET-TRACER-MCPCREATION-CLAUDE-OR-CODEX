from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MCPResource:
    uri: str
    name: str
    description: str
    mime_type: str
    text: str


class ResourceRegistry:
    def __init__(self, resources: dict[str, dict[str, Any]]) -> None:
        self._resources = {
            uri: MCPResource(
                uri=uri,
                name=str(payload["name"]),
                description=str(payload["description"]),
                mime_type=str(payload.get("mimeType", "application/json")),
                text=str(payload["text"]),
            )
            for uri, payload in resources.items()
        }

    def list_resources(self) -> list[MCPResource]:
        return list(self._resources.values())

    def read_resource(self, uri: str) -> MCPResource:
        resource = self._resources.get(uri)
        if resource is None:
            raise ValueError(f"Unknown resource: {uri}")
        return resource
