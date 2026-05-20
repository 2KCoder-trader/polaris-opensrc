import os
import requests
from dotenv import load_dotenv

load_dotenv()


def send_webhook_message(webhook_url: str, content: str, mention_user: bool = False):
    payload = {"content": content}
    if mention_user:
        user_id = os.getenv("DISCORD_USER_ID", "")
        payload = {"content": f"<@{user_id}> \n {content}"}
    r = requests.post(webhook_url, json=payload, timeout=10)
    r.raise_for_status()  # Raise an error for bad responses