# API Key Configuration

To get the system fully operational with LLMs, create a `.env` file in the root directory:

```env
# Google Gemini API Key (Required for Career Agents)
GOOGLE_API_KEY=your_gemini_api_key_here

# OpenAI API Key (Optional, if using OpenAI models)
OPENAI_API_KEY=your_openai_api_key_here

# Database URLs
POSTGRES_URL=postgresql://user:password@localhost:5432/career_db
MONGODB_URL=mongodb://localhost:27017
REDIS_URL=redis://localhost:6379
```

### Local LLM Alternative
If you prefer to run locally using **Ollama**:
1. Install Ollama from [ollama.com](https://ollama.com).
2. Run `ollama run llama3`.
3. Update `backend/agents/agent_factory.py` to use `ChatOllama` instead of `ChatGoogleGenerativeAI`.
