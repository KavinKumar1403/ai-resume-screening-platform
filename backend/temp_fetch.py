import json, urllib.request
headers = {'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJxYXRlc3RlcisxNzgxNjEzOTk1MjUwQGV4YW1wbGUuY29tIiwicm9sZSI6IlJlY3J1aXRlciIsImV4cCI6MTc4MTYxNTc5Nn0.j3wg71cycoLeKEnT0XFg6lQ-U1ErfUkcW0o3YkDut-g'}
ids = [21,22,23,24]
out = []
for id in ids:
    req = urllib.request.Request(f'http://localhost:8000/api/resumes/{id}', headers=headers)
    with urllib.request.urlopen(req) as res:
        out.append({'id': id, 'status': res.status, 'body': json.loads(res.read().decode())})
with open('backend/verification_api_responses.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print('saved backend/verification_api_responses.json')
