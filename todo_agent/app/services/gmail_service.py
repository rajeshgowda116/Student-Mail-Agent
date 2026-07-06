import base64
import binascii
import json
from pathlib import Path
from typing import Any

import socket
import httplib2
from google.auth.exceptions import GoogleAuthError, RefreshError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CREDENTIALS_FILE = PROJECT_ROOT / "credentials.json"
TOKEN_FILE = PROJECT_ROOT / "token.json"


class GmailServiceError(Exception):
    """Raised when Gmail authentication or email fetching fails."""


def get_gmail_service() -> Any:
    credentials = _load_credentials()

    if credentials and credentials.expired and credentials.refresh_token:
        try:
            credentials.refresh(Request())
            _save_credentials(credentials)
        except TransportError as exc:
            raise GmailServiceError("Gmail API connection failed during token refresh. Please check your internet connection.") from exc
        except (RefreshError, GoogleAuthError) as exc:
            raise GmailServiceError("Gmail OAuth token could not be refreshed. Please delete token.json and log in again.") from exc

    if not credentials or not credentials.valid:
        credentials = _run_oauth_flow()
        _save_credentials(credentials)

    try:
        return build("gmail", "v1", credentials=credentials)
    except Exception as exc:
        raise GmailServiceError("Gmail API service could not be created.") from exc


def get_unread_emails(query: str = "is:unread", max_results: int = 10) -> list[dict[str, str]]:
    service = get_gmail_service()

    try:
        response = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=max_results)
            .execute()
        )
    except HttpError as exc:
        raise GmailServiceError(f"Gmail messages could not be fetched: {exc}") from exc
    except (httplib2.HttpLib2Error, TransportError, socket.error, TimeoutError) as exc:
        raise GmailServiceError(f"Gmail API connection failed: {exc}") from exc
    except Exception as exc:
        raise GmailServiceError(f"An unexpected error occurred while fetching Gmail messages: {exc}") from exc

    messages = response.get("messages", [])
    emails: list[dict[str, str]] = []

    for message in messages:
        message_id = message.get("id", "")
        if message_id:
            emails.append(get_message_details(service, message_id))

    return emails


def mark_email_as_read(service: Any, message_id: str) -> None:
    try:
        service.users().messages().batchModify(
            userId="me",
            body={
                "ids": [message_id],
                "removeLabelIds": ["UNREAD"]
            }
        ).execute()
        print(f"Email {message_id} marked as read.")
    except HttpError as exc:
        raise GmailServiceError(f"Could not mark email {message_id} as read: {exc}") from exc
    except (httplib2.HttpLib2Error, TransportError, socket.error, TimeoutError) as exc:
        raise GmailServiceError(f"Gmail API connection failed: {exc}") from exc
    except Exception as exc:
        raise GmailServiceError(f"An unexpected error occurred while marking email {message_id} as read: {exc}") from exc


def get_message_details(service: Any, message_id: str) -> dict[str, str]:
    try:
        message = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
    except HttpError as exc:
        raise GmailServiceError(f"Gmail message {message_id} could not be fetched: {exc}") from exc
    except (httplib2.HttpLib2Error, TransportError, socket.error, TimeoutError) as exc:
        raise GmailServiceError(f"Gmail API connection failed: {exc}") from exc
    except Exception as exc:
        raise GmailServiceError(f"An unexpected error occurred while fetching details for Gmail message {message_id}: {exc}") from exc

    payload = message.get("payload", {})
    headers = extract_headers(payload)

    return {
        "message_id": message_id,
        "sender": headers.get("From", ""),
        "subject": headers.get("Subject", ""),
        "date": headers.get("Date", ""),
        "body": extract_plain_text_body(payload),
    }


def extract_headers(payload: dict[str, Any]) -> dict[str, str]:
    wanted_headers = {"From", "Subject", "Date"}
    extracted = {header: "" for header in wanted_headers}
    header_lookup = {header.lower(): header for header in wanted_headers}

    for header in payload.get("headers", []):
        name = header.get("name", "")
        normalized_name = name.lower()
        if normalized_name in header_lookup:
            extracted[header_lookup[normalized_name]] = header.get("value", "")

    return extracted


def extract_plain_text_body(part: dict[str, Any]) -> str:
    filename = part.get("filename", "")
    body = part.get("body", {})
    mime_type = part.get("mimeType", "")

    if filename or body.get("attachmentId"):
        return ""

    if mime_type == "text/plain" and body.get("data"):
        return decode_base64url_data(body["data"])

    for child_part in part.get("parts", []):
        text = extract_plain_text_body(child_part)
        if text:
            return text

    return ""


def decode_base64url_data(data: str) -> str:
    try:
        padding = "=" * (-len(data) % 4)
        decoded_bytes = base64.urlsafe_b64decode(data + padding)
        return decoded_bytes.decode("utf-8", errors="replace")
    except (ValueError, binascii.Error) as exc:
        raise GmailServiceError("Gmail message body could not be decoded.") from exc


def _load_credentials() -> Credentials | None:
    if not TOKEN_FILE.exists():
        return None

    try:
        return Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    except (ValueError, json.JSONDecodeError) as exc:
        raise GmailServiceError(
            "token.json is invalid. Delete token.json and authenticate with Gmail again."
        ) from exc


def _run_oauth_flow() -> Credentials:
    if not CREDENTIALS_FILE.exists():
        raise GmailServiceError(
            "Gmail OAuth credentials were not found. Download the OAuth Desktop App "
            "credentials from Google Cloud Console and save the file as credentials.json "
            "in the project root."
        )

    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        return flow.run_local_server(port=0)
    except Exception as exc:
        raise GmailServiceError("Gmail OAuth authentication failed.") from exc


def _save_credentials(credentials: Credentials) -> None:
    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")
