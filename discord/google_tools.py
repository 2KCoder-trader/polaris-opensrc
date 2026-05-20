from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import base64
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from zoneinfo import ZoneInfo
import datetime as dt
from google_auth_oauthlib.flow import InstalledAppFlow
from dotenv import load_dotenv

load_dotenv()

# Configure via .env:
#   PRIMARY_GOOGLE_CREDENTIALS / PRIMARY_GOOGLE_TOKEN  -> user's main Google account (Calendar + Gmail)
#   SECONDARY_GOOGLE_CREDENTIALS / SECONDARY_GOOGLE_TOKEN -> bot Gmail account used to send mail
#   USER_EMAIL          -> the primary user's email (used for calendar id, send target, filters)
#   SECONDARY_EMAIL_TAG -> substring used to detect mail sent by the bot account (e.g. local-part)
PRIMARY_CREDENTIALS_FILE = os.getenv("PRIMARY_GOOGLE_CREDENTIALS", "credentials_primary.json")
PRIMARY_TOKEN_FILE = os.getenv("PRIMARY_GOOGLE_TOKEN", "token_primary.json")
SECONDARY_CREDENTIALS_FILE = os.getenv("SECONDARY_GOOGLE_CREDENTIALS", "credentials_secondary.json")
SECONDARY_TOKEN_FILE = os.getenv("SECONDARY_GOOGLE_TOKEN", "token_secondary.json")
USER_EMAIL = os.getenv("USER_EMAIL", "")
SECONDARY_EMAIL_TAG = os.getenv("SECONDARY_EMAIL_TAG", "")

SCOPES = ["https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.readonly",
          "https://www.googleapis.com/auth/calendar"]
def force_create_token(scopes, credentials_file="credentials.json", token_file="token.json"):
    """
    Always runs the OAuth flow and writes a fresh token.json.
    
    Args:
        scopes (list[str]): list of Gmail API scopes
        credentials_file (str): path to your OAuth client secret file from Google Cloud Console
        token_file (str): where to save the new token.json
    """
    if not os.path.exists(credentials_file):
        raise FileNotFoundError(f"Missing {credentials_file}. Download it from Google Cloud Console.")
    
    # Force user to log in and consent
    flow = InstalledAppFlow.from_client_secrets_file(credentials_file, scopes)
    creds = flow.run_local_server(port=0)  # launches browser for consent
    
    # Write new token.json
    with open(token_file, "w") as token:
        token.write(creds.to_json())

creds = Credentials.from_authorized_user_file(PRIMARY_TOKEN_FILE, SCOPES)
if creds and creds.expired and creds.refresh_token:
    try:
        creds.refresh(Request())
    except Exception as e:
        if 'invalid_grant' in str(e):
            print("Rebuilding primary token...")
            force_create_token(SCOPES, credentials_file=PRIMARY_CREDENTIALS_FILE, token_file=PRIMARY_TOKEN_FILE)
            creds = Credentials.from_authorized_user_file(PRIMARY_TOKEN_FILE, SCOPES)
            print("Rebuilding secondary token...")
            force_create_token(SCOPES, credentials_file=SECONDARY_CREDENTIALS_FILE, token_file=SECONDARY_TOKEN_FILE)
        else:
            raise Exception(f"You are not connected to the internet or poor internet connection. Error: {e}")
with open(PRIMARY_TOKEN_FILE, 'w') as token:
    token.write(creds.to_json())
calendar_service = build("calendar", "v3", credentials=creds)
gmail_primary_service = build("gmail", "v1", credentials=creds)
creds = Credentials.from_authorized_user_file(SECONDARY_TOKEN_FILE, SCOPES)
if creds and creds.expired and creds.refresh_token:
    creds.refresh(Request())
with open(SECONDARY_TOKEN_FILE, 'w') as token:
    token.write(creds.to_json())
gmail_secondary_service = build("gmail", "v1", credentials=creds)

def refresh_tokens():
    """
    If you are gettng an error about expired tokens for gmail and calendar, call this function to refresh them. Then try again
    """
    global gmail_primary_service, gmail_secondary_service, calendar_service
    creds = Credentials.from_authorized_user_file(PRIMARY_TOKEN_FILE, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    with open(PRIMARY_TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
    calendar_service = build("calendar", "v3", credentials=creds)
    gmail_primary_service = build("gmail", "v1", credentials=creds)
    creds = Credentials.from_authorized_user_file(SECONDARY_TOKEN_FILE, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    with open(SECONDARY_TOKEN_FILE, 'w') as token:
        token.write(creds.to_json())
    gmail_secondary_service = build("gmail", "v1", credentials=creds)


# Calendar tools
CALENDAR_ID = USER_EMAIL

def get_events_on_date(date_str: str):
    """
    List events for a given date from a Google Calendar.

    Args:
        service: Authorized Google Calendar API service instance.
        date_str: Date string in "YYYY-MM-DD" format.
        calendar_id: Calendar ID (default: "primary").

    Returns:
        List of events (dicts). Each dict has 'summary', 'start', 'end', etc.
    """
    # Parse input date
    tz = ZoneInfo("America/New_York")
    date_obj = dt.datetime.strptime(date_str, "%Y-%m-%d").date()

    # Window: [start_of_day_local, start_of_next_day_local)
    start_of_day = dt.datetime.combine(date_obj, dt.time(0, 0), tzinfo=tz)
    start_of_next_day = start_of_day + dt.timedelta(days=1)

    time_min = start_of_day.isoformat()           # e.g., 2025-09-17T00:00:00-04:00
    time_max = start_of_next_day.isoformat()      # exclusive
    print(f"Getting events on {date_str} between {time_min} and {time_max} in America/New_York")

    events_result = calendar_service.events().list(
        calendarId=CALENDAR_ID,
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,        # expand recurring instances
        orderBy="startTime",
        timeZone="America/New_York",    # ensures consistent interpretation/expansion
        showDeleted=False,
    ).execute()
    events = []
    for event in events_result.get("items", []):
        filtered_event = {
            "id": event.get("id"),
            "title": event.get("summary"),
            "start": event.get("start", {}).get("dateTime"),
            "end": event.get("end", {}).get("dateTime")
        }
        if "description" in event:
            filtered_event["description"] = event.get("description")
        events.append(filtered_event)
    return events


def list_upcoming_events(days_ahead: int,):
    """
    List upcoming events from now until `days_ahead` days in the future.

    Args:
        days_ahead: How far ahead to look (default: 7 days).

    Returns:
        List of event dicts as returned by the API (sorted by start time).
    """
    now = dt.datetime.utcnow().isoformat() + "Z"
    time_max = (dt.datetime.utcnow() + dt.timedelta(days=days_ahead)).isoformat() + "Z"

    result = calendar_service.events().list(
        calendarId=CALENDAR_ID,
        timeMin=now,
        timeMax=time_max,
        singleEvents=True,        # expands recurring events
        orderBy="startTime",
    ).execute()

    events = []
    for event in result.get("items", []):
        filtered_event = {
            "id": event.get("id"),
            "title": event.get("summary"),
            "start": event.get("start", {}).get("dateTime"),
            "end": event.get("end", {}).get("dateTime")
        }
        if "description" in event:
            filtered_event["description"] = event.get("description")
        events.append(filtered_event)
    return events

def delete_event(event_id: str):
    """
    Delete an event from the Google Calendar.

    Args:
        event_id (str): The unique identifier of the event to delete.
                        You can get this ID from event creation or event listings.

    Returns:
        None. The event is removed from the specified calendar.

    Notes:
        - Uses the global `service` (Google Calendar API client) and `calendar_id`.
        - If the event_id does not exist, the API will raise an error.
    """
    calendar_service.events().delete(calendarId=CALENDAR_ID, eventId=event_id).execute()


def create_single_event(
                        summary: str,
                        start_iso: str,
                        end_iso: str,
                        location: str, description: str):
    """
    Create a single, timed event in the Google Calendar.

    Args:
        summary (str): Title of the event (appears as the event name).
        start_iso (str): Start datetime in RFC3339 format with offset
                         (e.g., "2025-09-16T10:00:00-04:00").
        end_iso (str): End datetime in RFC3339 format with offset.
        location (str, optional): Event location (address, link, etc.).If not providing a location, pass an empty string "".
        description (str, optional): Event description/details. If not providing a description, pass an empty string "".

    Returns:
        dict: The created event resource as returned by the API,
              including fields like 'id' and 'htmlLink'.

    """
    body = {
        "summary": summary,
        "location": location,
        "description": description,
        "start": {"dateTime": start_iso, "timeZone": "America/New_York"},
        "end": {"dateTime": end_iso, "timeZone": "America/New_York"},
    }
    evt = calendar_service.events().insert(calendarId=CALENDAR_ID, body=body).execute()
    return evt 

def is_user_busy() -> bool:
    events = list_upcoming_events(1)
    now = dt.datetime.now(ZoneInfo("America/New_York"))
    for event in events:
        # print(event)
        if not event["start"]:
            continue
        start = dt.datetime.fromisoformat(event["start"])
        end = dt.datetime.fromisoformat(event["end"])
        if start <= now <= end:
            return True
    return False


# Gmail tools

bot_label_id = "Label_4"

def list_primary_unread_messages():
    """
    Fetch unread emails from the user's Gmail "Primary" tab, return their key details,
    and mark each one as read.

    Behavior:
    - Uses a Gmail search query restricted to category:primary and is:unread.
    - Excludes Google Chat/Hangouts messages.
    - Returns a list of message dictionaries with fields: from, to, subject, date, labels.
    - For each message retrieved, the UNREAD label is removed (marking it as read) via the Gmail API.

    Notes for an agent:
    - Call this when you need to process the user's unread Primary inbox.
    - After execution, these messages will no longer appear as unread in Gmail.
    - This function both retrieves and mutates state (unread → read).
    """
    # Build a safe Gmail search query
    q_parts = [
        "is:unread",       # Only unread emails
        "-label:BOT_READ", # Exclude those already tagged as BOT_READ
        "-in:chats"        # Exclude Google Chat/Hangouts artifacts
    ]
    query = " ".join(q_parts)
    # Optional: exclude Google Chat/Hangouts artifacts
    query = " ".join(q_parts)

    # Using both labelIds and query is fine; labelIds ensures Primary tab specifically.
    resp = gmail_primary_service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        q=query,
    ).execute()

    messages = []
    for m in resp.get("messages", []):
        full = gmail_primary_service.users().messages().get(userId="me", id=m["id"], format="full").execute()
        headers = {h["name"]: h["value"] for h in full.get("payload", {}).get("headers", [])}
        if SECONDARY_EMAIL_TAG and SECONDARY_EMAIL_TAG in (headers.get("From") or ""):
            continue
        messages.append({
            "from": headers.get("From"),
            "to": headers.get("To"),
            "subject": headers.get("Subject"),
            "date": headers.get("Date"),
            "labels": full.get("labelIds", []),
        })
        gmail_primary_service.users().messages().modify(
            userId="me",
            id=full["id"],
            body={"addLabelIds": [bot_label_id]}
        ).execute()
    return messages


def send_email(subject, body_text, to=None):
    if to is None:
        to = USER_EMAIL
    msg = MIMEMultipart()
    msg["To"] = to
    msg["Subject"] = subject

    msg.attach(MIMEText(body_text, "plain"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    body = {"raw": raw}
    return gmail_secondary_service.users().messages().send(userId="me", body=body).execute()


def get_unread_screenshot_png_from_user(download_dir="./downloads"):
    """
    Find the first unread email from USER_EMAIL with 'screenshot' in the subject,
    download a PNG (attachment or inline), and return metadata. Leaves the email unread by default.
    """
    os.makedirs(download_dir, exist_ok=True)
    try:
        os.remove("phone_screenshot.png")
    except FileNotFoundError:
        pass

    # Narrow search: unread + subject + specific sender + exclude chats
    query = f'is:unread subject:"screenshot" from:{USER_EMAIL} -in:chats'

    resp = gmail_secondary_service.users().messages().list(
        userId="me",
        q=query,
        maxResults=10  # small page; we'll stop at the first match we can download
    ).execute()

    for m in resp.get("messages", []):
        full = gmail_secondary_service.users().messages().get(
            userId="me", id=m["id"], format="full"
        ).execute()

        headers = {h["name"]: h["value"] for h in full.get("payload", {}).get("headers", [])}
        subject = headers.get("Subject", "")
        from_hdr = headers.get("From", "")
        date_hdr = headers.get("Date", "")

        # Extra safety check (query already restricts this)
        if USER_EMAIL and USER_EMAIL not in from_hdr:
            continue

        # Walk MIME tree to find a PNG (attachment OR inline)
        def iter_parts(payload):
            if not payload:
                return
            mime_type = payload.get("mimeType", "")
            filename = payload.get("filename", "")
            body = payload.get("body", {}) or {}

            # If this node is a PNG (inline or attachment)
            if mime_type == "image/png" or filename.lower().endswith(".png"):
                yield (filename, body, mime_type)

            # Recurse into children if present
            for p in payload.get("parts", []) or []:
                yield from iter_parts(p)

        for filename, body, mime_type in iter_parts(full.get("payload", {})):
            # Prefer a real filename; otherwise synthesize one
            if not filename:
                filename = f"{m['id']}.png"

            # Two cases:
            # 1) Real attachment -> body.attachmentId
            # 2) Inline (base64) -> body.data
            data_b64 = body.get("data")
            if data_b64:
                file_bytes = base64.urlsafe_b64decode(data_b64.encode("utf-8"))
            else:
                attach_id = body.get("attachmentId")
                if not attach_id:
                    continue  # not downloadable
                att = gmail_secondary_service.users().messages().attachments().get(
                    userId="me", messageId=m["id"], id=attach_id
                ).execute()
                file_bytes = base64.urlsafe_b64decode(att["data"].encode("utf-8"))

            out_path = os.path.join(download_dir, filename)
            with open("phone_screenshot.png", "wb") as f:
                f.write(file_bytes)

            # Optional: mark as read
            gmail_secondary_service.users().messages().modify(
                userId="me",
                id=m["id"],
                body={"removeLabelIds": ["UNREAD"]}
            ).execute()

            return {
                "message_id": m["id"],
                "thread_id": full.get("threadId"),
                "subject": subject,
                "from": from_hdr,
                "date": date_hdr,
                "png_path": out_path,
                "mime_type": mime_type,
            }

    # If we get here, nothing matched or no PNG found
    return None
