import os
import json
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ATS_Simulator:
    """
    Enhanced ATS Simulator that mimics real applicant tracking system behavior.
    Uses AI when available, with robust fallback scoring logic.
    """
    
    def __init__(self):
        self.criteria = {
            "keyword_weight": 0.40,
            "experience_weight": 0.30,
            "formatting_weight": 0.15,
            "education_weight": 0.15
        }
        
        # Comprehensive skill database for ATS matching
        self.skill_database = {
            "programming": ["python", "java", "javascript", "typescript", "c++", "c#", "go", "rust", "ruby", "php", "swift", "kotlin", "scala", "r"],
            "web_frontend": ["react", "angular", "vue", "next.js", "html", "css", "tailwind", "bootstrap", "sass", "redux", "webpack"],
            "web_backend": ["node.js", "express", "fastapi", "flask", "django", "spring", "asp.net", "laravel", "rails"],
            "databases": ["sql", "mysql", "postgresql", "mongodb", "redis", "elasticsearch", "dynamodb", "cassandra", "sqlite"],
            "cloud": ["aws", "azure", "gcp", "google cloud", "heroku", "digitalocean", "cloudflare"],
            "devops": ["docker", "kubernetes", "jenkins", "github actions", "gitlab ci", "terraform", "ansible", "prometheus", "grafana"],
            "ai_ml": ["machine learning", "deep learning", "tensorflow", "pytorch", "keras", "scikit-learn", "nlp", "computer vision", "neural networks", "llm", "langchain", "transformers"],
            "data": ["pandas", "numpy", "spark", "hadoop", "airflow", "tableau", "power bi", "data analysis", "data science", "etl"],
            "tools": ["git", "jira", "confluence", "figma", "postman", "swagger", "linux", "bash", "vim", "vs code"],
            "soft_skills": ["leadership", "communication", "teamwork", "problem-solving", "agile", "scrum", "project management"]
        }

    async def simulate(self, resume_text, job_description):
        """
        Simulate ATS scoring with AI-powered analysis and robust fallback.
        Returns score (0-100), explanations, and improvement suggestions.
        """
        logger.info("Starting ATS simulation...")
        
        # Try AI-powered analysis first
        try:
            ai_result = await self._ai_analysis(resume_text, job_description)
            if ai_result and ai_result.get('score', 0) > 0:
                logger.info(f"AI analysis successful: {ai_result['score']}")
                return ai_result
        except Exception as e:
            logger.warning(f"AI analysis failed: {e}, using fallback scoring")
        
        # Robust fallback scoring
        return self._fallback_scoring(resume_text, job_description)

    async def _ai_analysis(self, resume_text, job_description):
        """Use LLM for detailed ATS analysis"""
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.prompts import PromptTemplate

        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            logger.warning("No API key - skipping AI analysis")
            return None

        llm = ChatGoogleGenerativeAI(
            model="gemini-flash-latest",
            google_api_key=api_key
        )

        template = """
        You are an expert ATS (Applicant Tracking System) analyzer. Evaluate how well this resume matches the job requirements.
        
        RESUME:
        {resume_text}
        
        JOB DESCRIPTION:
        {job_description}
        
        Analyze and return a JSON object with these exact fields:
        {{
            "score": <integer 0-100>,
            "explanations": [<3-5 specific bullet points about the match>],
            "missing_skills": [<key skills from job missing in resume>],
            "matched_skills": [<skills found in both>],
            "improvements": [<2-3 specific suggestions to improve the resume for this job>],
            "ats_compatibility": "<high/medium/low>"
        }}
        
        Be specific and actionable in your analysis. Only return valid JSON.
        """
        
        prompt = PromptTemplate(template=template, input_variables=["resume_text", "job_description"])
        chain = prompt | llm
        
        response = await chain.ainvoke({
            "resume_text": resume_text[:5000], 
            "job_description": job_description[:3000]
        })
        
        # Parse response
        raw_content = response.content
        if isinstance(raw_content, list):
            raw_content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in raw_content])
        
        # Clean JSON
        if "```json" in raw_content:
            content = raw_content.split("```json")[1].split("```")[0].strip()
        elif "```" in raw_content:
            content = raw_content.split("```")[1].split("```")[0].strip()
        else:
            content = raw_content.strip()
        
        return json.loads(content)

    def _fallback_scoring(self, resume_text, job_description):
        """
        Robust fallback scoring when AI is unavailable.
        Uses keyword matching, section analysis, and formatting checks.
        """
        logger.info("Running fallback ATS scoring...")
        
        resume_lower = resume_text.lower()
        job_lower = job_description.lower()
        
        # 1. Keyword Matching Score (40%)
        keyword_score, matched_skills, missing_skills = self._calculate_keyword_score(resume_lower, job_lower)
        
        # 2. Experience Relevance Score (30%)
        experience_score = self._calculate_experience_score(resume_lower, job_lower)
        
        # 3. Education Score (15%)
        education_score = self._calculate_education_score(resume_lower, job_lower)
        
        # 4. Formatting Score (15%)
        formatting_score = self._calculate_formatting_score(resume_text)
        
        # Combined score
        total_score = (
            keyword_score * self.criteria["keyword_weight"] +
            experience_score * self.criteria["experience_weight"] +
            education_score * self.criteria["education_weight"] +
            formatting_score * self.criteria["formatting_weight"]
        )
        
        final_score = round(total_score * 100)
        
        # Generate explanations
        explanations = self._generate_explanations(
            keyword_score, experience_score, education_score, formatting_score,
            len(matched_skills), len(missing_skills)
        )
        
        # Generate improvement suggestions
        improvements = self._generate_improvements(missing_skills, formatting_score, experience_score)
        
        # Determine ATS compatibility level
        if final_score >= 75:
            ats_compatibility = "high"
        elif final_score >= 50:
            ats_compatibility = "medium"
        else:
            ats_compatibility = "low"
        
        return {
            "score": final_score,
            "explanations": explanations,
            "missing_skills": missing_skills[:10],
            "matched_skills": matched_skills[:15],
            "improvements": improvements,
            "ats_compatibility": ats_compatibility,
            "breakdown": {
                "keywords": round(keyword_score * 100),
                "experience": round(experience_score * 100),
                "education": round(education_score * 100),
                "formatting": round(formatting_score * 100)
            }
        }

    def _calculate_keyword_score(self, resume_lower, job_lower):
        """Calculate keyword matching score"""
        matched_skills = []
        missing_skills = []
        
        # Extract job requirements
        job_words = set(re.findall(r'\b[a-z][a-z0-9+#.]+\b', job_lower))
        
        # Match against skill database
        for category, skills in self.skill_database.items():
            for skill in skills:
                skill_pattern = re.escape(skill.lower())
                in_job = re.search(rf'\b{skill_pattern}\b', job_lower) is not None
                in_resume = re.search(rf'\b{skill_pattern}\b', resume_lower) is not None
                
                if in_job:
                    if in_resume:
                        matched_skills.append(skill)
                    else:
                        missing_skills.append(skill)
        
        # Calculate score
        total_required = len(matched_skills) + len(missing_skills)
        if total_required == 0:
            return 0.5, matched_skills, missing_skills
        
        score = len(matched_skills) / total_required
        return score, matched_skills, missing_skills

    def _calculate_experience_score(self, resume_lower, job_lower):
        """Calculate experience relevance score"""
        score = 0.5  # Base score
        
        # Extract years of experience from job
        job_exp_match = re.search(r'(\d+)\+?\s*(?:years?|yrs?)', job_lower)
        required_exp = int(job_exp_match.group(1)) if job_exp_match else 0
        
        # Check for experience indicators in resume
        resume_exp_match = re.search(r'(\d+)\+?\s*(?:years?|yrs?)', resume_lower)
        resume_exp = int(resume_exp_match.group(1)) if resume_exp_match else 0
        
        if resume_exp >= required_exp:
            score += 0.3
        elif resume_exp >= required_exp - 1:
            score += 0.15
        
        # Check for experience section
        if any(term in resume_lower for term in ['experience', 'work history', 'employment']):
            score += 0.1
        
        # Check for internship/project experience
        if any(term in resume_lower for term in ['internship', 'project', 'portfolio']):
            score += 0.1
        
        return min(score, 1.0)

    def _calculate_education_score(self, resume_lower, job_lower):
        """Calculate education relevance score"""
        score = 0.5
        
        # Check for degree mentions
        degrees = ['bachelor', 'master', 'phd', 'b.tech', 'm.tech', 'bsc', 'msc', 'be', 'mba']
        for degree in degrees:
            if degree in job_lower and degree in resume_lower:
                score += 0.25
                break
        
        # Check for relevant fields
        fields = ['computer science', 'engineering', 'information technology', 'software', 'data science', 'ai', 'machine learning']
        for field in fields:
            if field in resume_lower:
                score += 0.15
                break
        
        # Check for certifications
        if any(term in resume_lower for term in ['certified', 'certification', 'certificate']):
            score += 0.1
        
        return min(score, 1.0)

    def _calculate_formatting_score(self, resume_text):
        """Calculate resume formatting score"""
        score = 0.6  # Base score for any structured text
        
        # Check for section headers
        section_headers = ['experience', 'education', 'skills', 'projects', 'summary', 'objective']
        headers_found = sum(1 for header in section_headers if header.lower() in resume_text.lower())
        score += min(headers_found * 0.05, 0.2)
        
        # Check for bullet points
        if any(bullet in resume_text for bullet in ['•', '●', '-', '*']):
            score += 0.1
        
        # Check for reasonable length (not too short or too long)
        word_count = len(resume_text.split())
        if 200 <= word_count <= 1000:
            score += 0.1
        elif word_count > 1000:
            score += 0.05  # Slightly penalize very long resumes
        
        return min(score, 1.0)

    def _generate_explanations(self, keyword_score, exp_score, edu_score, format_score, matched_count, missing_count):
        """Generate human-readable explanations"""
        explanations = []
        
        if keyword_score >= 0.7:
            explanations.append(f"✓ Strong keyword match: {matched_count} relevant skills found")
        elif keyword_score >= 0.4:
            explanations.append(f"◐ Moderate keyword match: {matched_count} skills found, {missing_count} missing")
        else:
            explanations.append(f"✗ Low keyword match: {missing_count} required skills not found in resume")
        
        if exp_score >= 0.7:
            explanations.append("✓ Experience level aligns well with job requirements")
        elif exp_score >= 0.5:
            explanations.append("◐ Experience partially matches requirements")
        else:
            explanations.append("✗ Experience may not meet job requirements")
        
        if edu_score >= 0.7:
            explanations.append("✓ Educational background is relevant")
        
        if format_score >= 0.7:
            explanations.append("✓ Resume formatting is ATS-friendly")
        else:
            explanations.append("◐ Consider improving resume structure with clear section headers")
        
        return explanations

    def _generate_improvements(self, missing_skills, format_score, exp_score):
        """Generate actionable improvement suggestions"""
        improvements = []
        
        if missing_skills:
            top_missing = missing_skills[:3]
            improvements.append(f"Add these missing keywords to your resume: {', '.join(top_missing)}")
        
        if format_score < 0.7:
            improvements.append("Use clear section headers (Experience, Skills, Education, Projects)")
        
        if exp_score < 0.6:
            improvements.append("Highlight relevant projects or internships that demonstrate required skills")
        
        if not improvements:
            improvements.append("Resume is well-optimized for this job posting")
        
        return improvements[:3]
