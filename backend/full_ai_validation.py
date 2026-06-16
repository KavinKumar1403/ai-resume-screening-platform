import time
import requests
import os

API_URL = os.getenv("AI_API_URL", "http://localhost:8000")
LOGIN = {
    "username": "recruiter@example.com",
    "password": "Recruiter123!",
}

JOBS = [
    {
        "title": "FastAPI Engineer",
        "description": "Seeking an experienced FastAPI engineer who can build production-grade APIs, integrate PostgreSQL, and deliver AI-powered hiring workflows. Must know Python, FastAPI, SQLAlchemy, and Docker.",
    },
    {
        "title": "Java Spring Engineer",
        "description": "Hiring a Senior Java Engineer to build Spring Boot microservices, integrate with enterprise databases, and deploy services to Kubernetes. Required skills include Java, Spring Boot, Hibernate, and REST API design.",
    },
    {
        "title": "ML Engineer",
        "description": "Looking for an ML Engineer with strong Python, model evaluation, feature engineering, and deployment experience. Preferred skills include PyTorch, TensorFlow, data pipelines, and production MLOps.",
    },
]

RESUMES = [
    {
        "candidate_name": "Senior Python Engineer",
        "file_name": "senior_python_engineer.txt",
        "content": "Senior Python Engineer\nExperience: 8 years building backend services with Python, FastAPI, SQLAlchemy, PostgreSQL, Docker, and Celery. Led teams building scalable microservices and AI-driven platforms.\nSkills: Python, FastAPI, SQLAlchemy, PostgreSQL, Docker, Kubernetes, Celery, Git, REST APIs.\n",
    },
    {
        "candidate_name": "Java Backend Engineer",
        "file_name": "java_backend_engineer.txt",
        "content": "Java Backend Engineer\nExperience: 7 years designing and developing Spring Boot applications, REST APIs, Hibernate-based persistence, and enterprise integration.\nSkills: Java, Spring Boot, Hibernate, PostgreSQL, Microservices, REST API, Kubernetes.\n",
    },
    {
        "candidate_name": "Data Scientist",
        "file_name": "data_scientist.txt",
        "content": "Data Scientist\nExperience: 5 years performing statistical modeling, machine learning, data visualization, and production model deployment. Worked with Python, pandas, scikit-learn, TensorFlow, and cloud analytics.\nSkills: Python, Pandas, scikit-learn, TensorFlow, SQL, data analysis, feature engineering.\n",
    },
    {
        "candidate_name": "Fresh Graduate",
        "file_name": "fresh_graduate.txt",
        "content": "Fresh Graduate\nEducation: B.S. in Computer Science. Internship experience building web applications and working with Python and Java. Eager to learn and contribute to backend systems and AI products.\nSkills: Python, Java, SQL, Git, teamwork, problem solving.\n",
    },
]

SESSION = requests.Session()


def wait_for_api(timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            res = SESSION.get(f"{API_URL}/health", timeout=10)
            if res.status_code == 200:
                print("API ready")
                return
        except requests.RequestException:
            pass
        print("Waiting for API...")
        time.sleep(3)
    raise RuntimeError("API did not become ready in time")


def login():
    res = SESSION.post(
        f"{API_URL}/auth/login",
        data={"username": LOGIN["username"], "password": LOGIN["password"]},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=20,
    )
    res.raise_for_status()
    data = res.json()
    token = data["access_token"]
    SESSION.headers.update({"Authorization": f"Bearer {token}"})
    print("Logged in as recruiter@example.com")
    return token


def create_jobs():
    created = []
    for job in JOBS:
        res = SESSION.post(f"{API_URL}/api/jobs/", json=job, timeout=20)
        res.raise_for_status()
        created.append(res.json())
        print("Created job", job["title"])
    return created


def upload_resume(job_id, resume):
    path = os.path.join(os.getcwd(), resume["file_name"])
    with open(path, "w", encoding="utf-8") as f:
        f.write(resume["content"])

    with open(path, "rb") as f:
        res = SESSION.post(
            f"{API_URL}/api/resumes/",
            data={"job_id": job_id, "candidate_name": resume["candidate_name"]},
            files={"file": (resume["file_name"], f, "text/plain")},
            timeout=30,
        )
    res.raise_for_status()
    print(f"Uploaded resume {resume['candidate_name']} for job_id {job_id}")
    return res.json()


def wait_for_resume(resume_id, timeout=180):
    deadline = time.time() + timeout
    while time.time() < deadline:
        res = SESSION.get(f"{API_URL}/api/resumes/{resume_id}", timeout=20)
        if res.status_code == 200:
            data = res.json()
            if data.get("match_score") is not None:
                return data
        time.sleep(5)
    raise RuntimeError(f"Resume {resume_id} did not finish processing in time")


def main():
    wait_for_api()
    login()
    jobs = create_jobs()

    resume_records = []
    for job in jobs:
        for resume in RESUMES:
            saved = upload_resume(job_id=job["id"], resume=resume)
            resume_records.append((job, saved))

    print("Waiting for AI processing for all resumes...")
    matrix = []
    for job, saved in resume_records:
        entry = {
            "job_id": job["id"],
            "job_title": job["title"],
            "candidate": saved["candidate_name"],
            "resume_id": saved["id"],
        }
        scored = wait_for_resume(saved["id"])
        entry.update({
            "score": scored.get("match_score"),
            "recommendation": scored.get("recommendation"),
            "skills": scored.get("skills"),
            "interview_questions": scored.get("interview_questions"),
        })
        matrix.append(entry)
        print("Processed resume", entry)

    print("\n=== Match Matrix ===")
    for row in matrix:
        print(row)


if __name__ == "__main__":
    main()
