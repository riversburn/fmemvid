"""
fmemvid - Flutter Orchestrator Python/Memvid

A Python-based rebuild of Flutter Orchestrator using Memvid's architecture,
providing comprehensive Flutter development capabilities without MCP dependencies.
"""

__version__ = "1.0.0"
__author__ = "Flutter Orchestrator Team"

from typing import Dict, Any, List, Optional

# Tool registry for all Flutter Orchestrator tools
TOOL_REGISTRY: Dict[str, Any] = {}

# QR code registry for tool discovery
QR_REGISTRY: Dict[str, str] = {}

# Memvid collections configuration
MEMVID_COLLECTIONS = [
    "flutter-patterns",
    "flutter-packages",
    "flutter-recipes",
    "flutter-updates",
    "flutter-videos"
]

class FMemvidConfig:
    """Configuration for fmemvid following memvid-env protocol"""

    def __init__(self):
        self.memvid_env_path = "/Users/kckc/Desktop/fmemvid/memvid-env"
        self.memvid_base_path = "/Users/kckc/Desktop/fmemvid/memvid"
        self.host = "0.0.0.0"
        self.port = 8000
        self.ws_port = 8080
        self.debug = True
        self.ai_engine = "memvid"
        self.qr_cache_path = "/Users/kckc/Desktop/fmemvid/qr_cache"

    @classmethod
    def from_env(cls):
        """Load configuration from environment variables"""
        import os
        from dotenv import load_dotenv

        load_dotenv()

        config = cls()
        config.memvid_env_path = os.getenv("MEMVID_ENV_PATH", config.memvid_env_path)
        config.memvid_base_path = os.getenv("MEMVID_BASE_PATH", config.memvid_base_path)
        config.host = os.getenv("FMEMVID_HOST", config.host)
        config.port = int(os.getenv("FMEMVID_PORT", config.port))
        config.ws_port = int(os.getenv("FMEMVID_WS_PORT", config.ws_port))
        config.debug = os.getenv("FMEMVID_DEBUG", "true").lower() == "true"
        config.ai_engine = os.getenv("AI_ENGINE", config.ai_engine)
        config.qr_cache_path = os.getenv("QR_CODE_CACHE_PATH", config.qr_cache_path)

        return config

# Global configuration instance
config = FMemvidConfig.from_env()

def register_tool(name: str, handler: Any, schema: Dict[str, Any], qr_code: Optional[str] = None):
    """Register a tool in the global registry"""
    TOOL_REGISTRY[name] = {
        "handler": handler,
        "schema": schema,
        "qr_code": qr_code
    }
    if qr_code:
        QR_REGISTRY[qr_code] = name

def get_tool(name: str) -> Optional[Dict[str, Any]]:
    """Get a tool from the registry"""
    return TOOL_REGISTRY.get(name)

def list_tools() -> List[str]:
    """List all registered tools"""
    return list(TOOL_REGISTRY.keys())

# Import and register all tools when package is imported
def initialize():
    """Initialize all tools and handlers"""
    # This will be populated as we implement each handler module
    pass