"""
Memvid Integration Module for fmemvid

Provides:
- QR code-based tool registry
- Pattern storage and retrieval
- Knowledge search capabilities
- AI engine abstraction
"""

# Try to import full QR registry, fallback to simple version
try:
    from .qr_registry import (
        QRRegistry,
        ToolMetadata,
        qr_registry,
        register_flutter_tool
    )
except ImportError:
    # Use simplified version if qrcode library is not available
    from .qr_registry_simple import (
        QRRegistry,
        ToolMetadata,
        qr_registry,
        register_flutter_tool
    )

__all__ = [
    'QRRegistry',
    'ToolMetadata',
    'qr_registry',
    'register_flutter_tool'
]