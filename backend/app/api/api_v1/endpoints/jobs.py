from fastapi import APIRouter, Body, HTTPException
from ai_modules.embedding_engine import EmbeddingEngine
from ai_modules.ats_simulator import ATS_Simulator
from agents.agent_factory import CareerAgentSystem
from typing import Dict, Any, Optional
import subprocess
import json
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()
embedding_engine = EmbeddingEngine()
ats_simulator = ATS_Simulator()
agent_system = CareerAgentSystem()

@router.post("/discover")
async def discover_jobs(criteria: Dict[str, Any] = Body(...)):
    """
    Discover jobs from various platforms based on search criteria.
    Uses Playwright automation to scrape job listings.
    """
    query = criteria.get('query')
    # Ensure resume_data is always a dict (handles case where key exists but value is None)
    resume_data = criteria.get('resume_data') or {}
    logger.info(f"DEBUG: resume_data type={type(resume_data)}, value={resume_data}")
    
    # Ensure resume_skills is always a list, never None
    resume_skills = (resume_data.get('skills') if isinstance(resume_data, dict) else None) or []
    logger.info(f"DEBUG: resume_skills type={type(resume_skills)}, count={len(resume_skills) if resume_skills else 0}")
    
    # Logic to generate related job roles based on skills
    try:
        is_ai_heavy = any(skill.lower() in ['ai', 'ml', 'machine learning', 'deep learning', 'neural networks', 'computer vision', 'nlp', 'pytorch', 'tensorflow'] for skill in resume_skills if skill)
    except TypeError as e:
        logger.error(f"DEBUG: TypeError in is_ai_heavy check: {e}, resume_skills={resume_skills}")
        is_ai_heavy = False
    
    if not query:
        if is_ai_heavy:
            query = "AI Engineer, Machine Learning Engineer"
        elif resume_skills:
            query = f"{', '.join(resume_skills[:3])} Developer"
        else:
            query = "Software Engineer"
    
    # If the user provided a query but is AI heavy, maybe append/prioritize AI
    if is_ai_heavy and "ai" not in query.lower() and "machine learning" not in query.lower():
        query = f"{query}, AI/ML Developer"

    location = criteria.get('location', 'Remote')
    platforms = criteria.get('platforms', ['LinkedIn'])
    platforms_str = ",".join(platforms)
    
    # Execute Playwright discovery script
    try:
        cwd = os.path.abspath(os.path.join(os.getcwd(), ".."))
        script_path = os.path.join("automation", "playwright", "job_discovery_cli.js")
        
        logger.info(f"Discovering jobs: query='{query}', location='{location}', platforms={platforms}")
        
        process = subprocess.Popen(
            ["node", script_path, query, location, platforms_str],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'  # Handle encoding errors gracefully
        )
        stdout, stderr = process.communicate()
        
        # Ensure stdout is not None before checking
        stdout = stdout or ""
        stderr = stderr or ""
        
        if process.returncode != 0:
            return {"status": "error", "message": f"Discovery execution failed: {stderr}"}
            
        # Extract JSON from stdout
        if "RESULTS_START" in stdout:
            json_str = stdout.split("RESULTS_START")[1].split("RESULTS_END")[0].strip()
            jobs = json.loads(json_str)
            return {
                "status": "success",
                "count": len(jobs),
                "jobs": jobs
            }
        
        return {"status": "error", "message": "No results found in discovery output."}
        
    except Exception as e:
        logger.error(f"Job discovery failed: {e}")
        return {"status": "error", "message": str(e)}

@router.post("/match")
async def match_job(
    job_data: Dict[str, Any] = Body(..., embed=True),
    resume_text: str = Body(..., embed=True),
    resume_skills: Optional[list] = Body(None, embed=True)
):
    """
    Match a job with a resume using multiple scoring methods.
    Returns comprehensive match analysis with explanations.
    """
    job_description = job_data.get("description", "")
    
    if not job_description or len(job_description) < 20:
        raise HTTPException(status_code=400, detail="Job description is required and must be meaningful")
    
    if not resume_text or len(resume_text) < 50:
        raise HTTPException(status_code=400, detail="Resume text is required and must be meaningful")
    
    logger.info("Computing comprehensive job match...")
    
    # 1. Comprehensive Embedding-based Match
    embedding_result = embedding_engine.compute_comprehensive_match(resume_text, job_description)
    
    # 2. ATS Simulation (with AI or fallback)
    ats_result = await ats_simulator.simulate(resume_text, job_description)
    
    # 3. Combined Final Score (weighted average)
    embedding_score = embedding_result['score']
    ats_score = ats_result.get('score', 50)
    
    # Weight ATS slightly higher as it's more comprehensive
    final_score = round(embedding_score * 0.40 + ats_score * 0.60)
    
    # 4. Strategic Recommendation
    if final_score >= 80:
        recommendation = "🎯 High Priority: Excellent match! Apply immediately."
    elif final_score >= 65:
        recommendation = "✅ Recommended: Good match. Consider tailoring resume for best results."
    elif final_score >= 50:
        recommendation = "⚠️ Moderate Match: Apply if interested, but strengthen relevant skills."
    else:
        recommendation = "❌ Low Match: Consider focusing on better-matched opportunities."
    
    # Combine explanations
    all_explanations = []
    all_explanations.extend(embedding_result.get('explanations', []))
    all_explanations.extend(ats_result.get('explanations', []))
    
    return {
        "match_score": final_score,
        "breakdown": {
            "embedding_analysis": embedding_result['breakdown'],
            "ats_simulation": ats_result.get('breakdown', {}),
            "embedding_score": embedding_score,
            "ats_score": ats_score
        },
        "matched_skills": ats_result.get('matched_skills', []),
        "missing_skills": ats_result.get('missing_skills', []),
        "improvements": ats_result.get('improvements', []),
        "explanations": all_explanations[:8],
        "ats_compatibility": ats_result.get('ats_compatibility', 'unknown'),
        "strategic_recommendation": recommendation
    }

@router.post("/apply")
async def apply_to_job(application_data: Dict[str, Any] = Body(...)):
    """
    Trigger auto-apply automation for a job.
    Opens a visible browser to apply on behalf of the user.
    Sends email notification on success/failure.
    """
    job_url = application_data.get("url")
    resume_filename = application_data.get("resume_path")
    email = application_data.get("email")
    explanation = application_data.get("explanation", "I am highly interested in this role and confident my skills align well with the requirements.")
    
    if not job_url:
        raise HTTPException(status_code=400, detail="Job URL is required")
    
    logger.info(f"Starting auto-apply for: {job_url}")
    
    try:
        root_dir = os.path.abspath(os.path.join(os.getcwd(), ".."))
        script_path = os.path.join("automation", "playwright", "auto_apply_cli.js")
        
        # Determine resume path
        if resume_filename:
            resume_path = os.path.join(os.getcwd(), "data", "resumes", resume_filename)
        else:
            # Look for any PDF in the resumes folder
            resumes_dir = os.path.join(os.getcwd(), "data", "resumes")
            if os.path.exists(resumes_dir):
                pdfs = [f for f in os.listdir(resumes_dir) if f.endswith('.pdf')]
                if pdfs:
                    resume_path = os.path.join(resumes_dir, pdfs[0])
                else:
                    raise HTTPException(status_code=400, detail="No resume found. Please upload a resume first.")
            else:
                raise HTTPException(status_code=400, detail="No resumes available")

        if not os.path.exists(resume_path):
            raise HTTPException(status_code=404, detail=f"Resume file not found: {resume_path}")

        logger.info(f"Using resume: {resume_path}")
        
        # Trigger automation with visible browser
        args = ["node", script_path, job_url, resume_path, explanation]
        if email:
            args.append(email)

        process = subprocess.Popen(
            args,
            cwd=root_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = process.communicate()
        
        logger.info(f"Auto-apply stdout: {stdout[:500]}...")
        
        if "APPLY_SUCCESS" in stdout:
            return {
                "status": "success",
                "message": f"Successfully applied to {job_url}",
                "details": "The automation agent navigated the portal and submitted your application. Check your email for confirmation.",
                "log": stdout[-1000:] if len(stdout) > 1000 else stdout
            }
        else:
            return {
                "status": "partial", 
                "message": "Application initiated but may need manual completion",
                "details": "The browser automation prepared the application. Please check the screenshots or apply manually.",
                "log": (stderr or stdout)[-1000:]
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auto-apply failed: {e}")
        return {
            "status": "error", 
            "message": str(e),
            "details": "An error occurred during automation. Please try applying manually."
        }

@router.get("/match/test")
async def test_match():
    """Quick test endpoint for the matching system"""
    test_resume = """
    John Doe - Software Engineer
    Skills: Python, JavaScript, React, Node.js, Machine Learning, TensorFlow, AWS, Docker
    Experience: 3 years at Tech Company building web applications and ML models
    Education: B.Tech in Computer Science
    """
    
    test_job = """
    We are looking for a Full Stack Developer with experience in:
    - Python and JavaScript
    - React and Node.js
    - Machine Learning basics
    - Cloud services (AWS preferred)
    Requirements: 2+ years experience, BS in Computer Science
    """
    
    result = embedding_engine.compute_comprehensive_match(test_resume, test_job)
    return {
        "test": "Match scoring test",
        "result": result
    }
