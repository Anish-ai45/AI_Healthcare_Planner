from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    MODEL_PATH: str = "models/hybrid_healthcare_recommender.joblib"
    PLAN_STORE: str = "data/us_healthcare_recommendation_datset.csv"
    # Optional: provider API keys for a future LLM client
    OPENAI_API_KEY: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
