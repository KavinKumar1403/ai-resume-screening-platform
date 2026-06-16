from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Job
from app.schemas import JobCreate, JobOut
from app.worker.tasks import parse_job_description
from app.core.security import get_current_active_user, require_roles

router = APIRouter(dependencies=[Depends(get_current_active_user)])

@router.post("/", response_model=JobOut, dependencies=[Depends(require_roles("Admin", "Recruiter"))])
def create_job(job_in: JobCreate, db: Session = Depends(get_db)):
    db_job = Job(title=job_in.title, description=job_in.description)
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    
    # Trigger async task to extract keywords
    parse_job_description.delay(db_job.id)
    
    return db_job

@router.get("/", response_model=list[JobOut])
def get_jobs(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Job).offset(skip).limit(limit).all()

@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.put("/{job_id}", response_model=JobOut, dependencies=[Depends(require_roles("Admin", "Recruiter"))])
def update_job(job_id: int, job_in: JobCreate, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.title = job_in.title
    job.description = job_in.description
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

@router.delete("/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return {"detail": "Job deleted"}
