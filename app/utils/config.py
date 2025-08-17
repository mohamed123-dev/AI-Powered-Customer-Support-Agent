import os
from dotenv import load_dotenv


def load_config():
    # Load .env if present
    dotenv_path = os.getenv("DOTENV_PATH", ".env")
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path)
    else:
        load_dotenv()

    return {
        "SECRET_KEY": os.getenv("SECRET_KEY", "change-me"),
        "DB_URL": os.getenv("DB_URL", "sqlite:///support.db"),
        "MONGO_URL": os.getenv("MONGO_URL", "mongodb://localhost:27017"),
        "MONGO_DB": os.getenv("MONGO_DB", "support"),
        "FAISS_INDEX_DIR": os.getenv("FAISS_INDEX_DIR", "faiss_index"),
        "EMBEDDING_MODEL": os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        "GPT_MODEL": os.getenv("GPT_MODEL", "gpt-4o-mini"),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY", ""),
        "CONFIDENCE_THRESHOLD": float(os.getenv("CONFIDENCE_THRESHOLD", "0.65")),
    }
