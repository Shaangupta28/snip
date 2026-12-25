"""Passkey (WebAuthn) registration and login. Same flow as the first project, now on SQLAlchemy."""
import json
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement,
)

from app.deps import current_user, get_db, limit_auth, token_hash
from app.models import Challenge, Credential, LoginSession, User
from app.schemas import CeremonyIn, UsernameIn

CHALLENGE_SECONDS = 120
SESSION_SECONDS = 7 * 24 * 3600

router = APIRouter(prefix="/api", tags=["auth"])


def save_challenge(db: Session, purpose, username, user_id, challenge) -> str:
    flow_id = secrets.token_urlsafe(16)
    db.execute(delete(Challenge).where(Challenge.expires_at < time.time()))  # tidy up old ones
    db.add(Challenge(flow_id=flow_id, purpose=purpose, username=username, user_id=user_id,
                     challenge=challenge, expires_at=time.time() + CHALLENGE_SECONDS))
    db.commit()
    return flow_id


def take_challenge(db: Session, flow_id: str, purpose: str):
    """Read and delete in one statement, so a challenge can never be used twice."""
    row = db.execute(
        delete(Challenge)
        .where(Challenge.flow_id == flow_id, Challenge.purpose == purpose)
        .returning(Challenge.challenge, Challenge.username, Challenge.user_id, Challenge.expires_at)
    ).first()
    db.commit()
    if row is None or row.expires_at < time.time():
        raise HTTPException(400, "That request expired. Try again")
    return row


def start_session(request: Request, response: Response, db: Session, user_id: bytes):
    token = secrets.token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires_at < time.time()))
    db.add(LoginSession(token_hash=token_hash(token), user_id=user_id,
                        expires_at=time.time() + SESSION_SECONDS))
    db.commit()
    response.set_cookie(
        "session", token, max_age=SESSION_SECONDS, httponly=True, samesite="strict",
        secure=request.app.state.settings.origin.startswith("https://"),
    )


@router.post("/register/options", dependencies=[Depends(limit_auth)])
def register_options(body: UsernameIn, request: Request, db: Session = Depends(get_db)):
    cfg = request.app.state.settings
    if db.scalar(select(User.id).where(User.username == body.username)):
        raise HTTPException(409, "That username is taken")
    user_id = secrets.token_bytes(32)
    options = generate_registration_options(
        rp_id=cfg.rp_id, rp_name="Snip", user_id=user_id, user_name=body.username,
        authenticator_selection=AuthenticatorSelectionCriteria(
            user_verification=UserVerificationRequirement.REQUIRED),
    )
    flow_id = save_challenge(db, "register", body.username, user_id, options.challenge)
    return {"flow_id": flow_id, "options": json.loads(options_to_json(options))}


@router.post("/register/verify", dependencies=[Depends(limit_auth)])
def register_verify(body: CeremonyIn, request: Request, response: Response, db: Session = Depends(get_db)):
    cfg = request.app.state.settings
    saved = take_challenge(db, body.flow_id, "register")
    try:
        result = verify_registration_response(
            credential=body.credential, expected_challenge=saved.challenge,
            expected_rp_id=cfg.rp_id, expected_origin=cfg.origin, require_user_verification=True)
    except Exception:  # the input is untrusted, so any failure means "rejected"
        raise HTTPException(400, "The passkey could not be verified")
    try:
        db.add(User(id=saved.user_id, username=saved.username))
        db.flush()  # write the user first: the passkey row points at it (no relationship() declared)
        db.add(Credential(id=result.credential_id, user_id=saved.user_id,
                          public_key=result.credential_public_key, sign_count=result.sign_count))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That username or passkey is already registered")
    start_session(request, response, db, saved.user_id)
    return {"username": saved.username}


@router.post("/login/options", dependencies=[Depends(limit_auth)])
def login_options(body: UsernameIn, request: Request, db: Session = Depends(get_db)):
    cfg = request.app.state.settings
    rows = db.execute(
        select(Credential.id, User.id.label("user_id"))
        .join(User, User.id == Credential.user_id).where(User.username == body.username)
    ).all()
    if not rows:
        raise HTTPException(404, "No passkey found for that username")
    options = generate_authentication_options(
        rp_id=cfg.rp_id,
        allow_credentials=[PublicKeyCredentialDescriptor(id=r.id) for r in rows],
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    flow_id = save_challenge(db, "login", body.username, rows[0].user_id, options.challenge)
    return {"flow_id": flow_id, "options": json.loads(options_to_json(options))}


@router.post("/login/verify", dependencies=[Depends(limit_auth)])
def login_verify(body: CeremonyIn, request: Request, response: Response, db: Session = Depends(get_db)):
    cfg = request.app.state.settings
    saved = take_challenge(db, body.flow_id, "login")
    try:
        credential_id = base64url_to_bytes(body.credential["rawId"])
        stored = db.scalar(select(Credential).where(
            Credential.id == credential_id, Credential.user_id == saved.user_id))
        result = verify_authentication_response(
            credential=body.credential, expected_challenge=saved.challenge,
            expected_rp_id=cfg.rp_id, expected_origin=cfg.origin,
            credential_public_key=stored.public_key,
            credential_current_sign_count=stored.sign_count, require_user_verification=True)
    except Exception:
        raise HTTPException(401, "Login failed")
    stored.sign_count = result.new_sign_count
    db.commit()
    start_session(request, response, db, saved.user_id)
    return {"username": saved.username}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"username": user.username}


@router.post("/logout")
def logout(response: Response, request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("session", "")
    db.execute(delete(LoginSession).where(LoginSession.token_hash == token_hash(token)))
    db.commit()
    response.delete_cookie("session")
    return {"status": "logged out"}
