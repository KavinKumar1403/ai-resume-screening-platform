from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
import json

ALLOWED_ROLES = {"Admin", "Recruiter", "Hiring Manager"}

class Token(BaseModel):
    access_token: str
    token_type: str
    refresh_token: str

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: str = "Recruiter"

    @validator("role")
    def validate_role(cls, value: str) -> str:
        if value not in ALLOWED_ROLES:
            raise ValueError("Invalid role")
        return value

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    @validator("role", pre=True, always=True)
    def parse_role(cls, value):
        if hasattr(value, "name"):
            return value.name
        return value

    class Config:
        from_attributes = True

class Role(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None

class SystemStatus(BaseModel):
    db_connected: bool
    total_jobs: int
    total_resumes: int
    pending_resumes: int
    scored_resumes: int
    ai_model: str
    scoring_enabled: bool

class AIConfig(BaseModel):
    model_name: str
    scoring_enabled: bool
    max_resume_upload_mb: int
    allowed_file_types: List[str]

class JobBase(BaseModel):
    title: str
    description: str

class JobCreate(JobBase):
    pass

class JobOut(JobBase):
    id: int
    created_at: datetime
    extracted_keywords: Optional[List[str]] = None
    required_experience_years: Optional[int] = None

    @validator("extracted_keywords", pre=True, always=True)
    def parse_extracted_keywords(cls, value):
        if isinstance(value, str):
            try:
                return json.loads(value) if value else []
            except json.JSONDecodeError:
                return []
        return value

    class Config:
        from_attributes = True

class ResumeBase(BaseModel):
    candidate_name: str
    job_id: int

class ResumeCreate(ResumeBase):
    pass

class ResumeOut(ResumeBase):
    id: int
    created_at: datetime
    skills: Optional[List[str]] = None
    experience_years: Optional[int] = None
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    parsed_text: Optional[str] = None
    match_score: Optional[float] = None
    recommendation: Optional[str] = None
    interview_questions: Optional[List[str]] = None

    @validator("skills", "strengths", "weaknesses", "interview_questions", pre=True, each_item=False)
    def parse_json_lists(cls, value):
        if isinstance(value, str):
            try:
                return json.loads(value) if value else []
            except json.JSONDecodeError:
                return [value]
        return value

    class Config:
        from_attributes = True
