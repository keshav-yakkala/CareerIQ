from crewai import Agent, Task, Crew, Process
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
import os
import logging
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CareerAgentSystem:
    """
    Multi-agent career intelligence system using CrewAI.
    Implements specialized agents for resume optimization, job matching,
    cover letter generation, and career strategy.
    Supports both Gemini and OpenAI models.
    """
    
    def __init__(self, prefer_openai=False):
        self._llm = None
        self._openai_llm = None
        self._agents_initialized = False
        self.prefer_openai = prefer_openai

    @property
    def llm(self):
        """Lazy-load the LLM - prefers OpenAI if available and preferred"""
        if self._llm is None:
            # Try OpenAI first if preferred
            if self.prefer_openai or os.getenv("OPENAI_API_KEY"):
                openai_key = os.getenv("OPENAI_API_KEY")
                if openai_key and len(openai_key) > 20:
                    try:
                        self._llm = ChatOpenAI(
                            model="gpt-4o-mini",
                            api_key=openai_key,
                            temperature=0.7
                        )
                        logger.info("LLM initialized with OpenAI GPT-4o-mini")
                        return self._llm
                    except Exception as e:
                        logger.warning(f"OpenAI failed: {e}, falling back to Gemini")
            
            # Fall back to Gemini
            api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
            if not api_key or "your_" in api_key.lower():
                logger.warning("No API key configured - agents will run in degraded mode")
                return None
            
            try:
                self._llm = ChatGoogleGenerativeAI(
                    model="gemini-flash-latest",
                    google_api_key=api_key
                )
                logger.info("LLM initialized with Google Gemini")
            except Exception as e:
                logger.error(f"Failed to initialize LLM: {e}")
                return None
        return self._llm

    @property
    def openai_llm(self):
        """Get OpenAI LLM specifically for cover letter generation"""
        if self._openai_llm is None:
            openai_key = os.getenv("OPENAI_API_KEY")
            if openai_key and len(openai_key) > 20:
                try:
                    self._openai_llm = ChatOpenAI(
                        model="gpt-4o-mini",
                        api_key=openai_key,
                        temperature=0.7
                    )
                    logger.info("OpenAI LLM ready for cover letter generation")
                except Exception as e:
                    logger.warning(f"OpenAI not available: {e}")
        return self._openai_llm

    def get_resume_agent(self):
        """Agent specialized in resume optimization and ATS compatibility"""
        return Agent(
            role='Resume Optimization Specialist',
            goal='Analyze and optimize resumes for maximum ATS compatibility and job relevance',
            backstory='''You are an expert career coach with 15 years of experience in resume optimization.
            You understand how Applicant Tracking Systems (ATS) work and know exactly what keywords,
            formatting, and structures make resumes stand out. You have helped thousands of candidates
            land interviews at top companies.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def get_job_matching_agent(self):
        """Agent specialized in job-resume matching analysis"""
        return Agent(
            role='Job Market Analyst',
            goal='Analyze job descriptions and determine strategic fit with candidate profiles',
            backstory='''You are a seasoned tech recruiter and market analyst who has reviewed
            over 50,000 job postings and candidate profiles. You can quickly identify which
            opportunities align with a candidate's skills, experience, and career trajectory.
            Your analysis helps candidates focus on high-probability opportunities.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def get_cover_letter_agent(self):
        """Agent specialized in generating tailored cover letters"""
        return Agent(
            role='Cover Letter Specialist',
            goal='Generate compelling, ATS-optimized cover letters tailored to specific jobs',
            backstory='''You are a professional writer who specializes in career communications.
            You have a talent for crafting cover letters that highlight a candidate's unique
            value proposition while naturally incorporating keywords from job descriptions.
            Your cover letters have a 40% higher interview callback rate than average.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def get_career_strategy_agent(self):
        """Agent specialized in career planning and strategy"""
        return Agent(
            role='Career Strategist',
            goal='Develop strategic career plans and application strategies to maximize success',
            backstory='''You are a master strategist who helps professionals navigate their career
            paths. You analyze market trends, company cultures, and individual goals to create
            actionable career roadmaps. You understand that successful job searching is about
            quality over quantity - applying strategically, not everywhere.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=True,
            memory=True
        )

    def get_decision_agent(self):
        """Agent specialized in apply/skip decisions"""
        return Agent(
            role='Application Decision Advisor',
            goal='Make data-driven recommendations on whether to apply to specific jobs',
            backstory='''You are an analytical advisor who helps candidates decide which
            opportunities are worth pursuing. You consider match scores, application
            effort, success probability, and career alignment to provide clear recommendations.
            You believe in honest, direct advice - telling candidates when a job isn't right.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def get_feedback_agent(self):
        """Agent specialized in processing application feedback and learning"""
        return Agent(
            role='Feedback Analyst',
            goal='Analyze application outcomes and provide insights for improvement',
            backstory='''You are a data scientist specializing in career analytics. You track
            application outcomes, identify patterns in successes and failures, and provide
            actionable insights to improve future applications. Your analysis has helped
            candidates double their interview rates.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def get_explainability_agent(self):
        """Agent specialized in explaining AI decisions in human-readable terms"""
        return Agent(
            role='AI Explainability Expert',
            goal='Translate complex AI decisions into clear, actionable explanations',
            backstory='''You bridge the gap between AI systems and humans. Your specialty
            is taking complex algorithmic decisions and explaining them in simple terms
            that users can understand and act upon. You believe transparency is key to trust.''',
            tools=[],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    async def run_matching_workflow(self, resume_data: dict, job_description: str) -> dict:
        """
        Run a collaborative agent workflow to analyze job match.
        Agents work together to provide comprehensive analysis.
        """
        if not self.llm:
            logger.warning("LLM not available - returning basic analysis")
            return self._fallback_analysis(resume_data, job_description)
        
        try:
            # Create tasks for the workflow
            analysis_task = Task(
                description=f"""Analyze this job description and determine how well it matches the candidate's profile.
                
                CANDIDATE PROFILE:
                Skills: {resume_data.get('skills', [])}
                Experience: {resume_data.get('experience', [])}
                Education: {resume_data.get('education', [])}
                
                JOB DESCRIPTION:
                {job_description[:2000]}
                
                Provide:
                1. Match assessment (strong/moderate/weak)
                2. Key matching skills
                3. Skill gaps
                4. Strategic recommendation (apply/skip/tailor resume first)
                """,
                expected_output="A structured analysis with match assessment, skills analysis, and recommendation",
                agent=self.get_job_matching_agent()
            )
            
            strategy_task = Task(
                description=f"""Based on the job analysis, provide strategic career advice.
                
                Consider:
                - Is this role aligned with career growth?
                - What's the expected competition level?
                - Is it worth investing time to apply?
                
                CANDIDATE SKILLS: {resume_data.get('skills', [])}
                """,
                expected_output="Strategic recommendation with reasoning",
                agent=self.get_career_strategy_agent()
            )
            
            # Run the crew
            crew = Crew(
                agents=[self.get_job_matching_agent(), self.get_career_strategy_agent()],
                tasks=[analysis_task, strategy_task],
                process=Process.sequential,
                verbose=True
            )
            
            result = crew.kickoff()
            
            return {
                "status": "success",
                "analysis": str(result),
                "workflow": "multi-agent"
            }
            
        except Exception as e:
            logger.error(f"Agent workflow failed: {e}")
            return self._fallback_analysis(resume_data, job_description)

    async def generate_cover_letter(self, resume_data: dict, job_data: dict) -> str:
        """Generate a tailored cover letter using the Cover Letter Agent"""
        if not self.llm:
            return self._fallback_cover_letter(resume_data, job_data)
        
        try:
            cover_letter_task = Task(
                description=f"""Generate a professional cover letter for this job application.
                
                CANDIDATE:
                Name: {resume_data.get('name', 'The Candidate')}
                Skills: {resume_data.get('skills', [])}
                Experience: {resume_data.get('experience', [])}
                
                JOB:
                Title: {job_data.get('title', 'the position')}
                Company: {job_data.get('company', 'your company')}
                Description: {job_data.get('description', '')[:1500]}
                
                Requirements:
                1. 3-4 paragraphs maximum
                2. Naturally include relevant keywords
                3. Highlight matching skills
                4. Professional but personable tone
                5. Include a strong call to action
                """,
                expected_output="A complete, ready-to-use cover letter",
                agent=self.get_cover_letter_agent()
            )
            
            crew = Crew(
                agents=[self.get_cover_letter_agent()],
                tasks=[cover_letter_task],
                process=Process.sequential,
                verbose=False
            )
            
            result = crew.kickoff()
            return str(result)
            
        except Exception as e:
            logger.error(f"Cover letter generation failed: {e}")
            return self._fallback_cover_letter(resume_data, job_data)

    async def should_apply(self, match_score: int, job_data: dict, career_goals: list = None) -> dict:
        """Make a strategic decision on whether to apply"""
        if not self.llm:
            return self._fallback_decision(match_score, job_data)
        
        try:
            decision_task = Task(
                description=f"""Decide if the candidate should apply to this job.
                
                MATCH SCORE: {match_score}/100
                JOB: {job_data.get('title', 'Unknown')} at {job_data.get('company', 'Unknown')}
                DESCRIPTION: {job_data.get('description', '')[:1000]}
                CAREER GOALS: {career_goals or ['career growth']}
                
                Consider:
                - Match score threshold (>60 usually worth applying)
                - Career alignment
                - Application effort vs probability of success
                
                Respond with:
                1. Decision: APPLY / SKIP / TAILOR_FIRST
                2. Confidence: HIGH / MEDIUM / LOW
                3. Reasoning: Brief explanation
                """,
                expected_output="Decision with confidence level and reasoning",
                agent=self.get_decision_agent()
            )
            
            crew = Crew(
                agents=[self.get_decision_agent()],
                tasks=[decision_task],
                process=Process.sequential,
                verbose=False
            )
            
            result = crew.kickoff()
            
            # Parse result
            result_text = str(result).upper()
            decision = "APPLY" if "APPLY" in result_text and "SKIP" not in result_text else "SKIP"
            
            return {
                "decision": decision,
                "analysis": str(result),
                "match_score": match_score
            }
            
        except Exception as e:
            logger.error(f"Decision agent failed: {e}")
            return self._fallback_decision(match_score, job_data)

    def _fallback_analysis(self, resume_data: dict, job_description: str) -> dict:
        """Simple fallback when LLM is not available"""
        skills = resume_data.get('skills', [])
        skills_lower = [s.lower() for s in skills]
        job_lower = job_description.lower()
        
        matched = [s for s in skills if s.lower() in job_lower]
        
        return {
            "status": "fallback",
            "matched_skills": matched,
            "total_skills": len(skills),
            "match_ratio": len(matched) / len(skills) if skills else 0,
            "recommendation": "Apply" if len(matched) >= 3 else "Review job requirements"
        }

    def _fallback_cover_letter(self, resume_data: dict, job_data: dict) -> str:
        """Simple fallback cover letter template"""
        name = resume_data.get('name', 'Applicant')
        title = job_data.get('title', 'the position')
        company = job_data.get('company', 'your company')
        skills = resume_data.get('skills', [])[:5]
        
        return f"""Dear Hiring Manager,

I am excited to apply for the {title} position at {company}. With my background in {', '.join(skills[:3]) if skills else 'software development'}, I am confident I can contribute effectively to your team.

My experience includes {', '.join(skills) if skills else 'various technical skills'}, which align well with the requirements of this role. I am passionate about delivering high-quality work and continuously learning new technologies.

I would welcome the opportunity to discuss how my skills and experience can benefit {company}. Thank you for considering my application.

Best regards,
{name}"""

    def _fallback_decision(self, match_score: int, job_data: dict) -> dict:
        """Simple fallback decision logic"""
        if match_score >= 70:
            decision = "APPLY"
            reasoning = "Strong match score indicates good alignment"
        elif match_score >= 50:
            decision = "TAILOR_FIRST"
            reasoning = "Moderate match - consider tailoring resume to job requirements"
        else:
            decision = "SKIP"
            reasoning = "Low match score - focus on better-aligned opportunities"
        
        return {
            "decision": decision,
            "reasoning": reasoning,
            "match_score": match_score,
            "status": "fallback"
        }
