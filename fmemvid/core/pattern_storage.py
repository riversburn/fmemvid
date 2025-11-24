"""
Pattern Storage for fmemvid
Stores and retrieves code patterns using Memvid
"""

import json
import hashlib
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import subprocess
import logging

logger = logging.getLogger(__name__)


@dataclass
class Pattern:
    """Code pattern structure"""
    id: str
    name: str
    category: str
    code: str
    description: str
    tags: List[str] = field(default_factory=list)
    source_project: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'code': self.code,
            'description': self.description,
            'tags': self.tags,
            'source_project': self.source_project,
            'created_at': self.created_at,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Pattern':
        return cls(**data)


class PatternStorage:
    """
    Pattern storage system using Memvid
    Stores code patterns for retrieval during code generation
    """

    def __init__(self, memvid_path: str = "/Users/kckc/Desktop/fmemvid/memvid"):
        self.memvid_path = Path(memvid_path)
        self.memvid_bin = self.memvid_path / "bin" / "memvid"
        self.memories_path = self.memvid_path / "memories"
        self.local_cache: Dict[str, Pattern] = {}
        self.cache_path = Path("/Users/kckc/Desktop/fmemvid/pattern_cache")
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self._load_cache()

    def _generate_pattern_id(self, name: str, category: str) -> str:
        """Generate unique pattern ID"""
        content = f"{name}:{category}:{datetime.utcnow().isoformat()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def _load_cache(self):
        """Load patterns from local cache"""
        cache_file = self.cache_path / "patterns.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    for pattern_data in data.get('patterns', []):
                        pattern = Pattern.from_dict(pattern_data)
                        self.local_cache[pattern.id] = pattern
            except Exception as e:
                logger.error(f"Failed to load pattern cache: {e}")

    def _save_cache(self):
        """Save patterns to local cache"""
        cache_file = self.cache_path / "patterns.json"
        try:
            data = {
                'patterns': [p.to_dict() for p in self.local_cache.values()],
                'updated_at': datetime.utcnow().isoformat()
            }
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save pattern cache: {e}")

    def store_pattern(
        self,
        name: str,
        category: str,
        code: str,
        description: str,
        tags: List[str] = None,
        source_project: str = None,
        metadata: Dict[str, Any] = None,
        save_to_memvid: bool = True
    ) -> str:
        """Store a new pattern"""
        pattern_id = self._generate_pattern_id(name, category)

        pattern = Pattern(
            id=pattern_id,
            name=name,
            category=category,
            code=code,
            description=description,
            tags=tags or [],
            source_project=source_project,
            metadata=metadata or {}
        )

        # Store locally
        self.local_cache[pattern_id] = pattern
        self._save_cache()

        # Store in Memvid if requested
        if save_to_memvid:
            self._store_in_memvid(pattern)

        return pattern_id

    def _store_in_memvid(self, pattern: Pattern) -> bool:
        """Store pattern in Memvid collection"""
        try:
            # Create text file for pattern
            pattern_file = self.cache_path / f"pattern_{pattern.id}.txt"
            pattern_content = f"""# {pattern.name}
Category: {pattern.category}
Tags: {', '.join(pattern.tags)}
Description: {pattern.description}

## Code
```dart
{pattern.code}
```

## Metadata
Source: {pattern.source_project or 'N/A'}
Created: {pattern.created_at}
"""
            with open(pattern_file, 'w') as f:
                f.write(pattern_content)

            # Encode to Memvid (if memvid CLI is available)
            if self.memvid_bin.exists():
                result = subprocess.run(
                    [str(self.memvid_bin), "encode", "flutter-patterns", str(pattern_file)],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                return result.returncode == 0
            return False
        except Exception as e:
            logger.error(f"Failed to store pattern in Memvid: {e}")
            return False

    def get_pattern(self, pattern_id: str) -> Optional[Pattern]:
        """Get pattern by ID"""
        return self.local_cache.get(pattern_id)

    def search_patterns(
        self,
        query: str,
        category: Optional[str] = None,
        tags: List[str] = None,
        limit: int = 10
    ) -> List[Pattern]:
        """Search patterns locally"""
        results = []
        query_lower = query.lower()

        for pattern in self.local_cache.values():
            # Filter by category
            if category and pattern.category != category:
                continue

            # Filter by tags
            if tags and not any(tag in pattern.tags for tag in tags):
                continue

            # Simple text search
            if (query_lower in pattern.name.lower() or
                query_lower in pattern.description.lower() or
                any(query_lower in tag.lower() for tag in pattern.tags)):
                results.append(pattern)

        return results[:limit]

    def search_memvid(
        self,
        query: str,
        collection: str = "flutter-patterns",
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search patterns in Memvid"""
        try:
            if not self.memvid_bin.exists():
                return []

            result = subprocess.run(
                [str(self.memvid_bin), "query", collection, query, "-k", str(top_k)],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                # Parse results
                lines = result.stdout.strip().split('\n')
                results = []
                for line in lines:
                    if line.strip():
                        results.append({'content': line, 'source': collection})
                return results
            return []
        except Exception as e:
            logger.error(f"Memvid search error: {e}")
            return []

    def list_patterns(
        self,
        category: Optional[str] = None,
        limit: int = 100
    ) -> List[Pattern]:
        """List all patterns"""
        patterns = list(self.local_cache.values())

        if category:
            patterns = [p for p in patterns if p.category == category]

        return sorted(patterns, key=lambda p: p.created_at, reverse=True)[:limit]

    def delete_pattern(self, pattern_id: str) -> bool:
        """Delete a pattern"""
        if pattern_id in self.local_cache:
            del self.local_cache[pattern_id]
            self._save_cache()
            return True
        return False

    def get_categories(self) -> List[str]:
        """Get all pattern categories"""
        categories = set()
        for pattern in self.local_cache.values():
            categories.add(pattern.category)
        return sorted(list(categories))

    def export_patterns(self, output_path: str) -> bool:
        """Export all patterns to file"""
        try:
            data = {
                'patterns': [p.to_dict() for p in self.local_cache.values()],
                'exported_at': datetime.utcnow().isoformat(),
                'count': len(self.local_cache)
            }
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            logger.error(f"Failed to export patterns: {e}")
            return False

    def import_patterns(self, input_path: str) -> int:
        """Import patterns from file"""
        try:
            with open(input_path, 'r') as f:
                data = json.load(f)

            imported = 0
            for pattern_data in data.get('patterns', []):
                pattern = Pattern.from_dict(pattern_data)
                if pattern.id not in self.local_cache:
                    self.local_cache[pattern.id] = pattern
                    imported += 1

            self._save_cache()
            return imported
        except Exception as e:
            logger.error(f"Failed to import patterns: {e}")
            return 0


# Global pattern storage instance
pattern_storage = PatternStorage()
