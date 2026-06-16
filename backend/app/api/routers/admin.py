from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import User, Role, Job, Resume
from app.schemas import UserOut, UserUpdate, Role as RoleOut, SystemStatus, AIConfig
from app.core.security import get_current_active_user, require_roles
from app.core.config import settings

router = APIRouter(dependencies=[Depends(get_current_active_user)])

@router.get("/users", response_model=list[UserOut], dependencies=[Depends(require_roles("Admin"))])
def get_users(db: Session = Depends(get_db)):
    return db.query(User).all()

@router.put("/users/{user_id}", response_model=UserOut, dependencies=[Depends(require_roles("Admin"))])
def update_user(user_id: int, user_update: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user_update.role:
        role = db.query(Role).filter(Role.name == user_update.role).first()
        if not role:
            raise HTTPException(status_code=400, detail="Invalid role")
        user.role = role
    if user_update.is_active is not None:
        user.is_active = user_update.is_active
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.get("/roles", response_model=list[RoleOut], dependencies=[Depends(require_roles("Admin"))])
def get_roles(db: Session = Depends(get_db)):
    return db.query(Role).all()

@router.get("/status", response_model=SystemStatus, dependencies=[Depends(require_roles("Admin"))])
def system_status(db: Session = Depends(get_db)):
    jobs_count = db.query(Job).count()
    resume_count = db.query(Resume).count()
    pending_count = db.query(Resume).filter(Resume.match_score == None).count()
    scored_count = db.query(Resume).filter(Resume.match_score != None).count()
    return SystemStatus(
        db_connected=True,
        total_jobs=jobs_count,
        total_resumes=resume_count,
        pending_resumes=pending_count,
        scored_resumes=scored_count,
        ai_model=settings.OPENAI_API_KEY and "LLM scoring enabled" or "No AI key configured",
        scoring_enabled=bool(settings.OPENAI_API_KEY or settings.GEMINI_API_KEY),
    )

@router.get("/config", response_model=AIConfig, dependencies=[Depends(require_roles("Admin"))])
def ai_config():
    return AIConfig(
        model_name="Gemini / OpenAI",
        scoring_enabled=bool(settings.OPENAI_API_KEY or settings.GEMINI_API_KEY),
        max_resume_upload_mb=10,
        allowed_file_types=["txt", "pdf", "doc", "docx"],
    )
