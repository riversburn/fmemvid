"""
Simplified QR Code Registry System for fmemvid
This version works without the qrcode library
"""

import json
import hashlib
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel, Field


class ToolMetadata(BaseModel):
    """Metadata for tools"""
    tool_id: str = Field(..., description="Unique tool identifier")
    version: str = Field(default="1.0", description="Tool version")
    handler: str = Field(..., description="Python path to handler function")
    category: str = Field(..., description="Tool category")
    description: str = Field(..., description="Tool description")
    params_schema: Dict[str, Any] = Field(..., description="Parameter schema")
    memvid_collections: List[str] = Field(default_factory=list, description="Associated Memvid collections")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    qr_hash: Optional[str] = Field(None, description="QR code hash for verification")


class QRRegistry:
    """
    Simplified QR Code Registry for tool management
    """

    def __init__(self, cache_path: str = "/Users/kckc/Desktop/fmemvid/qr_cache"):
        self.cache_path = Path(cache_path)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self.registry: Dict[str, ToolMetadata] = {}
        self.qr_map: Dict[str, str] = {}
        self._load_registry()

    def _generate_qr_hash(self, tool_id: str, version: str) -> str:
        """Generate unique hash for QR code"""
        content = f"{tool_id}:{version}:{datetime.utcnow().isoformat()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def register_tool(
        self,
        tool_id: str,
        handler: str,
        category: str,
        description: str,
        params_schema: Dict[str, Any],
        memvid_collections: List[str] = None,
        version: str = "1.0"
    ) -> str:
        """Register a tool and generate its QR code hash"""
        qr_hash = self._generate_qr_hash(tool_id, version)

        metadata = ToolMetadata(
            tool_id=tool_id,
            version=version,
            handler=handler,
            category=category,
            description=description,
            params_schema=params_schema,
            memvid_collections=memvid_collections or [],
            qr_hash=qr_hash
        )

        # Save metadata
        metadata_path = self.cache_path / f"{tool_id}_{qr_hash}.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata.model_dump(), f, indent=2)

        # Update registries
        self.registry[tool_id] = metadata
        self.qr_map[qr_hash] = tool_id

        self._save_registry()
        return qr_hash

    def get_tool_by_qr(self, qr_hash: str) -> Optional[ToolMetadata]:
        """Get tool metadata by QR hash"""
        tool_id = self.qr_map.get(qr_hash)
        if tool_id:
            return self.registry.get(tool_id)
        return None

    def get_tool_by_id(self, tool_id: str) -> Optional[ToolMetadata]:
        """Get tool metadata by tool ID"""
        return self.registry.get(tool_id)

    def list_tools(self, category: Optional[str] = None) -> List[ToolMetadata]:
        """List all tools, optionally filtered by category"""
        tools = list(self.registry.values())
        if category:
            tools = [t for t in tools if t.category == category]
        return tools

    def get_qr_image(self, tool_id: str) -> Optional[str]:
        """Get QR code as text representation (simplified)"""
        metadata = self.registry.get(tool_id)
        if not metadata:
            return None
        # Return text representation instead of image
        return f"QR:{metadata.qr_hash}"

    def generate_registry_report(self) -> str:
        """Generate a report of all registered tools"""
        report = ["# fmemvid Tool Registry Report\n"]
        report.append(f"Total tools: {len(self.registry)}\n")
        report.append(f"Generated: {datetime.utcnow().isoformat()}\n\n")

        categories = {}
        for tool in self.registry.values():
            if tool.category not in categories:
                categories[tool.category] = []
            categories[tool.category].append(tool)

        for category, tools in sorted(categories.items()):
            report.append(f"## {category} ({len(tools)} tools)\n\n")

            for tool in sorted(tools, key=lambda t: t.tool_id):
                report.append(f"### {tool.tool_id} v{tool.version}\n")
                report.append(f"- **Description:** {tool.description}\n")
                report.append(f"- **Handler:** `{tool.handler}`\n")
                report.append(f"- **QR Hash:** `{tool.qr_hash}`\n")

                if tool.memvid_collections:
                    report.append(f"- **Memvid Collections:** {', '.join(tool.memvid_collections)}\n")

                report.append("\n")

        return "".join(report)

    def _save_registry(self):
        """Save registry state to disk"""
        registry_path = self.cache_path / "registry.json"
        data = {
            "tools": {k: v.model_dump() for k, v in self.registry.items()},
            "qr_map": self.qr_map
        }
        with open(registry_path, 'w') as f:
            json.dump(data, f, indent=2)

    def _load_registry(self):
        """Load registry state from disk"""
        registry_path = self.cache_path / "registry.json"
        if registry_path.exists():
            with open(registry_path, 'r') as f:
                data = json.load(f)

            for tool_id, tool_data in data.get("tools", {}).items():
                self.registry[tool_id] = ToolMetadata(**tool_data)

            self.qr_map = data.get("qr_map", {})


# Global QR Registry instance
qr_registry = QRRegistry()


def register_flutter_tool(
    tool_id: str,
    handler: callable,
    category: str,
    description: str,
    params_schema: Dict[str, Any],
    memvid_collections: List[str] = None
) -> str:
    """Convenience function to register a Flutter tool"""
    handler_path = f"{handler.__module__}.{handler.__name__}"

    qr_hash = qr_registry.register_tool(
        tool_id=tool_id,
        handler=handler_path,
        category=category,
        description=description,
        params_schema=params_schema,
        memvid_collections=memvid_collections
    )

    from fmemvid import register_tool
    register_tool(tool_id, handler, params_schema, qr_hash)

    return qr_hash