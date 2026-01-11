# Wayfinder
## Open Source Technology Stack & Implementation Plan

> A privacy-first Retrieval-Augmented Generation (RAG) system for personalized career coaching and knowledge synthesis.

---

## 🎯 Project Vision

### The Problem: Information Fragmentation

We live in an age of scattered knowledge. Your professional insights are trapped across dozens of apps—meeting notes in one place, certificates in another, project learnings buried in emails, and career goals scribbled in journals. When you need to update your resume or prepare for an interview, you spend hours hunting through this chaos. The insights from one project are lost because they're stored in a different application than where you need them.

**Cloud-based AI solutions** offer to help, but at what cost? Uploading your salary negotiations, performance reviews, and personal career reflections to external servers creates privacy risks and ongoing subscription costs.

### The Solution: Your Private "Second Brain"

**Wayfinder** creates a unified, AI-powered knowledge base that runs **entirely on your machine**. It understands *you*—your skills, your growth trajectory, your learning patterns—without ever sending your data to the cloud.

### 🌟 How It Helps You Personally

| Daily Challenge | How This System Helps |
|-----------------|----------------------|
| **"What are my core skills for this job?"** | Instantly analyzes your entire document history to extract and rank your demonstrated skills |
| **"I forgot what I learned in that training..."** | Retrieves and summarizes your saved notes, manuals, and certificates on demand |
| **"My resume feels generic"** | Generates tailored resumes by mining real achievements from your documents |
| **"What should I learn next?"** | Identifies skill gaps by comparing your history with industry trends |
| **"Ideas are scattered everywhere"** | Connects insights across journals, meeting notes, and project docs contextually |
| **"I can't afford AI subscriptions"** | Runs 100% locally with no API costs after initial setup |

### 💡 Real-World Use Cases

1. **Career Coaching on Demand**  
   *"Based on my last 3 years of work, what senior roles am I qualified for?"*

2. **Interview Preparation**  
   *"Find examples from my experience that demonstrate leadership skills"*

3. **Learning Reinforcement**  
   *"Quiz me on the Python documentation I saved last week"*

4. **Knowledge Synthesis**  
   *"Connect the ideas from my product management notes with my recent strategy meeting"*

5. **Skill Gap Analysis**  
   *"Compare my current skills against Data Scientist job requirements and suggest what to learn"*

---

## 📊 Project Overview

| Aspect | Description |
|--------|-------------|
| **Philosophy** | "Small Model with Big Tools" — A lightweight 3B model handles conversation while specialized tools do heavy lifting |
| **Privacy** | 100% on-device processing. Your documents never leave your machine. |
| **Core Use Case** | Career coaching, knowledge synthesis, and professional growth from personal documents |
| **Document Types** | PDFs, resumes, certificates, meeting notes, journals, technical manuals, project docs |
| **AI Capabilities** | Semantic search, summarization, skill extraction, quiz generation, resume tailoring |

---

## 🗃️ Vector Database (Local Storage)

| Tool | Description | Recommendation |
|------|-------------|----------------|
| **[ChromaDB](https://github.com/chroma-core/chroma)** | Embedded vector store, Python-native | ⭐ **Primary Choice** |
| [LanceDB](https://github.com/lancedb/lancedb) | Serverless, zero config | Alternative |
| [Qdrant](https://github.com/qdrant/qdrant) | Rust-based, high performance | Production-scale |

---

## 🧠 Local LLM Runtime

| Tool | Description | Recommendation |
|------|-------------|----------------|
| **[Ollama](https://ollama.com)** | One-command local LLM runner | ⭐ **Primary Choice** |
| [LM Studio](https://lmstudio.ai) | GUI for local models | User-friendly alternative |
| [llama.cpp](https://github.com/ggerganov/llama.cpp) | C++ inference engine | Maximum performance |

---

## 🤖 Local LLM Models

### Conversational Model (3B - Small)
| Model | Size | Use Case |
|-------|------|----------|
| **Llama 3.2 3B** | 2 GB | Primary conversational interface |
| **Phi-3.5 Mini** | 2.3 GB | Reasoning tasks |

### Target/Verification Model (7B-8B)
| Model | Size | Use Case |
|-------|------|----------|
| **Mistral 7B** | 4.1 GB | General purpose verification |
| **Llama 3.1 8B** | 4.7 GB | High-quality generation |
| **Qwen 2.5 7B** | 4.5 GB | Coding + multilingual |

```bash
# Installation commands
ollama pull llama3.2:3b      # Conversational model
ollama pull mistral          # Verification model
ollama pull nomic-embed-text # Embeddings
```

---

## 📄 Document Parsing

| Tool | Formats Supported | Notes |
|------|-------------------|-------|
| **[Unstructured](https://github.com/Unstructured-IO/unstructured)** | PDF, DOCX, PPTX, HTML, MD, Images | ⭐ All-in-one, OCR support |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) | PDF | Fast extraction |
| [python-docx](https://github.com/python-openxml/python-docx) | DOCX | Word documents |
| [pdfplumber](https://github.com/jsvine/pdfplumber) | PDF | Tables in PDFs |
| [docling](https://github.com/DS4SD/docling) | PDF, DOCX | ML-powered parsing |

---

## 🔢 Embedding Models

| Model | Dimensions | Speed | Quality |
|-------|------------|-------|---------|
| **all-MiniLM-L6-v2** | 384 | ⚡ Fast | Good |
| **nomic-embed-text** | 768 | Medium | ⭐ Better |
| **bge-small-en-v1.5** | 384 | ⚡ Fast | Good |
| **mxbai-embed-large** | 1024 | Slower | Best |

---

## 🔗 RAG Framework

| Tool | Description | Complexity |
|------|-------------|------------|
| **[LlamaIndex](https://github.com/run-llama/llama_index)** | Document-focused RAG | ⭐ Recommended |
| [LangChain](https://github.com/langchain-ai/langchain) | Full-featured toolkit | Medium |
| [Haystack](https://github.com/deepset-ai/haystack) | Production pipelines | Higher |

---

## 💾 Semantic Caching

| Tool | Description |
|------|-------------|
| **[GPTCache](https://github.com/zilliztech/GPTCache)** | ⭐ Purpose-built LLM cache |
| [Redis Stack](https://redis.io/docs/stack/) | Vector similarity + caching |

**Target Cache Hit Rate**: 20%+ for significant cost/latency savings

---

## 🌐 Web Search (Industry Trends)

| Tool | Description |
|------|-------------|
| **[duckduckgo-search](https://github.com/deedy5/duckduckgo_search)** | ⭐ No API key required |
| [SearXNG](https://github.com/searxng/searxng) | Self-hosted meta search |

---

## 🖥️ User Interface

| Tool | Best For |
|------|----------|
| **[Gradio](https://github.com/gradio-app/gradio)** | ⭐ Quick chat UI, file upload |
| [Streamlit](https://github.com/streamlit/streamlit) | Dashboards, analytics |
| [Open WebUI](https://github.com/open-webui/open-webui) | ChatGPT-like interface |

---

## 📦 Python Dependencies

```txt
# requirements.txt

# === Core RAG ===
llama-index>=0.10.0
chromadb>=0.4.0
sentence-transformers>=2.2.0

# === Document Parsing ===
unstructured[all-docs]>=0.12.0
pymupdf>=1.23.0
python-docx>=1.0.0

# === LLM Integration ===
ollama>=0.1.0

# === Caching ===
gptcache>=0.1.0

# === Web Search ===
duckduckgo-search>=4.0.0

# === UI ===
gradio>=4.0.0

# === Utilities ===
python-dotenv>=1.0.0
pydantic>=2.0.0
```

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      USER INTERFACE                          │
│                        Gradio UI                             │
└───────────────────────────┬─────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                      RAG ENGINE                              │
│                  LlamaIndex + Python                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │  Semantic   │  │   Intent    │  │  Career Artifact    │  │
│  │   Cache     │  │  Clustering │  │    Generator        │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└────┬─────────────────┬─────────────────┬────────────────────┘
     │                 │                 │
┌────▼────┐     ┌──────▼──────┐    ┌─────▼────────┐
│ChromaDB │     │   Ollama    │    │ Unstructured │
│(Vectors)│     │ (LLM+Embed) │    │  (Parsing)   │
└─────────┘     └─────────────┘    └──────────────┘
```

---

## 💻 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **RAM** | 8 GB | 16 GB+ |
| **Storage** | 20 GB | 50 GB+ |
| **GPU** | Not required | NVIDIA 8GB+ (faster) |
| **OS** | Windows 10/11, macOS, Linux | Any |
| **Python** | 3.10+ | 3.11+ |

---

## 📋 Implementation Phases

### Phase 1: Foundation ✅
- [x] Set up Python virtual environment
- [x] Install Ollama and download models
- [x] Install ChromaDB
- [x] Create basic document ingestion pipeline

### Phase 2: Document Processing ✅
- [x] Implement document parsing (PDF, DOCX, MD, PPTX, TXT)
- [x] Build chunking strategy (sentence-aware chunks)
- [x] Create embedding pipeline (Ollama + SentenceTransformers)
- [x] Store vectors in ChromaDB

### Phase 3: RAG Pipeline ✅
- [x] Build semantic search functionality
- [x] Implement context retrieval
- [x] Connect to local LLM for synthesis
- [x] Add structured output enforcement (JSON schemas)

### Phase 4: Career Features ✅
- [x] Skill extraction from documents
- [x] Skill gap analysis engine
- [x] Resume/cover letter generator
- [x] Flashcard/quiz generator
- [x] Career profile builder

### Phase 5: Optimization 🔜
- [ ] Implement semantic caching (GPTCache)
- [ ] Add speculative decoding (if using multiple models)
- [ ] Build web search agent for industry trends
- [ ] Performance tuning

### Phase 6: UI & Polish ✅
- [x] Build Gradio chat interface
- [x] Add document upload functionality
- [x] Create skills analysis dashboard
- [x] Create resume builder interface
- [x] Create learning tools interface
- [x] Testing and refinement


---

## 🔧 Quick Start Commands

```bash
# 1. Create project directory
mkdir "Local Knowledge & Career Strategist"
cd "Local Knowledge & Career Strategist"

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # macOS/Linux

# 3. Install Ollama (download from https://ollama.com)
# Then pull models:
ollama pull llama3.2:3b
ollama pull nomic-embed-text

# 4. Install Python dependencies
pip install -r requirements.txt

# 5. Run the application
python app.py
```

---

## 📚 Key Optimization Strategies

### 1. Semantic Caching
```
Cache Hit Rate (H) = C_h / C_t
Target: H ≥ 0.20 (20%)
```

### 2. Structured Outputs
| Approach | Iterations | Reliability |
|----------|------------|-------------|
| Legacy Prompting | 2-3 turns | Low |
| JSON Schema Enforcement | 1 turn | ⭐ High |

### 3. Speculative Decoding (SLED)
- **Draft Model**: 125M - 1B parameters (fast, local)
- **Target Model**: 7B - 8B parameters (accurate, verification)

---

## 📝 Notes

- All tools listed are **100% open source**
- No cloud APIs required for core functionality
- Web search for trends is optional
- GPU acceleration is optional but recommended for speed

---

*Created: 2026-01-03*
