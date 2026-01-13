"""
Semantic Cache Module
=====================
Intelligent query caching using semantic similarity.
Avoids redundant LLM calls for similar queries.
"""

import json
import time
import hashlib
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, asdict

import chromadb
from chromadb.config import Settings
from rich.console import Console

console = Console()


@dataclass
class CacheEntry:
    """Represents a cached query-response pair."""
    query: str
    response: str
    sources: List[Dict[str, str]]
    context_hash: str  # Hash of context used (for invalidation)
    timestamp: float
    hit_count: int = 0
    
    def to_dict(self) -> Dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "CacheEntry":
        return cls(**data)


@dataclass
class CacheStats:
    """Cache performance statistics."""
    total_queries: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    entries_count: int = 0
    
    @property
    def hit_rate(self) -> float:
        if self.total_queries == 0:
            return 0.0
        return self.cache_hits / self.total_queries
    
    def to_dict(self) -> Dict:
        return {
            **asdict(self),
            "hit_rate": f"{self.hit_rate:.1%}"
        }


class SemanticCache:
    """
    Semantic similarity-based query cache.
    
    Uses ChromaDB to store query embeddings and find similar past queries.
    If a semantically similar query exists, returns the cached response
    instead of making an expensive LLM call.
    
    Features:
    - Configurable similarity threshold
    - TTL-based expiration
    - Context-aware invalidation
    - Hit/miss statistics
    """
    
    def __init__(
        self,
        persist_dir: str = "./data/semantic_cache",
        collection_name: str = "query_cache",
        similarity_threshold: float = 0.92,
        ttl_seconds: int = 86400,  # 24 hours default
        max_entries: int = 1000
    ):
        """
        Initialize the semantic cache.
        
        Args:
            persist_dir: Directory to persist cache database
            collection_name: Name of the ChromaDB collection
            similarity_threshold: Minimum similarity for cache hit (0-1)
            ttl_seconds: Time-to-live for cache entries in seconds
            max_entries: Maximum number of cached entries
        """
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        self.collection_name = collection_name
        self.similarity_threshold = similarity_threshold
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False)
        )
        
        self.collection = None
        self._embedding_function = None
        self._stats = CacheStats()
        self._initialized = False
        
    def initialize(self, embedding_function=None):
        """
        Initialize the cache with an embedding function.
        
        Args:
            embedding_function: ChromaDB-compatible embedding function
        """
        self._embedding_function = embedding_function
        
        # Get or create collection for cache
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=embedding_function,
            metadata={"description": "Semantic query cache for RAG responses"}
        )
        
        # Update stats with current entry count
        self._stats.entries_count = self.collection.count()
        self._initialized = True
        
        console.print(f"[green]✓ Semantic cache initialized[/green]")
        console.print(f"  Cached queries: {self._stats.entries_count}")
        console.print(f"  Similarity threshold: {self.similarity_threshold:.0%}")
        
    def _generate_id(self, query: str) -> str:
        """Generate a unique ID for a query."""
        return hashlib.sha256(query.encode()).hexdigest()[:16]
    
    def _hash_context(self, context: str) -> str:
        """Generate a hash of the context for invalidation checking."""
        return hashlib.sha256(context.encode()).hexdigest()[:16]
    
    def _is_expired(self, timestamp: float) -> bool:
        """Check if a cache entry has expired."""
        return (time.time() - timestamp) > self.ttl_seconds
    
    def get(
        self, 
        query: str, 
        context_hash: Optional[str] = None
    ) -> Optional[CacheEntry]:
        """
        Look up a semantically similar query in the cache.
        
        Args:
            query: The user's query
            context_hash: Optional hash of current context for validation
            
        Returns:
            CacheEntry if found and valid, None otherwise
        """
        if not self._initialized or self.collection.count() == 0:
            self._stats.total_queries += 1
            self._stats.cache_misses += 1
            return None
        
        self._stats.total_queries += 1
        
        try:
            # Search for similar queries
            results = self.collection.query(
                query_texts=[query],
                n_results=1,
                include=["documents", "metadatas", "distances"]
            )
            
            if not results["documents"] or not results["documents"][0]:
                self._stats.cache_misses += 1
                return None
            
            # Check similarity (distance is L2, lower = more similar)
            # Convert distance to similarity: similarity = 1 / (1 + distance)
            distance = results["distances"][0][0]
            similarity = 1 / (1 + distance)
            
            if similarity < self.similarity_threshold:
                self._stats.cache_misses += 1
                console.print(f"[dim]Cache miss (similarity: {similarity:.2%})[/dim]")
                return None
            
            # Parse the cached entry
            metadata = results["metadatas"][0][0]
            
            # Check expiration
            timestamp = float(metadata.get("timestamp", 0))
            if self._is_expired(timestamp):
                self._stats.cache_misses += 1
                console.print("[dim]Cache miss (expired)[/dim]")
                # Clean up expired entry
                self._remove_entry(results["ids"][0][0])
                return None
            
            # Optional: Check if context has changed
            if context_hash and metadata.get("context_hash") != context_hash:
                self._stats.cache_misses += 1
                console.print("[dim]Cache miss (context changed)[/dim]")
                return None
            
            # Cache hit!
            self._stats.cache_hits += 1
            
            entry = CacheEntry(
                query=results["documents"][0][0],
                response=metadata.get("response", ""),
                sources=json.loads(metadata.get("sources", "[]")),
                context_hash=metadata.get("context_hash", ""),
                timestamp=timestamp,
                hit_count=int(metadata.get("hit_count", 0)) + 1
            )
            
            # Update hit count
            self._update_hit_count(results["ids"][0][0], entry.hit_count)
            
            console.print(f"[green]✓ Cache hit![/green] (similarity: {similarity:.1%})")
            return entry
            
        except Exception as e:
            console.print(f"[yellow]Cache lookup error: {e}[/yellow]")
            self._stats.cache_misses += 1
            return None
    
    def put(
        self,
        query: str,
        response: str,
        sources: List[Dict[str, str]],
        context: str = ""
    ) -> bool:
        """
        Store a query-response pair in the cache.
        
        Args:
            query: The user's query
            response: The generated response
            sources: List of source documents used
            context: The context used for generation (for invalidation)
            
        Returns:
            True if successfully cached, False otherwise
        """
        if not self._initialized:
            return False
        
        try:
            # Check if we need to evict old entries
            if self.collection.count() >= self.max_entries:
                self._evict_oldest()
            
            query_id = self._generate_id(query)
            context_hash = self._hash_context(context) if context else ""
            
            # Store in ChromaDB
            self.collection.upsert(
                ids=[query_id],
                documents=[query],
                metadatas=[{
                    "response": response,
                    "sources": json.dumps(sources),
                    "context_hash": context_hash,
                    "timestamp": str(time.time()),
                    "hit_count": "0"
                }]
            )
            
            self._stats.entries_count = self.collection.count()
            console.print(f"[dim]Cached query (total: {self._stats.entries_count})[/dim]")
            return True
            
        except Exception as e:
            console.print(f"[yellow]Cache store error: {e}[/yellow]")
            return False
    
    def _update_hit_count(self, entry_id: str, new_count: int):
        """Update the hit count for a cache entry."""
        try:
            result = self.collection.get(ids=[entry_id], include=["metadatas"])
            if result["metadatas"]:
                metadata = result["metadatas"][0]
                metadata["hit_count"] = str(new_count)
                self.collection.update(
                    ids=[entry_id],
                    metadatas=[metadata]
                )
        except:
            pass  # Non-critical operation
    
    def _remove_entry(self, entry_id: str):
        """Remove a cache entry."""
        try:
            self.collection.delete(ids=[entry_id])
            self._stats.entries_count = self.collection.count()
        except:
            pass
    
    def _evict_oldest(self, count: int = 100):
        """Evict oldest entries when cache is full."""
        try:
            # Get all entries
            result = self.collection.get(include=["metadatas"])
            
            if not result["ids"]:
                return
            
            # Sort by timestamp and find oldest
            entries = list(zip(result["ids"], result["metadatas"]))
            entries.sort(key=lambda x: float(x[1].get("timestamp", 0)))
            
            # Remove oldest entries
            to_remove = [e[0] for e in entries[:count]]
            self.collection.delete(ids=to_remove)
            
            console.print(f"[dim]Evicted {len(to_remove)} old cache entries[/dim]")
            
        except Exception as e:
            console.print(f"[yellow]Cache eviction error: {e}[/yellow]")
    
    def clear(self):
        """Clear all cached entries."""
        if self.collection:
            try:
                self.client.delete_collection(self.collection_name)
                self.collection = self.client.get_or_create_collection(
                    name=self.collection_name,
                    embedding_function=self._embedding_function,
                    metadata={"description": "Semantic query cache for RAG responses"}
                )
                self._stats = CacheStats()
                console.print("[yellow]Cache cleared[/yellow]")
            except Exception as e:
                console.print(f"[red]Error clearing cache: {e}[/red]")
    
    def invalidate(self):
        """Invalidate all cache entries (e.g., when documents change)."""
        self.clear()
        console.print("[dim]Cache invalidated due to document changes[/dim]")
    
    def get_stats(self) -> Dict:
        """Get cache statistics."""
        self._stats.entries_count = self.collection.count() if self.collection else 0
        return self._stats.to_dict()
    
    @property
    def enabled(self) -> bool:
        """Check if cache is enabled and initialized."""
        return self._initialized


# === CLI for testing ===
if __name__ == "__main__":
    from .vector_store import get_ollama_embedding_function, get_default_embedding_function
    
    # Initialize cache
    cache = SemanticCache()
    embed_fn = get_ollama_embedding_function() or get_default_embedding_function()
    cache.initialize(embed_fn)
    
    # Test caching
    test_query = "What are my main skills?"
    test_response = "Based on your resume, your main skills are Python, JavaScript, and Machine Learning."
    
    # Store
    cache.put(test_query, test_response, [{"source": "resume.pdf"}])
    
    # Retrieve (exact match)
    result = cache.get(test_query)
    print(f"Exact match: {result is not None}")
    
    # Retrieve (similar query)
    similar_query = "What skills do I have?"
    result = cache.get(similar_query)
    print(f"Similar match: {result is not None}")
    
    # Stats
    print(f"Stats: {cache.get_stats()}")
