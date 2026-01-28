# System Architecture: Cognitive Career Intelligence

## High-Level Diagram
```mermaid
graph LR
    User([User]) <--> Dashboard[Next.js Dashboard]
    Dashboard <--> Backend[FastAPI Backend]
    
    subgraph AI Brain
        Backend --> Crew[CrewAI Orchestrator]
        Crew --> RA[Resume Agent]
        Crew --> JA[Job Agent]
        Crew --> SA[Strategy Agent]
    end
    
    subgraph Automation
        Backend --> Playwright[Playwright + extra-stealth]
        Playwright --> Portals[LinkedIn / Naukri / Internshala]
    end
    
    subgraph Persistence
        Backend --> Postgres[(PostgreSQL)]
        Backend --> Mongo[(MongoDB)]
        Backend --> FAISS[(FAISS Vector Store)]
    end
```

## Component Breakdown

### 1. Multi-Agent Layer (CrewAI + LangGraph)
Uses specialized LLM personas (Resume Specialist, Market Analyst) who "debate" the value of a job before recommending it.

### 2. Knowledge Layer
- **Digital Career Twin**: A persistent state of the user's skills and history.
- **Semantic Engine**: Uses `all-MiniLM-L6-v2` for high-precision text embeddings.

### 3. Automation Layer (Stealth 2.0)
Advanced browser management using **Firefox** (via `playwright-extra`) and `puppeteer-extra-plugin-stealth`. This layer handles:
- **Bot Detection Bypassing**: Masking browser fingerprints to avoid Akamai/WAF "Access Denied" errors.
- **Dynamic Exploration**: Identifying "Apply" buttons and form fields across varied job portals.
- **Human-in-the-Loop**: Safe execution pattern that prepares applications for final submission.
