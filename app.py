"""
Wayfinder - Local Knowledge & Career Strategist
================================================
Premium AI Career Coach - Warm Sophisticated Design
"""

import os
import sys
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gradio as gr
from rich.console import Console

from src.rag_engine import RAGEngine
from src.career_tools import CareerTools
from src.config import DOCUMENTS_DIR, CHROMA_PERSIST_DIR, ensure_directories

console = Console()

# Global instances
rag_engine = None
career_tools = None


def initialize_engine():
    global rag_engine, career_tools
    if rag_engine is None:
        console.print("\n[bold]🚀 Starting Wayfinder...[/bold]")
        rag_engine = RAGEngine()
        rag_engine.initialize()
        career_tools = CareerTools()
        doc_path = Path(DOCUMENTS_DIR)
        if doc_path.exists() and any(doc_path.iterdir()):
            rag_engine.index_documents()
    return rag_engine


def get_context(limit=8000):
    """Get document content for career analysis."""
    engine = initialize_engine()
    contexts = []
    
    # Broader queries to match resume content
    queries = [
        "professional experience work history employment",
        "skills technologies programming languages tools",
        "education degree university certification",
        "projects achievements accomplishments responsibilities",
        "summary profile objective qualifications"
    ]
    
    for q in queries:
        try:
            # Get results from vector store directly for better coverage
            results = engine.vector_store.search(q, n_results=5)
            for r in results:
                if r.content and r.content not in contexts:
                    contexts.append(r.content)
        except Exception as e:
            console.print(f"[dim]Context search error: {e}[/dim]")
    
    combined = "\n\n".join(contexts)
    
    # Debug: show how much context we have
    if combined:
        console.print(f"[dim]Retrieved {len(contexts)} context chunks ({len(combined)} chars)[/dim]")
    else:
        console.print("[yellow]No context retrieved - is content indexed?[/yellow]")
    
    return combined[:limit] if combined else ""


# === Handlers ===

def chat_handler(message, history):
    if not message.strip():
        return history
    
    engine = initialize_engine()
    history = history + [{"role": "user", "content": message}]
    yield history
    
    if message.lower() == '/help':
        resp = """**Commands:**
- `/stats` - Show system statistics
- `/cache` - Show cache statistics
- `/clearcache` - Clear semantic cache
- `/reindex` - Re-index documents
- `/help` - Show this help

*Ask anything about your career!*"""
    elif message.lower() == '/stats':
        s = engine.get_stats()
        resp = "\n".join([f"**{k}:** {v}" for k, v in s.items()])
    elif message.lower() == '/cache':
        if engine.semantic_cache:
            cs = engine.semantic_cache.get_stats()
            resp = f"""### ⚡ Semantic Cache Stats

**Cached Queries:** {cs.get('entries_count', 0)}
**Total Queries:** {cs.get('total_queries', 0)}
**Cache Hits:** {cs.get('cache_hits', 0)}
**Cache Misses:** {cs.get('cache_misses', 0)}
**Hit Rate:** {cs.get('hit_rate', '0%')}

*Similar queries return instant cached responses!*"""
        else:
            resp = "Semantic cache is disabled"
    elif message.lower() == '/clearcache':
        if engine.clear_cache():
            resp = "✅ **Cache cleared!** Future queries will be freshly generated."
        else:
            resp = "Cache is not enabled"
    else:
        r = engine.query(message)
        resp = r.answer
        if r.sources:
            resp += "\n\n---\n*Sources: " + ", ".join([s['source'] for s in r.sources[:2]]) + "*"
    
    history = history + [{"role": "assistant", "content": resp}]
    yield history


def upload_handler(files, progress=gr.Progress()):
    if not files:
        return "Select files to upload"
    
    progress(0.1, desc="Preparing...")
    ensure_directories()
    doc_path = Path(DOCUMENTS_DIR)
    
    for i, f in enumerate(files):
        progress((i+1)/len(files) * 0.7, desc=f"Uploading {Path(f.name).name}...")
        dest = doc_path / Path(f.name).name
        with open(f.name, 'rb') as src:
            with open(dest, 'wb') as dst:
                dst.write(src.read())
    
    progress(0.9, desc="Indexing...")
    engine = initialize_engine()
    count = engine.index_documents()
    
    return f"**Uploaded {len(files)} files** • {count} chunks indexed"


def clear_handler(progress=gr.Progress()):
    global rag_engine
    progress(0.5, desc="Clearing...")
    try:
        p = Path(CHROMA_PERSIST_DIR)
        if p.exists():
            shutil.rmtree(p)
        rag_engine = None
        return "**Index cleared** — Upload new documents"
    except Exception as e:
        return f"Error: {e}"


def stats_handler():
    try:
        e = initialize_engine()
        s = e.get_stats()
        vs = s.get('vector_store', {})
        cs = s.get('semantic_cache', {})
        
        cache_info = ""
        if s.get('cache_enabled'):
            cache_info = f" • **Cache:** {cs.get('entries_count', 0)} queries ({cs.get('hit_rate', '0%')} hit rate)"
        
        return f"**{vs.get('total_chunks', 0)}** chunks • **{s.get('llm_model')}**{cache_info}"
    except:
        return "No index"


def skills_handler():
    """Extract skills from uploaded documents with visible loading."""
    global career_tools
    
    # Immediately show loading state
    yield """<div style="display: flex; align-items: center; gap: 12px; padding: 20px;">
        <div style="width: 24px; height: 24px; border: 3px solid rgba(251,191,36,0.3); border-top-color: #fbbf24; border-radius: 50%; animation: spin 1s linear infinite;"></div>
        <span style="color: #a8a29e;">Analyzing your skills...</span>
    </div>
    <style>@keyframes spin { to { transform: rotate(360deg); } }</style>"""
    
    try:
        initialize_engine()
        ctx = get_context()
        
        if not ctx:
            yield """### ⚠️ No Documents Found

Upload your resume in the **Documents** tab first."""
            return
        
        console.print(f"[dim]Extracting skills from {len(ctx)} chars...[/dim]")
        raw_skills = career_tools.extract_skills(ctx)
        console.print(f"[dim]Raw skills: {len(raw_skills)}[/dim]")
        
        skills = career_tools.aggregate_skills(raw_skills)
        console.print(f"[dim]Aggregated: {len(skills)}[/dim]")
        
        if not skills:
            yield """### ⚠️ No Skills Found

Try asking in Chat: "What are my skills?" """
            return
        
        tech = [s.name for s in skills if s.category == "technical"][:12]
        soft = [s.name for s in skills if s.category == "soft"][:8]
        domain = [s.name for s in skills if s.category == "domain"][:6]
        
        out = f"### 🎯 Skills Found: {len(skills)}\n\n"
        
        if tech:
            out += "**💻 Technical**\n\n" + " · ".join([f"`{s}`" for s in tech]) + "\n\n"
        if soft:
            out += "**🤝 Soft Skills**\n\n" + " · ".join([f"`{s}`" for s in soft]) + "\n\n"
        if domain:
            out += "**🏢 Domain**\n\n" + " · ".join([f"`{s}`" for s in domain])
        
        if not (tech or soft or domain):
            all_names = [s.name for s in skills[:15]]
            out += " · ".join([f"`{s}`" for s in all_names])
        
        yield out
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        yield f"### ❌ Error\n\n`{e}`"


def gaps_handler(role):
    """Analyze skill gaps with visible loading."""
    global career_tools
    
    if not role.strip():
        yield "Enter a target role"
        return
    
    # Show loading spinner immediately
    yield f"""<div style="display: flex; align-items: center; gap: 12px; padding: 20px;">
        <div style="width: 24px; height: 24px; border: 3px solid rgba(251,191,36,0.3); border-top-color: #fbbf24; border-radius: 50%; animation: spin 1s linear infinite;"></div>
        <span style="color: #a8a29e;">Analyzing gaps for {role}...</span>
    </div>
    <style>@keyframes spin {{ to {{ transform: rotate(360deg); }} }}</style>"""
    
    try:
        initialize_engine()
        ctx = get_context()
        
        if not ctx:
            yield "Upload documents first"
            return
        
        skills = career_tools.aggregate_skills(career_tools.extract_skills(ctx))
        gaps = career_tools.analyze_skill_gaps(skills, role)
        
        if not gaps:
            yield f"### ✅ Ready for {role}!\n\nNo significant skill gaps found."
            return
        
        high = [g for g in gaps if g.priority == "high"][:5]
        medium = [g for g in gaps if g.priority == "medium"][:3]
        
        out = f"### 📊 Gap Analysis: {role}\n\n"
        
        if high:
            out += "**🔴 Critical Gaps**\n\n"
            for g in high:
                out += f"• **{g.skill}** — `{g.current_level}` → `{g.target_level}`\n"
            out += "\n"
        
        if medium:
            out += "**🟡 Important**\n\n"
            for g in medium:
                out += f"• **{g.skill}** — `{g.current_level}` → `{g.target_level}`\n"
        
        yield out
        
    except Exception as e:
        yield f"### ❌ Error\n\n`{e}`"


def resume_handler(role, section, progress=gr.Progress()):
    global career_tools
    progress(0.5, desc="Generating...")
    initialize_engine()
    ctx = get_context()
    if not ctx:
        return "Upload documents first"
    
    try:
        section_key = {"Professional Summary": "summary", "Experience": "experience", "Skills": "skills"}.get(section, "summary")
        result = career_tools.generate_resume_section(ctx, section_key, role if role.strip() else None)
        return f"### {section}\n\n{result}"
    except Exception as e:
        return f"Error: {e}"


def cover_handler(company, role, jd, progress=gr.Progress()):
    global career_tools
    if not company or not role:
        return "Enter company and role"
    
    progress(0.5, desc=f"Writing for {company}...")
    initialize_engine()
    ctx = get_context()
    if not ctx:
        return "Upload documents first"
    
    try:
        result = career_tools.generate_cover_letter(ctx, company, role, jd if jd.strip() else None)
        return result
    except Exception as e:
        return f"Error: {e}"


def quiz_handler(topic, count, progress=gr.Progress()):
    global career_tools
    progress(0.5, desc="Creating quiz...")
    initialize_engine()
    ctx = get_context()
    if not ctx:
        return "Upload study materials first"
    
    try:
        qs = career_tools.generate_quiz(ctx, topic if topic.strip() else None, int(count))
        if not qs:
            return "Could not generate quiz"
        
        out = f"### Quiz{': ' + topic if topic.strip() else ''}\n\n"
        for i, q in enumerate(qs, 1):
            out += f"**{i}. {q.question}**\n"
            for j, opt in enumerate(q.options):
                out += f"   {'ABCD'[j]}) {opt}\n"
            out += f"\n<details><summary>Answer</summary>**{chr(65+q.correct_answer)}** — {q.explanation}</details>\n\n"
        return out
    except Exception as e:
        return f"Error: {e}"


def create_ui():
    
    # Warm sophisticated theme - amber/gold on dark
    css = """
    /* Base */
    .gradio-container { max-width: 100% !important; padding: 0 !important; }
    .main { background: #0c0a09 !important; }
    
    /* Header */
    .app-header {
        padding: 4rem 3rem 3rem;
        text-align: left;
        background: linear-gradient(135deg, #0c0a09 0%, #1c1917 100%);
        border-bottom: 1px solid rgba(251, 191, 36, 0.1);
    }
    .app-title {
        font-size: 4rem;
        font-weight: 200;
        letter-spacing: -0.03em;
        color: #fafaf9;
        margin: 0;
        line-height: 1;
    }
    .app-title span {
        background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 50%, #d97706 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 600;
    }
    .app-subtitle {
        color: #78716c;
        font-size: 1rem;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        margin-top: 1rem;
    }
    
    /* Navigation */
    .tab-nav {
        background: transparent !important;
        border: none !important;
        padding: 0 3rem !important;
        margin-top: 1rem !important;
        border-bottom: 1px solid rgba(255,255,255,0.05) !important;
    }
    .tab-nav button {
        color: #78716c !important;
        font-size: 0.85rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.05em !important;
        text-transform: uppercase !important;
        padding: 1rem 1.5rem !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        background: transparent !important;
        transition: all 0.2s !important;
    }
    .tab-nav button:hover {
        color: #fafaf9 !important;
    }
    .tab-nav button.selected {
        color: #fbbf24 !important;
        border-bottom-color: #fbbf24 !important;
        background: transparent !important;
    }
    
    /* Content */
    .tabitem { padding: 3rem !important; }
    
    /* Cards */
    .block {
        background: rgba(255,255,255,0.02) !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        border-radius: 16px !important;
    }
    
    /* Inputs */
    input, textarea, select {
        background: rgba(255,255,255,0.03) !important;
        border: 1px solid rgba(255,255,255,0.08) !important;
        border-radius: 8px !important;
        color: #fafaf9 !important;
        font-size: 0.95rem !important;
    }
    input:focus, textarea:focus {
        border-color: #fbbf24 !important;
        box-shadow: 0 0 0 2px rgba(251, 191, 36, 0.15) !important;
    }
    input::placeholder { color: #57534e !important; }
    
    /* Primary Button - Gold */
    button.primary {
        background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%) !important;
        color: #0c0a09 !important;
        font-weight: 600 !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 12px 28px !important;
        font-size: 0.9rem !important;
        letter-spacing: 0.02em !important;
        transition: all 0.2s !important;
        box-shadow: 0 4px 20px rgba(251, 191, 36, 0.25) !important;
    }
    button.primary:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 30px rgba(251, 191, 36, 0.35) !important;
    }
    
    button.secondary {
        background: transparent !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        color: #a8a29e !important;
        border-radius: 8px !important;
    }
    button.secondary:hover {
        background: rgba(255,255,255,0.05) !important;
        color: #fafaf9 !important;
    }
    
    button.stop {
        background: #dc2626 !important;
        color: white !important;
    }
    
    /* Chat */
    .chatbot {
        background: transparent !important;
        border: none !important;
        min-height: 450px !important;
    }
    .message.user { 
        background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%) !important; 
        color: #0c0a09 !important;
        border-radius: 16px 16px 4px 16px !important;
    }
    .message.bot { 
        background: rgba(255,255,255,0.03) !important;
        border: 1px solid rgba(255,255,255,0.05) !important;
        border-radius: 16px 16px 16px 4px !important;
        color: #e7e5e4 !important;
    }
    
    /* Section Headers */
    .section-header {
        margin-bottom: 2rem;
    }
    .section-title {
        font-size: 2rem;
        font-weight: 300;
        color: #fafaf9;
        margin: 0 0 0.5rem 0;
        letter-spacing: -0.02em;
    }
    .section-desc {
        color: #78716c;
        font-size: 0.95rem;
    }
    
    /* Labels */
    label { 
        color: #a8a29e !important; 
        font-size: 0.8rem !important;
        letter-spacing: 0.05em !important;
        text-transform: uppercase !important;
    }
    
    /* Markdown */
    .prose { color: #e7e5e4 !important; }
    .prose h3 { color: #fbbf24 !important; font-weight: 500 !important; }
    .prose code {
        background: rgba(251, 191, 36, 0.1) !important;
        color: #fbbf24 !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
    }
    .prose strong { color: #fafaf9 !important; }
    
    /* File Upload */
    .upload-button {
        border: 1px dashed rgba(251, 191, 36, 0.3) !important;
        background: rgba(251, 191, 36, 0.02) !important;
        border-radius: 12px !important;
    }
    .upload-button:hover {
        border-color: rgba(251, 191, 36, 0.5) !important;
        background: rgba(251, 191, 36, 0.05) !important;
    }
    
    /* Progress */
    .progress-bar > div {
        background: linear-gradient(90deg, #fbbf24, #f59e0b) !important;
    }
    
    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 3px; }
    
    /* Grid */
    .two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 3rem; }
    .asymmetric { display: grid; grid-template-columns: 2fr 1fr; gap: 3rem; }
    
    /* Divider */
    .divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(251,191,36,0.2), transparent);
        margin: 3rem 0;
    }
    """
    
    theme = gr.themes.Base(
        primary_hue=gr.themes.colors.amber,
        secondary_hue=gr.themes.colors.stone,
        neutral_hue=gr.themes.colors.stone,
    ).set(
        body_background_fill="#0c0a09",
        block_background_fill="transparent",
    )
    
    with gr.Blocks(title="Wayfinder", theme=theme, css=css) as app:
        
        # Elegant Header
        gr.HTML("""
        <div class="app-header">
            <h1 class="app-title">Way<span>finder</span></h1>
            <p class="app-subtitle">Private AI Career Intelligence</p>
        </div>
        """)
        
        # === CHAT ===
        with gr.Tab("Chat"):
            chatbot = gr.Chatbot(height=480, label="", show_label=False)
            with gr.Row():
                msg = gr.Textbox(placeholder="Ask anything about your career...", show_label=False, scale=5)
                send = gr.Button("Send", variant="primary", scale=1)
            gr.Markdown("*Type `/help` for commands*", elem_classes=["section-desc"])
        
        # === SKILLS ===
        with gr.Tab("Skills"):
            with gr.Row():
                with gr.Column():
                    gr.HTML('<div class="section-header"><h2 class="section-title">Skill Analysis</h2><p class="section-desc">Extract and analyze your professional skills</p></div>')
                    extract_btn = gr.Button("Analyze My Skills", variant="primary")
                    skills_out = gr.HTML()  # HTML to show spinner animation
                    extract_btn.click(skills_handler, outputs=skills_out)
                
                with gr.Column():
                    gr.HTML('<div class="section-header"><h2 class="section-title">Gap Analysis</h2><p class="section-desc">Compare your skills to a target role</p></div>')
                    role_in = gr.Textbox(label="Target Role", placeholder="e.g., Senior Engineer")
                    gap_btn = gr.Button("Find Gaps", variant="primary")
                    gaps_out = gr.HTML()  # HTML to show spinner animation
                    gap_btn.click(gaps_handler, inputs=role_in, outputs=gaps_out)
        
        # === RESUME ===
        with gr.Tab("Resume"):
            with gr.Row():
                with gr.Column():
                    gr.HTML('<div class="section-header"><h2 class="section-title">Resume Builder</h2><p class="section-desc">Generate tailored resume content</p></div>')
                    res_role = gr.Textbox(label="Target Role", placeholder="Optional")
                    res_section = gr.Dropdown(label="Section", choices=["Professional Summary", "Experience", "Skills"], value="Professional Summary")
                    res_btn = gr.Button("Generate", variant="primary")
                    res_out = gr.Markdown()
                    res_btn.click(resume_handler, inputs=[res_role, res_section], outputs=res_out, show_progress="full")
                
                with gr.Column():
                    gr.HTML('<div class="section-header"><h2 class="section-title">Cover Letter</h2><p class="section-desc">Personalized application letters</p></div>')
                    cov_company = gr.Textbox(label="Company", placeholder="e.g., Google")
                    cov_role = gr.Textbox(label="Position", placeholder="e.g., Software Engineer")
                    cov_jd = gr.Textbox(label="Job Description", placeholder="Paste for better results", lines=2)
                    cov_btn = gr.Button("Write Letter", variant="primary")
                    cov_out = gr.Markdown()
                    cov_btn.click(cover_handler, inputs=[cov_company, cov_role, cov_jd], outputs=cov_out, show_progress="full")
        
        # === LEARN ===
        with gr.Tab("Learn"):
            gr.HTML('<div class="section-header"><h2 class="section-title">Knowledge Testing</h2><p class="section-desc">Generate quizzes from your documents</p></div>')
            with gr.Row():
                quiz_topic = gr.Textbox(label="Topic", placeholder="Optional", scale=2)
                quiz_count = gr.Slider(label="Questions", minimum=3, maximum=10, value=5, step=1, scale=1)
                quiz_btn = gr.Button("Generate Quiz", variant="primary", scale=1)
            quiz_out = gr.Markdown()
            quiz_btn.click(quiz_handler, inputs=[quiz_topic, quiz_count], outputs=quiz_out, show_progress="full")
        
        # === DOCUMENTS ===
        with gr.Tab("Documents"):
            with gr.Row():
                with gr.Column(scale=2):
                    gr.HTML('<div class="section-header"><h2 class="section-title">Upload</h2><p class="section-desc">PDF, DOCX, TXT, MD, PPTX</p></div>')
                    upload = gr.File(label="", file_count="multiple", file_types=[".pdf", ".docx", ".txt", ".md", ".pptx"])
                    upload_btn = gr.Button("Upload & Index", variant="primary")
                    upload_out = gr.Markdown()
                    upload_btn.click(upload_handler, inputs=upload, outputs=upload_out, show_progress="full")
                
                with gr.Column(scale=1):
                    gr.HTML('<div class="section-header"><h2 class="section-title">Index</h2></div>')
                    stats_btn = gr.Button("View Stats", variant="secondary")
                    stats_out = gr.Markdown()
                    stats_btn.click(stats_handler, outputs=stats_out)
                    gr.HTML('<div class="divider"></div>')
                    clear_btn = gr.Button("Clear All", variant="stop")
                    clear_out = gr.Markdown()
                    clear_btn.click(clear_handler, outputs=clear_out, show_progress="full")
        
        # Chat handlers
        msg.submit(chat_handler, [msg, chatbot], [chatbot])
        send.click(chat_handler, [msg, chatbot], [chatbot])
        msg.submit(lambda: "", None, msg)
        send.click(lambda: "", None, msg)
        
    return app


if __name__ == "__main__":
    console.print("\n[bold yellow]✦ Wayfinder[/bold yellow]\n")
    ensure_directories()
    app = create_ui()
    console.print("[dim]http://localhost:7860[/dim]\n")
    app.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
