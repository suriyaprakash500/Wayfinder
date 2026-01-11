"""
Document Loader Module
======================
Handles parsing and chunking of various document formats.
Supports: PDF, DOCX, TXT, MD, PPTX
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


@dataclass
class DocumentChunk:
    """Represents a chunk of text from a document."""
    content: str
    metadata: Dict[str, str]
    chunk_index: int
    

@dataclass  
class Document:
    """Represents a parsed document with its chunks."""
    filename: str
    filepath: str
    file_type: str
    chunks: List[DocumentChunk]
    total_chunks: int


class DocumentLoader:
    """
    Loads and chunks documents from various formats.
    
    Supported formats:
    - PDF (.pdf)
    - Word Documents (.docx, .doc)
    - Plain Text (.txt)
    - Markdown (.md)
    - PowerPoint (.pptx)
    """
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.doc', '.txt', '.md', '.pptx'}
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        """
        Initialize the document loader.
        
        Args:
            chunk_size: Maximum characters per chunk
            chunk_overlap: Number of overlapping characters between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
    def load_directory(self, directory_path: str) -> List[Document]:
        """
        Load all supported documents from a directory.
        
        Args:
            directory_path: Path to the directory containing documents
            
        Returns:
            List of Document objects
        """
        directory = Path(directory_path)
        if not directory.exists():
            console.print(f"[red]Directory not found: {directory_path}[/red]")
            return []
            
        documents = []
        files = list(directory.glob("**/*"))
        supported_files = [f for f in files if f.suffix.lower() in self.SUPPORTED_EXTENSIONS]
        
        if not supported_files:
            console.print(f"[yellow]No supported documents found in {directory_path}[/yellow]")
            return []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Loading documents...", total=len(supported_files))
            
            for filepath in supported_files:
                try:
                    doc = self.load_file(str(filepath))
                    if doc:
                        documents.append(doc)
                        progress.console.print(f"  ✓ Loaded: {filepath.name} ({doc.total_chunks} chunks)")
                except Exception as e:
                    progress.console.print(f"  ✗ Error loading {filepath.name}: {e}")
                finally:
                    progress.advance(task)
                    
        console.print(f"\n[green]Loaded {len(documents)} documents with {sum(d.total_chunks for d in documents)} total chunks[/green]")
        return documents
    
    def load_file(self, filepath: str) -> Optional[Document]:
        """
        Load a single file and return a Document object.
        
        Args:
            filepath: Path to the file
            
        Returns:
            Document object or None if loading fails
        """
        path = Path(filepath)
        extension = path.suffix.lower()
        
        if extension not in self.SUPPORTED_EXTENSIONS:
            console.print(f"[yellow]Unsupported file type: {extension}[/yellow]")
            return None
            
        # Extract text based on file type
        text = self._extract_text(path, extension)
        if not text:
            return None
            
        # Chunk the text
        chunks = self._chunk_text(text, path)
        
        return Document(
            filename=path.name,
            filepath=str(path.absolute()),
            file_type=extension,
            chunks=chunks,
            total_chunks=len(chunks)
        )
    
    def _extract_text(self, path: Path, extension: str) -> Optional[str]:
        """Extract text content from a file based on its type."""
        
        try:
            if extension == '.txt' or extension == '.md':
                return self._read_text_file(path)
            elif extension == '.pdf':
                return self._read_pdf(path)
            elif extension in ['.docx', '.doc']:
                return self._read_docx(path)
            elif extension == '.pptx':
                return self._read_pptx(path)
        except ImportError as e:
            console.print(f"[yellow]Missing dependency for {extension}: {e}[/yellow]")
            console.print("[dim]Run: pip install -r requirements.txt[/dim]")
            return None
        except Exception as e:
            console.print(f"[red]Error reading {path.name}: {e}[/red]")
            return None
            
        return None
    
    def _read_text_file(self, path: Path) -> str:
        """Read plain text or markdown files."""
        encodings = ['utf-8', 'latin-1', 'cp1252']
        for encoding in encodings:
            try:
                return path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError(f"Could not decode {path.name} with any supported encoding")
    
    def _read_pdf(self, path: Path) -> str:
        """Extract text from PDF files using PyMuPDF."""
        try:
            import fitz  # PyMuPDF
        except ImportError:
            # Fallback to pdfplumber
            import pdfplumber
            text_parts = []
            with pdfplumber.open(path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
            return "\n\n".join(text_parts)
        
        text_parts = []
        with fitz.open(path) as doc:
            for page in doc:
                text_parts.append(page.get_text())
        return "\n\n".join(text_parts)
    
    def _read_docx(self, path: Path) -> str:
        """Extract text from Word documents."""
        from docx import Document as DocxDocument
        
        doc = DocxDocument(path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n\n".join(paragraphs)
    
    def _read_pptx(self, path: Path) -> str:
        """Extract text from PowerPoint files."""
        from pptx import Presentation
        
        prs = Presentation(path)
        text_parts = []
        
        for slide in prs.slides:
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text)
            if slide_text:
                text_parts.append("\n".join(slide_text))
                
        return "\n\n---\n\n".join(text_parts)
    
    def _chunk_text(self, text: str, source_path: Path) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.
        
        Uses sentence-aware chunking to avoid breaking mid-sentence.
        """
        if not text.strip():
            return []
            
        # Clean the text
        text = text.strip()
        
        # Simple chunking with overlap
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            # Calculate end position
            end = start + self.chunk_size
            
            # If not at the end, try to break at a sentence boundary
            if end < len(text):
                # Look for sentence endings within the chunk
                for sep in ['. ', '.\n', '!\n', '?\n', '\n\n']:
                    last_sep = text[start:end].rfind(sep)
                    if last_sep > self.chunk_size // 2:  # Only if past halfway
                        end = start + last_sep + len(sep)
                        break
            
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunks.append(DocumentChunk(
                    content=chunk_text,
                    metadata={
                        'source': source_path.name,
                        'filepath': str(source_path.absolute()),
                        'chunk_index': str(chunk_index),
                    },
                    chunk_index=chunk_index
                ))
                chunk_index += 1
            
            # Move start position with overlap
            start = end - self.chunk_overlap
            if start >= len(text):
                break
                
        return chunks


# === CLI for testing ===
if __name__ == "__main__":
    import sys
    
    loader = DocumentLoader(chunk_size=500, chunk_overlap=50)
    
    if len(sys.argv) > 1:
        path = sys.argv[1]
        if os.path.isdir(path):
            docs = loader.load_directory(path)
        else:
            doc = loader.load_file(path)
            if doc:
                console.print(f"\n[bold]Document: {doc.filename}[/bold]")
                console.print(f"Type: {doc.file_type}")
                console.print(f"Chunks: {doc.total_chunks}")
                console.print(f"\n[dim]First chunk preview:[/dim]")
                console.print(doc.chunks[0].content[:300] + "...")
    else:
        console.print("[yellow]Usage: python document_loader.py <file_or_directory>[/yellow]")
