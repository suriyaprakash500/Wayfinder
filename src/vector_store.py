"""
Vector Store Module
===================
Manages document embeddings and similarity search using ChromaDB.
Uses ChromaDB's built-in embedding functions for reliability.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings
from rich.console import Console

from .document_loader import Document, DocumentChunk

console = Console()


@dataclass
class SearchResult:
    """Represents a search result with relevance score."""
    content: str
    metadata: Dict[str, str]
    score: float  # Distance (lower = more similar)


def get_ollama_embedding_function(model_name: str = "nomic-embed-text"):
    """
    Get ChromaDB's built-in Ollama embedding function.
    
    Args:
        model_name: Name of the Ollama embedding model
        
    Returns:
        ChromaDB OllamaEmbeddingFunction or None if not available
    """
    try:
        from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
        return OllamaEmbeddingFunction(
            model_name=model_name,
            url="http://localhost:11434"
        )
    except ImportError:
        console.print("[yellow]ChromaDB OllamaEmbeddingFunction not available[/yellow]")
        return None
    except Exception as e:
        console.print(f"[yellow]Could not create Ollama embedding function: {e}[/yellow]")
        return None


def get_default_embedding_function():
    """
    Get ChromaDB's default embedding function as fallback.
    Uses the built-in all-MiniLM-L6-v2 model.
    
    Returns:
        Default embedding function
    """
    try:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        return DefaultEmbeddingFunction()
    except ImportError:
        # Older ChromaDB versions
        return None


class VectorStore:
    """
    ChromaDB-based vector store for document embeddings.
    
    Provides:
    - Document indexing with embeddings
    - Semantic similarity search
    - Persistent storage on disk
    """
    
    def __init__(
        self, 
        persist_dir: str = "./data/chromadb",
        table_name: str = "career_documents"
    ):
        """
        Initialize the vector store.
        
        Args:
            persist_dir: Directory to persist the database
            table_name: Name of the ChromaDB collection
        """
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB with persistent storage
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False)
        )
        
        self.collection_name = table_name
        self.collection = None
        self._embedding_function = None
        
    def initialize(self, embedding_function=None):
        """
        Initialize or get the collection with an embedding function.
        
        Args:
            embedding_function: ChromaDB-compatible embedding function
        """
        self._embedding_function = embedding_function
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=embedding_function,
            metadata={"description": "Career and knowledge documents"}
        )
        
        console.print(f"[green]✓ Vector store initialized[/green]")
        console.print(f"  Collection: {self.collection_name}")
        console.print(f"  Documents indexed: {self.collection.count()}")
        
    def add_documents(self, documents: List[Document]) -> int:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of Document objects to index
            
        Returns:
            Number of chunks indexed
        """
        if not self.collection:
            raise RuntimeError("Vector store not initialized. Call initialize() first.")
            
        all_chunks = []
        all_ids = []
        all_metadatas = []
        
        for doc in documents:
            for chunk in doc.chunks:
                # Create unique ID for each chunk
                chunk_id = f"{doc.filename}_{chunk.chunk_index}"
                
                all_chunks.append(chunk.content)
                all_ids.append(chunk_id)
                all_metadatas.append({
                    **chunk.metadata,
                    'file_type': doc.file_type,
                })
        
        if not all_chunks:
            console.print("[yellow]No chunks to index[/yellow]")
            return 0
            
        # Add to ChromaDB (handles embedding automatically)
        try:
            # Check for existing IDs and skip them
            existing = set()
            try:
                result = self.collection.get(ids=all_ids)
                existing = set(result['ids']) if result['ids'] else set()
            except:
                pass
            
            # Filter out existing chunks
            new_chunks = []
            new_ids = []
            new_metadatas = []
            
            for chunk, chunk_id, metadata in zip(all_chunks, all_ids, all_metadatas):
                if chunk_id not in existing:
                    new_chunks.append(chunk)
                    new_ids.append(chunk_id)
                    new_metadatas.append(metadata)
            
            if new_chunks:
                # Add in small batches to prevent Ollama timeout
                batch_size = 10  # Very small batches for Ollama embedding
                total_batches = (len(new_chunks) + batch_size - 1) // batch_size
                
                for batch_num, i in enumerate(range(0, len(new_chunks), batch_size)):
                    batch_end = min(i + batch_size, len(new_chunks))
                    self.collection.add(
                        documents=new_chunks[i:batch_end],
                        ids=new_ids[i:batch_end],
                        metadatas=new_metadatas[i:batch_end]
                    )
                    # Progress feedback for large indexing jobs
                    if total_batches > 10 and (batch_num + 1) % 10 == 0:
                        console.print(f"[dim]  Indexed {batch_end}/{len(new_chunks)} chunks...[/dim]")
                    
                console.print(f"[green]✓ Indexed {len(new_chunks)} new chunks[/green]")
            else:
                console.print("[dim]All chunks already indexed[/dim]")
                
            return len(new_chunks)
            
        except Exception as e:
            console.print(f"[red]Error indexing documents: {e}[/red]")
            raise
            
    def search(
        self, 
        query: str, 
        n_results: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[SearchResult]:
        """
        Search for similar documents.
        
        Args:
            query: Search query text
            n_results: Maximum number of results to return
            filter_metadata: Optional metadata filter
            
        Returns:
            List of SearchResult objects sorted by relevance
        """
        if not self.collection:
            raise RuntimeError("Vector store not initialized. Call initialize() first.")
            
        if self.collection.count() == 0:
            console.print("[yellow]No documents indexed yet[/yellow]")
            return []
            
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=filter_metadata
            )
            
            search_results = []
            
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    search_results.append(SearchResult(
                        content=doc,
                        metadata=results['metadatas'][0][i] if results['metadatas'] else {},
                        score=results['distances'][0][i] if results['distances'] else 0.0
                    ))
                    
            return search_results
            
        except Exception as e:
            console.print(f"[red]Search error: {e}[/red]")
            return []
            
    def get_stats(self) -> Dict:
        """Get statistics about the vector store."""
        if not self.collection:
            return {"status": "not initialized"}
            
        return {
            "collection_name": self.collection_name,
            "total_chunks": self.collection.count(),
            "persist_dir": str(self.persist_dir),
        }
        
    def clear(self):
        """Delete all documents from the collection."""
        if self.collection:
            self.client.delete_collection(self.collection_name)
            self.collection = None
            console.print("[yellow]Vector store cleared[/yellow]")


# Legacy aliases for backward compatibility
OllamaEmbeddingFunction = get_ollama_embedding_function
SentenceTransformerEmbeddingFunction = get_default_embedding_function


# === CLI for testing ===
if __name__ == "__main__":
    # Test the vector store
    store = VectorStore()
    
    # Try Ollama first, fall back to default
    embed_fn = get_ollama_embedding_function() or get_default_embedding_function()
    store.initialize(embed_fn)
    
    print("\nVector Store Stats:")
    print(store.get_stats())
