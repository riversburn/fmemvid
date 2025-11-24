"""
QR Code Registry System for fmemvid

Each tool gets a unique QR code identifier that encodes:
- Tool ID
- Version
- Handler path
- Parameter schema
- Associated Memvid collections

This enables visual tool discovery and dynamic registration without hardcoding.
"""

import json
import os
import hashlib
import qrcode
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
from pydantic import BaseModel, Field
from PIL import Image
import io
import base64


class ToolMetadata(BaseModel):
    """Metadata encoded in QR codes"""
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
    QR Code Registry for tool management

    Features:
    - Generate unique QR codes for each tool
    - Store QR codes as images and metadata
    - Enable tool discovery by scanning QR codes
    - Dynamic tool registration without recompilation
    - Version management and tool evolution tracking
    """

    def __init__(self, cache_path: str = "/Users/kckc/Desktop/fmemvid/qr_cache"):
        self.cache_path = Path(cache_path)
        self.cache_path.mkdir(parents=True, exist_ok=True)

        # In-memory registry for fast access
        self.registry: Dict[str, ToolMetadata] = {}

        # QR hash to tool ID mapping
        self.qr_map: Dict[str, str] = {}

        # Load existing registry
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
        """
        Register a tool and generate its QR code

        Returns:
            QR code hash for the tool
        """
        # Generate QR hash
        qr_hash = self._generate_qr_hash(tool_id, version)

        # Create metadata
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

        # Generate QR code image
        qr_image = self._generate_qr_code(metadata)

        # Save QR code image
        qr_path = self.cache_path / f"{tool_id}_{qr_hash}.png"
        qr_image.save(str(qr_path))

        # Save metadata
        metadata_path = self.cache_path / f"{tool_id}_{qr_hash}.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata.model_dump(), f, indent=2)

        # Update registries
        self.registry[tool_id] = metadata
        self.qr_map[qr_hash] = tool_id

        # Save registry state
        self._save_registry()

        return qr_hash

    def _generate_qr_code(self, metadata: ToolMetadata) -> Image.Image:
        """Generate QR code image from metadata"""
        # Create compact JSON for QR code
        qr_data = {
            "id": metadata.tool_id,
            "v": metadata.version,
            "h": metadata.qr_hash,
            "c": metadata.category
        }

        # Generate QR code
        qr = qrcode.QRCode(
            version=None,  # Auto-determine version
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )

        qr.add_data(json.dumps(qr_data))
        qr.make(fit=True)

        # Create image
        img = qr.make_image(fill_color="black", back_color="white")

        # Add tool name as text overlay
        from PIL import ImageDraw, ImageFont

        # Convert to RGB for drawing
        if img.mode != 'RGB':
            img = img.convert('RGB')

        draw = ImageDraw.Draw(img)

        # Try to use a nice font, fallback to default
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 16)
        except:
            font = ImageFont.load_default()

        # Add tool ID text at bottom
        text = f"{metadata.tool_id} v{metadata.version}"
        img_width, img_height = img.size

        # Get text dimensions
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]

        # Center text horizontally
        x = (img_width - text_width) // 2
        y = img_height - 30

        # Draw white background for text
        draw.rectangle([x-5, y-5, x+text_width+5, y+20], fill="white")

        # Draw text
        draw.text((x, y), text, fill="black", font=font)

        return img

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
        """Get QR code image as base64 string"""
        metadata = self.registry.get(tool_id)
        if not metadata:
            return None

        qr_path = self.cache_path / f"{tool_id}_{metadata.qr_hash}.png"
        if not qr_path.exists():
            # Regenerate QR code if missing
            img = self._generate_qr_code(metadata)
            img.save(str(qr_path))

        # Read and encode as base64
        with open(qr_path, 'rb') as f:
            img_data = f.read()

        return base64.b64encode(img_data).decode('utf-8')

    def decode_qr_data(self, qr_data: str) -> Optional[ToolMetadata]:
        """Decode QR code data and return tool metadata"""
        try:
            data = json.loads(qr_data)
            qr_hash = data.get("h")
            if qr_hash:
                return self.get_tool_by_qr(qr_hash)
        except json.JSONDecodeError:
            pass
        return None

    def update_tool(self, tool_id: str, **updates) -> Optional[str]:
        """Update tool metadata and regenerate QR code"""
        metadata = self.registry.get(tool_id)
        if not metadata:
            return None

        # Update metadata
        for key, value in updates.items():
            if hasattr(metadata, key):
                setattr(metadata, key, value)

        # Increment version if not explicitly updated
        if "version" not in updates:
            parts = metadata.version.split(".")
            parts[-1] = str(int(parts[-1]) + 1)
            metadata.version = ".".join(parts)

        # Generate new QR hash
        old_hash = metadata.qr_hash
        new_hash = self._generate_qr_hash(tool_id, metadata.version)
        metadata.qr_hash = new_hash

        # Generate new QR code
        qr_image = self._generate_qr_code(metadata)
        qr_path = self.cache_path / f"{tool_id}_{new_hash}.png"
        qr_image.save(str(qr_path))

        # Save updated metadata
        metadata_path = self.cache_path / f"{tool_id}_{new_hash}.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata.model_dump(), f, indent=2)

        # Update registries
        self.registry[tool_id] = metadata
        del self.qr_map[old_hash]
        self.qr_map[new_hash] = tool_id

        # Clean up old files
        old_qr_path = self.cache_path / f"{tool_id}_{old_hash}.png"
        old_metadata_path = self.cache_path / f"{tool_id}_{old_hash}.json"
        old_qr_path.unlink(missing_ok=True)
        old_metadata_path.unlink(missing_ok=True)

        # Save registry state
        self._save_registry()

        return new_hash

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

            # Load tools
            for tool_id, tool_data in data.get("tools", {}).items():
                self.registry[tool_id] = ToolMetadata(**tool_data)

            # Load QR map
            self.qr_map = data.get("qr_map", {})

    def generate_registry_report(self) -> str:
        """Generate a report of all registered tools"""
        report = ["# fmemvid Tool Registry Report\n"]
        report.append(f"Total tools: {len(self.registry)}\n")
        report.append(f"Generated: {datetime.utcnow().isoformat()}\n\n")

        # Group by category
        categories = {}
        for tool in self.registry.values():
            if tool.category not in categories:
                categories[tool.category] = []
            categories[tool.category].append(tool)

        # Generate report by category
        for category, tools in sorted(categories.items()):
            report.append(f"## {category} ({len(tools)} tools)\n\n")

            for tool in sorted(tools, key=lambda t: t.tool_id):
                report.append(f"### {tool.tool_id} v{tool.version}\n")
                report.append(f"- **Description:** {tool.description}\n")
                report.append(f"- **Handler:** `{tool.handler}`\n")
                report.append(f"- **QR Hash:** `{tool.qr_hash}`\n")

                if tool.memvid_collections:
                    report.append(f"- **Memvid Collections:** {', '.join(tool.memvid_collections)}\n")

                report.append(f"- **Parameters:**\n")
                for param, schema in tool.params_schema.get("properties", {}).items():
                    required = param in tool.params_schema.get("required", [])
                    req_mark = "*" if required else ""
                    report.append(f"  - `{param}{req_mark}`: {schema.get('type', 'any')} - {schema.get('description', '')}\n")

                report.append("\n")

        return "".join(report)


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
    """
    Convenience function to register a Flutter tool

    Returns:
        QR code hash for the tool
    """
    # Convert handler function to module path
    handler_path = f"{handler.__module__}.{handler.__name__}"

    # Register with QR registry
    qr_hash = qr_registry.register_tool(
        tool_id=tool_id,
        handler=handler_path,
        category=category,
        description=description,
        params_schema=params_schema,
        memvid_collections=memvid_collections
    )

    # Also register with the global tool registry
    from fmemvid import register_tool
    register_tool(tool_id, handler, params_schema, qr_hash)

    return qr_hash