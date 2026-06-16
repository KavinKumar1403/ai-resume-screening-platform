import requests
import time
import os

API_URL = "http://localhost:8000"

def wait_for_api():
    while True:
        try:
            res = requests.get(f"{API_URL}/health")
            if res.status_code == 200:
                print("API is ready.")
                break
        except Exception:
            pass
        print("Waiting for API...")
        time.sleep(2)

def main():
    wait_for_api()

    # Create Job
    job_data = {
        "title": "Senior Python Backend Engineer",
        "description": "We are looking for a Senior Backend Engineer to build robust AI applications. Required skills: Python, FastAPI, SQLAlchemy, PostgreSQL, LangChain, Celery, and Docker. At least 4 years of experience required."
    }
    
    print("Creating Job...")
    res = requests.post(f"{API_URL}/api/jobs/", json=job_data)
    job = res.json()
    job_id = job["id"]
    print(f"Created Job ID: {job_id}")
    
    time.sleep(5) # Wait for celery to extract keywords
    job_res = requests.get(f"{API_URL}/api/jobs/{job_id}")
    print(f"Job Details (After AI): {job_res.json()}")

    # Create dummy resume text
    resume_text = """
    Jane Doe
    Senior Backend Developer
    
    Experience:
    - 5 years of experience building Python backend services.
    - Expert in FastAPI, Django, and SQLAlchemy.
    - Strong background in PostgreSQL, Docker, and Kubernetes.
    - Recent projects include building an LLM wrapper using LangChain and OpenAI.
    
    Education:
    - B.S. Computer Science, University of Technology
    """
    
    resume_path = "test_resume.txt"
    with open(resume_path, "w") as f:
        f.write(resume_text)
    
    print("Uploading Resume...")
    with open(resume_path, "rb") as f:
        res = requests.post(
            f"{API_URL}/api/resumes/",
            data={"job_id": job_id, "candidate_name": "Jane Doe"},
            files={"file": ("test_resume.txt", f, "text/plain")}
        )
    resume = res.json()
    resume_id = resume["id"]
    print(f"Uploaded Resume ID: {resume_id}")
    
    print("Waiting for AI processing...")
    time.sleep(15) # Wait for celery to parse, score, and generate interview questions
    
    resume_res = requests.get(f"{API_URL}/api/resumes/{resume_id}")
    print(f"Resume Details (After AI): {resume_res.json()}")

if __name__ == "__main__":
    main()
