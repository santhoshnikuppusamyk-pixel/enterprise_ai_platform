from pymongo import MongoClient
from app.config import settings

client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=3000)
database = client[settings.mongodb_database]
