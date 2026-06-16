from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.api.routers import jobs, resumes, auth, admin
from app.core.initial_data import create_default_roles_and_users
from app.core.config import settings

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="API for the AI Resume Screening & Interview Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    if settings.CREATE_TEST_USERS:
        create_default_roles_and_users()

@app.get("/health")
def health_check():
    return {"status": "healthy"}

app.include_router(auth, prefix="/auth", tags=["auth"])
app.include_router(jobs, prefix="/api/jobs", tags=["jobs"])
app.include_router(resumes, prefix="/api/resumes", tags=["resumes"])
app.include_router(admin, prefix="/api/admin", tags=["admin"])
