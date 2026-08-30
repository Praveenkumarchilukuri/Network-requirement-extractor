import os
from pydantic import BaseModel

class Settings(BaseModel):
    APP_NAME: str = "AI-Based Network Requirement Extractor"
    APP_VERSION: str = "1.0.0"
    HOST: str = os.getenv("HOST", "127.0.0.1")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # LLM Settings
    DEFAULT_LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "mock") # mock, gemini, openai, ollama
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    
    # Extraction thresholds
    CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.70"))
    NUMERIC_TOLERANCE_PERCENT: float = float(os.getenv("NUMERIC_TOLERANCE_PERCENT", "5.0"))

settings = Settings()
