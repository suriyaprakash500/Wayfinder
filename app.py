"""
Wayfinder - Local Knowledge & Career Strategist
================================================
Premium UI inspired by soft, warm design aesthetics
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
    queries = [
        "professional experience work history employment",
        "skills technologies programming languages tools",
        "education degree university certification",
        "projects achievements accomplishments responsibilities",
        "summary profile objective qualifications"
    ]
    for q in queries:
        try:
            results = engine.vector_store.search(q, n_results=5)
            for r in results:
                if r.content and r.content not in contexts:
                    contexts.append(r.content)
        except Exception as e:
            pass
    combined = "\n\n".join(contexts)
    if combined:
        console.print(f"[dim]Retrieved {len(contexts)} chunks ({len(combined)} chars)[/dim]")
    return combined[:limit] if combined else ""


# === Handlers ===

def chat_handler(message, history):
    if not message.strip():
        return history
    engine = initialize_engine()
    history = history + [{"role": "user", "content": message}]
    yield history
    
    if message.lower() == '/help':
        resp = "**Available commands:** `/stats` `/reindex` `/help`"
    elif message.lower() == '/stats':
        s = engine.get_stats()
        resp = "\n".join([f"• **{k}:** {v}" for k, v in s.items()])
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
    return f"✓ Uploaded {len(files)} files • {count} chunks indexed"


def clear_handler():
    global rag_engine
    yield """<div style="display:flex;align-items:center;gap:10px;padding:16px;color:#64748b;">
        <div style="width:20px;height:20px;border:2px solid #e0e7ff;border-top-color:#6366f1;border-radius:50%;animation:spin 1s linear infinite;"></div>
        Clearing index...
    </div><style>@keyframes spin{to{transform:rotate(360deg)}}</style>"""
    try:
        p = Path(CHROMA_PERSIST_DIR)
        if p.exists():
            shutil.rmtree(p)
        rag_engine = None
        yield "✓ Index cleared. Upload new documents to start fresh."
    except Exception as e:
        yield f"Error: {e}"


def stats_handler():
    try:
        e = initialize_engine()
        s = e.get_stats()
        vs = s.get('vector_store', {})
        return f"**{vs.get('total_chunks', 0)}** chunks indexed"
    except:
        return "No documents indexed"


def skills_handler():
    global career_tools
    yield """<div style="display:flex;align-items:center;gap:12px;padding:24px;background:linear-gradient(135deg,#fdf4ff,#faf5ff);border-radius:16px;color:#7c3aed;">
        <div style="width:24px;height:24px;border:3px solid #e9d5ff;border-top-color:#a855f7;border-radius:50%;animation:spin 1s linear infinite;"></div>
        <span>Analyzing your skills...</span>
    </div><style>@keyframes spin{to{transform:rotate(360deg)}}</style>"""
    
    try:
        initialize_engine()
        ctx = get_context()
        if not ctx:
            yield """<div style="padding:20px;background:#fef3c7;border-radius:12px;color:#92400e;">
                📄 Upload your resume first in the Documents tab.
            </div>"""
            return
        
        console.print(f"[dim]Extracting skills from {len(ctx)} chars...[/dim]")
        raw_skills = career_tools.extract_skills(ctx)
        skills = career_tools.aggregate_skills(raw_skills)
        console.print(f"[dim]Found {len(skills)} skills[/dim]")
        
        if not skills:
            yield """<div style="padding:20px;background:#fef3c7;border-radius:12px;color:#92400e;">
                Couldn't extract skills. Try the Chat tab: "What are my skills?"
            </div>"""
            return
        
        tech = [s.name for s in skills if s.category == "technical"][:12]
        soft = [s.name for s in skills if s.category == "soft"][:8]
        domain = [s.name for s in skills if s.category == "domain"][:6]
        
        html = f"""<div style="padding:24px;">
            <h3 style="color:#1e293b;margin:0 0 20px 0;font-size:1.5rem;">🎯 {len(skills)} Skills Found</h3>"""
        
        if tech:
            html += """<div style="margin-bottom:20px;">
                <h4 style="color:#6366f1;margin:0 0 12px 0;font-size:0.9rem;text-transform:uppercase;letter-spacing:0.05em;">💻 Technical</h4>
                <div style="display:flex;flex-wrap:wrap;gap:8px;">"""
            for s in tech:
                html += f'<span style="background:linear-gradient(135deg,#e0e7ff,#c7d2fe);color:#4338ca;padding:6px 14px;border-radius:20px;font-size:0.9rem;">{s}</span>'
            html += "</div></div>"
        
        if soft:
            html += """<div style="margin-bottom:20px;">
                <h4 style="color:#ec4899;margin:0 0 12px 0;font-size:0.9rem;text-transform:uppercase;letter-spacing:0.05em;">🤝 Soft Skills</h4>
                <div style="display:flex;flex-wrap:wrap;gap:8px;">"""
            for s in soft:
                html += f'<span style="background:linear-gradient(135deg,#fce7f3,#fbcfe8);color:#be185d;padding:6px 14px;border-radius:20px;font-size:0.9rem;">{s}</span>'
            html += "</div></div>"
        
        if domain:
            html += """<div>
                <h4 style="color:#14b8a6;margin:0 0 12px 0;font-size:0.9rem;text-transform:uppercase;letter-spacing:0.05em;">🏢 Domain</h4>
                <div style="display:flex;flex-wrap:wrap;gap:8px;">"""
            for s in domain:
                html += f'<span style="background:linear-gradient(135deg,#ccfbf1,#99f6e4);color:#0f766e;padding:6px 14px;border-radius:20px;font-size:0.9rem;">{s}</span>'
            html += "</div></div>"
        
        html += "</div>"
        yield html
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        yield f'<div style="padding:20px;background:#fee2e2;border-radius:12px;color:#991b1b;">Error: {e}</div>'


def gaps_handler(role):
    global career_tools
    if not role.strip():
        yield '<div style="padding:16px;color:#64748b;">Enter a target role above</div>'
        return
    
    yield f"""<div style="display:flex;align-items:center;gap:12px;padding:24px;background:linear-gradient(135deg,#fdf4ff,#faf5ff);border-radius:16px;color:#7c3aed;">
        <div style="width:24px;height:24px;border:3px solid #e9d5ff;border-top-color:#a855f7;border-radius:50%;animation:spin 1s linear infinite;"></div>
        <span>Analyzing gaps for {role}...</span>
    </div><style>@keyframes spin{{to{{transform:rotate(360deg)}}}}</style>"""
    
    try:
        initialize_engine()
        ctx = get_context()
        if not ctx:
            yield '<div style="padding:20px;background:#fef3c7;border-radius:12px;color:#92400e;">Upload your resume first.</div>'
            return
        
        skills = career_tools.aggregate_skills(career_tools.extract_skills(ctx))
        gaps = career_tools.analyze_skill_gaps(skills, role)
        
        if not gaps:
            yield f'<div style="padding:24px;background:linear-gradient(135deg,#d1fae5,#a7f3d0);border-radius:16px;color:#065f46;text-align:center;font-size:1.1rem;">✅ You\'re ready for {role}!</div>'
            return
        
        high = [g for g in gaps if g.priority == "high"][:5]
        medium = [g for g in gaps if g.priority == "medium"][:3]
        
        html = f'<div style="padding:24px;"><h3 style="color:#1e293b;margin:0 0 20px 0;">📊 Gap Analysis: {role}</h3>'
        
        if high:
            html += '<div style="margin-bottom:20px;"><h4 style="color:#dc2626;margin:0 0 12px 0;">🔴 Critical Skills to Develop</h4>'
            for g in high:
                html += f'<div style="background:#fef2f2;border-left:3px solid #ef4444;padding:12px 16px;margin-bottom:8px;border-radius:0 8px 8px 0;"><strong>{g.skill}</strong><br><span style="color:#64748b;font-size:0.85rem;">{g.current_level} → {g.target_level}</span></div>'
            html += '</div>'
        
        if medium:
            html += '<div><h4 style="color:#f59e0b;margin:0 0 12px 0;">🟡 Important to Learn</h4>'
            for g in medium:
                html += f'<div style="background:#fffbeb;border-left:3px solid #f59e0b;padding:12px 16px;margin-bottom:8px;border-radius:0 8px 8px 0;"><strong>{g.skill}</strong><br><span style="color:#64748b;font-size:0.85rem;">{g.current_level} → {g.target_level}</span></div>'
            html += '</div>'
        
        html += '</div>'
        yield html
        
    except Exception as e:
        yield f'<div style="padding:20px;background:#fee2e2;border-radius:12px;color:#991b1b;">Error: {e}</div>'


def resume_handler(role, section, progress=gr.Progress()):
    global career_tools
    progress(0.3, desc="Analyzing...")
    initialize_engine()
    ctx = get_context()
    if not ctx:
        return "Upload your resume first"
    progress(0.6, desc="Generating...")
    try:
        section_key = {"Summary": "summary", "Experience": "experience", "Skills": "skills"}.get(section, "summary")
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
        return "Upload your resume first"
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
            out += f"**{i}. {q.question}**\n\n"
            for j, opt in enumerate(q.options):
                out += f"{'ABCD'[j]}) {opt}  \n"
            out += f"\n<details><summary>Answer</summary>**{chr(65+q.correct_answer)}** — {q.explanation}</details>\n\n---\n\n"
        return out
    except Exception as e:
        return f"Error: {e}"


def create_ui():
    # Soft, warm aesthetic - inspired by Baba Care
    css = """
    /* Base */
    .gradio-container { max-width: 100% !important; padding: 0 !important; margin: 0 !important; }
    
    /* Soft gradient background */
    .main {
        background: linear-gradient(180deg, 
            #e0e7ff 0%, 
            #ede9fe 30%, 
            #fdf4ff 60%, 
            #fce7f3 100%) !important;
        min-height: 100vh;
    }
    
    /* Hero header */
    .hero {
        text-align: center;
        padding: 60px 20px 40px;
    }
    .hero h1 {
        font-size: 3.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #6366f1 0%, #a855f7 50%, #ec4899 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 12px 0;
    }
    .hero p {
        color: #64748b;
        font-size: 1.2rem;
        margin: 0;
    }
    
    /* Tab navigation */
    .tab-nav {
        background: rgba(255,255,255,0.6) !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(255,255,255,0.8) !important;
        border-radius: 16px !important;
        padding: 8px !important;
        margin: 0 auto 24px !important;
        max-width: 600px !important;
        box-shadow: 0 4px 24px rgba(99, 102, 241, 0.1) !important;
    }
    .tab-nav button {
        color: #64748b !important;
        font-weight: 500 !important;
        padding: 12px 20px !important;
        border-radius: 12px !important;
        border: none !important;
        background: transparent !important;
        transition: all 0.2s ease !important;
    }
    .tab-nav button:hover {
        color: #6366f1 !important;
        background: rgba(99, 102, 241, 0.05) !important;
    }
    .tab-nav button.selected {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
        color: white !important;
        box-shadow: 0 4px 16px rgba(99, 102, 241, 0.3) !important;
    }
    
    /* Content area */
    .tabitem { padding: 0 24px 40px !important; max-width: 1000px !important; margin: 0 auto !important; }
    
    /* Cards */
    .block {
        background: rgba(255,255,255,0.7) !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(255,255,255,0.9) !important;
        border-radius: 20px !important;
        box-shadow: 0 4px 24px rgba(0,0,0,0.04) !important;
    }
    
    /* Inputs */
    input, textarea {
        background: rgba(255,255,255,0.8) !important;
        border: 1px solid #e0e7ff !important;
        border-radius: 12px !important;
        font-size: 1rem !important;
        color: #1e293b !important;
    }
    input:focus, textarea:focus {
        border-color: #6366f1 !important;
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
    }
    input::placeholder { color: #94a3b8 !important; }
    
    /* Primary Button */
    button.primary {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
        color: white !important;
        border: none !important;
        padding: 14px 28px !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        box-shadow: 0 4px 16px rgba(99, 102, 241, 0.3) !important;
        transition: all 0.2s ease !important;
    }
    button.primary:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 24px rgba(99, 102, 241, 0.4) !important;
    }
    
    button.secondary {
        background: rgba(255,255,255,0.8) !important;
        border: 1px solid #e0e7ff !important;
        color: #6366f1 !important;
        border-radius: 12px !important;
    }
    
    button.stop {
        background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%) !important;
    }
    
    /* Chat */
    .chatbot {
        background: rgba(255,255,255,0.5) !important;
        border-radius: 20px !important;
        border: 1px solid rgba(255,255,255,0.8) !important;
        min-height: 400px !important;
    }
    .message.user {
        background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%) !important;
        color: white !important;
        border-radius: 20px 20px 6px 20px !important;
    }
    .message.bot {
        background: rgba(255,255,255,0.9) !important;
        border: 1px solid #e0e7ff !important;
        border-radius: 20px 20px 20px 6px !important;
        color: #1e293b !important;
    }
    
    /* Markdown */
    .prose { color: #1e293b !important; }
    .prose h3 { color: #6366f1 !important; }
    .prose code {
        background: #e0e7ff !important;
        color: #4338ca !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
    }
    
    /* Labels */
    label { color: #475569 !important; font-weight: 500 !important; }
    
    /* File upload */
    .upload-button {
        border: 2px dashed #c7d2fe !important;
        background: rgba(224, 231, 255, 0.3) !important;
        border-radius: 16px !important;
    }
    .upload-button:hover {
        border-color: #6366f1 !important;
        background: rgba(224, 231, 255, 0.5) !important;
    }
    
    /* Section headers */
    .section-header { margin-bottom: 20px; }
    .section-title { color: #1e293b; font-size: 1.5rem; font-weight: 600; margin: 0 0 4px 0; }
    .section-desc { color: #64748b; font-size: 0.95rem; margin: 0; }
    
    /* Scrollbar */
    ::-webkit-scrollbar { width: 8px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #c7d2fe; border-radius: 4px; }
    """
    
    theme = gr.themes.Soft(
        primary_hue=gr.themes.colors.indigo,
        secondary_hue=gr.themes.colors.purple,
        neutral_hue=gr.themes.colors.slate,
    )
    
    with gr.Blocks(title="Wayfinder", theme=theme, css=css) as app:
        
        # Hero
        gr.HTML("""
        <div class="hero">
            <h1>Wayfinder</h1>
            <p>Your private AI career companion — 100% local, zero cloud</p>
        </div>
        """)
        
        # === CHAT ===
        with gr.Tab("💬 Chat"):
            chatbot = gr.Chatbot(height=420, label="", show_label=False)
            with gr.Row():
                msg = gr.Textbox(placeholder="Ask anything about your career...", show_label=False, scale=5)
                send = gr.Button("Send", variant="primary", scale=1)
        
        # === SKILLS ===
        with gr.Tab("🎯 Skills"):
            with gr.Row():
                with gr.Column():
                    gr.HTML('<div class="section-header"><h3 class="section-title">Skill Extraction</h3><p class="section-desc">Discover all your professional skills</p></div>')
                    extract_btn = gr.Button("Analyze My Skills", variant="primary", size="lg")
                    skills_out = gr.HTML()
                    extract_btn.click(skills_handler, outputs=skills_out)
                
                with gr.Column():
                    gr.HTML('<div class="section-header"><h3 class="section-title">Gap Analysis</h3><p class="section-desc">Compare your skills to any role</p></div>')
                    role_in = gr.Textbox(label="Target Role", placeholder="e.g., Senior Data Scientist")
                    gap_btn = gr.Button("Find Gaps", variant="primary", size="lg")
                    gaps_out = gr.HTML()
                    gap_btn.click(gaps_handler, inputs=role_in, outputs=gaps_out)
        
        # === RESUME ===
        with gr.Tab("📝 Resume"):
            with gr.Row():
                with gr.Column():
                    gr.HTML('<div class="section-header"><h3 class="section-title">Resume Builder</h3><p class="section-desc">Generate tailored resume content</p></div>')
                    res_role = gr.Textbox(label="Target Role", placeholder="Optional")
                    res_section = gr.Dropdown(label="Section", choices=["Summary", "Experience", "Skills"], value="Summary")
                    res_btn = gr.Button("Generate", variant="primary")
                    res_out = gr.Markdown()
                    res_btn.click(resume_handler, [res_role, res_section], res_out, show_progress="full")
                
                with gr.Column():
                    gr.HTML('<div class="section-header"><h3 class="section-title">Cover Letter</h3><p class="section-desc">Create personalized applications</p></div>')
                    cov_company = gr.Textbox(label="Company", placeholder="e.g., Google")
                    cov_role = gr.Textbox(label="Position", placeholder="e.g., ML Engineer")
                    cov_jd = gr.Textbox(label="Job Description", placeholder="Paste for better results", lines=2)
                    cov_btn = gr.Button("Write Letter", variant="primary")
                    cov_out = gr.Markdown()
                    cov_btn.click(cover_handler, [cov_company, cov_role, cov_jd], cov_out, show_progress="full")
        
        # === LEARN ===
        with gr.Tab("📚 Learn"):
            gr.HTML('<div class="section-header"><h3 class="section-title">Knowledge Quiz</h3><p class="section-desc">Test yourself on your documents</p></div>')
            with gr.Row():
                quiz_topic = gr.Textbox(label="Topic", placeholder="Optional", scale=2)
                quiz_count = gr.Slider(label="Questions", minimum=3, maximum=10, value=5, step=1, scale=1)
                quiz_btn = gr.Button("Generate Quiz", variant="primary", scale=1)
            quiz_out = gr.Markdown()
            quiz_btn.click(quiz_handler, [quiz_topic, quiz_count], quiz_out, show_progress="full")
        
        # === DOCUMENTS ===
        with gr.Tab("📄 Documents"):
            with gr.Row():
                with gr.Column(scale=2):
                    gr.HTML('<div class="section-header"><h3 class="section-title">Upload Documents</h3><p class="section-desc">PDF, DOCX, TXT, MD, PPTX</p></div>')
                    upload = gr.File(label="", file_count="multiple", file_types=[".pdf", ".docx", ".txt", ".md", ".pptx"])
                    upload_btn = gr.Button("Upload & Index", variant="primary", size="lg")
                    upload_out = gr.Markdown()
                    upload_btn.click(upload_handler, upload, upload_out, show_progress="full")
                
                with gr.Column(scale=1):
                    gr.HTML('<div class="section-header"><h3 class="section-title">Manage Index</h3></div>')
                    stats_btn = gr.Button("View Stats", variant="secondary")
                    stats_out = gr.Markdown()
                    stats_btn.click(stats_handler, outputs=stats_out)
                    gr.HTML('<div style="height:20px"></div>')
                    clear_btn = gr.Button("Clear Index", variant="stop")
                    clear_out = gr.HTML()
                    clear_btn.click(clear_handler, outputs=clear_out)
        
        # Chat handlers
        msg.submit(chat_handler, [msg, chatbot], [chatbot])
        send.click(chat_handler, [msg, chatbot], [chatbot])
        msg.submit(lambda: "", None, msg)
        send.click(lambda: "", None, msg)
        
    return app


if __name__ == "__main__":
    console.print("\n[bold magenta]✨ Wayfinder[/bold magenta]\n")
    ensure_directories()
    app = create_ui()
    console.print("[dim]http://localhost:7860[/dim]\n")
    app.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)
