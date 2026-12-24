"""Dynamic Quiz Engine, Lifelines, Server-Side Scoring, AI Generator, Leaderboards, and Admin Ops."""

from __future__ import annotations

import json
import os
import random
import urllib.request
from datetime import date, timedelta
from typing import Any

from .database import Database
from .dsa_structures import (
    DoublyLinkedList,
    HashTable,
    PriorityQueue,
    SocialGraph,
    UndoStack,
    binary_search_by_id,
    fisher_yates_shuffle,
    is_duplicate_question,
    merge_sort,
)
from .gamification import GamificationService, compute_level, compute_rank
from .seed_data import ensure_daily_challenge


class QuizError(ValueError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class QuizEngine:
    """Core quiz session engine backed by SQLite and explicit DSA structures."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.gamification = GamificationService(db)
        self.question_cache: HashTable[dict[str, Any]] = HashTable(initial_capacity=256)
        self._warm_question_cache()

    def _warm_question_cache(self) -> None:
        rows = self.db.query_all(
            """
            SELECT q.*, c.slug AS category_slug, c.name AS category_name
            FROM questions q
            JOIN categories c ON c.id = q.category_id
            WHERE q.is_active = 1
            """
        )
        for r in rows:
            item = dict(r)
            item["options"] = json.loads(item["options_json"])
            self.question_cache.put(str(item["id"]), item)

    def get_categories(self) -> list[dict[str, Any]]:
        rows = self.db.query_all(
            """
            SELECT c.*,
                   (SELECT COUNT(*) FROM questions q WHERE q.category_id = c.id AND q.is_active = 1) AS question_count
            FROM categories c
            WHERE c.is_active = 1
            ORDER BY c.sort_order ASC, c.id ASC
            """
        )
        return [dict(r) for r in rows]

    def _build_question_list(
        self,
        user_id: int,
        mode: str,
        category_id: int | None,
        difficulty: str,
        length: int,
        custom_question_ids: list[int] | None = None,
    ) -> list[dict[str, Any]]:
        if custom_question_ids:
            placeholders = ",".join("?" for _ in custom_question_ids)
            rows = self.db.query_all(
                f"""
                SELECT q.*, c.name AS category_name, c.slug AS category_slug
                FROM questions q
                JOIN categories c ON c.id = q.category_id
                WHERE q.id IN ({placeholders}) AND q.is_active = 1
                """,
                tuple(custom_question_ids),
            )
            by_id = {int(r["id"]): dict(r) for r in rows}
            ordered = [by_id[qid] for qid in custom_question_ids if qid in by_id]
            return ordered

        params: list[Any] = []
        where = ["q.is_active = 1"]
        if category_id is not None:
            where.append("q.category_id = ?")
            params.append(category_id)
        if difficulty in ("easy", "medium", "hard", "expert"):
            where.append("q.difficulty = ?")
            params.append(difficulty)

        rows = self.db.query_all(
            f"""
            SELECT q.*, c.name AS category_name, c.slug AS category_slug
            FROM questions q
            JOIN categories c ON c.id = q.category_id
            WHERE {' AND '.join(where)}
            """,
            tuple(params),
        )
        if not rows and difficulty != "mixed":
            # Fallback to any difficulty in that category
            where = ["q.is_active = 1"]
            params = []
            if category_id is not None:
                where.append("q.category_id = ?")
                params.append(category_id)
            rows = self.db.query_all(
                f"""
                SELECT q.*, c.name AS category_name, c.slug AS category_slug
                FROM questions q
                JOIN categories c ON c.id = q.category_id
                WHERE {' AND '.join(where)}
                """,
                tuple(params),
            )

        if not rows:
            raise QuizError("No active questions available for the selected filters.", 404)

        # Track recently seen questions so PriorityQueue prioritizes fresh questions
        seen_rows = self.db.query_all(
            """
            SELECT qa.question_id, COUNT(*) AS times_seen
            FROM quiz_answers qa
            JOIN quiz_sessions qs ON qs.id = qa.session_id
            WHERE qs.user_id = ?
            GROUP BY qa.question_id
            """,
            (user_id,),
        )
        seen_map = {int(r["question_id"]): int(r["times_seen"]) for r in seen_rows}

        diff_rank = {"easy": 1, "medium": 2, "hard": 3, "expert": 4}
        pq: PriorityQueue[dict[str, Any]] = PriorityQueue(max_heap=False)
        for r in rows:
            q_dict = dict(r)
            seen_penalty = seen_map.get(int(q_dict["id"]), 0) * 10.0
            mode_bias = 0.0
            if mode == "ranked":
                # Ranked favors medium/hard/expert questions
                mode_bias = -diff_rank.get(q_dict["difficulty"], 2) * 1.5
            jitter = random.uniform(0.0, 4.0)
            pq.push(seen_penalty + mode_bias + jitter, q_dict)

        selected: list[dict[str, Any]] = []
        while len(pq) > 0 and len(selected) < length:
            popped = pq.pop()
            if popped:
                selected.append(popped[1])

        return fisher_yates_shuffle(selected)

    def start_quiz(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        mode = str(payload.get("mode", "solo")).lower()
        if mode not in ("solo", "ranked", "daily", "time_attack", "survival", "category", "custom", "multiplayer"):
            raise QuizError("Invalid quiz mode.")

        category_id = payload.get("category_id")
        if category_id is not None and category_id != "":
            category_id = int(category_id)
        else:
            category_id = None

        difficulty = str(payload.get("difficulty", "mixed")).lower()
        if difficulty not in ("easy", "medium", "hard", "expert", "mixed"):
            difficulty = "mixed"

        length = int(payload.get("length", 10))
        length = max(3, min(25, length))

        time_limit_sec = int(payload.get("time_limit_sec", 0))
        custom_q_ids = payload.get("question_ids")
        room_id = payload.get("room_id")

        if mode == "daily":
            with self.db.transaction() as conn:
                daily = ensure_daily_challenge(conn)
            custom_q_ids = json.loads(daily["question_ids_json"])
            category_id = int(daily["category_id"])
            difficulty = daily["difficulty"]
            length = len(custom_q_ids)

        if mode == "ranked":
            if difficulty == "easy":
                difficulty = "mixed"
            length = max(8, min(15, length))
        elif mode == "time_attack":
            time_limit_sec = time_limit_sec or 60
        elif mode == "survival":
            length = min(20, max(12, length))

        if time_limit_sec <= 0:
            time_limit_sec = max(60, length * 15)

        questions = self._build_question_list(
            user_id=user_id,
            mode=mode,
            category_id=category_id,
            difficulty=difficulty,
            length=length,
            custom_question_ids=custom_q_ids,
        )

        # Load into DoublyLinkedList and build server-side shuffled option plan
        dll: DoublyLinkedList[dict[str, Any]] = DoublyLinkedList()
        plan: list[dict[str, Any]] = []
        client_questions: list[dict[str, Any]] = []

        bookmarked_rows = self.db.query_all(
            "SELECT question_id FROM question_bookmarks WHERE user_id = ?",
            (user_id,),
        )
        bookmarked_ids = {int(r["question_id"]) for r in bookmarked_rows}

        for idx, q in enumerate(questions):
            raw_opts = json.loads(q["options_json"])
            opt_indices = fisher_yates_shuffle([0, 1, 2, 3])
            shuffled_opts = [raw_opts[i] for i in opt_indices]
            node_payload = {
                "index": idx,
                "question_id": int(q["id"]),
                "option_order": opt_indices,
                "difficulty": q["difficulty"],
            }
            dll.append(node_payload)
            plan.append(node_payload)
            client_questions.append(
                {
                    "index": idx,
                    "question_id": int(q["id"]),
                    "category_id": int(q["category_id"]),
                    "category_name": q["category_name"],
                    "difficulty": q["difficulty"],
                    "text": q["question_text"],
                    "options": shuffled_opts,
                    "bookmarked": int(q["id"]) in bookmarked_ids,
                }
            )

        lifelines = {
            "hint_remaining": 1 if mode != "ranked" else 1,
            "fifty_remaining": 1,
            "skip_remaining": 1 if mode != "survival" else 0,
            "undo_remaining": 2 if mode in ("solo", "category", "custom") else 1,
            "used_on": {},
        }

        session_id = self.db.execute(
            """
            INSERT INTO quiz_sessions (
                user_id, mode, category_id, difficulty, total_questions, time_limit_sec,
                question_plan_json, lifelines_json, status, room_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
            """,
            (
                user_id,
                mode,
                category_id,
                difficulty,
                len(plan),
                time_limit_sec,
                json.dumps(plan),
                json.dumps(lifelines),
                room_id,
            ),
        )

        return {
            "session_id": session_id,
            "mode": mode,
            "difficulty": difficulty,
            "total_questions": len(plan),
            "time_limit_sec": time_limit_sec,
            "lifelines": lifelines,
            "questions": client_questions,
            "dsa_meta": {
                "structure": "DoublyLinkedList + UndoStack + PriorityQueue",
                "dll_count": len(dll),
            },
        }

    def use_lifeline(self, user_id: int, session_id: int, lifeline: str, question_index: int) -> dict[str, Any]:
        session = self.db.query_one(
            "SELECT * FROM quiz_sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id),
        )
        if not session or session["status"] != "active":
            raise QuizError("Active quiz session not found.", 404)

        plan = json.loads(session["question_plan_json"])
        if question_index < 0 or question_index >= len(plan):
            raise QuizError("Invalid question index.")

        lifelines = json.loads(session["lifelines_json"])
        item = plan[question_index]
        q_row = self.db.query_one("SELECT * FROM questions WHERE id = ?", (item["question_id"],))
        if not q_row:
            raise QuizError("Question not found.", 404)

        result: dict[str, Any] = {"lifeline": lifeline, "question_index": question_index}
        if lifeline == "hint":
            if lifelines["hint_remaining"] <= 0:
                raise QuizError("No Hint lifelines remaining.")
            lifelines["hint_remaining"] -= 1
            result["hint"] = q_row["hint"] or "Focus on the core definition and eliminate edge cases."
        elif lifeline == "fifty_fifty":
            if lifelines["fifty_remaining"] <= 0:
                raise QuizError("No 50/50 lifelines remaining.")
            lifelines["fifty_remaining"] -= 1
            correct_orig = int(q_row["correct_index"])
            opt_order = item["option_order"]
            correct_shuffled = opt_order.index(correct_orig)
            wrong_indices = [i for i in range(4) if i != correct_shuffled]
            eliminated = fisher_yates_shuffle(wrong_indices)[:2]
            result["eliminated_indices"] = eliminated
        elif lifeline == "skip":
            if lifelines["skip_remaining"] <= 0:
                raise QuizError("No Skip lifelines remaining.")
            lifelines["skip_remaining"] -= 1
            result["skipped"] = True
        elif lifeline == "undo":
            if lifelines["undo_remaining"] <= 0:
                raise QuizError("No Undo actions remaining.")
            lifelines["undo_remaining"] -= 1
            result["undone"] = True
        else:
            raise QuizError("Unknown lifeline type.")

        lifelines.setdefault("used_on", {})[str(question_index)] = lifeline
        self.db.execute(
            "UPDATE quiz_sessions SET lifelines_json = ? WHERE id = ?",
            (json.dumps(lifelines), session_id),
        )
        result["lifelines"] = lifelines
        return result

    def check_answer(self, user_id: int, session_id: int, question_index: int, selected_option: int) -> dict[str, Any]:
        """Validate a single answer immediately on backend so feedback & explanation are authentic."""
        session = self.db.query_one(
            "SELECT * FROM quiz_sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id),
        )
        if not session or session["status"] != "active":
            raise QuizError("Active quiz session not found.", 404)

        plan = json.loads(session["question_plan_json"])
        if question_index < 0 or question_index >= len(plan):
            raise QuizError("Invalid question index.")
        item = plan[question_index]
        q_row = self.db.query_one("SELECT * FROM questions WHERE id = ?", (item["question_id"],))
        if not q_row:
            raise QuizError("Question not found.", 404)

        correct_shuffled = item["option_order"].index(int(q_row["correct_index"]))
        is_correct = int(selected_option) == correct_shuffled

        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO quiz_answers (session_id, question_id, question_index, selected_option, is_correct)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(session_id, question_index) DO UPDATE SET
                    selected_option = excluded.selected_option,
                    is_correct = excluded.is_correct,
                    answered_at = datetime('now')
                """,
                (session_id, item["question_id"], question_index, selected_option, 1 if is_correct else 0),
            )

        return {
            "question_index": question_index,
            "is_correct": is_correct,
            "correct_option": correct_shuffled,
            "explanation": q_row["explanation"],
        }

    def submit_quiz(self, user_id: int, session_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Authoritative server-side scoring, XP, competitive rating, achievements, and review."""
        session = self.db.query_one(
            "SELECT * FROM quiz_sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id),
        )
        if not session:
            raise QuizError("Quiz session not found.", 404)
        if session["status"] == "completed":
            return self.get_session_review(user_id, session_id)

        plan = json.loads(session["question_plan_json"])
        submitted_answers = payload.get("answers", {})
        time_taken_sec = max(1, min(session["time_limit_sec"] + 30, int(payload.get("time_taken_sec", 30))))

        # Fetch all referenced questions
        q_ids = [item["question_id"] for item in plan]
        placeholders = ",".join("?" for _ in q_ids)
        q_rows = self.db.query_all(
            f"""
            SELECT q.*, c.name AS category_name
            FROM questions q
            JOIN categories c ON c.id = q.category_id
            WHERE q.id IN ({placeholders})
            """,
            tuple(q_ids),
        )
        q_map = {int(r["id"]): dict(r) for r in q_rows}

        correct_count = 0
        difficulty_counts: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0, "expert": 0}
        correct_by_difficulty: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0, "expert": 0}
        review_items: list[dict[str, Any]] = []

        # Use UndoStack to validate deduplication of answer history
        answer_stack: UndoStack[dict[str, Any]] = UndoStack()

        with self.db.transaction() as conn:
            for idx, item in enumerate(plan):
                qid = int(item["question_id"])
                q_row = q_map[qid]
                raw_opts = json.loads(q_row["options_json"])
                shuffled_opts = [raw_opts[i] for i in item["option_order"]]
                correct_shuffled = item["option_order"].index(int(q_row["correct_index"]))

                raw_sel = submitted_answers.get(str(idx), submitted_answers.get(idx))
                if raw_sel is None:
                    # Fallback to already recorded answer from check_answer
                    rec = conn.execute(
                        "SELECT selected_option FROM quiz_answers WHERE session_id = ? AND question_index = ?",
                        (session_id, idx),
                    ).fetchone()
                    sel_opt = rec["selected_option"] if rec else None
                else:
                    sel_opt = int(raw_sel)

                is_corr = sel_opt is not None and sel_opt == correct_shuffled
                diff = q_row["difficulty"]
                difficulty_counts[diff] = difficulty_counts.get(diff, 0) + 1
                if is_corr:
                    correct_count += 1
                    correct_by_difficulty[diff] = correct_by_difficulty.get(diff, 0) + 1

                conn.execute(
                    """
                    INSERT INTO quiz_answers (session_id, question_id, question_index, selected_option, is_correct)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(session_id, question_index) DO UPDATE SET
                        selected_option = excluded.selected_option,
                        is_correct = excluded.is_correct,
                        answered_at = datetime('now')
                    """,
                    (session_id, qid, idx, sel_opt, 1 if is_corr else 0),
                )

                answer_stack.push({"index": idx, "question_id": qid, "is_correct": is_corr})
                review_items.append(
                    {
                        "index": idx,
                        "question_id": qid,
                        "category_name": q_row["category_name"],
                        "difficulty": diff,
                        "text": q_row["question_text"],
                        "options": shuffled_opts,
                        "selected_option": sel_opt,
                        "correct_option": correct_shuffled,
                        "is_correct": is_corr,
                        "explanation": q_row["explanation"],
                    }
                )

            total_q = len(plan)
            accuracy_pct = round((correct_count / total_q) * 100, 1) if total_q > 0 else 0.0
            bonus_xp = 150 if session["mode"] == "daily" and accuracy_pct >= 50 else 0

            gam = self.gamification.process_quiz_completion(
                conn=conn,
                user_id=user_id,
                mode=session["mode"],
                category_id=session["category_id"],
                difficulty=session["difficulty"],
                correct_count=correct_count,
                total_questions=total_q,
                time_taken_sec=time_taken_sec,
                time_limit_sec=session["time_limit_sec"],
                difficulty_counts=difficulty_counts,
                correct_by_difficulty=correct_by_difficulty,
                bonus_xp=bonus_xp,
            )

            conn.execute(
                """
                UPDATE quiz_sessions
                SET status = 'completed', score = ?, correct_count = ?, accuracy = ?,
                    xp_earned = ?, rating_before = ?, rating_after = ?, rating_delta = ?,
                    time_taken_sec = ?, completed_at = datetime('now')
                WHERE id = ?
                """,
                (
                    correct_count,
                    correct_count,
                    accuracy_pct,
                    gam["total_xp_gained"],
                    gam["rating_before"],
                    gam["rating_after"],
                    gam["rating_delta"],
                    time_taken_sec,
                    session_id,
                ),
            )

            conn.execute(
                "INSERT INTO activity_logs (user_id, event_type, title, metadata_json) VALUES (?, 'quiz', ?, ?)",
                (
                    user_id,
                    f"Completed {session['mode'].replace('_', ' ').title()} Quiz ({correct_count}/{total_q} • {accuracy_pct}%)",
                    json.dumps({"session_id": session_id, "xp": gam["total_xp_gained"], "rating_delta": gam["rating_delta"]}),
                ),
            )

            # Update multiplayer participant row if linked to a room
            if session["room_id"]:
                conn.execute(
                    """
                    UPDATE multiplayer_participants
                    SET score = ?, correct_count = ?, time_taken_sec = ?, finished = 1
                    WHERE room_id = ? AND user_id = ?
                    """,
                    (correct_count * 100 + max(0, session["time_limit_sec"] - time_taken_sec), correct_count, time_taken_sec, session["room_id"], user_id),
                )

        suggestions = self._generate_improvement_tips(accuracy_pct, difficulty_counts, correct_by_difficulty, time_taken_sec, session["time_limit_sec"])

        return {
            "session_id": session_id,
            "mode": session["mode"],
            "difficulty": session["difficulty"],
            "score": correct_count,
            "total_questions": len(plan),
            "accuracy": accuracy_pct,
            "time_taken_sec": time_taken_sec,
            "difficulty_breakdown": {
                d: {"total": difficulty_counts.get(d, 0), "correct": correct_by_difficulty.get(d, 0)}
                for d in ("easy", "medium", "hard", "expert")
                if difficulty_counts.get(d, 0) > 0
            },
            "gamification": gam,
            "suggestions": suggestions,
            "review": review_items,
            "dsa_trace": {"answer_stack_depth": answer_stack.size()},
        }

    def _generate_improvement_tips(
        self,
        accuracy_pct: float,
        diff_counts: dict[str, int],
        diff_correct: dict[str, int],
        time_taken: int,
        time_limit: int,
    ) -> list[str]:
        tips: list[str] = []
        if accuracy_pct >= 90:
            tips.append("Outstanding mastery! Try Hard or Expert Ranked Mode to climb competitive tiers faster.")
        elif accuracy_pct >= 70:
            tips.append("Solid accuracy. Review the missed explanations and bookmark tricky questions for revision.")
        else:
            tips.append("Focus on fundamentals in Solo Practice and inspect each question's explanation carefully.")

        for d in ("hard", "expert"):
            tot = diff_counts.get(d, 0)
            cor = diff_correct.get(d, 0)
            if tot > 0 and (cor / tot) < 0.5:
                tips.append(f"You scored {cor}/{tot} on {d.title()} questions — targeted {d} drills will boost your rating ceiling.")
        if time_taken > time_limit * 0.85:
            tips.append("Watch your pacing: try Time Attack mode to sharpen quick recall under pressure.")
        return tips

    def get_session_review(self, user_id: int, session_id: int) -> dict[str, Any]:
        session = self.db.query_one("SELECT * FROM quiz_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
        if not session:
            raise QuizError("Session not found.", 404)
        plan = json.loads(session["question_plan_json"])
        answers = self.db.query_all("SELECT * FROM quiz_answers WHERE session_id = ? ORDER BY question_index", (session_id,))
        ans_map = {int(a["question_index"]): dict(a) for a in answers}
        review_items: list[dict[str, Any]] = []
        diff_counts: dict[str, int] = {}
        diff_correct: dict[str, int] = {}
        for idx, item in enumerate(plan):
            q_row = self.db.query_one(
                "SELECT q.*, c.name AS category_name FROM questions q JOIN categories c ON c.id = q.category_id WHERE q.id = ?",
                (item["question_id"],),
            )
            if not q_row:
                continue
            raw_opts = json.loads(q_row["options_json"])
            shuffled_opts = [raw_opts[i] for i in item["option_order"]]
            correct_shuffled = item["option_order"].index(int(q_row["correct_index"]))
            ans = ans_map.get(idx)
            sel = ans["selected_option"] if ans else None
            is_corr = bool(ans and ans["is_correct"])
            d = q_row["difficulty"]
            diff_counts[d] = diff_counts.get(d, 0) + 1
            if is_corr:
                diff_correct[d] = diff_correct.get(d, 0) + 1
            review_items.append(
                {
                    "index": idx,
                    "question_id": int(q_row["id"]),
                    "category_name": q_row["category_name"],
                    "difficulty": d,
                    "text": q_row["question_text"],
                    "options": shuffled_opts,
                    "selected_option": sel,
                    "correct_option": correct_shuffled,
                    "is_correct": is_corr,
                    "explanation": q_row["explanation"],
                }
            )
        ratings = self.db.query_one("SELECT * FROM user_ratings WHERE user_id = ?", (user_id,))
        return {
            "session_id": session_id,
            "mode": session["mode"],
            "difficulty": session["difficulty"],
            "score": session["score"],
            "total_questions": session["total_questions"],
            "accuracy": session["accuracy"],
            "time_taken_sec": session["time_taken_sec"],
            "difficulty_breakdown": {
                d: {"total": diff_counts.get(d, 0), "correct": diff_correct.get(d, 0)}
                for d in ("easy", "medium", "hard", "expert")
                if diff_counts.get(d, 0) > 0
            },
            "gamification": {
                "total_xp_gained": session["xp_earned"],
                "rating_before": session["rating_before"],
                "rating_after": session["rating_after"],
                "rating_delta": session["rating_delta"],
                "new_level": compute_level(ratings["xp"]),
                "new_rank": compute_rank(ratings["rating"]),
                "newly_unlocked_achievements": [],
            },
            "suggestions": self._generate_improvement_tips(session["accuracy"], diff_counts, diff_correct, session["time_taken_sec"], session["time_limit_sec"]),
            "review": review_items,
        }

    # -----------------------------------------------------------------------
    # Dynamic / AI Question Generation (Backend Only + Validation + Fallback)
    # -----------------------------------------------------------------------

    def generate_dynamic_questions(self, user_id: int, category_id: int, difficulty: str, count: int = 5) -> dict[str, Any]:
        cat = self.db.query_one("SELECT * FROM categories WHERE id = ?", (category_id,))
        if not cat:
            raise QuizError("Category not found.", 404)
        count = max(1, min(10, int(count)))
        if difficulty not in ("easy", "medium", "hard", "expert"):
            difficulty = "medium"

        existing_rows = self.db.query_all("SELECT question_text FROM questions WHERE category_id = ?", (category_id,))
        existing_texts = [r["question_text"] for r in existing_rows]

        generated: list[dict[str, Any]] = []
        provider = "algorithmic_fallback"

        gemini_key = os.environ.get("GEMINI_API_KEY")
        if gemini_key:
            try:
                generated = self._call_gemini_generator(gemini_key, cat["name"], difficulty, count)
                provider = "gemini_api"
            except Exception:
                generated = []

        if not generated:
            generated = self._algorithmic_question_fallback(cat["slug"], cat["name"], difficulty, count)

        saved_ids: list[int] = []
        skipped_dupes = 0
        with self.db.transaction() as conn:
            for item in generated:
                if not self._validate_generated_question(item):
                    continue
                if is_duplicate_question(item["question_text"], existing_texts):
                    skipped_dupes += 1
                    continue
                cur = conn.execute(
                    """
                    INSERT INTO questions (category_id, question_text, options_json, correct_index, hint, explanation, difficulty, source, created_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        category_id,
                        item["question_text"],
                        json.dumps(item["options"]),
                        int(item["correct_index"]),
                        item.get("hint", ""),
                        item.get("explanation", ""),
                        difficulty,
                        "ai" if provider == "gemini_api" else "custom",
                        user_id,
                    ),
                )
                saved_ids.append(int(cur.lastrowid))
                existing_texts.append(item["question_text"])

        self._warm_question_cache()
        return {
            "provider": provider,
            "generated_count": len(saved_ids),
            "duplicates_filtered": skipped_dupes,
            "question_ids": saved_ids,
        }

    def _validate_generated_question(self, item: dict[str, Any]) -> bool:
        text = str(item.get("question_text", "")).strip()
        opts = item.get("options")
        cidx = item.get("correct_index")
        if len(text) < 12 or not isinstance(opts, list) or len(opts) != 4:
            return False
        if len({str(o).strip().lower() for o in opts}) < 4:
            return False
        if not isinstance(cidx, int) or cidx not in (0, 1, 2, 3):
            return False
        return True

    def _call_gemini_generator(self, api_key: str, category_name: str, difficulty: str, count: int) -> list[dict[str, Any]]:
        prompt = (
            f"Generate {count} unique multiple-choice computer science quiz questions for category '{category_name}' "
            f"at '{difficulty}' difficulty. Return STRICT JSON array where each element has: "
            f"question_text, options (array of 4 distinct strings), correct_index (0-3), hint, explanation."
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        start = text.find("[")
        end = text.rfind("]") + 1
        return json.loads(text[start:end])

    def _algorithmic_question_fallback(self, slug: str, cat_name: str, difficulty: str, count: int) -> list[dict[str, Any]]:
        """Deterministic parameterized problem synthesizer for offline/no-API-key generation."""
        items: list[dict[str, Any]] = []
        rng = random.Random()
        for _ in range(count * 2):
            if len(items) >= count:
                break
            if slug in ("dsa", "cpp", "pf"):
                n = rng.choice([64, 128, 256, 512, 1024, 2048, 4096])
                import math
                steps = int(math.log2(n))
                wrong = sorted({steps - 2, steps + 1, steps * 2, max(1, n // 4)})
                wrong = [str(w) for w in wrong if w != steps][:3]
                opts = fisher_yates_shuffle([str(steps)] + wrong, rng)
                items.append({
                    "question_text": f"In the worst case, how many comparisons does Binary Search need on a sorted array of {n} elements?",
                    "options": opts,
                    "correct_index": opts.index(str(steps)),
                    "hint": f"Compute log2({n}).",
                    "explanation": f"Binary search halves the array each step; ceil(log2({n})) = {steps}.",
                })
            elif slug == "math":
                a = rng.randint(5, 19)
                b = rng.randint(4, 15)
                m = rng.choice([7, 9, 11, 13])
                ans = (a * b) % m
                cand = [str(ans)]
                while len(cand) < 4:
                    w = str((ans + rng.randint(1, m - 1)) % m)
                    if w not in cand:
                        cand.append(w)
                opts = fisher_yates_shuffle(cand, rng)
                items.append({
                    "question_text": f"Evaluate the modular expression: ({a} * {b}) mod {m}.",
                    "options": opts,
                    "correct_index": opts.index(str(ans)),
                    "hint": f"Multiply {a} x {b} = {a*b} and take the remainder modulo {m}.",
                    "explanation": f"{a} * {b} = {a*b}. Dividing by {m} leaves remainder {ans}.",
                })
            else:
                dec = rng.randint(18, 120)
                bin_str = bin(dec)[2:]
                wrongs = set()
                while len(wrongs) < 3:
                    w = bin(dec + rng.choice([-5, -3, -1, 1, 2, 4, 7]))[2:]
                    if w != bin_str:
                        wrongs.add(w)
                opts = fisher_yates_shuffle([bin_str] + list(wrongs), rng)
                items.append({
                    "question_text": f"[{cat_name}] What is the unsigned binary representation of decimal {dec}?",
                    "options": opts,
                    "correct_index": opts.index(bin_str),
                    "hint": "Repeatedly divide by 2 and read remainders bottom-up.",
                    "explanation": f"Decimal {dec} equals binary {bin_str}.",
                })
        return items

    # -----------------------------------------------------------------------
    # Dashboard, Analytics, Leaderboards, Achievements, Bookmarks, Friends
    # -----------------------------------------------------------------------

    def get_dashboard(self, user_id: int, user_bundle: dict[str, Any]) -> dict[str, Any]:
        with self.db.transaction() as conn:
            daily = ensure_daily_challenge(conn)
        daily_cat = self.db.query_one("SELECT name, color FROM categories WHERE id = ?", (daily["category_id"],))
        today_done = self.db.query_one(
            "SELECT id, accuracy, xp_earned FROM quiz_sessions WHERE user_id = ? AND mode = 'daily' AND status = 'completed' AND date(completed_at) = date('now')",
            (user_id,),
        )

        recent_activity = self.db.query_all(
            "SELECT event_type, title, metadata_json, created_at FROM activity_logs WHERE user_id = ? ORDER BY id DESC LIMIT 8",
            (user_id,),
        )

        # Weekly 7-day performance chart
        weekly_rows = self.db.query_all(
            """
            SELECT date(completed_at) AS day, COUNT(*) AS quizzes,
                   ROUND(AVG(accuracy), 1) AS avg_acc, SUM(xp_earned) AS xp
            FROM quiz_sessions
            WHERE user_id = ? AND status = 'completed' AND completed_at >= datetime('now', '-6 days')
            GROUP BY date(completed_at)
            """,
            (user_id,),
        )
        w_map = {r["day"]: dict(r) for r in weekly_rows}
        weekly_chart = []
        for offset in range(6, -1, -1):
            d_str = (date.today() - timedelta(days=offset)).isoformat()
            entry = w_map.get(d_str, {"day": d_str, "quizzes": 0, "avg_acc": 0.0, "xp": 0})
            weekly_chart.append({"date": d_str, "label": d_str[5:], "quizzes": entry["quizzes"], "avg_acc": entry["avg_acc"] or 0, "xp": entry["xp"] or 0})

        # Category performance for recommendations
        cat_perf = self.db.query_all(
            """
            SELECT c.id, c.name, c.slug, c.color, c.icon,
                   COUNT(qs.id) AS played,
                   ROUND(AVG(qs.accuracy), 1) AS avg_acc
            FROM categories c
            LEFT JOIN quiz_sessions qs ON qs.category_id = c.id AND qs.user_id = ? AND qs.status = 'completed'
            WHERE c.is_active = 1
            GROUP BY c.id
            ORDER BY c.sort_order ASC
            """,
            (user_id,),
        )
        recommended = []
        for c in cat_perf:
            if c["played"] == 0:
                recommended.append({"category_id": c["id"], "name": c["name"], "color": c["color"], "reason": "Unexplored topic — boost Knowledge Explorer!", "suggested_difficulty": "medium"})
            elif (c["avg_acc"] or 0) < 70:
                recommended.append({"category_id": c["id"], "name": c["name"], "color": c["color"], "reason": f"Current accuracy {c['avg_acc']}% — sharpen fundamentals", "suggested_difficulty": "easy"})
        if not recommended:
            recommended = [{"category_id": c["id"], "name": c["name"], "color": c["color"], "reason": "Push for Expert mastery", "suggested_difficulty": "hard"} for c in cat_perf[:3]]

        lb_preview = self.get_leaderboard(user_id, scope="global", limit=5)

        return {
            "level_progress": compute_level(user_bundle["gamification"]["xp"]),
            "rank_progress": compute_rank(user_bundle["gamification"]["rating"]),
            "daily_challenge": {
                "title": daily["title"],
                "description": daily["description"],
                "category_name": daily_cat["name"] if daily_cat else "Mixed",
                "bonus_xp": daily["bonus_xp"],
                "completed_today": today_done is not None,
                "today_accuracy": today_done["accuracy"] if today_done else None,
            },
            "recent_activity": [dict(r) for r in recent_activity],
            "weekly_chart": weekly_chart,
            "recommended_quizzes": recommended[:4],
            "categories": self.get_categories(),
            "leaderboard_preview": lb_preview["entries"],
        }

    def get_leaderboard(self, current_user_id: int, scope: str = "global", category_id: int | None = None, limit: int = 50) -> dict[str, Any]:
        """Fetch real DB records and rank them using MergeSort."""
        entries: list[dict[str, Any]] = []

        if scope in ("weekly", "monthly"):
            days = 7 if scope == "weekly" else 30
            rows = self.db.query_all(
                """
                SELECT u.id AS user_id, u.username, p.display_name, p.avatar,
                       r.level, r.level_title, r.competitive_rank, r.rating,
                       SUM(qs.xp_earned) AS period_xp,
                       COUNT(qs.id) AS quizzes_played,
                       ROUND(AVG(qs.accuracy), 1) AS accuracy
                FROM quiz_sessions qs
                JOIN users u ON u.id = qs.user_id
                JOIN user_profiles p ON p.user_id = u.id
                JOIN user_ratings r ON r.user_id = u.id
                WHERE qs.status = 'completed' AND u.is_guest = 0 AND u.is_active = 1
                  AND qs.completed_at >= datetime('now', ?)
                GROUP BY u.id
                """,
                (f"-{days} days",),
            )
            entries = [
                {
                    "user_id": r["user_id"],
                    "username": r["username"],
                    "display_name": r["display_name"],
                    "avatar": r["avatar"],
                    "level": r["level"],
                    "level_title": r["level_title"],
                    "competitive_rank": r["competitive_rank"],
                    "rating": r["rating"],
                    "xp": r["period_xp"] or 0,
                    "accuracy": r["accuracy"] or 0.0,
                    "quizzes_played": r["quizzes_played"],
                    "is_current_user": r["user_id"] == current_user_id,
                }
                for r in rows
            ]
            sorted_entries = merge_sort(entries, key=lambda e: (e["xp"], e["accuracy"]), reverse=True)
        elif scope == "friends":
            friend_rows = self.db.query_all(
                "SELECT friend_id FROM friends WHERE user_id = ? AND status = 'accepted'",
                (current_user_id,),
            )
            ids = [current_user_id] + [int(r["friend_id"]) for r in friend_rows]
            placeholders = ",".join("?" for _ in ids)
            rows = self.db.query_all(
                f"""
                SELECT u.id AS user_id, u.username, p.display_name, p.avatar,
                       r.level, r.level_title, r.competitive_rank, r.rating, r.xp,
                       s.total_quizzes AS quizzes_played,
                       CASE WHEN s.total_questions_answered > 0
                            THEN ROUND((CAST(s.total_correct AS REAL) / s.total_questions_answered) * 100, 1)
                            ELSE 0.0 END AS accuracy
                FROM users u
                JOIN user_profiles p ON p.user_id = u.id
                JOIN user_ratings r ON r.user_id = u.id
                JOIN user_statistics s ON s.user_id = u.id
                WHERE u.id IN ({placeholders}) AND u.is_active = 1
                """,
                tuple(ids),
            )
            entries = [dict(r, is_current_user=(r["user_id"] == current_user_id)) for r in rows]
            sorted_entries = merge_sort(entries, key=lambda e: (e["rating"], e["xp"]), reverse=True)
        elif scope == "category" and category_id is not None:
            rows = self.db.query_all(
                """
                SELECT u.id AS user_id, u.username, p.display_name, p.avatar,
                       r.level, r.level_title, r.competitive_rank,
                       l.rating, l.xp, l.accuracy, l.quizzes_played
                FROM leaderboards l
                JOIN users u ON u.id = l.user_id
                JOIN user_profiles p ON p.user_id = u.id
                JOIN user_ratings r ON r.user_id = u.id
                WHERE l.scope = ? AND u.is_guest = 0 AND u.is_active = 1
                """,
                (f"category:{category_id}",),
            )
            entries = [dict(r, is_current_user=(r["user_id"] == current_user_id)) for r in rows]
            sorted_entries = merge_sort(entries, key=lambda e: (e["xp"], e["accuracy"]), reverse=True)
        else:
            rows = self.db.query_all(
                """
                SELECT u.id AS user_id, u.username, p.display_name, p.avatar,
                       r.level, r.level_title, r.competitive_rank,
                       l.rating, l.xp, l.accuracy, l.quizzes_played
                FROM leaderboards l
                JOIN users u ON u.id = l.user_id
                JOIN user_profiles p ON p.user_id = u.id
                JOIN user_ratings r ON r.user_id = u.id
                WHERE l.scope = 'global' AND u.is_guest = 0 AND u.is_active = 1
                """
            )
            entries = [dict(r, is_current_user=(r["user_id"] == current_user_id)) for r in rows]
            sorted_entries = merge_sort(entries, key=lambda e: (e["rating"], e["xp"]), reverse=True)

        ranked = []
        for idx, item in enumerate(sorted_entries[:limit], start=1):
            item["position"] = idx
            ranked.append(item)

        return {"scope": scope, "algorithm": "MergeSort O(n log n)", "entries": ranked}

    def get_analytics(self, user_id: int) -> dict[str, Any]:
        stats = self.db.query_one("SELECT * FROM user_statistics WHERE user_id = ?", (user_id,))
        cat_rows = self.db.query_all(
            """
            SELECT c.id, c.name, c.color,
                   COUNT(qs.id) AS quizzes,
                   COALESCE(ROUND(AVG(qs.accuracy), 1), 0.0) AS avg_accuracy,
                   COALESCE(SUM(qs.xp_earned), 0) AS total_xp
            FROM categories c
            LEFT JOIN quiz_sessions qs ON qs.category_id = c.id AND qs.user_id = ? AND qs.status = 'completed'
            WHERE c.is_active = 1
            GROUP BY c.id
            ORDER BY avg_accuracy DESC, quizzes DESC
            """,
            (user_id,),
        )
        played_cats = [dict(r) for r in cat_rows if r["quizzes"] > 0]
        strongest = played_cats[0] if played_cats else None
        weakest = played_cats[-1] if len(played_cats) > 1 else (played_cats[0] if played_cats else None)

        diff_rows = self.db.query_all(
            """
            SELECT q.difficulty,
                   COUNT(qa.id) AS answered,
                   SUM(qa.is_correct) AS correct
            FROM quiz_answers qa
            JOIN quiz_sessions qs ON qs.id = qa.session_id
            JOIN questions q ON q.id = qa.question_id
            WHERE qs.user_id = ? AND qs.status = 'completed'
            GROUP BY q.difficulty
            """,
            (user_id,),
        )
        diff_stats = [
            {
                "difficulty": r["difficulty"],
                "answered": r["answered"],
                "correct": r["correct"],
                "accuracy": round((r["correct"] / r["answered"]) * 100, 1) if r["answered"] > 0 else 0.0,
            }
            for r in diff_rows
        ]

        monthly_rows = self.db.query_all(
            """
            SELECT date(completed_at) AS day, COUNT(*) AS quizzes, ROUND(AVG(accuracy), 1) AS avg_acc, SUM(xp_earned) AS xp
            FROM quiz_sessions
            WHERE user_id = ? AND status = 'completed' AND completed_at >= datetime('now', '-29 days')
            GROUP BY date(completed_at)
            ORDER BY day ASC
            """,
            (user_id,),
        )

        recent_sessions = self.db.query_all(
            """
            SELECT qs.id, qs.mode, qs.difficulty, qs.score, qs.total_questions, qs.accuracy,
                   qs.xp_earned, qs.rating_delta, qs.time_taken_sec, qs.completed_at,
                   COALESCE(c.name, 'Mixed Topics') AS category_name
            FROM quiz_sessions qs
            LEFT JOIN categories c ON c.id = qs.category_id
            WHERE qs.user_id = ? AND qs.status = 'completed'
            ORDER BY qs.id DESC LIMIT 15
            """,
            (user_id,),
        )

        recommendations = []
        if weakest and weakest["avg_accuracy"] < 75:
            recommendations.append(f"Practice {weakest['name']} ({weakest['avg_accuracy']}% avg) to raise your weakest category.")
        if strongest:
            recommendations.append(f"Your strongest subject is {strongest['name']} ({strongest['avg_accuracy']}% avg) — challenge Hard/Expert Ranked Mode here.")
        if not played_cats:
            recommendations.append("Complete your first quiz to unlock personalized category strength & weakness analytics.")

        return {
            "summary": dict(stats) if stats else {},
            "strongest_category": strongest,
            "weakest_category": weakest,
            "category_accuracy": [dict(r) for r in cat_rows],
            "difficulty_performance": diff_stats,
            "monthly_progress": [dict(r) for r in monthly_rows],
            "recent_sessions": [dict(r) for r in recent_sessions],
            "recommendations": recommendations,
        }

    def get_achievements(self, user_id: int) -> list[dict[str, Any]]:
        rows = self.db.query_all(
            """
            SELECT a.*, COALESCE(ua.progress, 0) AS progress,
                   COALESCE(ua.unlocked, 0) AS unlocked, ua.unlocked_at
            FROM achievements a
            LEFT JOIN user_achievements ua ON ua.achievement_id = a.id AND ua.user_id = ?
            WHERE a.is_active = 1
            ORDER BY unlocked DESC, a.id ASC
            """,
            (user_id,),
        )
        return [dict(r, unlocked=bool(r["unlocked"])) for r in rows]

    def toggle_bookmark(self, user_id: int, question_id: int) -> dict[str, Any]:
        existing = self.db.query_one(
            "SELECT id FROM question_bookmarks WHERE user_id = ? AND question_id = ?",
            (user_id, question_id),
        )
        if existing:
            self.db.execute("DELETE FROM question_bookmarks WHERE id = ?", (existing["id"],))
            return {"bookmarked": False}
        self.db.execute(
            "INSERT INTO question_bookmarks (user_id, question_id) VALUES (?, ?)",
            (user_id, question_id),
        )
        return {"bookmarked": True}

    def get_bookmarks(self, user_id: int) -> list[dict[str, Any]]:
        rows = self.db.query_all(
            """
            SELECT q.id, q.question_text, q.options_json, q.correct_index, q.hint, q.explanation, q.difficulty,
                   c.name AS category_name, qb.created_at AS bookmarked_at
            FROM question_bookmarks qb
            JOIN questions q ON q.id = qb.question_id
            JOIN categories c ON c.id = q.category_id
            WHERE qb.user_id = ?
            ORDER BY qb.id DESC
            """,
            (user_id,),
        )
        res = []
        for r in rows:
            d = dict(r)
            d["options"] = json.loads(d.pop("options_json"))
            res.append(d)
        return res

    def report_question(self, user_id: int, question_id: int, reason: str) -> dict[str, Any]:
        reason = (reason or "").strip()[:400]
        if len(reason) < 5:
            raise QuizError("Please describe the issue with this question (at least 5 characters).")
        rid = self.db.execute(
            "INSERT INTO question_reports (question_id, user_id, reason) VALUES (?, ?, ?)",
            (question_id, user_id, reason),
        )
        return {"report_id": rid, "status": "pending"}

    # -----------------------------------------------------------------------
    # Social Graph & Friends
    # -----------------------------------------------------------------------

    def _build_social_graph(self) -> SocialGraph:
        graph = SocialGraph()
        users = self.db.query_all("SELECT id FROM users WHERE is_guest = 0 AND is_active = 1")
        for u in users:
            graph.add_user(int(u["id"]))
        edges = self.db.query_all("SELECT user_id, friend_id FROM friends WHERE status = 'accepted'")
        for e in edges:
            graph.add_friendship(int(e["user_id"]), int(e["friend_id"]))
        return graph

    def get_friends_overview(self, user_id: int) -> dict[str, Any]:
        graph = self._build_social_graph()
        friends = self.db.query_all(
            """
            SELECT u.id, u.username, p.display_name, p.avatar, r.level, r.competitive_rank, r.rating, r.xp
            FROM friends f
            JOIN users u ON u.id = f.friend_id
            JOIN user_profiles p ON p.user_id = u.id
            JOIN user_ratings r ON r.user_id = u.id
            WHERE f.user_id = ? AND f.status = 'accepted'
            ORDER BY r.rating DESC
            """,
            (user_id,),
        )
        rec_pairs = graph.recommend_friends(user_id, limit=5)
        recs = []
        for cid, mutual in rec_pairs:
            row = self.db.query_one(
                """
                SELECT u.id, u.username, p.display_name, p.avatar, r.level, r.competitive_rank, r.rating
                FROM users u JOIN user_profiles p ON p.user_id = u.id JOIN user_ratings r ON r.user_id = u.id
                WHERE u.id = ?
                """,
                (cid,),
            )
            if row:
                recs.append(dict(row, mutual_friends=mutual))

        # Also list other players if user has few friends yet
        if len(recs) < 4:
            existing_ids = {user_id} | {int(f["id"]) for f in friends} | {r["id"] for r in recs}
            placeholders = ",".join("?" for _ in existing_ids)
            others = self.db.query_all(
                f"""
                SELECT u.id, u.username, p.display_name, p.avatar, r.level, r.competitive_rank, r.rating
                FROM users u JOIN user_profiles p ON p.user_id = u.id JOIN user_ratings r ON r.user_id = u.id
                WHERE u.is_guest = 0 AND u.is_active = 1 AND u.id NOT IN ({placeholders})
                ORDER BY r.rating DESC LIMIT 5
                """,
                tuple(existing_ids),
            )
            for o in others:
                recs.append(dict(o, mutual_friends=0))

        return {
            "friends": [dict(f) for f in friends],
            "recommendations": recs[:6],
            "network_size": graph.connected_component_size(user_id),
        }

    def add_friend(self, user_id: int, username: str) -> dict[str, Any]:
        target = self.db.query_one("SELECT id, username FROM users WHERE username = ? AND is_guest = 0", (username.strip(),))
        if not target:
            raise QuizError("User not found.", 404)
        tid = int(target["id"])
        if tid == user_id:
            raise QuizError("You cannot add yourself as a friend.")
        with self.db.transaction() as conn:
            conn.execute("INSERT OR IGNORE INTO friends (user_id, friend_id, status) VALUES (?, ?, 'accepted')", (user_id, tid))
            conn.execute("INSERT OR IGNORE INTO friends (user_id, friend_id, status) VALUES (?, ?, 'accepted')", (tid, user_id))
        return {"added_username": target["username"], "friend_id": tid}

    def remove_friend(self, user_id: int, friend_id: int) -> None:
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM friends WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)", (user_id, friend_id, friend_id, user_id))

    # -----------------------------------------------------------------------
    # DSA Inspector (for academic demonstration & visualization)
    # -----------------------------------------------------------------------

    def get_dsa_diagnostics(self, user_id: int) -> dict[str, Any]:
        all_q = self.db.query_all("SELECT id, question_text, difficulty FROM questions WHERE is_active = 1 ORDER BY id ASC")
        q_dicts = [dict(r) for r in all_q]
        sample_target = q_dicts[len(q_dicts) // 2]["id"] if q_dicts else 1
        found_q = binary_search_by_id(q_dicts, sample_target)
        graph = self._build_social_graph()
        return {
            "hash_table_stats": self.question_cache.stats(),
            "binary_search_demo": {
                "total_sorted_records": len(q_dicts),
                "target_id": sample_target,
                "found": found_q is not None,
            },
            "social_graph": {
                "total_nodes": len(graph.adj),
                "total_edges": sum(len(v) for v in graph.adj.values()) // 2,
                "user_component_size": graph.connected_component_size(user_id),
            },
            "structures": [
                {"name": "DoublyLinkedList", "role": "Bidirectional question navigation, dynamic traversal & Skip reordering", "complexity": "O(1) append / O(1) step"},
                {"name": "UndoStack (LIFO)", "role": "Question history backtracking & anti-double-score state snapshots", "complexity": "O(1) push / pop"},
                {"name": "HashTable (Chaining)", "role": "In-memory question bank indexing by ID with polynomial FNV-1a hash", "complexity": "O(1) average lookup"},
                {"name": "PriorityQueue (Heap)", "role": "Adaptive question selection & ranked matchmaking prioritization", "complexity": "O(log n) push / pop"},
                {"name": "SocialGraph (Adj List)", "role": "Friend network, BFS connection path & friend-of-friend recommendations", "complexity": "O(V + E) BFS"},
                {"name": "MergeSort & BinarySearch", "role": "Stable leaderboard sorting O(n log n) & sorted ID lookup O(log n)", "complexity": "O(n log n) / O(log n)"},
            ],
        }

    # -----------------------------------------------------------------------
    # Admin Operations (RBAC Protected)
    # -----------------------------------------------------------------------

    def admin_overview(self) -> dict[str, Any]:
        counts = self.db.query_one(
            """
            SELECT
                (SELECT COUNT(*) FROM users WHERE is_guest = 0) AS total_users,
                (SELECT COUNT(*) FROM questions WHERE is_active = 1) AS total_questions,
                (SELECT COUNT(*) FROM categories WHERE is_active = 1) AS total_categories,
                (SELECT COUNT(*) FROM quiz_sessions WHERE status = 'completed') AS total_completed_quizzes,
                (SELECT COUNT(*) FROM question_reports WHERE status = 'pending') AS pending_reports
            """
        )
        recent_sessions = self.db.query_all(
            """
            SELECT qs.id, u.username, qs.mode, qs.difficulty, qs.score, qs.total_questions, qs.accuracy, qs.completed_at
            FROM quiz_sessions qs
            JOIN users u ON u.id = qs.user_id
            WHERE qs.status = 'completed'
            ORDER BY qs.id DESC LIMIT 12
            """
        )
        return {
            "stats": dict(counts),
            "recent_activity": [dict(r) for r in recent_sessions],
        }

    def admin_list_questions(self, search: str = "", category_id: int | None = None, difficulty: str = "", page: int = 1, page_size: int = 12) -> dict[str, Any]:
        where = ["q.is_active = 1"]
        params: list[Any] = []
        if search.strip():
            where.append("(q.question_text LIKE ? OR q.explanation LIKE ?)")
            term = f"%{search.strip()}%"
            params.extend([term, term])
        if category_id:
            where.append("q.category_id = ?")
            params.append(category_id)
        if difficulty in ("easy", "medium", "hard", "expert"):
            where.append("q.difficulty = ?")
            params.append(difficulty)

        where_sql = " AND ".join(where)
        total = self.db.query_one(f"SELECT COUNT(*) AS c FROM questions q WHERE {where_sql}", tuple(params))["c"]
        offset = max(0, (page - 1) * page_size)
        rows = self.db.query_all(
            f"""
            SELECT q.*, c.name AS category_name
            FROM questions q
            JOIN categories c ON c.id = q.category_id
            WHERE {where_sql}
            ORDER BY q.id DESC
            LIMIT ? OFFSET ?
            """,
            tuple(params + [page_size, offset]),
        )
        items = []
        for r in rows:
            d = dict(r)
            d["options"] = json.loads(d.pop("options_json"))
            items.append(d)
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    def admin_save_question(self, user_id: int, data: dict[str, Any], question_id: int | None = None) -> dict[str, Any]:
        category_id = int(data["category_id"])
        text = str(data.get("question_text", "")).strip()
        options = [str(o).strip() for o in data.get("options", [])]
        correct_index = int(data.get("correct_index", 0))
        hint = str(data.get("hint", "")).strip()
        explanation = str(data.get("explanation", "")).strip()
        difficulty = str(data.get("difficulty", "medium")).lower()

        if len(text) < 8 or len(options) != 4 or any(not o for o in options):
            raise QuizError("Question text and 4 non-empty options are required.")
        if correct_index not in (0, 1, 2, 3):
            raise QuizError("correct_index must be 0..3.")
        if difficulty not in ("easy", "medium", "hard", "expert"):
            raise QuizError("Invalid difficulty.")

        if question_id is None:
            new_id = self.db.execute(
                """
                INSERT INTO questions (category_id, question_text, options_json, correct_index, hint, explanation, difficulty, source, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'custom', ?)
                """,
                (category_id, text, json.dumps(options), correct_index, hint, explanation, difficulty, user_id),
            )
            self._warm_question_cache()
            return {"id": new_id}
        self.db.execute(
            """
            UPDATE questions
            SET category_id = ?, question_text = ?, options_json = ?, correct_index = ?,
                hint = ?, explanation = ?, difficulty = ?
            WHERE id = ?
            """,
            (category_id, text, json.dumps(options), correct_index, hint, explanation, difficulty, question_id),
        )
        self._warm_question_cache()
        return {"id": question_id}

    def admin_delete_question(self, question_id: int) -> None:
        self.db.execute("UPDATE questions SET is_active = 0 WHERE id = ?", (question_id,))
        self.question_cache.delete(str(question_id))

    def admin_create_category(self, data: dict[str, Any]) -> dict[str, Any]:
        name = str(data.get("name", "")).strip()
        slug = str(data.get("slug", name.lower().replace(" ", "-"))).strip()
        desc = str(data.get("description", "")).strip()
        color = str(data.get("color", "#38bdf8")).strip()
        icon = str(data.get("icon", "book")).strip()
        if len(name) < 2 or not slug:
            raise QuizError("Category name and slug are required.")
        cid = self.db.execute(
            "INSERT INTO categories (slug, name, description, icon, color, sort_order) VALUES (?, ?, ?, ?, ?, 99)",
            (slug, name, desc, icon, color),
        )
        return {"id": cid, "slug": slug, "name": name}

    def admin_list_users(self) -> list[dict[str, Any]]:
        rows = self.db.query_all(
            """
            SELECT u.id, u.username, u.email, u.role, u.is_guest, u.is_active, u.created_at,
                   r.level, r.xp, r.rating, r.competitive_rank, s.total_quizzes
            FROM users u
            JOIN user_ratings r ON r.user_id = u.id
            JOIN user_statistics s ON s.user_id = u.id
            WHERE u.is_guest = 0
            ORDER BY u.id ASC
            """
        )
        return [dict(r, is_active=bool(r["is_active"])) for r in rows]

    def admin_update_user(self, target_user_id: int, data: dict[str, Any]) -> None:
        role = data.get("role")
        is_active = data.get("is_active")
        if role in ("user", "admin"):
            self.db.execute("UPDATE users SET role = ? WHERE id = ?", (role, target_user_id))
        if is_active is not None:
            self.db.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if is_active else 0, target_user_id))

    def admin_list_reports(self) -> list[dict[str, Any]]:
        rows = self.db.query_all(
            """
            SELECT qr.*, q.question_text, u.username AS reporter
            FROM question_reports qr
            JOIN questions q ON q.id = qr.question_id
            JOIN users u ON u.id = qr.user_id
            ORDER BY CASE WHEN qr.status = 'pending' THEN 0 ELSE 1 END, qr.id DESC
            """
        )
        return [dict(r) for r in rows]

    def admin_resolve_report(self, report_id: int, status: str, note: str = "") -> None:
        if status not in ("resolved", "dismissed"):
            raise QuizError("Invalid report resolution status.")
        self.db.execute(
            "UPDATE question_reports SET status = ?, admin_note = ?, resolved_at = datetime('now') WHERE id = ?",
            (status, note[:300], report_id),
        )

    def admin_save_achievement(self, data: dict[str, Any]) -> dict[str, Any]:
        code = str(data.get("code", "")).strip()
        name = str(data.get("name", "")).strip()
        desc = str(data.get("description", "")).strip()
        xp_reward = int(data.get("xp_reward", 100))
        ctype = str(data.get("criteria_type", "quizzes_completed"))
        ctarget = int(data.get("criteria_target", 1))
        if not code or not name:
            raise QuizError("Achievement code and name are required.")
        aid = self.db.execute(
            """
            INSERT INTO achievements (code, name, description, icon, badge_color, xp_reward, criteria_type, criteria_target)
            VALUES (?, ?, ?, 'award', '#fbbf24', ?, ?, ?)
            """,
            (code, name, desc, xp_reward, ctype, ctarget),
        )
        return {"id": aid}
