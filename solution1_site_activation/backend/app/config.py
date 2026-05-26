from enum import Enum

from pydantic_settings import BaseSettings


class LLMMode(str, Enum):
    MOCK = "mock"       # Template-based, no LLM call
    FAKE = "fake"       # FakeLLMClient deterministic responses (testing without Azure)
    CACHED = "cached"   # Pre-captured real LLM responses
    LIVE = "live"       # Real-time Azure OpenAI calls


class Settings(BaseSettings):
    llm_mode: LLMMode = LLMMode.MOCK
    azure_openai_api_key: str | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_deployment: str = "gpt-4o"
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = {"env_file": ".env"}


settings = Settings()
