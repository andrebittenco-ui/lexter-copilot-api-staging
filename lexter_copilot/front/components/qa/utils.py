import pandas as pd


def prepare_message_content(msg) -> str:
    """Prepare message content based on message type."""
    body_text = "" if pd.isna(msg["body"]) else str(msg["body"])

    if msg["type"] == "audio":
        transcription = msg["transcription"]
        if pd.isna(transcription):
            transcription = "Não foi possível transcribir o áudio"
        formatted_text = f"(audio) {transcription}"
    elif msg["type"] == "text":
        formatted_text = body_text
    else:
        formatted_text = f"({msg['type']}) {body_text}"

    # Convert WhatsApp bold (*) to Markdown bold (**)
    return formatted_text.replace("*", "**")
