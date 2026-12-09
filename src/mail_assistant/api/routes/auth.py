"""OAuth 2.0 authentication routes."""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mail_assistant.config import get_settings
from mail_assistant.core.database import get_session
from mail_assistant.core.models import Mailbox, User
from mail_assistant.core.security import encrypt_token

router = APIRouter(prefix="/auth/gmail", tags=["auth"])


def get_flow(request: Request) -> Flow:
    """Initialize the OAuth 2.0 flow."""
    settings = get_settings()
    client_secrets_path = settings.gmail_client_secrets_path
    if not Path(client_secrets_path).exists():
        raise HTTPException(
            status_code=500, detail=f"client_secrets.json not found at {client_secrets_path}"
        )

    redirect_uri = str(request.url_for("auth_callback"))

    try:
        flow = Flow.from_client_secrets_file(
            client_secrets_path, scopes=settings.gmail_scopes, redirect_uri=redirect_uri
        )
        return flow
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"OAuth Flow initialization error: {str(e)}")


@router.get("/start")
async def start_auth(request: Request):
    """Start the OAuth 2.0 flow for Gmail."""
    flow = get_flow(request)
    authorization_url, state = flow.authorization_url(
        access_type="offline", prompt="consent", include_granted_scopes="true"
    )
    response = RedirectResponse(authorization_url)
    response.set_cookie(key="oauth_state", value=state, httponly=True)
    if getattr(flow, "code_verifier", None):
        response.set_cookie(key="code_verifier", value=flow.code_verifier, httponly=True)
    return response


@router.get("/callback", name="auth_callback")
async def auth_callback(
    request: Request, state: str, code: str, session: AsyncSession = Depends(get_session)
):
    """Handle OAuth 2.0 callback."""
    cookie_state = request.cookies.get("oauth_state")
    if cookie_state and cookie_state != state:
        raise HTTPException(status_code=400, detail="Invalid state parameter")

    flow = get_flow(request)
    cookie_cv = request.cookies.get("code_verifier")
    if cookie_cv:
        flow.code_verifier = cookie_cv

    try:
        flow.fetch_token(code=code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch token: {e}")

    creds = flow.credentials

    # Get user profile info using the token (synchronous but fast enough for auth)
    try:
        service = build("gmail", "v1", credentials=creds)
        profile = service.users().getProfile(userId="me").execute()
        email_address = profile.get("emailAddress")
        history_id = str(profile.get("historyId"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch user profile: {e}")

    if not email_address:
        raise HTTPException(status_code=500, detail="Could not determine email address")

    # Find or create User
    result = await session.execute(select(User).where(User.email == email_address))
    user = result.scalar_one_or_none()
    if not user:
        user = User(email=email_address)
        session.add(user)
        await session.flush()  # get user.id

    # Find or create Mailbox
    result = await session.execute(
        select(Mailbox).where(
            Mailbox.user_id == user.id,
            Mailbox.provider_type == "gmail",
            Mailbox.provider_email == email_address,
        )
    )
    mailbox = result.scalar_one_or_none()
    if not mailbox:
        mailbox = Mailbox(user_id=user.id, provider_type="gmail", provider_email=email_address)
        session.add(mailbox)

    # Update tokens
    if creds.refresh_token:
        mailbox.encrypted_refresh_token = encrypt_token(creds.refresh_token)
    if creds.token:
        mailbox.encrypted_access_token = encrypt_token(creds.token)

    mailbox.token_expires_at = creds.expiry

    if not mailbox.last_history_id:
        mailbox.last_history_id = history_id

    await session.commit()
    
    # Redirect to the frontend analysis page, passing the mailbox ID
    frontend_url = "http://localhost:3000/analysis"
    return RedirectResponse(f"{frontend_url}?mailbox_id={mailbox.id}")
