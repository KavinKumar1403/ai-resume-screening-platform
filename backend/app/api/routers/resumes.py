from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Resume, Job
from app.schemas import ResumeOut
from app.worker.tasks import parse_resume_and_score
from app.core.security import get_current_active_user, require_roles
import shutil
import os
import uuid

router = APIRouter(dependencies=[Depends(get_current_active_user)])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/", response_model=ResumeOut, dependencies=[Depends(require_roles("Admin", "Recruiter", "Hiring Manager"))])
def upload_resume(
    job_id: int = Form(...),
    candidate_name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    unique_filename = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    db_resume = Resume(
        job_id=job_id,
        candidate_name=candidate_name,
        file_path=file_path
    )
    db.add(db_resume)
    db.commit()
    db.refresh(db_resume)
    
    parse_resume_and_score.delay(db_resume.id)
    
    return db_resume

@router.get("/", response_model=list[ResumeOut])
def get_resumes(job_id: int = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(Resume)
    if job_id:
        query = query.filter(Resume.job_id == job_id)
    return query.offset(skip).limit(limit).all()

@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume
