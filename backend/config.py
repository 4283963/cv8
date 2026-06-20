import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", "http://localhost:8000/v1")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-xxxx")
    MODEL_NAME = os.getenv("MODEL_NAME", "qwen-code")
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "4096"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))
