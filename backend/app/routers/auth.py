"""
Auth router — register, login, and profile endpoints.

Fixes applied:
  - Login supports BOTH OAuth2PasswordRequestForm (Swagger "Authorize" button)
    AND a JSON body (frontend fetch calls). A single /login endpoint handles both
    by checking Content-Type.
  - RegisterRequest uses EmailStr for proper email validation.
  - password max_length=72 surfaces a clean 422 message instead of bcrypt truncation.
  - 422 RequestValidationError handler in main.py adds CORS headers.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional
from datetime import datetime, timedelta, timezone
from jose import jwt
from passlib.context import CryptContext
import os
import logging

from app.db.database import get_db
from app.models.user import User
from app.models.case import Case
from app.utils.deps import get_current_user, SECRET_KEY, ALGORITHM

router = APIRouter(prefix="/api/auth", tags=["auth"])
logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))  # 7 days default


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr  # Validates format — "notanemail" will now 422 with a clear message
    password: str = Field(..., min_length=6, max_length=72)
    session_id: Optional[str] = None  # For claiming anonymous cases

    @field_validator("password")
    @classmethod
    def password_max_bytes(cls, v: str) -> str:
        """
        bcrypt silently truncates passwords longer than 72 bytes.
        We explicitly reject them with a clear error instead.
        """
        if len(v.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 characters. Please shorten your password."
            )
        return v


class LoginRequest(BaseModel):
    """Used when the frontend sends Content-Type: application/json."""
    email: EmailStr
    password: str = Field(..., min_length=1)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class PreferencesRequest(BaseModel):
    """Used by PATCH /api/auth/preferences to update user settings."""
    preferred_language: Optional[str] = None


class UserProfile(BaseModel):
    id: int
    name: Optional[str]
    email: str
    preferred_language: str
    created_at: datetime
    total_cases: int

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(plain: str) -> str:
    # Password is already validated to <= 72 bytes by the Pydantic validator above.
    return pwd_context.hash(plain)


def _authenticate_user(email: str, password: str, db: Session) -> User:
    """Shared credential verification used by both login routes."""
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )
    return user


def _build_auth_response(user: User) -> AuthResponse:
    """Build the standard AuthResponse from a User ORM object."""
    token = create_access_token(user.id)
    return AuthResponse(
        access_token=token,
        user={
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "preferred_language": user.preferred_language or "en",
            "created_at": user.created_at.isoformat() if user.created_at else None,
        },
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """Create a new user account. Optionally claim anonymous cases via session_id."""
    existing = db.query(User).filter(User.email == str(body.email).lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    new_user = User(
        name=body.name.strip(),
        email=str(body.email).lower().strip(),
        password_hash=hash_password(body.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Claim anonymous cases if session_id was provided
    if body.session_id:
        anonymous_cases = db.query(Case).filter(
            Case.session_id == body.session_id,
            Case.user_id.is_(None),
        ).all()
        for case in anonymous_cases:
            case.user_id = new_user.id
        if anonymous_cases:
            db.commit()
            logger.info(f"Claimed {len(anonymous_cases)} anonymous case(s) for user {new_user.id}")

    return _build_auth_response(new_user)


@router.post("/login", response_model=AuthResponse)
async def login(request: Request, db: Session = Depends(get_db)):
    """
    Authenticate and return a JWT.

    Supports two content types:
      - application/x-www-form-urlencoded  →  used by Swagger "Authorize" button
      - application/json                   →  used by the React frontend
    """
    content_type = request.headers.get("content-type", "")

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        # Swagger / OAuth2 flow — parse as form data
        form = await request.form()
        email = form.get("username", "")   # OAuth2 spec uses "username" field name
        password = form.get("password", "")
    else:
        # React frontend — parse as JSON
        try:
            body = await request.json()
            email = body.get("email", "")
            password = body.get("password", "")
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Request body must be valid JSON with 'email' and 'password' fields.",
            )

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Both 'email' and 'password' are required.",
        )

    user = _authenticate_user(str(email), str(password), db)
    return _build_auth_response(user)


@router.get("/me", response_model=UserProfile)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the authenticated user's profile."""
    total_cases = db.query(Case).filter(Case.user_id == current_user.id).count()

    return UserProfile(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        preferred_language=current_user.preferred_language or "en",
        created_at=current_user.created_at,
        total_cases=total_cases,
    )


@router.patch("/preferences", summary="Update User Preferences (language, etc.)")
def update_preferences(
    body: PreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Persist user preferences (currently: preferred_language) to the database.
    Called by the Profile page language selector after a successful local switch.

    Supported language codes: 'en', 'hi'
    Future: 'mr', 'ta', 'bn', 'te', 'kn', 'gu'
    """
    from app.utils.language_context import is_supported

    if body.preferred_language is not None:
        if not is_supported(body.preferred_language):
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported language code '{body.preferred_language}'. Supported: en, hi",
            )
        current_user.preferred_language = body.preferred_language
        db.commit()
        db.refresh(current_user)
        logger.info("User %s updated preferred_language to '%s'", current_user.id, body.preferred_language)

    return {
        "message": "Preferences updated successfully.",
        "preferred_language": current_user.preferred_language,
    }
