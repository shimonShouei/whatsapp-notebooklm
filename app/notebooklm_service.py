import asyncio
from datetime import datetime, timezone

from notebooklm import NotebookLMClient

from app.config import AUDIO_OUTPUT_DIR


async def generate_audio_overview(chat_text: str) -> str:
    """Create a NotebookLM notebook from chat text and generate an audio overview.

    Returns the local file path to the downloaded MP3.
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    async with await NotebookLMClient.from_storage() as client:
        # 1. Create notebook
        nb = await client.notebooks.create(f"WhatsApp Chat {timestamp}")

        # 2. Add parsed chat text as a source
        await client.sources.add_text(
            notebook_id=nb.id,
            title=f"Chat Export {timestamp}",
            content=chat_text,
            wait=True,
            wait_timeout=120.0,
        )

        # 3. Generate audio overview
        gen_status = await client.artifacts.generate_audio(
            notebook_id=nb.id,
            instructions="Create an engaging summary of this WhatsApp conversation",
        )

        # 4. Wait for audio generation to complete
        await client.artifacts.wait_for_completion(
            notebook_id=nb.id,
            task_id=gen_status.task_id,
            timeout=1200.0,
        )

        # 5. Download the MP3
        output_path = str(AUDIO_OUTPUT_DIR / f"overview_{timestamp}.mp3")
        await client.artifacts.download_audio(
            notebook_id=nb.id,
            output_path=output_path,
        )

    return output_path
