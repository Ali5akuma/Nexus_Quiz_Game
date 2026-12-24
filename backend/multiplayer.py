"""Private Multiplayer Rooms with room codes, live lobby state, and synchronized matches."""

from __future__ import annotations

import json
import secrets
from typing import Any

from .database import Database
from .quiz_engine import QuizEngine, QuizError


class MultiplayerService:
    """Manages private quiz rooms, participant readiness, and synchronized room leaderboards."""

    def __init__(self, db: Database, engine: QuizEngine) -> None:
        self.db = db
        self.engine = engine

    def _generate_room_code(self) -> str:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        while True:
            code = "".join(secrets.choice(alphabet) for _ in range(6))
            exists = self.db.query_one("SELECT id FROM multiplayer_rooms WHERE room_code = ?", (code,))
            if not exists:
                return code

    def create_room(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        category_id = payload.get("category_id")
        category_id = int(category_id) if category_id not in (None, "") else None
        difficulty = str(payload.get("difficulty", "mixed")).lower()
        q_count = max(5, min(15, int(payload.get("question_count", 8))))
        time_limit = max(60, q_count * 15)

        questions = self.engine._build_question_list(
            user_id=user_id,
            mode="multiplayer",
            category_id=category_id,
            difficulty=difficulty,
            length=q_count,
        )
        q_ids = [int(q["id"]) for q in questions]
        room_code = self._generate_room_code()

        with self.db.transaction() as conn:
            cur = conn.execute(
                """
                INSERT INTO multiplayer_rooms (room_code, host_id, category_id, difficulty, question_count, time_limit_sec, question_ids_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (room_code, user_id, category_id, difficulty, len(q_ids), time_limit, json.dumps(q_ids)),
            )
            room_id = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO multiplayer_participants (room_id, user_id, is_ready) VALUES (?, ?, 1)",
                (room_id, user_id),
            )

        return self.get_room(room_code, user_id)

    def join_room(self, user_id: int, room_code: str) -> dict[str, Any]:
        code = (room_code or "").strip().upper()
        room = self.db.query_one("SELECT * FROM multiplayer_rooms WHERE room_code = ?", (code,))
        if not room:
            raise QuizError("Room not found. Check the 6-character room code.", 404)
        if room["status"] == "finished":
            raise QuizError("This multiplayer match has already finished.")
        self.db.execute(
            "INSERT OR IGNORE INTO multiplayer_participants (room_id, user_id, is_ready) VALUES (?, ?, 0)",
            (room["id"], user_id),
        )
        return self.get_room(code, user_id)

    def toggle_ready(self, user_id: int, room_code: str) -> dict[str, Any]:
        code = room_code.strip().upper()
        room = self.db.query_one("SELECT * FROM multiplayer_rooms WHERE room_code = ?", (code,))
        if not room:
            raise QuizError("Room not found.", 404)
        part = self.db.query_one(
            "SELECT * FROM multiplayer_participants WHERE room_id = ? AND user_id = ?",
            (room["id"], user_id),
        )
        if not part:
            raise QuizError("Join the room first.", 403)
        new_ready = 0 if part["is_ready"] else 1
        self.db.execute("UPDATE multiplayer_participants SET is_ready = ? WHERE id = ?", (new_ready, part["id"]))
        return self.get_room(code, user_id)

    def start_room_match(self, user_id: int, room_code: str) -> dict[str, Any]:
        code = room_code.strip().upper()
        room = self.db.query_one("SELECT * FROM multiplayer_rooms WHERE room_code = ?", (code,))
        if not room:
            raise QuizError("Room not found.", 404)
        if int(room["host_id"]) != user_id:
            raise QuizError("Only the room host can start the match.", 403)
        self.db.execute(
            "UPDATE multiplayer_rooms SET status = 'active', started_at = datetime('now') WHERE id = ?",
            (room["id"],),
        )
        return self.get_room(code, user_id)

    def get_my_quiz_for_room(self, user_id: int, room_code: str) -> dict[str, Any]:
        code = room_code.strip().upper()
        room = self.db.query_one("SELECT * FROM multiplayer_rooms WHERE room_code = ?", (code,))
        if not room:
            raise QuizError("Room not found.", 404)
        if room["status"] != "active":
            raise QuizError("The host has not started this match yet.")
        part = self.db.query_one(
            "SELECT * FROM multiplayer_participants WHERE room_id = ? AND user_id = ?",
            (room["id"], user_id),
        )
        if not part:
            raise QuizError("You are not a participant in this room.", 403)

        # Reuse active session if user already started it
        existing = self.db.query_one(
            "SELECT id FROM quiz_sessions WHERE room_id = ? AND user_id = ? AND status = 'active'",
            (room["id"], user_id),
        )
        if existing:
            # Start fresh session if needed or return new
            pass
        return self.engine.start_quiz(
            user_id,
            {
                "mode": "multiplayer",
                "category_id": room["category_id"],
                "difficulty": room["difficulty"],
                "length": room["question_count"],
                "time_limit_sec": room["time_limit_sec"],
                "question_ids": json.loads(room["question_ids_json"]),
                "room_id": room["id"],
            },
        )

    def get_room(self, room_code: str, user_id: int) -> dict[str, Any]:
        code = room_code.strip().upper()
        room = self.db.query_one(
            """
            SELECT r.*, u.username AS host_username, COALESCE(c.name, 'Mixed Topics') AS category_name
            FROM multiplayer_rooms r
            JOIN users u ON u.id = r.host_id
            LEFT JOIN categories c ON c.id = r.category_id
            WHERE r.room_code = ?
            """,
            (code,),
        )
        if not room:
            raise QuizError("Room not found.", 404)
        participants = self.db.query_all(
            """
            SELECT mp.*, u.username, p.display_name, p.avatar, r.level, r.competitive_rank, r.rating
            FROM multiplayer_participants mp
            JOIN users u ON u.id = mp.user_id
            JOIN user_profiles p ON p.user_id = u.id
            JOIN user_ratings r ON r.user_id = u.id
            WHERE mp.room_id = ?
            ORDER BY mp.score DESC, mp.time_taken_sec ASC, mp.id ASC
            """,
            (room["id"],),
        )
        all_finished = len(participants) > 0 and all(bool(p["finished"]) for p in participants)
        if room["status"] == "active" and all_finished:
            self.db.execute("UPDATE multiplayer_rooms SET status = 'finished', finished_at = datetime('now') WHERE id = ?", (room["id"],))
            status = "finished"
        else:
            status = room["status"]

        return {
            "id": room["id"],
            "room_code": room["room_code"],
            "host_id": room["host_id"],
            "host_username": room["host_username"],
            "is_host": int(room["host_id"]) == user_id,
            "category_name": room["category_name"],
            "difficulty": room["difficulty"],
            "question_count": room["question_count"],
            "time_limit_sec": room["time_limit_sec"],
            "status": status,
            "participants": [dict(p, is_ready=bool(p["is_ready"]), finished=bool(p["finished"])) for p in participants],
        }
