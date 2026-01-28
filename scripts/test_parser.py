import asyncio
import os
import sys
import json

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from ai_modules.resume_parser import ResumeParser
from dotenv import load_dotenv

async def test_parser():
    load_dotenv()
    parser = ResumeParser()
    file_path = 'backend/data/resumes/Keshav_AIML.pdf'
    
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    print(f"Testing parser with: {file_path}")
    text = parser.extract_text_from_pdf(file_path)
    print(f"Extracted {len(text)} characters of text.")
    
    data = await parser.parse(text)
    print("\nParsed Data:")
    print(json.dumps(data, indent=2))
    
    if data.get('skills') and len(data['skills']) > 0:
        print(f"\nSUCCESS: Extracted {len(data['skills'])} skills.")
    else:
        print("\nFAILURE: 0 skills extracted.")

if __name__ == "__main__":
    asyncio.run(test_parser())
