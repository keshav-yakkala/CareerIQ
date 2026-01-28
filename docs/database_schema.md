# Database Schema Design

## PostgreSQL (Relational Data)
Used for structured data: Users, Jobs, Applications, Submissions.

### Users Table
- `id`: UUID (PK)
- `email`: String (Unique)
- `hashed_password`: String
- `is_active`: Boolean
- `created_at`: Timestamp

### Jobs Table
- `id`: UUID (PK)
- `external_id`: String (Unique source ID)
- `title`: String
- `company`: String
- `location`: String
- `description`: Text
- `salary_range`: String
- `source_url`: String
- `technologies`: JSONB (List of tags)
- `ats_match_score`: Float
- `status`: Enum (NEW, SCRAPED, MATCHED, APPLIED, REJECTED)
- `created_at`: Timestamp

### Applications Table
- `id`: UUID (PK)
- `user_id`: UUID (FK)
- `job_id`: UUID (FK)
- `resume_version_id`: UUID (FK)
- `status`: Enum (DRAFT, PENDING, SUBMITTED, INTERVIEW, REJECTED, OFFER)
- `cover_letter`: Text
- `submission_data`: JSONB (Answers to screening questions)
- `applied_at`: Timestamp

---

## MongoDB (Unstructured & Agent Logs)
Used for XAI logs, agent debate history, and raw scraping data.

### Agent Logs Collection
- `application_id`: UUID
- `agent_name`: String
- `action`: String
- `thought_process`: String
- `decision`: String
- `confidence_score`: Float
- `timestamp`: Date

### Digital Career Twin (State)
- `user_id`: UUID
- `summary`: String
- `skills`: List
- `experiences`: List
- `long_term_goals`: List
- `rejection_analysis`: Map (Learnings from rejections)

---

## Vector Store (FAISS/Pinecone)
Used for semantic search and matching.

### Embeddings
- `job_embeddings`: Vectorized job descriptions.
- `resume_embeddings`: Vectorized resume versions.
