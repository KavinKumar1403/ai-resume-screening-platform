import logging
import json

from app.worker.celery_app import celery_app
from app.core.database import SessionLocal
from app.models import Job, Resume
from app.services.ai_service import (
    extract_job_requirements,
    parse_file,
    extract_resume_details,
    score_candidate,
    generate_interview_questions,
)

logger = logging.getLogger("ai_tasks")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler("ai_tasks.log")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)

@celery_app.task(name="app.worker.tasks.parse_job_description")
def parse_job_description(job_id: int):
    db = SessionLocal()
    try:
        logger.info("parse_job_description start job_id=%s", job_id)
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            logger.warning("parse_job_description could not find job %s", job_id)
            return

        logger.info("Job title=%s description_length=%s", job.title, len(job.description or ""))
        extracted = extract_job_requirements(job.description)
        job.extracted_keywords = json.dumps(extracted.get("keywords", []))
        job.required_experience_years = extracted.get("years_experience", 0)
        logger.info("Extracted job keywords=%s years=%s", extracted.get("keywords", []), extracted.get("years_experience", 0))
        db.commit()
        logger.info("parse_job_description committed for job_id=%s", job_id)
    finally:
        db.close()

@celery_app.task(name="app.worker.tasks.parse_resume_and_score")
def parse_resume_and_score(resume_id: int):
    db = SessionLocal()
    try:
        logger.info("parse_resume_and_score start resume_id=%s", resume_id)
        resume = db.query(Resume).filter(Resume.id == resume_id).first()
        if not resume:
            logger.warning("parse_resume_and_score could not find resume %s", resume_id)
            return

        job = resume.job
        if not job:
            logger.warning("parse_resume_and_score resume_id=%s has no job", resume_id)
            return

        logger.info("Resume=%s job_id=%s file_path=%s", resume.candidate_name, resume.job_id, resume.file_path)
        text = parse_file(resume.file_path)
        resume.parsed_text = text
        logger.info("Parsed resume_text length=%s for resume_id=%s", len(text), resume_id)

        details = extract_resume_details(text)
        resume.skills = json.dumps(details.get("skills", []))
        resume.experience_years = details.get("years_experience", 0)
        logger.info("Extracted resume details resume_id=%s skills=%s years=%s", resume_id, details.get("skills", []), details.get("years_experience", 0))

        job_keywords = json.loads(job.extracted_keywords) if job.extracted_keywords else []
        logger.info("Job keywords for scoring resume_id=%s: %s", resume_id, job_keywords)
        score_result = score_candidate(
            resume_text=text,
            resume_skills=details.get("skills", []),
            job_desc=job.description,
            job_keywords=job_keywords,
        )
        resume.match_score = score_result.get("score", 0.0)
        resume.recommendation = score_result.get("recommendation", "Consider")
        resume.strengths = json.dumps(score_result.get("strengths", []))
        resume.weaknesses = json.dumps(score_result.get("weaknesses", []))
        logger.info("Score result resume_id=%s score=%s recommendation=%s strengths=%s weaknesses=%s",
                    resume_id, resume.match_score, resume.recommendation,
                    score_result.get("strengths", []), score_result.get("weaknesses", []))

        questions = generate_interview_questions(job.title, details.get("skills", []), text)
        resume.interview_questions = json.dumps(questions)
        logger.info("Interview questions resume_id=%s questions=%s", resume_id, questions)

        db.commit()
        logger.info("parse_resume_and_score committed resume_id=%s", resume_id)
    finally:
        db.close()
