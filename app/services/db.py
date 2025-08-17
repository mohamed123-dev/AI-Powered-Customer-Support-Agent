from flask import Flask
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pymongo import MongoClient

SessionLocal = None
engine = None
mongo_client = None
mongo_db = None


def init_databases(app: Flask):
    global SessionLocal, engine, mongo_client, mongo_db

    engine = create_engine(app.config["DB_URL"], pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    mongo_client = MongoClient(app.config["MONGO_URL"])  # nosec - URL from env
    mongo_db = mongo_client[app.config["MONGO_DB"]]


def get_db_session():
    if SessionLocal is None:
        raise RuntimeError("DB not initialized")
    return SessionLocal()


def get_mongo_db():
    if mongo_db is None:
        raise RuntimeError("Mongo not initialized")
    return mongo_db
