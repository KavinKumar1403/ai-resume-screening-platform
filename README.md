# AI Resume Screening & Interview Platform (Aura ATS)

A production-ready monorepo for an AI-powered applicant tracking and screening system.

## 🚀 Features
- **Resume Parsing:** Extracts structured data (skills, experience, education) from PDF/DOCX using LangChain and OpenAI.
- **Job Description Analysis:** Extracts ATS keywords and requirements.
- **AI Scoring:** Calculates candidate-job match scores and ranks candidates.
- **Interview Generation:** Generates tailored technical and behavioral questions.
- **Premium UI:** Built with Next.js and Tailwind, featuring a stunning modern interface.

## 📁 Architecture
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS.
- **Backend:** FastAPI, SQLAlchemy, Pydantic.
- **Database:** PostgreSQL.
- **Background Processing:** Celery + Redis.
- **AI Layer:** LangChain + OpenAI `gpt-4o`.
- **Deployment:** Docker & Docker Compose.

## 🛠️ Quickstart

### Prerequisites
- Docker and Docker Compose
- Node.js 20+ (for local frontend dev)
- Python 3.11+ (for local backend dev)
- OpenAI API Key

### Running with Docker Compose

1. Clone the repository and navigate to the project root.
2. Set your OpenAI API key in the `docker-compose.yml` or your `.env` file.
3. Run the complete stack:
   ```bash
   docker-compose up --build
   ```

4. **Access the Application:**
   - Frontend: [http://localhost:3000](http://localhost:3000)
   - Backend API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## 🏗️ Project Structure
```text
ai-resume-screener/
├── backend/                  # FastAPI Backend
│   ├── app/
│   │   ├── api/              # REST Endpoints
│   │   ├── core/             # Config, DB, Security
│   │   ├── models/           # SQLAlchemy Models
│   │   ├── schemas/          # Pydantic Models
│   │   ├── services/         # LangChain AI Services
│   │   └── worker/           # Celery Tasks
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # Next.js Frontend
│   ├── src/
│   │   ├── app/              # Pages & Layouts
│   │   └── components/       # UI Components
│   └── Dockerfile
└── docker-compose.yml        # Full Stack Orchestration
```

## 🧠 AI Integration Highlights
- Uses `ChatOpenAI` and `PromptTemplate` to intelligently match candidates.
- Asynchronous processing with Celery prevents long-running AI requests from blocking the API.

## 📜 Next Steps
1. Add full JWT authentication flows.
2. Complete the PostgreSQL migrations (`alembic`).
3. Add S3 bucket configuration for resume uploads.
