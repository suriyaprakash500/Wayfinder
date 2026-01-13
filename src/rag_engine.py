"""
RAG Engine Module
=================
Core Retrieval-Augmented Generation pipeline.
Combines document retrieval with local LLM generation.
"""

import json
from typing import List, Dict, Optional
from dataclasses import dataclass

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from .document_loader import DocumentLoader, Document
from .vector_store import VectorStore, SearchResult, get_ollama_embedding_function, get_default_embedding_function
from .semantic_cache import SemanticCache, CacheEntry, CacheStats
from .config import (
    OLLAMA_MODEL, 
    OLLAMA_EMBED_MODEL,
    DOCUMENTS_DIR, 
    CHROMA_PERSIST_DIR,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    CACHE_ENABLED,
    CACHE_PERSIST_DIR,
    CACHE_SIMILARITY_THRESHOLD,
    CACHE_TTL_SECONDS,
    CACHE_MAX_ENTRIES,
    ensure_directories
)

console = Console()


@dataclass
class RAGResponse:
    """Response from the RAG engine."""
    answer: str
    sources: List[Dict[str, str]]
    context_used: str
    model: str


class RAGEngine:
    """
    Retrieval-Augmented Generation engine.
    
    Workflow:
    1. Load and index documents
    2. Embed user query
    3. Retrieve relevant chunks
    4. Generate response using local LLM with retrieved context
    """
    
    def __init__(
        self,
        documents_dir: str = None,
        persist_dir: str = None,
        llm_model: str = None,
        embed_model: str = None,
        use_ollama_embeddings: bool = True,
        cache_enabled: bool = None
    ):
        """
        Initialize the RAG engine.
        
        Args:
            documents_dir: Directory containing documents to index
            persist_dir: Directory for ChromaDB persistence
            llm_model: Ollama model name for generation
            embed_model: Model name for embeddings
            use_ollama_embeddings: Use Ollama for embeddings (vs sentence-transformers)
            cache_enabled: Enable semantic caching (default: from config)
        """
        ensure_directories()
        
        self.documents_dir = documents_dir or str(DOCUMENTS_DIR)
        self.persist_dir = persist_dir or str(CHROMA_PERSIST_DIR)
        self.llm_model = llm_model or OLLAMA_MODEL
        self.embed_model = embed_model or OLLAMA_EMBED_MODEL
        self.use_ollama_embeddings = use_ollama_embeddings
        self.cache_enabled = cache_enabled if cache_enabled is not None else CACHE_ENABLED
        
        # Initialize components
        self.document_loader = DocumentLoader(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP
        )
        self.vector_store = VectorStore(
            persist_dir=self.persist_dir,
            table_name="career_documents"
        )
        
        # Initialize semantic cache
        self.semantic_cache = None
        if self.cache_enabled:
            self.semantic_cache = SemanticCache(
                persist_dir=str(CACHE_PERSIST_DIR),
                similarity_threshold=CACHE_SIMILARITY_THRESHOLD,
                ttl_seconds=CACHE_TTL_SECONDS,
                max_entries=CACHE_MAX_ENTRIES
            )
        
        self._ollama_client = None
        self._initialized = False
        
    def initialize(self):
        """Initialize the RAG engine components."""
        console.print("\n[bold blue]🚀 Initializing RAG Engine...[/bold blue]\n")
        
        # Set up embedding function using ChromaDB's built-in functions
        embed_fn = None
        
        if self.use_ollama_embeddings:
            try:
                # Test Ollama connection first
                import ollama
                ollama.embeddings(model=self.embed_model, prompt="test")
                
                # Use ChromaDB's built-in Ollama embedding function
                embed_fn = get_ollama_embedding_function(self.embed_model)
                if embed_fn:
                    console.print(f"[green]✓ Using Ollama embeddings: {self.embed_model}[/green]")
                else:
                    raise Exception("Could not create Ollama embedding function")
                    
            except Exception as e:
                console.print(f"[yellow]⚠ Ollama embeddings unavailable: {e}[/yellow]")
                console.print("[dim]Falling back to default embeddings...[/dim]")
                self.use_ollama_embeddings = False
        
        if embed_fn is None:
            embed_fn = get_default_embedding_function()
            console.print(f"[green]✓ Using default embeddings (all-MiniLM-L6-v2)[/green]")
            
        # Initialize vector store
        self.vector_store.initialize(embed_fn)
        
        # Initialize semantic cache with same embedding function
        if self.semantic_cache:
            self.semantic_cache.initialize(embed_fn)
        
        self._initialized = True
        console.print("\n[bold green]✓ RAG Engine ready![/bold green]\n")
        
    def index_documents(self) -> int:
        """
        Load and index all documents from the documents directory.
        
        Returns:
            Number of chunks indexed
        """
        if not self._initialized:
            self.initialize()
            
        console.print(f"\n[bold]📄 Indexing documents from: {self.documents_dir}[/bold]\n")
        
        # Load documents
        documents = self.document_loader.load_directory(self.documents_dir)
        
        if not documents:
            console.print("[yellow]No documents found to index[/yellow]")
            return 0
            
        # Index in vector store
        chunks_indexed = self.vector_store.add_documents(documents)
        
        # Invalidate cache when documents change
        if chunks_indexed > 0 and self.semantic_cache:
            self.semantic_cache.invalidate()
        
        return chunks_indexed
        
    def query(
        self, 
        question: str, 
        n_context: int = 5,
        show_sources: bool = True,
        use_cache: bool = True
    ) -> RAGResponse:
        """
        Query the knowledge base and generate a response.
        
        Args:
            question: User's question
            n_context: Number of context chunks to retrieve
            show_sources: Whether to include source information
            use_cache: Whether to check/use semantic cache
            
        Returns:
            RAGResponse with answer and sources
        """
        if not self._initialized:
            self.initialize()
        
        # Check semantic cache first
        if use_cache and self.semantic_cache and self.semantic_cache.enabled:
            cached = self.semantic_cache.get(question)
            if cached:
                console.print("[bold green]⚡ Cache hit - returning instant response[/bold green]")
                return RAGResponse(
                    answer=cached.response + "\n\n*⚡ Cached response*",
                    sources=cached.sources if show_sources else [],
                    context_used="[from cache]",
                    model=self.llm_model
                )
            
        # Retrieve relevant context
        console.print(f"\n[dim]🔍 Searching for relevant context...[/dim]")
        results = self.vector_store.search(question, n_results=n_context)
        
        if not results:
            return RAGResponse(
                answer="I don't have any relevant information in my knowledge base to answer this question. Please add some documents first.",
                sources=[],
                context_used="",
                model=self.llm_model
            )
            
        # Build context from retrieved chunks
        context_parts = []
        sources = []
        
        for i, result in enumerate(results, 1):
            context_parts.append(f"[Source {i}]: {result.content}")
            sources.append({
                "source": result.metadata.get("source", "Unknown"),
                "chunk": result.metadata.get("chunk_index", "?"),
                "relevance": f"{1 - result.score:.2%}"  # Convert distance to similarity
            })
            
        context = "\n\n".join(context_parts)
        
        # Generate response using LLM
        console.print(f"[dim]🤖 Generating response with {self.llm_model}...[/dim]")
        
        answer = self._generate_response(question, context)
        
        # Store in cache for future similar queries
        if use_cache and self.semantic_cache and self.semantic_cache.enabled:
            self.semantic_cache.put(
                query=question,
                response=answer,
                sources=sources,
                context=context
            )
        
        response = RAGResponse(
            answer=answer,
            sources=sources if show_sources else [],
            context_used=context,
            model=self.llm_model
        )
        
        return response
        
    def _generate_response(self, question: str, context: str) -> str:
        """Generate a response using the local LLM."""
        
        system_prompt = """You are a helpful career coach and knowledge assistant. 
Your role is to provide personalized advice and insights based on the user's own documents and history.

Guidelines:
- Base your answers primarily on the provided context
- Be specific and actionable in your advice
- If the context doesn't contain enough information, say so honestly
- Maintain a supportive and professional tone
- When discussing skills or experience, reference specific examples from the context"""

        user_prompt = f"""Based on the following context from my documents, please answer my question.

CONTEXT:
{context}

QUESTION: {question}

Please provide a helpful, specific answer based on the context above."""

        try:
            import ollama
            
            response = ollama.chat(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                options={
                    "temperature": 0.7,
                    "num_predict": 1024,
                }
            )
            
            return response['message']['content']
            
        except Exception as e:
            console.print(f"[red]LLM Error: {e}[/red]")
            return f"I encountered an error generating a response: {str(e)}\n\nPlease ensure Ollama is running with the {self.llm_model} model."
            
    def chat(self, question: str) -> str:
        """
        Simple chat interface that returns just the answer.
        
        Args:
            question: User's question
            
        Returns:
            Answer string
        """
        response = self.query(question)
        return response.answer
        
    def get_stats(self) -> Dict:
        """Get statistics about the RAG engine."""
        vs_stats = self.vector_store.get_stats() if self._initialized else {}
        cache_stats = self.semantic_cache.get_stats() if self.semantic_cache else {"enabled": False}
        
        return {
            "initialized": self._initialized,
            "llm_model": self.llm_model,
            "embed_model": self.embed_model,
            "documents_dir": self.documents_dir,
            "use_ollama_embeddings": self.use_ollama_embeddings,
            "cache_enabled": self.cache_enabled,
            "vector_store": vs_stats,
            "semantic_cache": cache_stats
        }
    
    def clear_cache(self):
        """Clear the semantic cache."""
        if self.semantic_cache:
            self.semantic_cache.clear()
            return True
        return False


def display_response(response: RAGResponse):
    """Pretty-print a RAG response."""
    console.print("\n")
    console.print(Panel(
        Markdown(response.answer),
        title="[bold green]Answer[/bold green]",
        border_style="green"
    ))
    
    if response.sources:
        console.print("\n[bold blue]📚 Sources:[/bold blue]")
        for source in response.sources:
            console.print(f"  • {source['source']} (chunk {source['chunk']}) - {source['relevance']} match")


# === CLI for testing ===
if __name__ == "__main__":
    import sys
    
    engine = RAGEngine()
    engine.initialize()
    
    # Index documents
    engine.index_documents()
    
    # Interactive query loop
    console.print("\n[bold]💬 Career Knowledge Assistant[/bold]")
    console.print("[dim]Type 'quit' to exit, 'stats' for statistics[/dim]\n")
    
    while True:
        try:
            question = console.input("[bold blue]You:[/bold blue] ")
            
            if question.lower() in ['quit', 'exit', 'q']:
                break
            elif question.lower() == 'stats':
                console.print(engine.get_stats())
                continue
            elif question.lower() == 'reindex':
                engine.index_documents()
                continue
            elif not question.strip():
                continue
                
            response = engine.query(question)
            display_response(response)
            
        except KeyboardInterrupt:
            break
            
    console.print("\n[dim]Goodbye![/dim]")
