from pymongo import MongoClient

from threatlens.config import DB_NAME, MONGO_URI

client = MongoClient(MONGO_URI)
database = client[DB_NAME]
