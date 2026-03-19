import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

AUDIO_OUTPUT_DIR: Path = Path(
    os.getenv("AUDIO_OUTPUT_DIR", "./audio_output")
).resolve()
AUDIO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FLASK_PORT: int = int(os.getenv("FLASK_PORT", "5000"))
