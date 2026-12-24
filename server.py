"""NexusQuiz Platform HTTP Server & REST API Entry Point.

Run with:
    python server.py
Then open:
    http://127.0.0.1:8080
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from backend.auth import AuthError, AuthService
from backend.database import Database
from backend.multiplayer import MultiplayerService
from backend.quiz_engine import QuizEngine, QuizError
from backend.seed_data import seed_database

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
SESSION_COOKIE = "nexusquiz_session"


def create_app(db_path: str | None = None) -> dict[str, Any]:
    """Initialize database, seed initial data, and construct core services."""
    db = Database(db_path) if db_path else Database()
    seed_database(db)
    auth = AuthService(db)
    engine = QuizEngine(db)
    multiplayer = MultiplayerService(db, engine)
    return {"db": db, "auth": auth, "engine": engine, "multiplayer": multiplayer}


class NexusRequestHandler(BaseHTTPRequestHandler):
    """Handles REST JSON endpoints and static SPA frontend assets."""

    server_version = "NexusQuiz/2.0"

    @property
    def app(self) -> dict[str, Any]:
        return self.server.app  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: Any) -> None:
        # Concise request logging
        sys.stdout.write(f"[NexusQuiz] {self.address_string()} - {format % args}\n")

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        if length > 1_000_000:
            raise QuizError("Request payload too large.", 413)
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw) if raw.strip() else {}
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError as exc:
            raise QuizError(f"Invalid JSON payload: {exc}", 400) from exc

    def _get_session_token(self) -> str | None:
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:].strip()
        cookie_header = self.headers.get("Cookie", "")
        if cookie_header:
            c = cookies.SimpleCookie()
            c.load(cookie_header)
            if SESSION_COOKIE in c:
                return c[SESSION_COOKIE].value
        return None

    def _current_user(self) -> dict[str, Any] | None:
        token = self._get_session_token()
        return self.app["auth"].authenticate_token(token)

    def _require_user(self) -> dict[str, Any]:
        user = self._current_user()
        if not user:
            raise AuthError("Authentication required. Please sign in.", 401)
        return user

    def _require_admin(self) -> dict[str, Any]:
        user = self._require_user()
        if user["role"] != "admin":
            raise AuthError("Administrator privileges required.", 403)
        return user

    def _send_json(self, status: int, data: Any, cookie_header: str | None = None) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if cookie_header:
            self.send_header("Set-Cookie", cookie_header)
        self.end_headers()
        self.wfile.write(body)

    def _format_cookie(self, token: str, max_age: int) -> str:
        return f"{SESSION_COOKIE}={token}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax"

    def _clear_cookie(self) -> str:
        return f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"

    def _serve_static(self, rel_path: str) -> None:
        clean_rel = rel_path.lstrip("/") or "index.html"
        target = os.path.abspath(os.path.join(FRONTEND_DIR, clean_rel))
        if not target.startswith(os.path.abspath(FRONTEND_DIR)):
            self._send_json(403, {"error": "Forbidden"})
            return
        if not os.path.isfile(target):
            # SPA fallback to index.html for non-API routes without extension
            if "." not in os.path.basename(clean_rel):
                target = os.path.join(FRONTEND_DIR, "index.html")
            else:
                self._send_json(404, {"error": "Asset not found"})
                return

        mime, _ = mimetypes.guess_type(target)
        with open(target, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if not path.startswith("/api/"):
            if method == "GET":
                self._serve_static(path)
            else:
                self._send_json(405, {"error": "Method not allowed"})
            return

        try:
            self._handle_api(method, path, qs)
        except AuthError as err:
            self._send_json(err.status_code, {"error": str(err)})
        except QuizError as err:
            self._send_json(err.status_code, {"error": str(err)})
        except Exception as exc:
            self._send_json(500, {"error": f"Internal server error: {exc}"})

    def _handle_api(self, method: str, path: str, qs: dict[str, list[str]]) -> None:
        auth: AuthService = self.app["auth"]
        engine: QuizEngine = self.app["engine"]
        mp: MultiplayerService = self.app["multiplayer"]

        # --- Health & Auth ---
        if method == "GET" and path == "/api/health":
            self._send_json(200, {"status": "ok", "platform": "NexusQuiz"})
            return

        if method == "GET" and path == "/api/auth/me":
            user = self._current_user()
            self._send_json(200, {"authenticated": user is not None, "user": user})
            return

        if method == "POST" and path == "/api/auth/register":
            body = self._read_json_body()
            user, token, max_age = auth.register(
                username=body.get("username", ""),
                email=body.get("email", ""),
                password=body.get("password", ""),
                display_name=body.get("display_name"),
                avatar=body.get("avatar", "avatar-1"),
                remember_me=bool(body.get("remember_me", True)),
            )
            self._send_json(201, {"user": user, "token": token}, cookie_header=self._format_cookie(token, max_age))
            return

        if method == "POST" and path == "/api/auth/login":
            body = self._read_json_body()
            user, token, max_age = auth.login(
                identifier=body.get("identifier", ""),
                password=body.get("password", ""),
                remember_me=bool(body.get("remember_me", False)),
            )
            self._send_json(200, {"user": user, "token": token}, cookie_header=self._format_cookie(token, max_age))
            return

        if method == "POST" and path == "/api/auth/guest":
            user, token, max_age = auth.login_guest()
            self._send_json(201, {"user": user, "token": token}, cookie_header=self._format_cookie(token, max_age))
            return

        if method == "POST" and path == "/api/auth/logout":
            auth.logout(self._get_session_token())
            self._send_json(200, {"logged_out": True}, cookie_header=self._clear_cookie())
            return

        if method == "POST" and path == "/api/auth/change-password":
            user = self._require_user()
            body = self._read_json_body()
            auth.change_password(user["id"], body.get("current_password", ""), body.get("new_password", ""))
            self._send_json(200, {"message": "Password updated successfully."})
            return

        # --- Profile ---
        if method == "PUT" and path == "/api/profile":
            user = self._require_user()
            body = self._read_json_body()
            updated = auth.update_profile(user["id"], body)
            self._send_json(200, {"user": updated})
            return

        # --- Categories & Dashboard ---
        if method == "GET" and path == "/api/categories":
            self._send_json(200, {"categories": engine.get_categories()})
            return

        if method == "GET" and path == "/api/dashboard":
            user = self._require_user()
            self._send_json(200, engine.get_dashboard(user["id"], user))
            return

        # --- Quiz Session Lifecycle ---
        if method == "POST" and path == "/api/quiz/start":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(201, engine.start_quiz(user["id"], body))
            return

        if method == "POST" and path == "/api/quiz/lifeline":
            user = self._require_user()
            body = self._read_json_body()
            res = engine.use_lifeline(
                user["id"],
                int(body.get("session_id", 0)),
                str(body.get("lifeline", "")),
                int(body.get("question_index", 0)),
            )
            self._send_json(200, res)
            return

        if method == "POST" and path == "/api/quiz/check-answer":
            user = self._require_user()
            body = self._read_json_body()
            res = engine.check_answer(
                user["id"],
                int(body.get("session_id", 0)),
                int(body.get("question_index", 0)),
                int(body.get("selected_option", -1)),
            )
            self._send_json(200, res)
            return

        if method == "POST" and path == "/api/quiz/submit":
            user = self._require_user()
            body = self._read_json_body()
            res = engine.submit_quiz(user["id"], int(body.get("session_id", 0)), body)
            self._send_json(200, res)
            return

        if method == "GET" and path.startswith("/api/quiz/review/"):
            user = self._require_user()
            sid = int(path.rsplit("/", 1)[-1])
            self._send_json(200, engine.get_session_review(user["id"], sid))
            return

        if method == "POST" and path == "/api/quiz/generate":
            user = self._require_user()
            body = self._read_json_body()
            res = engine.generate_dynamic_questions(
                user["id"],
                int(body.get("category_id", 1)),
                str(body.get("difficulty", "medium")),
                int(body.get("count", 5)),
            )
            self._send_json(201, res)
            return

        # --- Leaderboards, Achievements, Analytics, Bookmarks, Reports, Friends ---
        if method == "GET" and path == "/api/leaderboards":
            user = self._require_user()
            scope = qs.get("scope", ["global"])[0]
            cat_str = qs.get("category_id", [""])[0]
            cat_id = int(cat_str) if cat_str.isdigit() else None
            self._send_json(200, engine.get_leaderboard(user["id"], scope=scope, category_id=cat_id))
            return

        if method == "GET" and path == "/api/achievements":
            user = self._require_user()
            self._send_json(200, {"achievements": engine.get_achievements(user["id"])})
            return

        if method == "GET" and path == "/api/analytics":
            user = self._require_user()
            self._send_json(200, engine.get_analytics(user["id"]))
            return

        if method == "GET" and path == "/api/dsa/diagnostics":
            user = self._require_user()
            self._send_json(200, engine.get_dsa_diagnostics(user["id"]))
            return

        if method == "GET" and path == "/api/bookmarks":
            user = self._require_user()
            self._send_json(200, {"bookmarks": engine.get_bookmarks(user["id"])})
            return

        if method == "POST" and path == "/api/bookmarks/toggle":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, engine.toggle_bookmark(user["id"], int(body.get("question_id", 0))))
            return

        if method == "POST" and path == "/api/questions/report":
            user = self._require_user()
            body = self._read_json_body()
            res = engine.report_question(user["id"], int(body.get("question_id", 0)), str(body.get("reason", "")))
            self._send_json(201, res)
            return

        if method == "GET" and path == "/api/friends":
            user = self._require_user()
            self._send_json(200, engine.get_friends_overview(user["id"]))
            return

        if method == "POST" and path == "/api/friends/add":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, engine.add_friend(user["id"], str(body.get("username", ""))))
            return

        if method == "DELETE" and path.startswith("/api/friends/"):
            user = self._require_user()
            fid = int(path.rsplit("/", 1)[-1])
            engine.remove_friend(user["id"], fid)
            self._send_json(200, {"removed": True})
            return

        # --- Multiplayer Rooms ---
        if method == "POST" and path == "/api/multiplayer/create":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(201, mp.create_room(user["id"], body))
            return

        if method == "POST" and path == "/api/multiplayer/join":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, mp.join_room(user["id"], str(body.get("room_code", ""))))
            return

        if method == "POST" and path == "/api/multiplayer/ready":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, mp.toggle_ready(user["id"], str(body.get("room_code", ""))))
            return

        if method == "POST" and path == "/api/multiplayer/start":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, mp.start_room_match(user["id"], str(body.get("room_code", ""))))
            return

        if method == "POST" and path == "/api/multiplayer/quiz":
            user = self._require_user()
            body = self._read_json_body()
            self._send_json(200, mp.get_my_quiz_for_room(user["id"], str(body.get("room_code", ""))))
            return

        if method == "GET" and path.startswith("/api/multiplayer/room/"):
            user = self._require_user()
            code = path.rsplit("/", 1)[-1]
            self._send_json(200, mp.get_room(code, user["id"]))
            return

        # --- Admin Routes ---
        if path.startswith("/api/admin/"):
            admin = self._require_admin()

            if method == "GET" and path == "/api/admin/overview":
                self._send_json(200, engine.admin_overview())
                return

            if method == "GET" and path == "/api/admin/questions":
                search = qs.get("search", [""])[0]
                cat_str = qs.get("category_id", [""])[0]
                cat_id = int(cat_str) if cat_str.isdigit() else None
                diff = qs.get("difficulty", [""])[0]
                page = int(qs.get("page", ["1"])[0])
                self._send_json(200, engine.admin_list_questions(search=search, category_id=cat_id, difficulty=diff, page=page))
                return

            if method == "POST" and path == "/api/admin/questions":
                body = self._read_json_body()
                self._send_json(201, engine.admin_save_question(admin["id"], body))
                return

            if method == "PUT" and path.startswith("/api/admin/questions/"):
                qid = int(path.rsplit("/", 1)[-1])
                body = self._read_json_body()
                self._send_json(200, engine.admin_save_question(admin["id"], body, question_id=qid))
                return

            if method == "DELETE" and path.startswith("/api/admin/questions/"):
                qid = int(path.rsplit("/", 1)[-1])
                engine.admin_delete_question(qid)
                self._send_json(200, {"deleted": True})
                return

            if method == "POST" and path == "/api/admin/categories":
                body = self._read_json_body()
                self._send_json(201, engine.admin_create_category(body))
                return

            if method == "GET" and path == "/api/admin/users":
                self._send_json(200, {"users": engine.admin_list_users()})
                return

            if method == "PUT" and path.startswith("/api/admin/users/"):
                uid = int(path.rsplit("/", 1)[-1])
                body = self._read_json_body()
                engine.admin_update_user(uid, body)
                self._send_json(200, {"updated": True})
                return

            if method == "GET" and path == "/api/admin/reports":
                self._send_json(200, {"reports": engine.admin_list_reports()})
                return

            if method == "PUT" and path.startswith("/api/admin/reports/"):
                rid = int(path.rsplit("/", 1)[-1])
                body = self._read_json_body()
                engine.admin_resolve_report(rid, str(body.get("status", "resolved")), str(body.get("admin_note", "")))
                self._send_json(200, {"resolved": True})
                return

            if method == "POST" and path == "/api/admin/achievements":
                body = self._read_json_body()
                self._send_json(201, engine.admin_save_achievement(body))
                return

        self._send_json(404, {"error": f"Endpoint not found: {method} {path}"})


def run_server(host: str = "127.0.0.1", port: int = 8080, db_path: str | None = None) -> None:
    app = create_app(db_path=db_path)
    httpd = ThreadingHTTPServer((host, port), NexusRequestHandler)
    httpd.app = app  # type: ignore[attr-defined]
    print(f"NexusQuiz Platform running at http://{host}:{port}")
    print("Demo Accounts: admin / Admin@123  |  fakhar / Quiz@123")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down NexusQuiz server...")
        httpd.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    run_server(port=port)
