from fastapi import APIRouter, UploadFile, File, HTTPException
from ai_modules.resume_parser import ResumeParser
from agents.agent_factory import CareerAgentSystem
import shutil
import os

router = APIRouter()
parser = ResumeParser()
agent_system = CareerAgentSystem()

@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    if not file.filename.endswith(('.pdf', '.docx')):
        raise HTTPException(status_code=400, detail="Invalid file type. Only PDF and DOCX are supported.")
    
    file_path = f"data/resumes/{file.filename}"
    os.makedirs("data/resumes", exist_ok=True)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # 1. Extract Text
    text = ""
    if file.filename.endswith('.pdf'):
        text = parser.extract_text_from_pdf(file_path)
    else:
        text = parser.extract_text_from_docx(file_path)
    
    # 2. Parse into structured JSON using AI
    structured_data = await parser.parse(text)
    
    return {
        "filename": file.filename,
        "message": "Resume uploaded and parsed successfully.",
        "data": structured_data
    }
