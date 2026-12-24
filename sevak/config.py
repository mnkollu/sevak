import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DATA_DIR = Path(os.getenv("SEVAK_DATA_DIR", "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

GOOGLE_CLIENT_SECRETS = os.getenv("GOOGLE_CLIENT_SECRETS", "credentials.json")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OUTLOOK_CLIENT_ID = os.getenv("OUTLOOK_CLIENT_ID", "")
