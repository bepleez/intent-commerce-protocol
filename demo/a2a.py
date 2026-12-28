"""One of our messages, as it travels in A2A (spec/intent.md, § 3.1).

The A2A form is always built from the message itself, so it can never differ from it.
"""
CAPABILITY = "com.bepleez.shopping.intent"
EXTENSION = "https://bepleez.com/spec/intent/2026-10-25"

def wrap(message, from_client):
    """The A2A Message that carries `message`.

    from_client: True when the sender is the A2A client (the buyer's side), False when it is the agent that answers.
    """
    parts = [{"data": {CAPABILITY: message}, "mediaType": "application/json"}]
    if message.get("text"):
        parts.append({"text": message["text"]})
    return {
        "messageId": message["message_id"],
        "contextId": message["session_id"],
        "taskId": message["thread_id"],
        "role": "ROLE_USER" if from_client else "ROLE_AGENT",
        "extensions": [EXTENSION],
        "parts": parts,
    }
