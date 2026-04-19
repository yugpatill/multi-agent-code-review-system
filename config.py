from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str = ""
    github_token: str = ""
    model: str = "gemini-2.0-flash"
    max_diff_size: int = 100_000
    max_files: int = 50
    request_timeout: int = 120

    model_config = {"env_file": ".env", "extra": "ignore"}
