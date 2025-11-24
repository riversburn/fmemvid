"""
Core infrastructure module for fmemvid
"""

from .communication import CommunicationProtocol, WebSocketManager
from .ai_bridge import AIBridge, AIEngineConfig
from .pattern_storage import PatternStorage
from .knowledge_search import KnowledgeSearch

__all__ = [
    'CommunicationProtocol',
    'WebSocketManager',
    'AIBridge',
    'AIEngineConfig',
    'PatternStorage',
    'KnowledgeSearch'
]
