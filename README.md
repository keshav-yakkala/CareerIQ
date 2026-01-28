# AI Career Intelligence System

An autonomous, multi-agent platform for intelligent job discovery, matching, and automated applications. This system leverages advanced LLMs and specialized browser automation to streamline the job hunt process.

## 🚀 Key Features

- **Multi-Platform Discovery**: Automated scanning across **LinkedIn, Naukri, Indeed, Internshala, and Foundit**.
- **Stealth Automation**: Advanced browser fingerprint masking using **Firefox + Playwright-Extra + Stealth Plugins** to bypass Akamai/WAF bot detection.
- **AI Job Matching**: In-depth analysis of job descriptions vs. resume skills with **ATS Simulation & Logic** (via Google Gemini).
- **Auto-Apply Engine**: Intelligent form-filler that prepares applications by navigating portals and uploading resumes.
- **XAI Dashboard**: Real-time agent logs and match explanations for full transparency.

## 🛠️ Tech Stack

- **Frontend**: Next.js, Tailwind CSS, Recharts.
- **Backend**: FastAPI, Python, CrewAI, LangChain.
- **Automation**: Playwright, Node.js (Stealth mode enabled).
- **AI Models**: Google Gemini (via `gemini-flash-latest`).

## ⚡ Quick Start

### 1. Setup Environment
Create a `.env` file in the root directory:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 2. Launch Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 3. Setup Automation
```bash
cd automation/playwright
npm install
npx playwright install firefox
```

### 4. Launch Frontend
```bash
cd frontend
npm install
npm run dev
```

## 🔍 Technical Highlights

### Bypassing Bot Detection
The system successfully handles "Access Denied" errors from platforms like Naukri by:
1. Using **Firefox** instead of Chromium.
2. Integrating `puppeteer-extra-plugin-stealth`.
3. Overriding browser fingerprints and using realistic HTTP headers.

### Real-Time AI Agents
The system orchestrates specialized agents:
- **Resume Agent**: High-precision skill extraction.
- **Matching Agent**: Simulates ATS logic and provides logical justifications.
- **Automation Agent**: Navigates complex job portals dynamically.

---
*Developed for intelligent software engineering job discovery.*
