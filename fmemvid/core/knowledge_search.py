"""
Knowledge Search for fmemvid
Semantic search across Memvid collections
"""

import subprocess
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Search result structure"""
    content: str
    source: str
    collection: str
    score: float = 0.0
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'content': self.content,
            'source': self.source,
            'collection': self.collection,
            'score': self.score,
            'metadata': self.metadata or {}
        }


class KnowledgeSearch:
    """
    Knowledge search system using Memvid
    Provides semantic search across Flutter documentation and patterns
    """

    COLLECTIONS = {
        'flutter-recipes': 'Cookbook tutorials and recipes',
        'flutter-patterns': 'Code patterns from analyzed projects',
        'flutter-packages': 'Package documentation',
        'flutter-updates': 'Migration guides and breaking changes',
        'flutter-videos': 'Knowledge from video content'
    }

    ROUTING_KEYWORDS = {
        'flutter-recipes': ['how to', 'tutorial', 'example', 'implement', 'create', 'build'],
        'flutter-updates': ['migration', 'upgrade', 'breaking', 'deprecated', 'new in', 'changed'],
        'flutter-packages': ['package', 'library', 'dependency', 'pub.dev', 'install'],
        'flutter-patterns': ['pattern', 'architecture', 'structure', 'design', 'best practice'],
        'flutter-videos': ['video', 'talk', 'conference', 'youtube', 'presentation']
    }

    def __init__(self, memvid_path: str = "/Users/kckc/Desktop/fmemvid/memvid"):
        self.memvid_path = Path(memvid_path)
        self.memvid_bin = self.memvid_path / "bin" / "memvid"
        self.memories_path = self.memvid_path / "memories"

    def _route_query(self, query: str) -> List[str]:
        """Auto-route query to best collections based on keywords"""
        query_lower = query.lower()
        matched_collections = []

        for collection, keywords in self.ROUTING_KEYWORDS.items():
            for keyword in keywords:
                if keyword in query_lower:
                    if collection not in matched_collections:
                        matched_collections.append(collection)
                    break

        # Default to patterns and recipes if no specific match
        if not matched_collections:
            matched_collections = ['flutter-patterns', 'flutter-recipes']

        return matched_collections

    def search(
        self,
        query: str,
        collections: List[str] = None,
        auto_route: bool = True,
        top_k: int = 5
    ) -> List[SearchResult]:
        """
        Search across Memvid collections

        Args:
            query: Search query
            collections: Specific collections to search (None for auto-routing)
            auto_route: Enable smart routing to best collections
            top_k: Number of results per collection
        """
        results = []

        # Determine collections to search
        if collections and collections != ['auto']:
            search_collections = collections
        elif auto_route:
            search_collections = self._route_query(query)
        else:
            search_collections = list(self.COLLECTIONS.keys())

        # Search each collection
        for collection in search_collections:
            collection_results = self._search_collection(query, collection, top_k)
            results.extend(collection_results)

        # Sort by score and limit
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k * 2]  # Return double the top_k as we searched multiple collections

    def _search_collection(
        self,
        query: str,
        collection: str,
        top_k: int
    ) -> List[SearchResult]:
        """Search a specific Memvid collection"""
        try:
            if not self.memvid_bin.exists():
                logger.warning(f"Memvid binary not found at {self.memvid_bin}")
                return []

            result = subprocess.run(
                [str(self.memvid_bin), "query", collection, query, "-k", str(top_k)],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0 and result.stdout.strip():
                return self._parse_results(result.stdout, collection)
            return []
        except subprocess.TimeoutExpired:
            logger.warning(f"Memvid search timeout for {collection}")
            return []
        except Exception as e:
            logger.error(f"Memvid search error for {collection}: {e}")
            return []

    def _parse_results(self, output: str, collection: str) -> List[SearchResult]:
        """Parse Memvid query output"""
        results = []
        lines = output.strip().split('\n')

        for i, line in enumerate(lines):
            if line.strip():
                # Try to parse as JSON first
                try:
                    data = json.loads(line)
                    results.append(SearchResult(
                        content=data.get('content', line),
                        source=data.get('source', collection),
                        collection=collection,
                        score=data.get('score', 1.0 - (i * 0.1)),
                        metadata=data.get('metadata')
                    ))
                except:
                    # Plain text result
                    results.append(SearchResult(
                        content=line,
                        source=collection,
                        collection=collection,
                        score=1.0 - (i * 0.1)
                    ))

        return results

    def list_collections(self) -> Dict[str, Dict[str, Any]]:
        """List all available collections with metadata"""
        collections = {}

        for name, description in self.COLLECTIONS.items():
            memory_path = self.memories_path / name
            collections[name] = {
                'description': description,
                'available': memory_path.exists(),
                'path': str(memory_path)
            }

            # Get size if available
            if memory_path.exists():
                try:
                    total_size = sum(
                        f.stat().st_size for f in memory_path.rglob('*') if f.is_file()
                    )
                    collections[name]['size_mb'] = round(total_size / (1024 * 1024), 2)
                except:
                    pass

        return collections

    def get_collection_info(self, collection: str) -> Optional[Dict[str, Any]]:
        """Get detailed info about a collection"""
        if collection not in self.COLLECTIONS:
            return None

        memory_path = self.memories_path / collection

        info = {
            'name': collection,
            'description': self.COLLECTIONS[collection],
            'available': memory_path.exists()
        }

        if memory_path.exists():
            # Get file count and size
            files = list(memory_path.rglob('*'))
            info['file_count'] = len([f for f in files if f.is_file()])
            info['total_size_mb'] = round(
                sum(f.stat().st_size for f in files if f.is_file()) / (1024 * 1024), 2
            )

            # Check for index files
            index_files = list(memory_path.glob('*.idx')) + list(memory_path.glob('*.index'))
            info['indexed'] = len(index_files) > 0

        return info

    def format_results_for_code(self, results: List[SearchResult]) -> str:
        """Format search results for inclusion in generated code"""
        if not results:
            return ""

        output = []
        output.append("// ═══════════════════════════════════════════════════════════════")
        output.append("// INSPIRATION FOUND FROM MEMVID KNOWLEDGE BASE")
        output.append("// ═══════════════════════════════════════════════════════════════")

        for i, result in enumerate(results[:3], 1):
            output.append(f"// ")
            output.append(f"// [{i}] Source: {result.collection}")

            # Truncate content if too long
            content = result.content[:500] if len(result.content) > 500 else result.content
            for line in content.split('\n'):
                output.append(f"//     {line}")

        output.append("// ")
        output.append("// ═══════════════════════════════════════════════════════════════")

        return '\n'.join(output)


# Global knowledge search instance
knowledge_search = KnowledgeSearch()
