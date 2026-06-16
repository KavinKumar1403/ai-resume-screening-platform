import time
import requests
from pathlib import Path

BASE = 'http://localhost:8000'
print('backend', BASE)
print('health', requests.get(f'{BASE}/health').json())

# Login as recruiter
login_data = {'username': 'recruiter@example.com', 'password': 'Recruiter123!'}
resp = requests.post(f'{BASE}/auth/login', data=login_data)
print('login status', resp.status_code, resp.text[:200])
resp.raise_for_status()
json_data = resp.json()
access_token = json_data['access_token']
refresh_token = json_data['refresh_token']
headers = {'Authorization': f'Bearer {access_token}'}
print('access_token length', len(access_token))
# get profile
profile = requests.get(f'{BASE}/auth/me', headers=headers).json()
print('profile', profile)
# create job
job_req = {
    'title': 'Backend Python Engineer',
    'description': 'We are hiring a Python backend engineer experienced with FastAPI, SQLAlchemy, PostgreSQL, and Docker. Must have 5+ years experience and strong coding skills.'
}
job_resp = requests.post(f'{BASE}/api/jobs/', json=job_req, headers=headers)
print('create job', job_resp.status_code, job_resp.text[:300])
job_resp.raise_for_status()
job = job_resp.json()
job_id = job['id']
print('job created', job_id, job)
# upload resume file
resume_path = Path('test_resume.txt')
if not resume_path.exists():
    raise FileNotFoundError(resume_path)
with open(resume_path, 'rb') as f:
    files = {'file': (resume_path.name, f, 'text/plain')}
    data = {'job_id': str(job_id), 'candidate_name': 'John Doe'}
    upload_resp = requests.post(f'{BASE}/api/resumes/', headers=headers, files=files, data=data)
print('upload status', upload_resp.status_code, upload_resp.text[:400])
upload_resp.raise_for_status()
resume = upload_resp.json()
resume_id = resume['id']
print('resume uploaded', resume_id)
# poll resume scoring and job parsing
result = None
for i in range(30):
    time.sleep(2)
    r = requests.get(f'{BASE}/api/resumes/{resume_id}', headers=headers)
    data = r.json()
    print('poll', i, 'match_score', data.get('match_score'), 'recommendation', data.get('recommendation'))
    if data.get('match_score') is not None:
        result = data
        break
if result is None:
    raise RuntimeError('Resume scoring did not complete in time')
# admin status using admin user
admin_login = requests.post(f'{BASE}/auth/login', data={'username': 'admin@example.com', 'password': 'Password123!'})
admin_login.raise_for_status()
admin_token = admin_login.json()['access_token']
admin_headers = {'Authorization': f'Bearer {admin_token}'}
status = requests.get(f'{BASE}/api/admin/status', headers=admin_headers).json()
print('admin status', status)
print('final resume', result)
