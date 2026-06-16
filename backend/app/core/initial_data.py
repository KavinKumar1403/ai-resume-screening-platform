from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models import Role, User

DEFAULT_USERS = [
    {
        "email": "admin@example.com",
        "password": "Password123!",
        "full_name": "Platform Administrator",
        "role_name": "Admin",
    },
    {
        "email": "recruiter@example.com",
        "password": "Recruiter123!",
        "full_name": "Recruiter User",
        "role_name": "Recruiter",
    },
    {
        "email": "hiringmanager@example.com",
        "password": "HiringManager123!",
        "full_name": "Hiring Manager",
        "role_name": "Hiring Manager",
    },
]

DEFAULT_ROLES = ["Admin", "Recruiter", "Hiring Manager"]


def create_default_roles_and_users() -> None:
    db = SessionLocal()
    try:
        roles = {}
        for role_name in DEFAULT_ROLES:
            role = db.query(Role).filter(Role.name == role_name).first()
            if not role:
                role = Role(name=role_name)
                db.add(role)
                db.commit()
                db.refresh(role)
            roles[role_name] = role

        for user_data in DEFAULT_USERS:
            if db.query(User).filter(User.email == user_data["email"]).first():
                continue
            role = roles.get(user_data["role_name"])
            user = User(
                email=user_data["email"],
                hashed_password=get_password_hash(user_data["password"]),
                full_name=user_data["full_name"],
                role_id=role.id,
                is_active=True,
            )
            db.add(user)
        db.commit()
    finally:
        db.close()
