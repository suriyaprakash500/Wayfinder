"""
Career Tools Module
===================
AI-powered career coaching features:
- Skill extraction from documents
- Skill gap analysis
- Resume/cover letter generation
- Quiz/flashcard generation
"""

import json
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

import ollama
from rich.console import Console
from rich.table import Table

from .config import OLLAMA_MODEL

console = Console()


# === Data Classes ===

@dataclass
class Skill:
    """Represents an extracted skill."""
    name: str
    category: str  # technical, soft, domain
    proficiency: str  # beginner, intermediate, advanced, expert
    evidence: str  # Where this was found
    frequency: int = 1  # How often mentioned


@dataclass
class SkillGap:
    """Represents a gap between current and target skills."""
    skill: str
    current_level: str
    target_level: str
    priority: str  # high, medium, low
    learning_resources: List[str] = field(default_factory=list)


@dataclass
class CareerProfile:
    """Aggregated career profile from documents."""
    skills: List[Skill]
    experience_years: Optional[int]
    roles: List[str]
    industries: List[str]
    education: List[str]
    achievements: List[str]
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class QuizQuestion:
    """A quiz question generated from documents."""
    question: str
    options: List[str]
    correct_answer: int  # Index of correct option
    explanation: str
    source: str  # Document source


@dataclass
class Flashcard:
    """A flashcard for learning."""
    front: str
    back: str
    category: str
    source: str


# === Career Tools Class ===

class CareerTools:
    """
    AI-powered career coaching tools.
    
    Uses local LLM (Ollama) for intelligent analysis and generation.
    """
    
    SKILL_CATEGORIES = {
        "technical": ["programming", "software", "data", "cloud", "devops", "machine learning", 
                     "ai", "database", "web", "mobile", "security", "networking"],
        "soft": ["leadership", "communication", "teamwork", "problem-solving", "creativity",
                "time management", "adaptability", "collaboration", "mentoring"],
        "domain": ["finance", "healthcare", "marketing", "sales", "operations", "hr",
                  "legal", "consulting", "research", "education"]
    }
    
    PROFICIENCY_LEVELS = ["beginner", "intermediate", "advanced", "expert"]
    
    def __init__(self, llm_model: str = None):
        """
        Initialize career tools.
        
        Args:
            llm_model: Ollama model name to use
        """
        self.llm_model = llm_model or OLLAMA_MODEL
        self._client = None
        
    def _get_client(self):
        """Lazy initialization of Ollama client."""
        if self._client is None:
            self._client = ollama.Client()
        return self._client
    
    def _call_llm(self, prompt: str, system_prompt: str = None) -> str:
        """
        Call the local LLM with a prompt.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            
        Returns:
            LLM response text
        """
        client = self._get_client()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        try:
            response = client.chat(
                model=self.llm_model,
                messages=messages,
                options={"temperature": 0.3}  # Lower temperature for more focused output
            )
            return response["message"]["content"]
        except Exception as e:
            console.print(f"[red]LLM Error: {e}[/red]")
            return ""
    
    def _parse_json_response(self, response: str) -> dict:
        """
        Parse JSON from LLM response, handling markdown code blocks.
        
        Args:
            response: LLM response text
            
        Returns:
            Parsed JSON dict or empty dict on failure
        """
        # Try to extract JSON from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response)
        if json_match:
            response = json_match.group(1)
        
        # Clean up common issues
        response = response.strip()
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to find JSON object in response
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(response[start:end])
                except:
                    pass
            
            # Try to find JSON array
            start = response.find('[')
            end = response.rfind(']') + 1
            if start >= 0 and end > start:
                try:
                    return {"items": json.loads(response[start:end])}
                except:
                    pass
                    
            return {}
    
    # === Skill Extraction ===
    
    def extract_skills(self, context: str) -> List[Skill]:
        """
        Extract skills from document context using LLM.
        
        Args:
            context: Text content from documents
            
        Returns:
            List of extracted Skill objects
        """
        system_prompt = """You are an expert career coach analyzing a resume.
Extract ALL professional skills mentioned. Return ONLY a JSON array, no other text."""
        
        prompt = f"""Extract all skills from this resume/document:

{context[:4000]}

Return JSON array only:
[
  {{"name": "Python", "category": "technical", "proficiency": "advanced", "evidence": "used for data analysis"}},
  {{"name": "Leadership", "category": "soft", "proficiency": "intermediate", "evidence": "led team of 5"}}
]

Categories: technical, soft, domain
Be thorough - extract every skill mentioned or implied."""
        
        console.print("[dim]Calling LLM for skill extraction...[/dim]")
        response = self._call_llm(prompt, system_prompt)
        
        # Debug: show first 500 chars of response
        console.print(f"[dim]LLM response (first 500 chars): {response[:500]}...[/dim]")
        
        data = self._parse_json_response(response)
        console.print(f"[dim]Parsed data type: {type(data)}, keys: {data.keys() if isinstance(data, dict) else 'N/A'}[/dim]")
        
        skills = []
        items = data.get("items", data) if isinstance(data, dict) else data
        
        if isinstance(items, list):
            console.print(f"[dim]Found {len(items)} items in parsed data[/dim]")
            for item in items:
                if isinstance(item, dict) and "name" in item:
                    skills.append(Skill(
                        name=item.get("name", "Unknown"),
                        category=item.get("category", "technical"),
                        proficiency=item.get("proficiency", "intermediate"),
                        evidence=item.get("evidence", ""),
                        frequency=1
                    ))
        else:
            console.print(f"[yellow]Items is not a list: {type(items)}[/yellow]")
        
        console.print(f"[dim]Extracted {len(skills)} skills[/dim]")
        return skills
    
    def aggregate_skills(self, all_skills: List[Skill]) -> List[Skill]:
        """
        Aggregate skills from multiple extractions, combining duplicates.
        
        Args:
            all_skills: List of skills from multiple documents
            
        Returns:
            Deduplicated and merged skill list
        """
        skill_map = {}
        
        for skill in all_skills:
            key = skill.name.lower().strip()
            if key in skill_map:
                # Increase frequency and keep higher proficiency
                existing = skill_map[key]
                existing.frequency += 1
                
                # Upgrade proficiency if new one is higher
                levels = self.PROFICIENCY_LEVELS
                if levels.index(skill.proficiency) > levels.index(existing.proficiency):
                    existing.proficiency = skill.proficiency
                    
                # Append evidence
                if skill.evidence and skill.evidence not in existing.evidence:
                    existing.evidence += f"; {skill.evidence}"
            else:
                skill_map[key] = Skill(
                    name=skill.name,
                    category=skill.category,
                    proficiency=skill.proficiency,
                    evidence=skill.evidence,
                    frequency=1
                )
        
        # Sort by frequency (most mentioned first)
        return sorted(skill_map.values(), key=lambda s: s.frequency, reverse=True)
    
    # === Skill Gap Analysis ===
    
    def analyze_skill_gaps(
        self, 
        current_skills: List[Skill], 
        target_role: str
    ) -> List[SkillGap]:
        """
        Analyze gaps between current skills and target role requirements.
        
        Args:
            current_skills: List of current skills
            target_role: Target job role
            
        Returns:
            List of SkillGap objects
        """
        # Format current skills for prompt
        skills_text = "\n".join([
            f"- {s.name} ({s.proficiency})" for s in current_skills
        ])
        
        system_prompt = """You are a career coach helping identify skill gaps.
Analyze the gap between current skills and target role requirements.
Return ONLY valid JSON."""
        
        prompt = f"""Compare these current skills with requirements for a {target_role} role.

CURRENT SKILLS:
{skills_text}

TARGET ROLE: {target_role}

Identify skill gaps - skills that are missing or need improvement.

Return JSON:
```json
[
  {{
    "skill": "Kubernetes",
    "current_level": "none",
    "target_level": "intermediate",
    "priority": "high",
    "learning_resources": ["Kubernetes Documentation", "CKAD Certification"]
  }}
]
```

Priority levels: high (essential), medium (important), low (nice-to-have)
Current levels: none, beginner, intermediate, advanced, expert

Focus on the most impactful gaps first."""
        
        response = self._call_llm(prompt, system_prompt)
        data = self._parse_json_response(response)
        
        gaps = []
        items = data.get("items", data) if isinstance(data, dict) else data
        
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and "skill" in item:
                    gaps.append(SkillGap(
                        skill=item.get("skill", "Unknown"),
                        current_level=item.get("current_level", "none"),
                        target_level=item.get("target_level", "intermediate"),
                        priority=item.get("priority", "medium"),
                        learning_resources=item.get("learning_resources", [])
                    ))
        
        # Sort by priority
        priority_order = {"high": 0, "medium": 1, "low": 2}
        gaps.sort(key=lambda g: priority_order.get(g.priority, 1))
        
        return gaps
    
    # === Resume Generation ===
    
    def generate_resume_section(
        self, 
        context: str, 
        section: str, 
        target_role: str = None
    ) -> str:
        """
        Generate a specific resume section tailored to a target role.
        
        Args:
            context: Document context with experience/skills
            section: Section to generate (summary, experience, skills)
            target_role: Optional target role to tailor for
            
        Returns:
            Generated resume section text
        """
        role_context = f" for a {target_role} position" if target_role else ""
        
        system_prompt = f"""You are an expert resume writer. 
Generate a compelling {section} section{role_context}.
Use action verbs, quantify achievements, and be concise."""
        
        prompts = {
            "summary": f"""Based on this background, write a professional summary (3-4 sentences){role_context}.

BACKGROUND:
{context[:3000]}

Focus on: years of experience, key expertise, notable achievements, and career goals.
Be specific and impactful. Start with the job title.""",
            
            "experience": f"""Based on this background, write 3-5 bullet points for work experience{role_context}.

BACKGROUND:
{context[:3000]}

Each bullet should:
- Start with a strong action verb
- Include specific achievements with metrics if possible
- Be 1-2 lines maximum
- Focus on impact and results""",
            
            "skills": f"""Based on this background, create a skills section{role_context}.

BACKGROUND:
{context[:3000]}

Group skills by category (Technical Skills, Soft Skills, Tools, etc.).
List the most relevant skills first.
Be specific (e.g., "Python" not "programming")."""
        }
        
        prompt = prompts.get(section, prompts["summary"])
        return self._call_llm(prompt, system_prompt)
    
    def generate_cover_letter(
        self, 
        context: str, 
        company: str, 
        role: str,
        job_description: str = None
    ) -> str:
        """
        Generate a tailored cover letter.
        
        Args:
            context: Document context with experience/skills
            company: Target company name
            role: Target role
            job_description: Optional job description to tailor for
            
        Returns:
            Generated cover letter text
        """
        jd_context = f"\n\nJOB DESCRIPTION:\n{job_description[:1500]}" if job_description else ""
        
        system_prompt = """You are an expert cover letter writer.
Write compelling, personalized cover letters that highlight relevant experience.
Be enthusiastic but professional. Keep it to 3-4 paragraphs."""
        
        prompt = f"""Write a cover letter for {role} at {company}.

CANDIDATE BACKGROUND:
{context[:3000]}
{jd_context}

Structure:
1. Opening: Hook + why this role/company
2. Body: 2-3 specific achievements that match the role
3. Closing: Call to action + enthusiasm

Be specific, not generic. Show personality while staying professional."""
        
        return self._call_llm(prompt, system_prompt)
    
    # === Quiz Generation ===
    
    def generate_quiz(
        self, 
        context: str, 
        topic: str = None, 
        num_questions: int = 5
    ) -> List[QuizQuestion]:
        """
        Generate quiz questions from document content.
        
        Args:
            context: Document content to quiz on
            topic: Optional topic focus
            num_questions: Number of questions to generate
            
        Returns:
            List of QuizQuestion objects
        """
        topic_focus = f" Focus on {topic}." if topic else ""
        
        system_prompt = """You are an expert quiz creator.
Generate challenging but fair multiple-choice questions.
Return ONLY valid JSON."""
        
        prompt = f"""Create {num_questions} quiz questions based on this content.{topic_focus}

CONTENT:
{context[:4000]}

Return JSON:
```json
[
  {{
    "question": "What is the primary purpose of...",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": 0,
    "explanation": "This is correct because..."
  }}
]
```

Make questions that test understanding, not just memorization.
Include 4 options per question. correct_answer is the index (0-3)."""
        
        response = self._call_llm(prompt, system_prompt)
        data = self._parse_json_response(response)
        
        questions = []
        items = data.get("items", data) if isinstance(data, dict) else data
        
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and "question" in item:
                    questions.append(QuizQuestion(
                        question=item.get("question", ""),
                        options=item.get("options", []),
                        correct_answer=item.get("correct_answer", 0),
                        explanation=item.get("explanation", ""),
                        source="Generated from documents"
                    ))
        
        return questions
    
    def generate_flashcards(
        self, 
        context: str, 
        topic: str = None, 
        num_cards: int = 10
    ) -> List[Flashcard]:
        """
        Generate flashcards for learning from document content.
        
        Args:
            context: Document content
            topic: Optional topic focus
            num_cards: Number of flashcards to generate
            
        Returns:
            List of Flashcard objects
        """
        topic_focus = f" Focus on {topic}." if topic else ""
        
        system_prompt = """You are an expert educator creating study flashcards.
Create cards that help reinforce key concepts and terminology.
Return ONLY valid JSON."""
        
        prompt = f"""Create {num_cards} flashcards based on this content.{topic_focus}

CONTENT:
{context[:4000]}

Return JSON:
```json
[
  {{
    "front": "What is [concept]?",
    "back": "Clear, concise definition or explanation",
    "category": "terminology"
  }}
]
```

Categories: terminology, concept, process, fact, application
Make the front a question and the back a clear answer."""
        
        response = self._call_llm(prompt, system_prompt)
        data = self._parse_json_response(response)
        
        cards = []
        items = data.get("items", data) if isinstance(data, dict) else data
        
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict) and "front" in item:
                    cards.append(Flashcard(
                        front=item.get("front", ""),
                        back=item.get("back", ""),
                        category=item.get("category", "concept"),
                        source="Generated from documents"
                    ))
        
        return cards
    
    # === Career Profile Building ===
    
    def build_career_profile(self, context: str) -> CareerProfile:
        """
        Build a comprehensive career profile from document content.
        
        Args:
            context: Aggregated document content
            
        Returns:
            CareerProfile object
        """
        system_prompt = """You are a career analyst extracting professional information.
Analyze the text and extract career-related information.
Return ONLY valid JSON."""
        
        prompt = f"""Extract career information from this content.

CONTENT:
{context[:5000]}

Return JSON:
```json
{{
  "experience_years": 5,
  "roles": ["Software Engineer", "Team Lead"],
  "industries": ["Technology", "Finance"],
  "education": ["BS Computer Science"],
  "achievements": ["Led team of 8", "Increased revenue by 20%"]
}}
```

Be thorough but only include information that is clearly stated or implied."""
        
        response = self._call_llm(prompt, system_prompt)
        data = self._parse_json_response(response)
        
        # Extract skills separately
        skills = self.extract_skills(context)
        
        return CareerProfile(
            skills=skills,
            experience_years=data.get("experience_years"),
            roles=data.get("roles", []),
            industries=data.get("industries", []),
            education=data.get("education", []),
            achievements=data.get("achievements", [])
        )


# === Display Helpers ===

def display_skills(skills: List[Skill]):
    """Pretty-print skills in a table."""
    table = Table(title="Extracted Skills")
    table.add_column("Skill", style="cyan")
    table.add_column("Category", style="magenta")
    table.add_column("Proficiency", style="green")
    table.add_column("Mentions", style="yellow")
    
    for skill in skills[:20]:  # Limit display
        table.add_row(
            skill.name,
            skill.category,
            skill.proficiency,
            str(skill.frequency)
        )
    
    console.print(table)


def display_gaps(gaps: List[SkillGap]):
    """Pretty-print skill gaps in a table."""
    table = Table(title="Skill Gap Analysis")
    table.add_column("Skill", style="cyan")
    table.add_column("Current", style="red")
    table.add_column("Target", style="green")
    table.add_column("Priority", style="yellow")
    
    for gap in gaps:
        priority_color = {"high": "red", "medium": "yellow", "low": "green"}.get(gap.priority, "white")
        table.add_row(
            gap.skill,
            gap.current_level,
            gap.target_level,
            f"[{priority_color}]{gap.priority}[/{priority_color}]"
        )
    
    console.print(table)


# === CLI for testing ===
if __name__ == "__main__":
    tools = CareerTools()
    
    # Test with sample text
    sample_text = """
    I am a Senior Software Engineer with 7 years of experience in Python, JavaScript, and cloud technologies.
    I have led teams of up to 10 developers and implemented CI/CD pipelines that reduced deployment time by 60%.
    I hold a Master's degree in Computer Science from MIT and am certified in AWS Solutions Architect.
    My expertise includes machine learning, data engineering, and building scalable microservices.
    I have excellent communication skills and experience mentoring junior developers.
    """
    
    console.print("\n[bold blue]🎯 Testing Career Tools[/bold blue]\n")
    
    # Test skill extraction
    console.print("[yellow]Extracting skills...[/yellow]")
    skills = tools.extract_skills(sample_text)
    display_skills(skills)
    
    # Test skill gap analysis
    console.print("\n[yellow]Analyzing skill gaps for 'Principal Engineer'...[/yellow]")
    gaps = tools.analyze_skill_gaps(skills, "Principal Engineer")
    display_gaps(gaps)
    
    # Test resume generation
    console.print("\n[yellow]Generating resume summary...[/yellow]")
    summary = tools.generate_resume_section(sample_text, "summary", "Staff Engineer")
    console.print(f"\n[green]Summary:[/green]\n{summary}")
