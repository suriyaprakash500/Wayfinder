# Wayfinder - Local Knowledge & Career Strategist
# ================================================
# A privacy-first RAG system for career coaching

__version__ = "1.0.0"

from .config import (
    OLLAMA_MODEL,
    OLLAMA_EMBED_MODEL,
    DOCUMENTS_DIR,
    CHROMA_PERSIST_DIR,
    ensure_directories,
)
from .document_loader import DocumentLoader, Document, DocumentChunk
from .vector_store import VectorStore, get_ollama_embedding_function, get_default_embedding_function, SearchResult
from .rag_engine import RAGEngine, RAGResponse
from .career_tools import (
    CareerTools,
    Skill,
    SkillGap,
    CareerProfile,
    QuizQuestion,
    Flashcard,
)

__all__ = [
    # Config
    "OLLAMA_MODEL",
    "OLLAMA_EMBED_MODEL", 
    "DOCUMENTS_DIR",
    "CHROMA_PERSIST_DIR",
    "ensure_directories",
    # Document Loading
    "DocumentLoader",
    "Document",
    "DocumentChunk",
    # Vector Store
    "VectorStore",
    "get_ollama_embedding_function",
    "get_default_embedding_function",
    "SearchResult",
    # RAG Engine
    "RAGEngine",
    "RAGResponse",
    # Career Tools
    "CareerTools",
    "Skill",
    "SkillGap",
    "CareerProfile",
    "QuizQuestion",
    "Flashcard",
]
