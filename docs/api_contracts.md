# API Contracts (FastAPI)

## Authentication
- `POST /api/v1/auth/register`: User registration.
- `POST /api/v1/auth/login`: JWT login.

## Resume Management
- `POST /api/v1/resumes/upload`: Upload PDF/DOC.
- `GET /api/v1/resumes/versions`: List versioned resumes.
- `GET /api/v1/resumes/{version_id}/optimize`: AI optimization request.

## Job Discovery
- `GET /api/v1/jobs/search`: Search matched jobs.
- `POST /api/v1/jobs/discover`: Trigger scraping agent.

## Applications
- `POST /api/v1/applications/apply`: Trigger auto-apply for a job.
- `GET /api/v1/applications/status`: Track application progress.
- `PATCH /api/v1/applications/{id}/approve`: Human-in-the-loop approval.

## Insights & XAI
- `GET /api/v1/insights/match-analysis/{job_id}`: Decision logs for a match.
- `GET /api/v1/insights/career-roadmap`: Career Planning Agent output.
