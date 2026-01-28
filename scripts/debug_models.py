import os
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

try:
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=api_key)
    print("Testing gemini-1.5-flash...")
    response = llm.invoke("Hello")
    print("Success with gemini-1.5-flash")
except Exception as e:
    print(f"Failed with gemini-1.5-flash: {e}")

try:
    llm = ChatGoogleGenerativeAI(model="gemini-pro", google_api_key=api_key)
    print("\nTesting gemini-pro...")
    response = llm.invoke("Hello")
    print("Success with gemini-pro")
except Exception as e:
    print(f"Failed with gemini-pro: {e}")
