import json
import logging
import re

import google.generativeai as genai
import pdfplumber
from app.core.config import settings

logger = logging.getLogger("ai_service")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.FileHandler("gemini_requests.log")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)

SKILL_BANK = [
    "Python", "FastAPI", "SQLAlchemy", "PostgreSQL", "Docker", "Celery", "Kubernetes",
    "Redis", "REST", "API", "AWS", "GCP", "Git", "Java", "JavaScript", "TypeScript",
    "React", "Node", "Django", "Flask", "NLP", "Machine Learning", "Data Engineering",
]


def normalize_list(values):
    return [str(v).strip() for v in values if v and str(v).strip()]


def extract_skills_from_text(text: str) -> list:
    found = []
    for skill in SKILL_BANK:
        if re.search(rf"\b{re.escape(skill)}\b", text, flags=re.I):
            found.append(skill)
    return sorted(set(found), key=str.lower)


def estimate_years_from_text(text: str) -> int:
    if not text:
        return 0
    patterns = [r"(\d+)\+?\s*(?:years|yrs?)", r"over\s+(\d+)\s*(?:years|yrs?)", r"(\d+)-year"]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.I)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                continue
    return 0


def call_gemini(prompt: str, model: str = "gemini-2.5-pro", temperature: float = 0.0, max_output_tokens: int = 1024) -> str:
    api_key = settings.GEMINI_API_KEY or settings.OPENAI_API_KEY
    logger.info("Calling Gemini with model=%s, temperature=%s, max_tokens=%s, api_key_present=%s",
                model, temperature, max_output_tokens, bool(api_key))
    if not api_key:
        raise RuntimeError("Gemini API key is required for live AI scoring")

    if not settings.GEMINI_API_KEY:
        logger.warning("Using OPENAI_API_KEY as a fallback for Gemini API calls. This may fail if the key is not valid for Gemini.")

    try:
        genai.configure(api_key=api_key)
        model_name = f"models/{model}"
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        logger.info("Gemini library request model=%s generation_config=%s", model_name, generation_config)
        model_client = genai.GenerativeModel(model_name)
        response = model_client.generate_content(prompt, generation_config=generation_config)

        if hasattr(response, "text") and response.text:
            content = response.text.strip()
        elif getattr(response, "candidates", None):
            candidate = response.candidates[0]
            content = getattr(candidate, "content", None) or getattr(candidate, "text", "")
            content = str(content).strip()
        else:
            content = ""

        logger.info("Gemini response content length=%s", len(content))
        if not content:
            raise RuntimeError("Gemini returned no generated text")
        return content
    except Exception as exc:
        logger.error("Gemini library call failed: %s", exc, exc_info=True)
        raise RuntimeError(f"Gemini request failed: {exc}") from exc


def parse_json_from_text(raw: str) -> dict:
    logger.info("Parsing JSON from raw text length=%s", len(raw))
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            snippet = raw[start:end + 1]
            logger.info("Attempting JSON parse on snippet: %s", snippet[:1000])
            try:
                return json.loads(snippet)
            except json.JSONDecodeError:
                logger.error("JSON parse failed for extracted snippet")
    logger.warning("Unable to parse JSON from raw text")
    return {}


def parse_file(file_path: str) -> str:
    text = ""
    ext = file_path.lower().split('.')[-1]
    logger.info("Parsing resume file %s with extension %s", file_path, ext)
    try:
        if ext == 'pdf':
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        elif ext == 'docx':
            import docx
            doc = docx.Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
        else:
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
        logger.info("Parsed text length=%s from %s", len(text), file_path)
    except Exception as e:
        logger.error("Error reading file %s: %s", file_path, e)
    return text


def fallback_job_requirements(description: str) -> dict:
    keywords = extract_skills_from_text(description)
    return {
        "keywords": normalize_list(keywords),
        "years_experience": estimate_years_from_text(description),
    }


def fallback_resume_details(resume_text: str) -> dict:
    skills = extract_skills_from_text(resume_text)
    return {
        "skills": normalize_list(skills),
        "years_experience": estimate_years_from_text(resume_text),
    }


def fallback_score_candidate(resume_text: str, resume_skills: list, job_desc: str, job_keywords: list) -> dict:
    resume_skills = normalize_list(resume_skills)
    job_keywords = normalize_list(job_keywords)
    matched_skills = sum(1 for kw in job_keywords if any(re.search(rf"\b{re.escape(kw)}\b", skill, flags=re.I) for skill in resume_skills))
    match_ratio = matched_skills / max(1, len(job_keywords)) if job_keywords else min(1.0, len(resume_skills) / 5)
    required_years = estimate_years_from_text(job_desc)
    experience_years = estimate_years_from_text(resume_text)
    experience_bonus = max(0, min(30, (experience_years - required_years) * 5)) if required_years > 0 else min(30, experience_years * 3)
    score = round(min(100, match_ratio * 70 + experience_bonus), 1)
    recommendation = "Strong Hire" if score >= 80 else "Consider" if score >= 55 else "Needs Review"
    strengths = [f"Experience with {skill}" for skill in resume_skills[:3]]
    weaknesses = []
    if job_keywords:
        missing = [kw for kw in job_keywords if not any(re.search(rf"\b{re.escape(kw)}\b", skill, flags=re.I) for skill in resume_skills)]
        weaknesses.extend([f"Limited evidence of {kw}" for kw in missing[:3]])
    if required_years and experience_years < required_years:
        weaknesses.append(f"Less than {required_years} years of experience")
    return {
        "score": float(score),
        "recommendation": recommendation,
        "strengths": strengths or ["Candidate shows relevant skills."],
        "weaknesses": weaknesses or ["More detail on specific technologies would help."],
    }


def fallback_generate_interview_questions(job_title: str, candidate_skills: list, resume_text: str) -> list:
    skill_list = normalize_list(candidate_skills)
    base_title = job_title or "candidate"
    questions = []
    if skill_list:
        for skill in skill_list[:3]:
            questions.append(f"Describe a project where you used {skill} effectively for a {base_title} role.")
    else:
        questions.append(f"Tell me about your background related to {base_title}.")
    questions.append(f"How would you solve a backend performance problem in a {base_title} application?")
    questions.append(f"Describe how you collaborate with product and engineering teams when requirements change.")
    questions.append(f"Give an example of a time you handled a difficult technical challenge under deadline.")
    questions.append(f"What is your process for learning new backend tools or frameworks?")
    return questions[:5]


def extract_job_requirements(description: str):
    prompt = (
        "Extract ATS keywords, required skills, and required years of experience from this job description. "
        "Return JSON strictly in this format: {\"keywords\": [\"skill1\", \"skill2\"], \"years_experience\": 0}.\n\n"
        f"Job Description:\n{description}\n"
    )
    logger.info("Generating job requirement prompt for description length=%s", len(description))
    try:
        raw = call_gemini(prompt, temperature=0.2)
        result = parse_json_from_text(raw)
    except RuntimeError as exc:
        logger.warning("AI job requirement extraction failed, using fallback: %s", exc)
        return fallback_job_requirements(description)
    logger.info("Extracted job requirements: %s", result)
    return {
        "keywords": result.get("keywords", []),
        "years_experience": int(result.get("years_experience", 0)),
    }


def extract_resume_details(resume_text: str):
    prompt = (
        "Extract the candidate's skills and total years of experience from this resume text. "
        "Return JSON strictly in this format: {\"skills\": [\"skill1\", \"skill2\"], \"years_experience\": 0}.\n\n"
        f"Resume Text:\n{resume_text}\n"
    )
    logger.info("Generating resume detail prompt for text length=%s", len(resume_text))
    try:
        raw = call_gemini(prompt, temperature=0.2)
        result = parse_json_from_text(raw)
    except RuntimeError as exc:
        logger.warning("AI resume detail extraction failed, using fallback: %s", exc)
        return fallback_resume_details(resume_text)
    logger.info("Extracted resume details: %s", result)
    return {
        "skills": result.get("skills", []),
        "years_experience": int(result.get("years_experience", 0)),
    }


def score_candidate(resume_text: str, resume_skills: list, job_desc: str, job_keywords: list):
    prompt = (
        "Compare the candidate's resume against the job description and job keywords. "
        "Provide a match score from 0 to 100, a recommendation, strengths, and weaknesses. "
        "Return JSON strictly in this format: {\"score\": 0.0, \"recommendation\": \"string\", \"strengths\": [\"string\"], \"weaknesses\": [\"string\"]}.\n\n"
        f"Job Description:\n{job_desc}\n\n"
        f"Job Keywords: {', '.join(job_keywords)}\n\n"
        f"Resume Skills: {', '.join(resume_skills)}\n\n"
        f"Resume Text:\n{resume_text}\n"
    )
    logger.info("Generating scoring prompt, resume skills=%s, job keywords=%s", resume_skills, job_keywords)
    try:
        raw = call_gemini(prompt, temperature=0.2)
        result = parse_json_from_text(raw)
        score = float(result.get("score", 0.0))
        recommendation = result.get("recommendation", "Consider")
        strengths = result.get("strengths", [])
        weaknesses = result.get("weaknesses", [])
    except RuntimeError as exc:
        logger.warning("AI scoring failed, using fallback: %s", exc)
        fallback = fallback_score_candidate(resume_text, resume_skills, job_desc, job_keywords)
        return fallback
    logger.info("Scoring result: %s", result)
    return {
        "score": score,
        "recommendation": recommendation,
        "strengths": strengths,
        "weaknesses": weaknesses,
    }


def generate_interview_questions(job_title: str, candidate_skills: list, resume_text: str):
    prompt = (
        "Generate 3 technical and 2 behavioral interview questions for a candidate applying to a {job_title}. "
        "Base the questions on the candidate's skills and resume context. "
        "Return JSON strictly in this format: {\"questions\": [\"q1\", \"q2\", \"q3\", \"q4\", \"q5\"]}.\n\n"
        f"Job Title: {job_title}\n"
        f"Candidate Skills: {', '.join(candidate_skills)}\n\n"
        f"Resume Text:\n{resume_text}\n"
    )
    logger.info("Generating interview questions prompt for job_title=%s, skills=%s", job_title, candidate_skills)
    try:
        raw = call_gemini(prompt, temperature=0.2)
        result = parse_json_from_text(raw)
        questions = result.get("questions", [])
    except RuntimeError as exc:
        logger.warning("AI interview generation failed, using fallback: %s", exc)
        questions = fallback_generate_interview_questions(job_title, candidate_skills, resume_text)
    logger.info("Generated interview questions result: %s", questions)
    return questions
