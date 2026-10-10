from datetime import datetime, timezone
from infrastructure.mongodb.client import db

users = db["users"]

def find_user_by_email(email):
    return users.find_one({"email": email.strip().lower()})

def create_user(name, email, password_hash):
    now = datetime.now(timezone.utc)
    doc = {
        "name": name.strip(),
        "email": email.strip().lower(),
        "password_hash": password_hash,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
    }
    result = users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return doc

def ensure_user_indexes():
    users.create_index("email", unique=True, name="uniq_users_email")
