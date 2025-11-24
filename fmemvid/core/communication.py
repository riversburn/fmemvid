"""
Communication Protocol for fmemvid
Handles WebSocket and REST communication with Flutter apps
"""

import json
import asyncio
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Message structure for communication"""
    type: str
    payload: Dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    id: Optional[str] = None


class WebSocketManager:
    """Manages WebSocket connections to Flutter apps"""

    def __init__(self):
        self.connections: Dict[str, Any] = {}
        self.handlers: Dict[str, Callable] = {}
        self.message_queue: asyncio.Queue = asyncio.Queue()

    async def connect(self, client_id: str, websocket: Any) -> None:
        """Register a new WebSocket connection"""
        self.connections[client_id] = {
            'websocket': websocket,
            'connected_at': datetime.utcnow().isoformat(),
            'last_message': None
        }
        logger.info(f"Client {client_id} connected")

    async def disconnect(self, client_id: str) -> None:
        """Remove a WebSocket connection"""
        if client_id in self.connections:
            del self.connections[client_id]
            logger.info(f"Client {client_id} disconnected")

    async def send_message(self, client_id: str, message: Message) -> bool:
        """Send message to specific client"""
        if client_id not in self.connections:
            return False

        try:
            ws = self.connections[client_id]['websocket']
            await ws.send_json(message.__dict__)
            self.connections[client_id]['last_message'] = message.timestamp
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {client_id}: {e}")
            return False

    async def broadcast(self, message: Message) -> int:
        """Broadcast message to all connected clients"""
        sent_count = 0
        for client_id in list(self.connections.keys()):
            if await self.send_message(client_id, message):
                sent_count += 1
        return sent_count

    def register_handler(self, message_type: str, handler: Callable) -> None:
        """Register a handler for a specific message type"""
        self.handlers[message_type] = handler

    async def handle_message(self, client_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Handle incoming message from client"""
        message_type = data.get('type')

        if message_type in self.handlers:
            try:
                result = await self.handlers[message_type](client_id, data)
                return result
            except Exception as e:
                logger.error(f"Handler error for {message_type}: {e}")
                return {'error': str(e)}

        return {'error': f'Unknown message type: {message_type}'}

    def get_connected_clients(self) -> List[str]:
        """Get list of connected client IDs"""
        return list(self.connections.keys())


class CommunicationProtocol:
    """
    Communication protocol for Flutter app integration
    Handles bidirectional communication for:
    - Widget tree updates
    - Property changes
    - Hot reload triggers
    - Code synchronization
    """

    def __init__(self):
        self.ws_manager = WebSocketManager()
        self._setup_default_handlers()

    def _setup_default_handlers(self):
        """Setup default message handlers"""
        self.ws_manager.register_handler('ping', self._handle_ping)
        self.ws_manager.register_handler('widget_update', self._handle_widget_update)
        self.ws_manager.register_handler('property_change', self._handle_property_change)
        self.ws_manager.register_handler('hot_reload', self._handle_hot_reload)
        self.ws_manager.register_handler('widget_tree_request', self._handle_widget_tree_request)

    async def _handle_ping(self, client_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ping message"""
        return {'type': 'pong', 'timestamp': datetime.utcnow().isoformat()}

    async def _handle_widget_update(self, client_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle widget update from Flutter app"""
        widget_id = data.get('payload', {}).get('widget_id')
        updates = data.get('payload', {}).get('updates', {})

        # Process widget updates
        return {
            'type': 'widget_update_ack',
            'widget_id': widget_id,
            'success': True
        }

    async def _handle_property_change(self, client_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle property change request"""
        widget_id = data.get('payload', {}).get('widget_id')
        property_name = data.get('payload', {}).get('property')
        new_value = data.get('payload', {}).get('value')

        return {
            'type': 'property_change_ack',
            'widget_id': widget_id,
            'property': property_name,
            'success': True
        }

    async def _handle_hot_reload(self, client_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle hot reload trigger"""
        return {
            'type': 'hot_reload_ack',
            'success': True,
            'timestamp': datetime.utcnow().isoformat()
        }

    async def _handle_widget_tree_request(self, client_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle widget tree request"""
        # This would integrate with widget tracking system
        return {
            'type': 'widget_tree_response',
            'tree': {},
            'timestamp': datetime.utcnow().isoformat()
        }

    async def send_code_update(self, client_id: str, code: str, file_path: str) -> bool:
        """Send code update to Flutter app for hot reload"""
        message = Message(
            type='code_update',
            payload={
                'code': code,
                'file_path': file_path,
                'trigger_reload': True
            }
        )
        return await self.ws_manager.send_message(client_id, message)

    async def request_widget_tree(self, client_id: str) -> bool:
        """Request widget tree from Flutter app"""
        message = Message(
            type='widget_tree_request',
            payload={}
        )
        return await self.ws_manager.send_message(client_id, message)

    async def trigger_hot_reload(self, client_id: str) -> bool:
        """Trigger hot reload on Flutter app"""
        message = Message(
            type='hot_reload_trigger',
            payload={'timestamp': datetime.utcnow().isoformat()}
        )
        return await self.ws_manager.send_message(client_id, message)


# Global instances
ws_manager = WebSocketManager()
protocol = CommunicationProtocol()
