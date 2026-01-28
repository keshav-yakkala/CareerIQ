import spacy
from pdfminer.high_level import extract_text
import docx
import json
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ResumeParser:
    def __init__(self):
        try:
            # Attempt to load model, fallback to None if not present
            self.nlp = spacy.load("en_core_web_sm")
        except Exception as e:
            logger.warning(f"Spacy model 'en_core_web_sm' not found: {e}")
            self.nlp = None

    def extract_text_from_pdf(self, file_path):
        logger.info(f"Extracting text from PDF: {file_path}")
        return extract_text(file_path)

    def extract_text_from_docx(self, file_path):
        logger.info(f"Extracting text from DOCX: {file_path}")
        doc = docx.Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])

    async def parse(self, text):
        logger.info("Starting AI-powered resume parsing...")
        # High-level extraction using Gemini LLM
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.prompts import PromptTemplate

        api_key = os.getenv("GOOGLE_API_KEY")
        logger.info(f"API Key present: {bool(api_key)}")
        if not api_key:
            logger.error("GOOGLE_API_KEY missing in environment!")
            return {"error": "API Key missing"}

        logger.info(f"Connecting to model: gemini-flash-latest")
        llm = ChatGoogleGenerativeAI(
            model="gemini-flash-latest",
            google_api_key=api_key
        )

        template = """
        You are an expert ATS (Applicant Tracking System) resume parser. 
        Extract the following information from the resume text and format it as a valid JSON object.
        
        REQUIRED FIELDS:
        - name: Full name of the candidate.
        - skills: A detailed list of technical and soft skills (e.g., ["Python", "Machine Learning", "Project Management"]). Be comprehensive.
        - experience: A list of work experiences, each with 'company', 'role', and 'duration'.
        - education: A list of education details.
        - projects: A list of key projects mentioned.

        If any field is missing, return an empty list or null for that field.
        Only return the JSON object, nothing else.

        Resume text:
        {text}
        """
        
        prompt = PromptTemplate(template=template, input_variables=["text"])
        chain = prompt | llm
        
        try:
            # Use a timeout or async call if possible, but LangChain's ainvoke is better
            response = await chain.ainvoke({"text": text[:10000]}) # Limit text length for speed
            
            # Robust JSON cleaning
            raw_content = response.content
            logger.info(f"Raw LLM Response type: {type(raw_content)}")
            
            # Handle list content (common in some LLM responses)
            if isinstance(raw_content, list):
                raw_content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in raw_content])

            logger.info("Raw LLM Response received.")
            
            if "```json" in raw_content:
                content = raw_content.split("```json")[1].split("```")[0].strip()
            elif "```" in raw_content:
                content = raw_content.split("```")[1].split("```")[0].strip()
            else:
                content = raw_content.strip()

            logger.info(f"Cleaned content length: {len(content)}")
            parsed_data = json.loads(content)
            logger.info(f"Parsed {len(parsed_data.get('skills', []))} skills.")
            return parsed_data
        except Exception as e:
            if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
                logger.warning("Gemini AI Quota Exceeded. Falling back to heuristic parsing.")
                return self._heuristic_parse(text)
            
            logger.error(f"LLM Parsing failed: {e}")
            return {"skills": [], "experience": [], "error": str(e)}

    def _heuristic_parse(self, text):
        """Ultra-precision fallback parser with aggressive noise filtering and layout awareness."""
        import re
        
        # 1. Broad Noise & Date Patterns
        months = r'(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)'
        date_pattern = rf'(?:{months}\s+\d{{4}}|\d{{4}}\s*-\s*(?:\d{{4}}|Present))'
        filler_prefixes = [r'gained hands', r'on experience', r'knowledge of', r'proficient in', r'and core', r'highly skilled']
        
        skill_noise = {'learn', 'learning', 'fundamentals', 'basics', 'advanced', 'proficient', 'knowledge', 'experience', 'using', 'tools', 'with', 'the', 'and', 'for', 'from', 'highly', 'strong'}
        
        # 2. Aggressive Skill Database (Base technical terms)
        skill_db = {
            "Core": ["Python", "JavaScript", "TypeScript", "Java", "C\+\+", "C#", "SQL", "Go", "Rust", "Swift", "PHP", "Ruby", "HTML", "CSS", "C", "R"],
            "AI_DS": ["Machine Learning", "Deep Learning", "Artificial Intelligence", "Neural Networks", "NLP", "Natural Language Processing", "Computer Vision", "TensorFlow", "PyTorch", "Keras", "Scikit\\-learn", "Pandas", "NumPy", "Matplotlib", "Seaborn", "OpenCV", "LLM", "Generative AI", "LangChain", "Vector Databases", "FAISS", "Pinecone", "ChromaDB", "Statistics", "Data Mining", "Tableau", "NLTK", "Spacy", "Transformers", "BERT", "GPT"],
            "Cloud_Web": ["React", "Next\\.js", "Angular", "Vue", "Node\\.js", "FastAPI", "Flask", "Django", "AWS", "Azure", "GCP", "Google Cloud", "Docker", "Kubernetes", "PostgreSQL", "MySQL", "MongoDB", "Redis", "Firebase", "GraphQL", "REST API", "Microservices", "Git", "GitHub", "Terraform", "Ansible", "Jenkins", "CI/CD", "Linux", "Unix"]
        }
        
        extracted_skills = set()
        
        # Helper: Clean and Validate Skill
        def is_valid_skill(s):
            s_lower = s.lower()
            # Must not be a date
            if re.search(date_pattern, s, re.IGNORECASE): return False
            # Must not start with filler
            for prefix in filler_prefixes:
                if s_lower.startswith(prefix): return False
            # Must not be purely noisy words
            if s_lower in skill_noise: return False
            # Must not be too short or too long
            if len(s) < 2 or len(s) > 35: return False
            # Filter phrases like "And Core Machine"
            if " and " in s_lower or " with " in s_lower: 
                parts = re.split(r'\s(?:and|with)\s', s_lower)
                if len(parts) > 1 and len(parts[0].split()) > 2: return False
            return True

        # 3. Stage 1: Dictionary Matching
        for category, keywords in skill_db.items():
            for keyword in keywords:
                clean_keyword = keyword.replace('\\', '')
                pattern = rf'\b{keyword}\b' if not any(c in keyword for c in '+.#') else re.escape(clean_keyword)
                if re.search(pattern, text, re.IGNORECASE):
                    extracted_skills.add(clean_keyword)

        # 4. Stage 2: Section Extraction (Skills)
        skills_match = re.search(r'(?i)(?:SKILLS|TECHNICAL SKILLS|STRENGTHS|CORE COMPETENCIES|TOOLS|TECHNOLOGIES)[:\s]+(.*?)(?:\n\n|\n[A-Z\s]{5,}:|$)', text, re.DOTALL)
        if skills_match:
            block = skills_match.group(1)
            items = re.split(r'[,|•\-\*;\n\t/]+', block)
            for item in items:
                item = item.strip().strip('.')
                if is_valid_skill(item):
                    normalized = item if item.isupper() else item.title()
                    extracted_skills.add(normalized)

        # 5. Stage 3: Capitalized Phrase Extraction (Niche Tools)
        capitalized_phrases = re.findall(r'\b[A-Z][a-z0-9+#.]+(?:\s[A-Z][a-z0-9+#.]+)*\b', text)
        for cp in capitalized_phrases:
            if is_valid_skill(cp) and cp.lower() not in ['university', 'college', 'engineering', 'science', 'education', 'experience', 'projects', 'internship']:
                # Avoid common month names if not already caught
                if not re.search(rf'\b{months}\b', cp, re.IGNORECASE):
                    extracted_skills.add(cp)

        # 6. Education & Experience Extraction (High Precision)
        def get_clean_section(pattern):
            match = re.search(rf'(?i){pattern}[:\s\n]+(.*?)(?:\n\n\n|\n[A-Z\s]{{5,}}[:\n]|$)', text, re.DOTALL)
            if not match: return []
            lines = [l.strip() for l in match.group(1).split('\n') if l.strip()]
            cleaned = []
            for line in lines:
                # Skip lines that look like skill lists (too many commas or bullets)
                if line.count(',') > 3 or line.count('|') > 2 or line.count('•') > 2: continue
                # Skip very short lines
                if len(line) < 10: continue
                cleaned.append(line)
            return cleaned[:5]

        exp_raw = get_clean_section(r'(?:EXPERIENCE|WORK EXPERIENCE|INTERNSHIPS)')
        experience = [{"company": "Refer to Resume", "role": line, "duration": ""} for line in exp_raw]
        
        edu_raw = get_clean_section(r'(?:EDUCATION|ACADEMIC BACKGROUND)')
        education = [{"degree": line, "duration": ""} for line in edu_raw]

        final_skills = sorted(list(extracted_skills))
        
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        name = lines[0] if lines and 2 <= len(lines[0].split()) <= 4 else "Unknown"

        return {
            "name": name,
            "skills": final_skills,
            "experience": experience if experience else [{"company": "Refer to Resume", "role": "Experience", "duration": ""}],
            "education": education if education else [{"degree": "Refer to Resume", "duration": ""}],
            "projects": [],
            "note": f"Precision extraction found {len(final_skills)} items."
        }
