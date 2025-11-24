# fmemvid - Flutter Orchestrator Python/Memvid

A Python-based rebuild of Flutter Orchestrator using Memvid's architecture, providing the same comprehensive Flutter development capabilities without MCP or Claude Code dependencies.

## Features

- 47+ Flutter development tools
- QR code-based tool registry
- Memvid integration for knowledge storage and retrieval
- WebSocket real-time communication
- Visual editor with hot reload
- AI engine abstraction (pluggable backends)
- Resource-optimized Python implementation

## Architecture

- **FastAPI** server replacing MCP protocol
- **Memvid** for semantic memory and pattern storage
- **QR Code System** for tool registration and discovery
- **WebSocket** for real-time Flutter app communication
- **Async Python** for optimal performance

## Installation

```bash
# Setup virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python -m fmemvid.server
```

## Usage

The server provides the same API as Flutter Orchestrator MCP but through REST/WebSocket endpoints:

```python
# Example: Generate a Flutter widget
POST http://localhost:8000/tools/generate_flutter_widget
{
  "name": "CustomButton",
  "type": "stateful",
  "props": [{"name": "onPressed", "type": "VoidCallback"}],
  "includeAnimation": true
}
```

## Tool Categories

1. **Code Generation** - Flutter widgets, BLoC patterns, API clients
2. **Widget Tracking** - Real-time widget tracking and visualization
3. **Visual Editor** - WYSIWYG Flutter development
4. **Project Analysis** - Code analysis, pattern extraction
5. **Performance** - Performance audits and optimization
6. **Accessibility** - WCAG compliance, i18n/l10n
7. **Testing** - Unit, widget, and integration test generation
8. **Design System** - Theme generation, design token extraction
9. **Feature Generation** - Complete feature scaffolding

## Memvid Integration

All tools integrate with Memvid for:
- Pattern storage and retrieval
- Auto-search during code generation
- Knowledge base queries
- Project analysis storage

## Protocol

Follows `/Users/kckc/Desktop/fmemvid/memvid-env` protocol for AI engine integration.