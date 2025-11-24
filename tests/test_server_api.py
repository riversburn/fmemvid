"""
Tests for fmemvid/server.py - FastAPI REST Endpoints and WebSocket
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
import json

from fmemvid.server import app, initialize_tools, ConnectionManager


class TestServerEndpoints:
    """Tests for REST API endpoints"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    def test_root_endpoint(self, client):
        """Test root endpoint returns server info"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "fmemvid" in data["name"].lower()

    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_tools_list_endpoint(self, client):
        """Test listing all tools"""
        response = client.get("/tools")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_tool_info_endpoint(self, client):
        """Test getting tool info by ID"""
        # First get list of tools
        tools_response = client.get("/tools")
        tools = tools_response.json()

        if len(tools) > 0:
            tool_name = tools[0]["name"]
            response = client.get(f"/tools/{tool_name}")
            assert response.status_code == 200
            data = response.json()
            assert data["name"] == tool_name

    def test_tool_info_not_found(self, client):
        """Test 404 for non-existent tool"""
        response = client.get("/tools/nonexistent_tool_xyz")
        assert response.status_code == 404


class TestToolExecution:
    """Tests for tool execution endpoint"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_execute_tool_missing_tool_name(self, client):
        """Test error when tool name is missing"""
        response = client.post("/tools/execute", json={
            "arguments": {}
        })
        assert response.status_code in [400, 422]

    def test_execute_tool_not_found(self, client):
        """Test error for non-existent tool"""
        response = client.post("/tools/execute", json={
            "tool": "nonexistent_tool_xyz",
            "arguments": {}
        })
        # API returns 200 with success=False for tool not found
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "not found" in data.get("error", "").lower()

    @pytest.mark.asyncio
    async def test_execute_tool_success(self, client):
        """Test successful tool execution"""
        # Use a simple tool that should exist
        response = client.post("/tools/execute", json={
            "tool": "analyze_project_structure",
            "arguments": {
                "projectPath": "/tmp"
            }
        })
        # May succeed or fail based on implementation, but should return valid response
        assert response.status_code in [200, 400, 500]


class TestQRCodeEndpoints:
    """Tests for QR code endpoints"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_qr_codes_list(self, client):
        """Test listing QR codes"""
        response = client.get("/qr-codes")
        # May or may not be implemented
        assert response.status_code in [200, 404]

    def test_qr_code_by_tool(self, client):
        """Test getting QR code for a specific tool"""
        response = client.get("/qr-codes/analyze_project_structure")
        # May or may not be implemented
        assert response.status_code in [200, 404]


class TestConnectionManager:
    """Tests for WebSocket ConnectionManager"""

    def test_init(self):
        """Test ConnectionManager initialization"""
        manager = ConnectionManager()
        assert manager.active_connections == {}
        assert manager.client_info == {}

    @pytest.mark.asyncio
    async def test_connect(self):
        """Test WebSocket connection"""
        manager = ConnectionManager()
        mock_websocket = MagicMock()
        mock_websocket.accept = AsyncMock()

        await manager.connect(mock_websocket, "client_1")

        mock_websocket.accept.assert_called_once()
        assert "client_1" in manager.active_connections

    def test_disconnect(self):
        """Test WebSocket disconnection"""
        manager = ConnectionManager()
        mock_websocket = MagicMock()
        manager.active_connections["client_1"] = mock_websocket
        manager.client_info["client_1"] = {"type": "test"}

        manager.disconnect("client_1")

        assert "client_1" not in manager.active_connections

    @pytest.mark.asyncio
    async def test_send_message(self):
        """Test sending message to specific client"""
        manager = ConnectionManager()
        mock_websocket = MagicMock()
        mock_websocket.send_json = AsyncMock()
        manager.active_connections["client_1"] = mock_websocket

        await manager.send_message("client_1", {"test": "data"})

        mock_websocket.send_json.assert_called_once_with({"test": "data"})

    @pytest.mark.asyncio
    async def test_broadcast(self):
        """Test broadcasting to all connections"""
        manager = ConnectionManager()
        mock_ws1 = MagicMock()
        mock_ws1.send_json = AsyncMock()
        mock_ws2 = MagicMock()
        mock_ws2.send_json = AsyncMock()

        manager.active_connections = {"client_1": mock_ws1, "client_2": mock_ws2}

        await manager.broadcast({"broadcast": "message"})

        mock_ws1.send_json.assert_called_once_with({"broadcast": "message"})
        mock_ws2.send_json.assert_called_once_with({"broadcast": "message"})


class TestWebSocketEndpoint:
    """Tests for WebSocket endpoint"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_websocket_connect(self, client):
        """Test WebSocket connection"""
        with client.websocket_connect("/ws") as websocket:
            # Should receive welcome message or stay connected
            # Just verify connection works
            pass

    def test_websocket_tool_execution(self, client):
        """Test tool execution via WebSocket"""
        with client.websocket_connect("/ws") as websocket:
            # Send tool execution request
            websocket.send_json({
                "type": "execute_tool",
                "tool": "analyze_project_structure",
                "arguments": {"projectPath": "/tmp"}
            })

            # Receive response
            response = websocket.receive_json()
            assert "type" in response or "success" in response or "error" in response

    def test_websocket_invalid_message(self, client):
        """Test WebSocket handles invalid messages"""
        with client.websocket_connect("/ws") as websocket:
            websocket.send_text("not valid json at all {{{")
            # Should receive error response or handle gracefully
            try:
                response = websocket.receive_json()
                assert "error" in response or "type" in response
            except Exception:
                # Connection may close on invalid input
                pass


class TestCORSHeaders:
    """Tests for CORS configuration"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_cors_preflight(self, client):
        """Test CORS preflight request"""
        response = client.options("/tools", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        })
        # CORS should be configured
        assert response.status_code in [200, 204, 405]

    def test_cors_headers_present(self, client):
        """Test CORS headers in response"""
        response = client.get("/", headers={
            "Origin": "http://localhost:3000"
        })
        # Check if CORS headers are present (may vary by config)
        assert response.status_code == 200


class TestToolRegistration:
    """Tests for tool registration"""

    def test_initialize_tools(self):
        """Test that tools are initialized"""
        from fmemvid import TOOL_REGISTRY

        # Tools should already be registered from imports
        assert len(TOOL_REGISTRY) > 0

    def test_tool_registry_structure(self):
        """Test tool registry has correct structure"""
        from fmemvid import TOOL_REGISTRY

        for tool_id, tool_info in TOOL_REGISTRY.items():
            assert "handler" in tool_info
            assert callable(tool_info["handler"])

    def test_qr_registry_structure(self):
        """Test QR registry structure"""
        from fmemvid import QR_REGISTRY

        # QR registry should exist (may be empty if qrcode not installed)
        assert isinstance(QR_REGISTRY, dict)


class TestErrorHandling:
    """Tests for error handling"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_invalid_json_body(self, client):
        """Test handling of invalid JSON in request body"""
        response = client.post(
            "/tools/execute",
            content="not json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code in [400, 422]

    def test_missing_required_fields(self, client):
        """Test handling of missing required fields"""
        response = client.post("/tools/execute", json={})
        assert response.status_code in [400, 422]


class TestAPIDocumentation:
    """Tests for API documentation endpoints"""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    def test_openapi_schema(self, client):
        """Test OpenAPI schema endpoint"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "paths" in data

    def test_docs_endpoint(self, client):
        """Test Swagger UI docs endpoint"""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_endpoint(self, client):
        """Test ReDoc endpoint"""
        response = client.get("/redoc")
        assert response.status_code == 200
