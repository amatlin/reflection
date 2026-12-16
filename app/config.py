import os

from pydantic_settings import BaseSettings

# Which settings file to load. Production and normal local work use .env.
# The agent sandbox uses .env.agents: start the app with
#   REFLECTION_ENV_FILE=.env.agents python -m uvicorn app.main:app --port 8001
ENV_FILE = os.environ.get("REFLECTION_ENV_FILE", ".env")


class Settings(BaseSettings):
    posthog_api_key: str = ""
    posthog_host: str = "https://us.i.posthog.com"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    bigquery_project: str = ""
    bigquery_dataset: str = "reflection"
    bigquery_key_path: str = ""
    bigquery_key_json: str = ""
    anthropic_api_key: str = ""
    stripe_secret_key: str = ""
    stripe_publishable_key: str = ""
    stripe_webhook_secret: str = ""
    openai_api_key: str = ""
    dbt_cron_hour_utc: int = 6
    # True only in the agent sandbox. See app/sandbox.py.
    sandbox: bool = False

    model_config = {"env_file": ENV_FILE, "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
