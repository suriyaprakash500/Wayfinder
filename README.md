# 🧠 Wayfinder

> Your private AI-powered career coach and knowledge synthesis tool.

A **privacy-first** Retrieval-Augmented Generation (RAG) system that runs **100% locally** on your machine. Upload your professional documents, and get personalized career coaching, skill analysis, and knowledge retrieval—without ever sending your data to the cloud.

---

## ✨ Features

### Core Functionality
- 🔒 **Privacy-First**: All processing happens on your device
- 📄 **Document Understanding**: Parse PDFs, DOCX, Markdown, PPTX, and more
- 💬 **Smart Chat**: Ask questions about your career and get personalized answers
- ⚡ **Semantic Caching**: Instant responses for similar queries (no repeated LLM calls)
- 💰 **Zero API Costs**: No subscriptions, no usage fees

### Career Tools
- 🎯 **Skill Extraction**: Automatically identify skills from your documents
- 📊 **Skill Gap Analysis**: Compare your skills against target roles
- 📝 **Resume Builder**: Generate tailored resume sections
- 📧 **Cover Letter Generator**: Create compelling, personalized cover letters

### Learning Tools
- 🧪 **Knowledge Quizzes**: Test yourself on your saved materials
- 📚 **Flashcard Generator**: Create study materials from your content

---

## 🚀 Quick Start

### Prerequisites

1. **Python 3.11+** - [Download](https://python.org)
2. **Ollama** - [Download](https://ollama.com)

### Installation

```bash
# 1. Clone/navigate to project
cd "Local Knowledge & Career Strategist"

# 2. Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install Ollama models
ollama pull llama3.2:3b
ollama pull nomic-embed-text

# 5. Copy environment config
copy .env.example .env  # Windows
# cp .env.example .env  # macOS/Linux

# 6. Add your documents
# Place files in the 'documents' folder

# 7. Run the application
python app.py
```

The application will open at `http://localhost:7860`

---

## � What Documents to Upload

### Career Documents
| Type | Description |
|------|-------------|
| **Resume / CV** | Your professional experience summary (most important!) |
| **Cover Letters** | Previous applications you've written |
| **LinkedIn Profile** | Exported as PDF |
| **Portfolio descriptions** | Project showcases |

### Professional Records
- **Certificates** — AWS, Google, Coursera, Udemy completions
- **Training completion docs** — Corporate training records
- **Performance reviews** — Annual reviews, feedback
- **Promotion/Offer letters** — Career progression evidence
- **Recommendation letters** — References and endorsements

### Work Samples
- **Project descriptions** — What you built, technologies used
- **Technical documentation** — Docs you've written
- **Meeting notes** — Notes from important discussions
- **Presentations** — PPTX slides from work

### Learning Materials
- **Course notes** — ML, Python, cloud certifications
- **Study guides** — Exam prep materials
- **Technical books** — PDF textbooks
- **Research papers** — Papers you've read or authored

### Supported File Formats

| Format | Extensions |
|--------|------------|
| PDF | `.pdf` |
| Word | `.docx`, `.doc` |
| Text | `.txt` |
| Markdown | `.md` |
| PowerPoint | `.pptx` |

> **💡 Tip:** Your **resume** is the most valuable document for skill extraction. Make sure to upload it first!

---

## �📁 Project Structure

```
Wayfinder/
├── src/                    # Source code
│   ├── __init__.py         # Package exports
│   ├── config.py           # Configuration management
│   ├── document_loader.py  # Document parsing (PDF, DOCX, etc.)
│   ├── vector_store.py     # ChromaDB vector database
│   ├── semantic_cache.py   # Semantic query caching
│   ├── rag_engine.py       # RAG pipeline
│   └── career_tools.py     # Career coaching features
├── data/
│   ├── chromadb/           # Vector database storage
│   └── semantic_cache/     # Query cache storage
├── documents/              # Your personal documents (gitignored)
├── app.py                  # Main application with Gradio UI
├── requirements.txt        # Python dependencies
├── .env.example            # Example environment config
└── README.md               # This file
```

---

## 🛠️ Technology Stack

| Component | Technology |
|-----------|------------|
| **LLM Runtime** | Ollama |
| **Language Model** | Llama 3.2 3B |
| **Embeddings** | nomic-embed-text |
| **Vector Store** | ChromaDB |
| **RAG Framework** | LlamaIndex |
| **Document Parsing** | PyMuPDF, python-docx |
| **UI** | Gradio |

---

## 📖 Usage Guide

### 💬 Chat Tab
Ask natural language questions about your career:
- "What are my core skills?"
- "Summarize my work experience"
- "What skills should I develop for a senior role?"

**Special Commands:**
- `/stats` - Show system statistics
- `/cache` - Show semantic cache statistics
- `/clearcache` - Clear cached responses
- `/reindex` - Re-scan and index documents
- `/help` - Show help message

### ⚡ Semantic Caching
The app automatically caches your queries and responses. When you ask a similar question:
- **Instant response** — No LLM call needed
- **92% similarity threshold** — Only truly similar queries hit cache
- **24-hour TTL** — Cached responses expire automatically
- **Auto-invalidation** — Cache clears when you upload new documents

Use `/cache` to see cache statistics and `/clearcache` to force fresh responses.

### 🎯 Skills Analysis Tab
1. Click **"Extract My Skills"** to analyze your documents
2. Enter a **Target Role** and click **"Analyze Skill Gaps"**
3. Build a complete **Career Profile** from your documents

### 📝 Resume Builder Tab
1. Enter your target role (optional)
2. Choose a section to generate (Summary, Experience, or Skills)
3. Click **"Generate Section"** for tailored content

**Cover Letters:**
1. Enter company name and position
2. Optionally paste the job description for better tailoring
3. Click **"Generate Cover Letter"**

### 🧪 Learning Tools Tab
- **Quizzes**: Generate multiple-choice questions from your documents
- **Flashcards**: Create study materials for review

---

## 🔐 Privacy

This application is designed with privacy as the core principle:

- ✅ All document processing happens locally
- ✅ No data is sent to external servers
- ✅ Your documents folder is gitignored by default
- ✅ No telemetry or analytics
- ✅ Works completely offline (after initial model download)

---

## 📊 Implementation Status

| Phase | Feature | Status |
|-------|---------|--------|
| 1 | Project Setup | ✅ Complete |
| 2 | Document Processing | ✅ Complete |
| 3 | RAG Pipeline | ✅ Complete |
| 4 | Skill Extraction | ✅ Complete |
| 4 | Skill Gap Analysis | ✅ Complete |
| 4 | Resume Generator | ✅ Complete |
| 4 | Cover Letter Generator | ✅ Complete |
| 4 | Quiz Generator | ✅ Complete |
| 4 | Flashcard Generator | ✅ Complete |
| 5 | Semantic Caching | ✅ Complete |
| 5 | Web Search Agent | 🔜 Planned |
| 6 | UI Polish | ✅ Complete |

---

## 📜 License

MIT License - Use freely for personal and commercial purposes.

---

## 🙏 Acknowledgments

Built with:
- [Ollama](https://ollama.com) - Local LLM runtime
- [ChromaDB](https://github.com/chroma-core/chroma) - Vector database
- [Gradio](https://gradio.app) - Web UI framework
- [LlamaIndex](https://www.llamaindex.ai/) - RAG framework

---

*Created: 2026-01-03 | Updated: 2026-01-13*
