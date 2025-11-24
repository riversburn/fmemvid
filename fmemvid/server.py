"""
fmemvid FastAPI Server

Replaces MCP protocol with REST/WebSocket endpoints
Provides the same Flutter Orchestrator capabilities through HTTP API
"""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from fmemvid import config, register_tool, get_tool, list_tools
from fmemvid.memvid_integration import qr_registry


# Configure logging
logging.basicConfig(
    level=logging.DEBUG if config.debug else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Pydantic models for request/response
class ToolRequest(BaseModel):
    """Request model for tool execution"""
    tool: str = Field(..., description="Tool name to execute")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Tool arguments")
    request_id: Optional[str] = Field(None, description="Optional request ID for tracking")


class ToolResponse(BaseModel):
    """Response model for tool execution"""
    success: bool = Field(..., description="Whether the tool executed successfully")
    tool: str = Field(..., description="Tool name that was executed")
    result: Optional[Any] = Field(None, description="Tool execution result")
    error: Optional[str] = Field(None, description="Error message if failed")
    request_id: Optional[str] = Field(None, description="Request ID if provided")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ToolInfo(BaseModel):
    """Information about a registered tool"""
    name: str
    category: str
    description: str
    qr_code: Optional[str] = None
    params_schema: Dict[str, Any]
    memvid_collections: List[str] = Field(default_factory=list)


# Create FastAPI app
app = FastAPI(
    title="fmemvid - Flutter Orchestrator Server",
    description="Python-based Flutter Orchestrator with Memvid integration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# WebSocket connection manager
class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.client_info: Dict[str, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.client_info[client_id] = {
            "connected_at": datetime.utcnow().isoformat(),
            "type": "unknown"
        }
        logger.info(f"Client {client_id} connected")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            del self.client_info[client_id]
            logger.info(f"Client {client_id} disconnected")

    async def send_message(self, client_id: str, message: Dict[str, Any]):
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_json(message)

    async def broadcast(self, message: Dict[str, Any], exclude: Optional[str] = None):
        for client_id, connection in self.active_connections.items():
            if client_id != exclude:
                try:
                    await connection.send_json(message)
                except:
                    pass

    def get_client_count(self) -> int:
        return len(self.active_connections)

    def get_clients_by_type(self) -> Dict[str, int]:
        types = {}
        for info in self.client_info.values():
            client_type = info.get("type", "unknown")
            types[client_type] = types.get(client_type, 0) + 1
        return types


# Global connection manager
manager = ConnectionManager()


# API Routes

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "fmemvid",
        "version": "1.0.0",
        "description": "Flutter Orchestrator Python/Memvid Server",
        "endpoints": {
            "tools": "/tools",
            "execute": "/tools/execute",
            "websocket": "/ws",
            "qr": "/qr/{tool_id}",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "tools_registered": len(list_tools()),
        "websocket_clients": manager.get_client_count()
    }


@app.get("/tools", response_model=List[ToolInfo])
async def get_tools(category: Optional[str] = None):
    """List all registered tools"""
    tools = []

    # Get tools from QR registry
    for tool_metadata in qr_registry.list_tools(category):
        tools.append(ToolInfo(
            name=tool_metadata.tool_id,
            category=tool_metadata.category,
            description=tool_metadata.description,
            qr_code=tool_metadata.qr_hash,
            params_schema=tool_metadata.params_schema,
            memvid_collections=tool_metadata.memvid_collections
        ))

    return tools


@app.get("/tools/{tool_id}")
async def get_tool_info(tool_id: str):
    """Get information about a specific tool"""
    tool_metadata = qr_registry.get_tool_by_id(tool_id)
    if not tool_metadata:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found")

    return ToolInfo(
        name=tool_metadata.tool_id,
        category=tool_metadata.category,
        description=tool_metadata.description,
        qr_code=tool_metadata.qr_hash,
        params_schema=tool_metadata.params_schema,
        memvid_collections=tool_metadata.memvid_collections
    )


@app.post("/tools/execute", response_model=ToolResponse)
async def execute_tool(request: ToolRequest):
    """Execute a tool"""
    tool = get_tool(request.tool)
    if not tool:
        return ToolResponse(
            success=False,
            tool=request.tool,
            error=f"Tool '{request.tool}' not found",
            request_id=request.request_id
        )

    try:
        # Get handler
        handler = tool.get("handler")
        if not handler:
            raise ValueError(f"No handler registered for tool '{request.tool}'")

        # Execute handler (async if available)
        if asyncio.iscoroutinefunction(handler):
            result = await handler(request.arguments)
        else:
            result = handler(request.arguments)

        return ToolResponse(
            success=True,
            tool=request.tool,
            result=result,
            request_id=request.request_id
        )

    except Exception as e:
        logger.error(f"Error executing tool '{request.tool}': {str(e)}")
        return ToolResponse(
            success=False,
            tool=request.tool,
            error=str(e),
            request_id=request.request_id
        )


@app.get("/qr/{tool_id}")
async def get_qr_code(tool_id: str):
    """Get QR code image for a tool"""
    qr_image = qr_registry.get_qr_image(tool_id)
    if not qr_image:
        raise HTTPException(status_code=404, detail=f"QR code for tool '{tool_id}' not found")

    # Return as HTML with embedded image
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>QR Code - {tool_id}</title>
        <style>
            body {{
                display: flex;
                justify-content: center;
                align-items: center;
                height: 100vh;
                margin: 0;
                background: #f0f0f0;
                font-family: Arial, sans-serif;
            }}
            .container {{
                text-align: center;
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            }}
            img {{
                max-width: 400px;
                margin: 20px 0;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>{tool_id}</h1>
            <img src="data:image/png;base64,{qr_image}" alt="QR Code for {tool_id}">
            <p>Scan this QR code to access tool information</p>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.get("/qr")
async def qr_registry_report():
    """Get QR registry report"""
    report = qr_registry.generate_registry_report()
    return {"report": report, "total_tools": len(qr_registry.registry)}


# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time communication"""
    import uuid
    client_id = str(uuid.uuid4())

    await manager.connect(websocket, client_id)

    try:
        # Send welcome message
        await websocket.send_json({
            "type": "welcome",
            "client_id": client_id,
            "message": "Connected to fmemvid WebSocket",
            "timestamp": datetime.utcnow().isoformat()
        })

        while True:
            # Receive message
            data = await websocket.receive_json()

            # Handle different message types
            message_type = data.get("type")

            if message_type == "ping":
                # Respond to ping
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                })

            elif message_type == "execute_tool":
                # Execute tool through WebSocket
                tool_name = data.get("tool")
                arguments = data.get("arguments", {})

                tool = get_tool(tool_name)
                if not tool:
                    await websocket.send_json({
                        "type": "error",
                        "error": f"Tool '{tool_name}' not found",
                        "request_id": data.get("request_id")
                    })
                    continue

                try:
                    handler = tool.get("handler")
                    if asyncio.iscoroutinefunction(handler):
                        result = await handler(arguments)
                    else:
                        result = handler(arguments)

                    await websocket.send_json({
                        "type": "tool_result",
                        "tool": tool_name,
                        "result": result,
                        "request_id": data.get("request_id"),
                        "timestamp": datetime.utcnow().isoformat()
                    })

                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "error": str(e),
                        "tool": tool_name,
                        "request_id": data.get("request_id")
                    })

            elif message_type == "register_client":
                # Register client type (flutter_app, web_ui, etc.)
                client_type = data.get("client_type", "unknown")
                manager.client_info[client_id]["type"] = client_type

                await websocket.send_json({
                    "type": "registration_confirmed",
                    "client_id": client_id,
                    "client_type": client_type
                })

            elif message_type == "broadcast":
                # Broadcast message to all other clients
                await manager.broadcast(
                    {
                        "type": "broadcast",
                        "from": client_id,
                        "payload": data.get("payload"),
                        "timestamp": datetime.utcnow().isoformat()
                    },
                    exclude=client_id
                )

            else:
                # Unknown message type
                await websocket.send_json({
                    "type": "error",
                    "error": f"Unknown message type: {message_type}"
                })

    except WebSocketDisconnect:
        manager.disconnect(client_id)
        await manager.broadcast({
            "type": "client_disconnected",
            "client_id": client_id,
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {str(e)}")
        manager.disconnect(client_id)


# Static file serving for web UI
web_path = Path(__file__).parent.parent / "web"
if web_path.exists():
    app.mount("/static", StaticFiles(directory=str(web_path)), name="static")


def initialize_tools():
    """Initialize and register all tools"""
    logger.info("Initializing tools...")

    # Import all handler modules
    # This will trigger tool registration
    try:
        from fmemvid.handlers import code_generation
        from fmemvid.handlers import deployment
        from fmemvid.handlers import visual_design
        from fmemvid.handlers import performance
        from fmemvid.handlers import accessibility
        from fmemvid.handlers import api_data
        from fmemvid.handlers import state_management
        from fmemvid.handlers import project_analysis
        from fmemvid.handlers import ui_components
        from fmemvid.handlers import testing
        from fmemvid.handlers import design_system
        from fmemvid.handlers import package_discovery
        from fmemvid.handlers import feature_generation
        from fmemvid.handlers import preview
        from fmemvid.core import widget_tracking
        from fmemvid.core import visual_editor

        logger.info(f"Initialized {len(list_tools())} tools")
    except ImportError as e:
        logger.warning(f"Some handlers not yet implemented: {e}")


@app.on_event("startup")
async def startup_event():
    """Initialize server on startup"""
    logger.info("Starting fmemvid server...")
    initialize_tools()
    logger.info(f"Server started on {config.host}:{config.port}")
    logger.info(f"WebSocket available on ws://{config.host}:{config.port}/ws")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown"""
    logger.info("Shutting down fmemvid server...")


def main():
    """Main entry point"""
    uvicorn.run(
        "fmemvid.server:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="debug" if config.debug else "info"
    )


def run_server():
    """Run the server (for console script)"""
    main()


if __name__ == "__main__":
    main()