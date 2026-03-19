import asyncio
import os
import traceback

from whatsapp_chatbot_python import GreenAPIBot, Notification

from app.config import GREEN_API_ID, GREEN_API_TOKEN
from app.parser import parse_whatsapp_chat
from app.notebooklm_service import generate_audio_overview

bot = GreenAPIBot(GREEN_API_ID, GREEN_API_TOKEN)


@bot.router.message(command="start")
def handle_start(notification: Notification) -> None:
    notification.answer(
        "Welcome to the WhatsApp-to-NotebookLM Audio Overview bot!\n\n"
        "Send me a WhatsApp chat export (paste the text) and I'll generate "
        "a podcast-style audio overview for you.\n\n"
        "Commands:\n"
        "/start - Show this message\n"
        "/help - Show usage instructions"
    )


@bot.router.message(command="help")
def handle_help(notification: Notification) -> None:
    notification.answer(
        "How to use this bot:\n\n"
        "1. Open a WhatsApp chat you want summarized\n"
        "2. Export the chat (without media)\n"
        "3. Copy the exported text and paste it here\n"
        "4. Wait for the audio overview to be generated\n\n"
        "Or send /summarize to automatically generate an audio overview "
        "from the last message in this chat.\n\n"
        "The bot will parse your chat, create a NotebookLM notebook, "
        "generate a podcast-style audio summary, and send it back as an MP3."
    )


@bot.router.message(command="summarize")
def handle_summarize(notification: Notification) -> None:
    chat_id = notification.chat
    notification.answer("Fetching the last message and generating audio overview... This may take several minutes.")

    try:
        response = notification.api.request(
            "POST",
            f"waInstance{GREEN_API_ID}/getChatHistory/{GREEN_API_TOKEN}",
            payload={"chatId": chat_id, "count": 1},
        )
        messages = response.data if response.data else []
        if not messages:
            notification.answer("No messages found in this chat.")
            return

        last = messages[0]
        text = last.get("textMessage") or last.get("extendedTextMessage", {}).get("text", "")
        sender = last.get("senderName") or last.get("senderId", "Unknown")

        if not text.strip():
            notification.answer("The last message has no text content to summarize.")
            return

        chat_text = f"{sender}: {text}"
        audio_path = asyncio.run(generate_audio_overview(chat_text))

        notification.answer_with_file(
            file=audio_path,
            file_name="audio_overview.mp3",
            caption="Here is your audio overview!",
        )

        try:
            os.remove(audio_path)
        except OSError:
            pass

    except Exception:
        traceback.print_exc()
        notification.answer("An error occurred while fetching the chat. Please try again later.")


@bot.router.message()
def handle_text(notification: Notification) -> None:
    raw_text = notification.message_text
    if not raw_text or not raw_text.strip():
        notification.answer("Please send some text to generate an audio overview.")
        return

    notification.answer(
        "Processing your chat, generating audio overview... "
        "This may take several minutes."
    )

    try:
        # Parse the chat text
        parsed = parse_whatsapp_chat(raw_text)
        if not parsed.strip():
            notification.answer(
                "Could not extract any chat content from your message. "
                "Please paste a WhatsApp chat export."
            )
            return

        # Generate audio overview via NotebookLM
        audio_path = asyncio.run(generate_audio_overview(parsed))

        # Send the audio file back
        notification.answer_with_file(
            file=audio_path,
            file_name="audio_overview.mp3",
            caption="Here is your audio overview!",
        )

        # Clean up the temp file
        try:
            os.remove(audio_path)
        except OSError:
            pass

    except Exception:
        traceback.print_exc()
        notification.answer(
            "An error occurred while generating the audio overview. "
            "Please try again later."
        )


if __name__ == "__main__":
    bot.run_forever()
