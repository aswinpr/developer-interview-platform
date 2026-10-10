import os
from pymongo import MongoClient
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "developer_interview_db")
client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
db = client[MONGODB_DATABASE]
def check_database_connection():
    client.admin.command("ping")
    return True
