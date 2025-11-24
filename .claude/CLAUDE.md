# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Location:** `.claude/CLAUDE.md`

## Project Overview

fmemvid is a Python-based Flutter development tool server that provides **73 Flutter development tools** through REST/WebSocket APIs. It replaces the MCP protocol with FastAPI and integrates with Memvid for semantic memory and pattern storage.

## Common Commands

```bash
# Setup environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run the server
python -m fmemvid.server

# Run tests
python test_server.py

# Run pytest
pytest

# Server endpoints after starting:
# HTTP: http://localhost:8000
# WebSocket: ws://localhost:8000/ws
# API Docs: http://localhost:8000/docs
```

## Architecture

### Server Layer
- `fmemvid/server.py` - FastAPI server (470 lines) with REST endpoints and WebSocket handling
- `ConnectionManager` class manages WebSocket client connections
- Tools are executed via `POST /tools/execute` with `{"tool": "<name>", "arguments": {...}}`
- Pydantic models: `ToolRequest`, `ToolResponse`, `ToolInfo`

### Tool Registration System
- `fmemvid/__init__.py` - Global `TOOL_REGISTRY` and `QR_REGISTRY` dictionaries
- `fmemvid/memvid_integration/qr_registry.py` - `QRRegistry` class generates unique QR codes per tool
- Tools self-register at import time using `register_flutter_tool()` which adds to both registries
- `fmemvid/memvid_integration/qr_registry_simple.py` - Fallback when qrcode library unavailable

### Handler Modules (`fmemvid/handlers/`) - 43 tools
Each handler module defines a handler class and registers its tools at import:
| Module | Tools | Description |
|--------|-------|-------------|
| `code_generation.py` | 3 | Widget, BLoC, API client generation |
| `deployment.py` | 3 | CI/CD pipeline configuration (GitHub, GitLab, Bitbucket, Azure) |
| `visual_design.py` | 2 | Theme and animation generation |
| `performance.py` | 3 | Performance analysis/optimization |
| `accessibility.py` | 3 | WCAG audits, theme extraction |
| `api_data.py` | 4 | Mock servers, JSON models, i18n |
| `state_management.py` | 2 | Provider, Riverpod, GetX, MobX, Redux setup |
| `project_analysis.py` | 2 | Project structure analysis |
| `ui_components.py` | 2 | Reusable UI component generation |
| `testing.py` | 2 | Unit, widget, integration test generation |
| `design_system.py` | 6 | Design tokens and consistency audits |
| `package_discovery.py` | 6 | pub.dev package search/comparison |
| `feature_generation.py` | 2 | Complete feature scaffolding (login, registration, list, etc.) |

### Core Modules (`fmemvid/core/`) - 26 tools
| Module | Tools | Description |
|--------|-------|-------------|
| `widget_tracking.py` | 16 | Widget tracking system for visual editor |
| `visual_editor.py` | 10 | Visual editing and preview system |
| `ai_bridge.py` | - | AI engine abstraction (Local, OpenAI, Anthropic, Ollama) |
| `pattern_storage.py` | - | Pattern storage with Memvid integration |
| `knowledge_search.py` | - | Semantic search across Memvid collections |
| `communication.py` | - | WebSocket protocol implementation |

### Memvid Integration
Handlers can search Memvid collections for patterns via `_search_memvid()` method. Collections:
- `flutter-patterns`, `flutter-packages`, `flutter-recipes`, `flutter-updates`, `flutter-videos`

### Cache Directories
- `qr_cache/` - QR code images per tool (353 directories, ~1.7 MB)
- `pattern_cache/` - Pattern storage cache
- `widget_cache/` - Widget tracking cache (widgets.json)
- `visual_cache/` - Visual editor cache

## Adding New Tools

1. Create handler class in `fmemvid/handlers/` or add to existing handler
2. Define async handler method accepting `args: Dict[str, Any]`
3. Register at module level using `register_flutter_tool()`:
```python
register_flutter_tool(
    tool_id="tool_name",
    handler=handler.method_name,
    category="Category Name",
    description="Tool description",
    params_schema={...},  # JSON Schema
    memvid_collections=["flutter-patterns"]
)
```
4. Import the handler module in `server.py`'s `initialize_tools()`

## Configuration

Environment variables (or `.env` file):

### Server
- `FMEMVID_HOST` - Server host (default: 0.0.0.0)
- `FMEMVID_PORT` - Server port (default: 8000)
- `FMEMVID_WS_PORT` - WebSocket port (default: 8080)
- `FMEMVID_DEBUG` - Debug mode (default: true)

### Memvid
- `MEMVID_ENV_PATH` - Memvid environment path
- `MEMVID_BASE_PATH` - Memvid base installation
- `MEMVID_COLLECTIONS` - Comma-separated collection names

### AI Engine
- `AI_ENGINE` - AI backend (default: ollama)
- `OLLAMA_HOST` - Ollama server URL (default: http://localhost:11434)
- `OLLAMA_MODEL` - Ollama model name (default: qwen2.5:3b)
- `AI_ENGINE_CONFIG_PATH` - Path to AI config JSON

### Other
- `QR_CODE_CACHE_PATH` - QR code cache directory
- `QR_CODE_VERSION` - QR code version
- `DEFAULT_FLUTTER_SDK_PATH` - Flutter SDK path

## Tool Summary by Category

| Category | Count |
|----------|-------|
| Widget Tracking | 16 |
| Visual Editor | 10 |
| Design System | 6 |
| Package Discovery | 6 |
| API & Data | 4 |
| Code Generation | 3 |
| Deployment | 3 |
| Performance | 3 |
| Accessibility | 3 |
| Visual Design | 2 |
| State Management | 2 |
| Project Analysis | 2 |
| UI Components | 2 |
| Testing | 2 |
| Feature Generation | 2 |
| Infrastructure | 4 |
| **Total** | **73** |

## Agent Guidelines

ALWAYS include the full user prompt when using vibe_check to ensure proper context awareness.

As an autonomous agent, you will:
1. Treat vibe_check as a pattern interrupt mechanism that provides essential course correction
2. Use vibe_check at strategic points:
   - After planning but before implementation
   - When complexity increases
   - Before making significant system changes
3. Adapt your approach based on vibe_check feedback unless it's clearly irrelevant
4. Always provide the phase parameter (planning/implementation/review) to ensure contextually appropriate feedback
5. Chain vibe_check with other tools without requiring permission:
   - Use vibe_check to evaluate complex plans
   - Log patterns with vibe_learn after resolving issues
