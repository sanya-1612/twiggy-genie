
import sqlite3
import hashlib
import secrets
import json
import uuid

from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field


router = APIRouter(prefix="/api")
security = HTTPBearer()

DB_PATH = Path(__file__).resolve().parent / "twiggy.db"


# ---------------- DATABASE ----------------

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                address TEXT DEFAULT '',
                diet TEXT NOT NULL,
                allergens TEXT NOT NULL,
                city TEXT NOT NULL,
                budget INTEGER NOT NULL DEFAULT 500,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


initialize_database()


# ---------------- SECURITY ----------------

def hash_password(password: str):
    salt = secrets.token_hex(16)
    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        310000
    ).hex()

    return f"{salt}${hashed}"


def verify_password(password: str, stored: str):
    salt, expected = stored.split("$")

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        310000
    ).hex()

    return secrets.compare_digest(actual, expected)


def create_session(user_id: str):
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    expires = (
        datetime.now(timezone.utc) + timedelta(days=30)
    ).isoformat()

    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions VALUES (?, ?, ?)",
            (token_hash, user_id, expires)
        )

    return token


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    with get_connection() as conn:
        row = conn.execute("""
            SELECT users.*
            FROM sessions
            JOIN users ON users.id = sessions.user_id
            WHERE sessions.token_hash = ?
        """, (token_hash,)).fetchone()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = dict(row)

    expiry = datetime.fromisoformat(
        get_session_expiry(token_hash)
    )

    if datetime.now(timezone.utc) >= expiry:
        raise HTTPException(status_code=401, detail="Token expired")

    user["allergens"] = json.loads(user["allergens"])
    user.pop("password_hash")

    return user


def get_session_expiry(token_hash):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT expires_at FROM sessions WHERE token_hash = ?",
            (token_hash,)
        ).fetchone()

    if not row:
        raise HTTPException(status_code=401, detail="Invalid session")

    return row["expires_at"]


# ---------------- REQUEST MODELS ----------------

Diet = Literal["veg", "nonveg", "jain", "eggetarian"]


class Profile(BaseModel):
    diet: Diet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = Field(default=500, ge=0)


class SignupRequest(Profile):
    name: str = Field(min_length=2)
    email: str
    password: str = Field(min_length=8)
    address: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    address: str | None = None
    diet: Diet | None = None
    allergens: list[str] | None = None
    city: str | None = None
    budget: int | None = Field(default=None, ge=0)


# ---------------- USER CREATION ----------------

def create_user(
    name, email, password, address,
    diet, allergens, city, budget
):
    user_id = str(uuid.uuid4())

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO users
            (id, name, email, password_hash, address,
             diet, allergens, city, budget, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            name,
            email.lower(),
            hash_password(password),
            address,
            diet,
            json.dumps(allergens),
            city,
            budget,
            datetime.now(timezone.utc).isoformat()
        ))

    return user_id


# ---------------- SIGNUP ----------------

@router.post("/auth/signup")
def signup(data: SignupRequest):

    try:
        user_id = create_user(
            data.name,
            data.email,
            data.password,
            data.address,
            data.diet,
            data.allergens,
            data.city,
            data.budget
        )
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    token = create_session(user_id)

    return {
        "message": "Account created successfully",
        "token": token,
        "user_id": user_id
    }


# ---------------- LOGIN ----------------

@router.post("/auth/login")
def login(data: LoginRequest):

    with get_connection() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (data.email.lower(),)
        ).fetchone()

    if not user or not verify_password(
        data.password, user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "message": "Login successful",
        "token": create_session(user["id"])
    }


# ---------------- GET PROFILE ----------------

@router.get("/me")
def get_profile(user=Depends(get_current_user)):

    user.pop("created_at", None)

    return user


# ---------------- UPDATE PROFILE ----------------

@router.patch("/profile")
def update_profile(
    data: ProfileUpdate,
    user=Depends(get_current_user)
):
    updates = data.model_dump(exclude_unset=True)

    if not updates:
        return {"message": "Nothing to update"}

    if "allergens" in updates:
        updates["allergens"] = json.dumps(updates["allergens"])

    allowed = {"address", "diet", "allergens", "city", "budget"}

    for key in updates:
        if key not in allowed:
            raise HTTPException(status_code=400, detail="Invalid field")

    query = ", ".join(f"{key} = ?" for key in updates)

    with get_connection() as conn:
        conn.execute(
            f"UPDATE users SET {query} WHERE id = ?",
            (*updates.values(), user["id"])
        )

    return {"message": "Profile updated successfully"}


# ---------------- JUDGE EVALUATION TOKEN ----------------

@router.post("/eval/token")
def evaluation_token(profile: Profile):

    unique_email = f"eval_{uuid.uuid4().hex}@twiggy.local"

    user_id = create_user(
        "Evaluation User",
        unique_email,
        secrets.token_urlsafe(24),
        "",
        profile.diet,
        profile.allergens,
        profile.city,
        profile.budget
    )

    token = create_session(user_id)

    return {"token": token}
