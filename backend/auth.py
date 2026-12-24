"""Authentication, secure password hashing, session cookies, and guest mode."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from .database import Database

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

PBKDF2_ITERATIONS = 180_000


def hash_password(password: str) -> str:
    """Hash password with per-user random salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification against stored PBKDF2 hash."""
    try:
        scheme, iter_str, salt_hex, digest_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _utc_now_str(offset_hours: int = 0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(hours=offset_hours)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


class AuthError(ValueError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class AuthService:
    """Manages user accounts, sessions, profiles, and guest login."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def _init_user_records(self, conn: Any, user_id: int, display_name: str, avatar: str = "avatar-1") -> None:
        conn.execute(
            "INSERT INTO user_profiles (user_id, display_name, avatar) VALUES (?, ?, ?)",
            (user_id, display_name, avatar),
        )
        conn.execute("INSERT INTO user_statistics (user_id) VALUES (?)", (user_id,))
        conn.execute("INSERT INTO user_ratings (user_id) VALUES (?)", (user_id,))
        conn.execute(
            """
            INSERT INTO leaderboards (user_id, scope, rating, xp, accuracy, quizzes_played)
            VALUES (?, 'global', 1000, 0, 0.0, 0)
            """,
            (user_id,),
        )
        achievements = conn.execute("SELECT id FROM achievements WHERE is_active = 1").fetchall()
        for ach in achievements:
            conn.execute(
                "INSERT OR IGNORE INTO user_achievements (user_id, achievement_id, progress, unlocked) VALUES (?, ?, 0, 0)",
                (user_id, ach["id"]),
            )

    def create_session(self, user_id: int, remember_me: bool = False) -> tuple[str, int]:
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        ttl_hours = 24 * 30 if remember_me else 24
        expires_at = _utc_now_str(ttl_hours)
        with self.db.transaction() as conn:
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id, remember_me, expires_at) VALUES (?, ?, ?, ?)",
                (token_hash, user_id, 1 if remember_me else 0, expires_at),
            )
            conn.execute(
                "UPDATE users SET last_login_at = datetime('now') WHERE id = ?",
                (user_id,),
            )
        return raw_token, ttl_hours * 3600

    def register(
        self,
        username: str,
        email: str,
        password: str,
        display_name: str | None = None,
        avatar: str = "avatar-1",
        remember_me: bool = True,
    ) -> tuple[dict[str, Any], str, int]:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        display = (display_name or username).strip()[:32]

        if not USERNAME_RE.match(username):
            raise AuthError("Username must be 3-24 characters (letters, numbers, underscores).")
        if not EMAIL_RE.match(email):
            raise AuthError("Please provide a valid email address.")
        if len(password or "") < 6:
            raise AuthError("Password must be at least 6 characters long.")

        if self.db.query_one("SELECT id FROM users WHERE username = ?", (username,)):
            raise AuthError("Username is already taken.", 409)
        if self.db.query_one("SELECT id FROM users WHERE email = ?", (email,)):
            raise AuthError("An account with this email already exists.", 409)

        pw_hash = hash_password(password)
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, email, password_hash, role, is_guest) VALUES (?, ?, ?, 'user', 0)",
                (username, email, pw_hash),
            )
            user_id = int(cur.lastrowid)
            self._init_user_records(conn, user_id, display or username, avatar)
            conn.execute(
                "INSERT INTO activity_logs (user_id, event_type, title) VALUES (?, 'account', ?)",
                (user_id, "Joined NexusQuiz Platform"),
            )

        token, max_age = self.create_session(user_id, remember_me=remember_me)
        user_data = self.get_user_bundle(user_id)
        return user_data, token, max_age

    def login(self, identifier: str, password: str, remember_me: bool = False) -> tuple[dict[str, Any], str, int]:
        identifier = (identifier or "").strip()
        if not identifier or not password:
            raise AuthError("Username/email and password are required.")

        row = self.db.query_one(
            "SELECT * FROM users WHERE (username = ? OR email = ?) AND is_guest = 0",
            (identifier, identifier.lower()),
        )
        if not row or not verify_password(password, row["password_hash"]):
            raise AuthError("Invalid credentials.", 401)
        if not row["is_active"]:
            raise AuthError("This account has been deactivated by an administrator.", 403)

        token, max_age = self.create_session(int(row["id"]), remember_me=remember_me)
        return self.get_user_bundle(int(row["id"])), token, max_age

    def login_guest(self) -> tuple[dict[str, Any], str, int]:
        suffix = secrets.token_hex(3).upper()
        username = f"Guest_{suffix}"
        pw_hash = hash_password(secrets.token_urlsafe(16))
        with self.db.transaction() as conn:
            cur = conn.execute(
                "INSERT INTO users (username, email, password_hash, role, is_guest) VALUES (?, NULL, ?, 'user', 1)",
                (username, pw_hash),
            )
            user_id = int(cur.lastrowid)
            self._init_user_records(conn, user_id, f"Guest {suffix}", "avatar-guest")
        token, max_age = self.create_session(user_id, remember_me=False)
        return self.get_user_bundle(user_id), token, max_age

    def logout(self, raw_token: str | None) -> None:
        if not raw_token:
            return
        self.db.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(raw_token),))

    def authenticate_token(self, raw_token: str | None) -> dict[str, Any] | None:
        if not raw_token:
            return None
        row = self.db.query_one(
            """
            SELECT s.user_id, s.expires_at, u.is_active
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
            """,
            (_hash_token(raw_token),),
        )
        if not row or not row["is_active"]:
            return None
        if row["expires_at"] < _utc_now_str():
            self.logout(raw_token)
            return None
        return self.get_user_bundle(int(row["user_id"]))

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        user = self.db.query_one("SELECT * FROM users WHERE id = ?", (user_id,))
        if not user or user["is_guest"]:
            raise AuthError("Guest accounts cannot change passwords. Please register an account.", 403)
        if not verify_password(current_password, user["password_hash"]):
            raise AuthError("Current password is incorrect.", 401)
        if len(new_password or "") < 6:
            raise AuthError("New password must be at least 6 characters long.")
        new_hash = hash_password(new_password)
        with self.db.transaction() as conn:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
            conn.execute(
                "INSERT INTO activity_logs (user_id, event_type, title) VALUES (?, 'security', ?)",
                (user_id, "Updated account password"),
            )

    def update_profile(self, user_id: int, data: dict[str, Any]) -> dict[str, Any]:
        profile = self.db.query_one("SELECT * FROM user_profiles WHERE user_id = ?", (user_id,))
        if not profile:
            raise AuthError("Profile not found.", 404)

        display_name = str(data.get("display_name", profile["display_name"])).strip()[:32]
        if not display_name:
            raise AuthError("Display name cannot be empty.")
        avatar = str(data.get("avatar", profile["avatar"])).strip()[:256]
        bio = str(data.get("bio", profile["bio"])).strip()[:240]
        theme = data.get("theme", profile["theme"])
        if theme not in ("dark", "light"):
            theme = profile["theme"]
        sound_enabled = 1 if data.get("sound_enabled", bool(profile["sound_enabled"])) else 0

        # Validate custom avatar URL if provided
        if avatar.startswith("http://") or avatar.startswith("https://"):
            pass
        elif avatar.startswith("data:image/"):
            raise AuthError("Please choose a preset avatar or HTTPS image URL.")

        self.db.execute(
            """
            UPDATE user_profiles
            SET display_name = ?, avatar = ?, bio = ?, theme = ?, sound_enabled = ?, updated_at = datetime('now')
            WHERE user_id = ?
            """,
            (display_name, avatar, bio, theme, sound_enabled, user_id),
        )
        return self.get_user_bundle(user_id)

    def get_user_bundle(self, user_id: int) -> dict[str, Any]:
        row = self.db.query_one(
            """
            SELECT u.id, u.username, u.email, u.role, u.is_guest, u.is_active, u.created_at, u.last_login_at,
                   p.display_name, p.avatar, p.bio, p.theme, p.sound_enabled,
                   s.total_quizzes, s.total_questions_answered, s.total_correct, s.best_score,
                   s.best_accuracy, s.avg_time_sec, s.current_streak, s.longest_streak, s.last_activity_date,
                   r.xp, r.level, r.level_title, r.rating, r.peak_rating, r.competitive_rank,
                   r.ranked_played, r.ranked_wins
            FROM users u
            JOIN user_profiles p ON p.user_id = u.id
            JOIN user_statistics s ON s.user_id = u.id
            JOIN user_ratings r ON r.user_id = u.id
            WHERE u.id = ?
            """,
            (user_id,),
        )
        if not row:
            raise AuthError("User not found.", 404)
        total_q = row["total_questions_answered"] or 0
        overall_acc = round((row["total_correct"] / total_q) * 100, 1) if total_q > 0 else 0.0
        return {
            "id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "role": row["role"],
            "is_guest": bool(row["is_guest"]),
            "is_active": bool(row["is_active"]),
            "created_at": row["created_at"],
            "last_login_at": row["last_login_at"],
            "profile": {
                "display_name": row["display_name"],
                "avatar": row["avatar"],
                "bio": row["bio"],
                "theme": row["theme"],
                "sound_enabled": bool(row["sound_enabled"]),
            },
            "stats": {
                "total_quizzes": row["total_quizzes"],
                "total_questions_answered": total_q,
                "total_correct": row["total_correct"],
                "overall_accuracy": overall_acc,
                "best_score": row["best_score"],
                "best_accuracy": round(row["best_accuracy"], 1),
                "avg_time_sec": round(row["avg_time_sec"], 1),
                "current_streak": row["current_streak"],
                "longest_streak": row["longest_streak"],
                "last_activity_date": row["last_activity_date"],
            },
            "gamification": {
                "xp": row["xp"],
                "level": row["level"],
                "level_title": row["level_title"],
                "rating": row["rating"],
                "peak_rating": row["peak_rating"],
                "competitive_rank": row["competitive_rank"],
                "ranked_played": row["ranked_played"],
                "ranked_wins": row["ranked_wins"],
            },
        }
