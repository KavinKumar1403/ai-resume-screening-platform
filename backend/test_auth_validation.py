import json
import urllib.request
import urllib.error
import urllib.parse

BASE = "http://localhost:8000"


def call(path, data=None, headers=None):
    url = BASE + path
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(path, '->', r.status)
            print(r.read().decode())
    except urllib.error.HTTPError as e:
        print(path, 'ERR', e.code)
        print(e.read().decode())
    except Exception as e:
        print(path, 'EX', e)


if __name__ == '__main__':
    call('/health')
    call('/api/jobs/')
    print('--- login ---')
    form = urllib.parse.urlencode({'username': 'admin@example.com', 'password': 'Password123!'}).encode()
    req = urllib.request.Request(BASE + '/auth/login', data=form, headers={'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode()
            print('login ok', body)
            token = json.loads(body)['access_token']
            call('/api/jobs/', headers={'Authorization': f'Bearer {token}'})
    except Exception as e:
        print('login fail', e)
