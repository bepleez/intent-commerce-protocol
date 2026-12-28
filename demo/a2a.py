"""One of our messages, as it travels in A2A (spec/intent.md, § 3.1).

The A2A form is always built from the message itself, so it can never differ from it.
"""
CAPABILITY = "com.bepleez.shopping.intent"
EXTENSION = "https://bepleez.com/spec/intent/2026-10-25"

def wrap(message, from_client, task_id=None):
    """The A2A Message that carries `message`.

    from_client: True when the sender is the A2A client (the buyer's side), False when it is the agent that answers.
    task_id: the identifier the A2A server gave to the thread's task; None in the client's first message, before the task exists.
    """
    parts = [{"data": {CAPABILITY: message}, "mediaType": "application/json"}]
    if message.get("text"):
        parts.append({"text": message["text"]})
    return {
        "messageId": message["message_id"],
        "contextId": message["session_id"],
        **({"taskId": task_id} if task_id else {}),
        "role": "ROLE_USER" if from_client else "ROLE_AGENT",
        "extensions": [EXTENSION],
        "parts": parts,
    }
