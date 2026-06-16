from pathlib import Path
for name in ["backend/verification_celery.log", "backend/verification_backend.log", "backend/verification_db_resumes_job13.txt"]:
    path = Path(name)
    if not path.exists():
        print("MISSING", name)
        continue
    data = path.read_bytes()
    for encoding in ["utf-8", "utf-16", "utf-16-le", "utf-16-be"]:
        try:
            text = data.decode(encoding)
            break
        except Exception:
            text = None
    if text is None:
        print(name, "decode failed")
        continue
    print("---", name, "encoding", encoding, "---")
    lines = [line for line in text.strip().splitlines() if line.strip()]
    for line in lines[-30:]:
        print(line)
    print()
