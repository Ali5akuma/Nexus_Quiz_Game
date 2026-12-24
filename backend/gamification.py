"""XP, Levels (1-9), Competitive Ranks (Bronze-Grandmaster), Streaks, Achievements, and Analytics."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from .database import Database

# ---------------------------------------------------------------------------
# Separate Level/XP System vs Competitive Rating/Rank System
# ---------------------------------------------------------------------------

LEVEL_THRESHOLDS: list[tuple[int, int, str]] = [
    (1, 0, "Beginner"),
    (2, 250, "Learner"),
    (3, 700, "Explorer"),
    (4, 1400, "Thinker"),
    (5, 2500, "Scholar"),
    (6, 4000, "Expert"),
    (7, 6200, "Master"),
    (8, 9000, "Grandmaster"),
    (9, 13000, "Legend"),
]

COMPETITIVE_RANKS: list[tuple[str, int, str]] = [
    ("Bronze", 0, "#cd7f32"),
    ("Silver", 1100, "#cbd5e1"),
    ("Gold", 1300, "#fbbf24"),
    ("Platinum", 1550, "#38bdf8"),
    ("Diamond", 1850, "#818cf8"),
    ("Master", 2150, "#e879f9"),
    ("Grandmaster", 2500, "#f43f5e"),
]

DIFFICULTY_WEIGHTS = {
    "easy": 1.0,
    "medium": 1.35,
    "hard": 1.75,
    "expert": 2.2,
    "mixed": 1.45,
}


def compute_level(xp: int) -> dict[str, Any]:
    level = 1
    title = "Beginner"
    curr_floor = 0
    next_xp: int | None = LEVEL_THRESHOLDS[1][1]
    for i, (lvl, threshold, lbl) in enumerate(LEVEL_THRESHOLDS):
        if xp >= threshold:
            level = lvl
            title = lbl
            curr_floor = threshold
            next_xp = LEVEL_THRESHOLDS[i + 1][1] if i + 1 < len(LEVEL_THRESHOLDS) else None
    progress_pct = 100.0
    if next_xp is not None and next_xp > curr_floor:
        progress_pct = round(((xp - curr_floor) / (next_xp - curr_floor)) * 100, 1)
    return {
        "level": level,
        "title": title,
        "current_floor_xp": curr_floor,
        "next_level_xp": next_xp,
        "progress_pct": min(100.0, max(0.0, progress_pct)),
    }


def compute_rank(rating: int) -> dict[str, Any]:
    rank_name = "Bronze"
    rank_color = "#cd7f32"
    curr_floor = 0
    next_rank_name: str | None = "Silver"
    next_floor: int | None = 1100
    for i, (name, floor, color) in enumerate(COMPETITIVE_RANKS):
        if rating >= floor:
            rank_name = name
            rank_color = color
            curr_floor = floor
            if i + 1 < len(COMPETITIVE_RANKS):
                next_rank_name = COMPETITIVE_RANKS[i + 1][0]
                next_floor = COMPETITIVE_RANKS[i + 1][1]
            else:
                next_rank_name = None
                next_floor = None
    progress_pct = 100.0
    if next_floor is not None and next_floor > curr_floor:
        progress_pct = round(((rating - curr_floor) / (next_floor - curr_floor)) * 100, 1)
    return {
        "rank": rank_name,
        "color": rank_color,
        "rating": rating,
        "next_rank": next_rank_name,
        "next_rank_rating": next_floor,
        "progress_pct": min(100.0, max(0.0, progress_pct)),
    }


def calculate_quiz_xp(
    correct_count: int,
    total_questions: int,
    difficulty_counts: dict[str, int],
    correct_by_difficulty: dict[str, int],
    time_taken_sec: int,
    time_limit_sec: int,
    streak: int,
    mode: str,
    bonus_xp: int = 0,
) -> dict[str, int]:
    """Compute XP transparently from performance, difficulty, time, accuracy, and streak."""
    base_xp = 0
    for diff, cnt in correct_by_difficulty.items():
        base_xp += int(cnt * 20 * DIFFICULTY_WEIGHTS.get(diff, 1.2))

    accuracy = (correct_count / total_questions) if total_questions > 0 else 0.0
    accuracy_bonus = int(round(accuracy * 50)) if correct_count > 0 else 0

    time_ratio = max(0.0, 1.0 - (time_taken_sec / max(1, time_limit_sec)))
    time_bonus = int(round(time_ratio * 40)) if accuracy >= 0.5 else 0

    streak_bonus = min(60, streak * 6)
    mode_multiplier = 1.25 if mode in ("ranked", "daily", "multiplayer") else (1.15 if mode in ("survival", "time_attack") else 1.0)

    subtotal = base_xp + accuracy_bonus + time_bonus + streak_bonus
    total_xp = max(10, int(round(subtotal * mode_multiplier)) + bonus_xp)
    return {
        "base_xp": base_xp,
        "accuracy_bonus": accuracy_bonus,
        "time_bonus": time_bonus,
        "streak_bonus": streak_bonus,
        "mode_bonus": int(round(subtotal * (mode_multiplier - 1.0))) + bonus_xp,
        "total_xp": total_xp,
    }


def calculate_rating_delta(
    current_rating: int,
    accuracy: float,
    difficulty: str,
    mode: str,
    time_taken_sec: int,
    time_limit_sec: int,
    total_questions: int,
) -> int:
    """Competitive Elo-inspired rating delta.

    Crucial design: Playing only Easy quizzes yields a low expected rating cap (~1150)
    so users cannot farm their way to Diamond/Master/Grandmaster on Easy questions!
    Ranked, Daily, and Hard/Expert quizzes carry higher stakes and higher ceilings.
    """
    if mode == "solo" and difficulty == "easy":
        return 0  # Solo easy practice awards XP only, keeping competitive ranks meaningful

    difficulty_target_rating = {
        "easy": 1100,
        "medium": 1450,
        "mixed": 1550,
        "hard": 1950,
        "expert": 2550,
    }.get(difficulty, 1500)

    # Expected performance score using Elo logistic curve
    expected = 1.0 / (1.0 + 10 ** ((current_rating - difficulty_target_rating) / 450.0))

    # Actual performance blends accuracy and speed
    speed_factor = max(0.0, min(1.0, 1.0 - (time_taken_sec / max(1, time_limit_sec))))
    actual = min(1.0, max(0.0, (accuracy * 0.88) + (speed_factor * 0.12)))

    k_factor = 44 if mode in ("ranked", "multiplayer") else (32 if mode in ("daily", "survival", "time_attack") else 22)
    if total_questions < 5:
        k_factor = int(k_factor * 0.6)

    delta = int(round(k_factor * (actual - expected)))
    # Prevent giant drops for beginners below 900, and prevent easy-quiz farming above ceiling
    if difficulty == "easy" and current_rating >= 1150 and delta > 0:
        delta = 0
    if difficulty == "medium" and current_rating >= 1550 and delta > 0:
        delta = min(delta, 2)
    return max(-35, min(55, delta))


class GamificationService:
    """Updates streaks, XP, levels, ranks, leaderboards, and unlocks achievements."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def process_quiz_completion(
        self,
        conn: Any,
        user_id: int,
        mode: str,
        category_id: int | None,
        difficulty: str,
        correct_count: int,
        total_questions: int,
        time_taken_sec: int,
        time_limit_sec: int,
        difficulty_counts: dict[str, int],
        correct_by_difficulty: dict[str, int],
        bonus_xp: int = 0,
    ) -> dict[str, Any]:
        stats = conn.execute("SELECT * FROM user_statistics WHERE user_id = ?", (user_id,)).fetchone()
        ratings = conn.execute("SELECT * FROM user_ratings WHERE user_id = ?", (user_id,)).fetchone()

        today_str = date.today().isoformat()
        yesterday_str = (date.today() - timedelta(days=1)).isoformat()
        last_date = stats["last_activity_date"]
        curr_streak = stats["current_streak"]
        if last_date == today_str:
            new_streak = max(1, curr_streak)
        elif last_date == yesterday_str:
            new_streak = curr_streak + 1
        else:
            new_streak = 1
        longest_streak = max(stats["longest_streak"], new_streak)

        accuracy = (correct_count / total_questions) if total_questions > 0 else 0.0
        accuracy_pct = round(accuracy * 100, 1)

        xp_breakdown = calculate_quiz_xp(
            correct_count=correct_count,
            total_questions=total_questions,
            difficulty_counts=difficulty_counts,
            correct_by_difficulty=correct_by_difficulty,
            time_taken_sec=time_taken_sec,
            time_limit_sec=time_limit_sec,
            streak=new_streak,
            mode=mode,
            bonus_xp=bonus_xp,
        )

        rating_before = ratings["rating"]
        rating_delta = calculate_rating_delta(
            current_rating=rating_before,
            accuracy=accuracy,
            difficulty=difficulty,
            mode=mode,
            time_taken_sec=time_taken_sec,
            time_limit_sec=time_limit_sec,
            total_questions=total_questions,
        )
        rating_after = max(500, rating_before + rating_delta)
        peak_rating = max(ratings["peak_rating"], rating_after)

        old_level_info = compute_level(ratings["xp"])
        old_rank_info = compute_rank(rating_before)

        # Update statistics
        new_total_quizzes = stats["total_quizzes"] + 1
        new_total_answered = stats["total_questions_answered"] + total_questions
        new_total_correct = stats["total_correct"] + correct_count
        new_total_time = stats["total_time_sec"] + time_taken_sec
        new_avg_time = round(new_total_time / new_total_quizzes, 2)
        new_best_score = max(stats["best_score"], correct_count)
        new_best_accuracy = max(stats["best_accuracy"], accuracy_pct)

        conn.execute(
            """
            UPDATE user_statistics
            SET total_quizzes = ?, total_questions_answered = ?, total_correct = ?,
                best_score = ?, best_accuracy = ?, avg_time_sec = ?, total_time_sec = ?,
                current_streak = ?, longest_streak = ?, last_activity_date = ?
            WHERE user_id = ?
            """,
            (
                new_total_quizzes,
                new_total_answered,
                new_total_correct,
                new_best_score,
                new_best_accuracy,
                new_avg_time,
                new_total_time,
                new_streak,
                longest_streak,
                today_str,
                user_id,
            ),
        )

        # Evaluate achievements (may grant bonus XP)
        preliminary_xp = ratings["xp"] + xp_breakdown["total_xp"]
        newly_unlocked = self._evaluate_achievements(
            conn=conn,
            user_id=user_id,
            total_quizzes=new_total_quizzes,
            accuracy_pct=accuracy_pct,
            time_taken_sec=time_taken_sec,
            time_limit_sec=time_limit_sec,
            current_streak=new_streak,
            preliminary_level=compute_level(preliminary_xp)["level"],
            rating_after=rating_after,
            mode=mode,
        )
        ach_bonus_xp = sum(a["xp_reward"] for a in newly_unlocked)
        final_xp = preliminary_xp + ach_bonus_xp
        new_level_info = compute_level(final_xp)
        new_rank_info = compute_rank(rating_after)

        ranked_played = ratings["ranked_played"] + (1 if mode == "ranked" else 0)
        ranked_wins = ratings["ranked_wins"] + (1 if mode == "ranked" and accuracy >= 0.7 else 0)

        conn.execute(
            """
            UPDATE user_ratings
            SET xp = ?, level = ?, level_title = ?, rating = ?, peak_rating = ?,
                competitive_rank = ?, ranked_played = ?, ranked_wins = ?, updated_at = datetime('now')
            WHERE user_id = ?
            """,
            (
                final_xp,
                new_level_info["level"],
                new_level_info["title"],
                rating_after,
                peak_rating,
                new_rank_info["rank"],
                ranked_played,
                ranked_wins,
                user_id,
            ),
        )

        overall_acc = round((new_total_correct / new_total_answered) * 100, 1) if new_total_answered > 0 else 0.0
        conn.execute(
            """
            INSERT INTO leaderboards (user_id, scope, rating, xp, accuracy, quizzes_played, updated_at)
            VALUES (?, 'global', ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id, scope) DO UPDATE SET
                rating = excluded.rating,
                xp = excluded.xp,
                accuracy = excluded.accuracy,
                quizzes_played = excluded.quizzes_played,
                updated_at = datetime('now')
            """,
            (user_id, rating_after, final_xp, overall_acc, new_total_quizzes),
        )

        if category_id is not None:
            cat_row = conn.execute(
                """
                SELECT COUNT(*) AS cnt,
                       COALESCE(SUM(correct_count), 0) AS sum_c,
                       COALESCE(SUM(total_questions), 0) AS sum_t,
                       COALESCE(SUM(xp_earned), 0) AS sum_xp
                FROM quiz_sessions
                WHERE user_id = ? AND category_id = ? AND status = 'completed'
                """,
                (user_id, category_id),
            ).fetchone()
            cat_acc = round(((cat_row["sum_c"] + correct_count) / max(1, cat_row["sum_t"] + total_questions)) * 100, 1)
            cat_xp = (cat_row["sum_xp"] or 0) + xp_breakdown["total_xp"]
            cat_cnt = (cat_row["cnt"] or 0) + 1
            conn.execute(
                """
                INSERT INTO leaderboards (user_id, scope, rating, xp, accuracy, quizzes_played, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
                ON CONFLICT(user_id, scope) DO UPDATE SET
                    rating = excluded.rating,
                    xp = excluded.xp,
                    accuracy = excluded.accuracy,
                    quizzes_played = excluded.quizzes_played,
                    updated_at = datetime('now')
                """,
                (user_id, f"category:{category_id}", rating_after, cat_xp, cat_acc, cat_cnt),
            )

        leveled_up = new_level_info["level"] > old_level_info["level"]
        ranked_up = new_rank_info["rank"] != old_rank_info["rank"] and rating_after > rating_before

        if leveled_up:
            conn.execute(
                "INSERT INTO activity_logs (user_id, event_type, title, metadata_json) VALUES (?, 'level_up', ?, ?)",
                (user_id, f"Reached Level {new_level_info['level']}: {new_level_info['title']}", json.dumps(new_level_info)),
            )
        if ranked_up:
            conn.execute(
                "INSERT INTO activity_logs (user_id, event_type, title, metadata_json) VALUES (?, 'rank_up', ?, ?)",
                (user_id, f"Promoted to {new_rank_info['rank']} Rank!", json.dumps(new_rank_info)),
            )

        return {
            "xp_breakdown": xp_breakdown,
            "achievement_bonus_xp": ach_bonus_xp,
            "total_xp_gained": xp_breakdown["total_xp"] + ach_bonus_xp,
            "new_total_xp": final_xp,
            "rating_before": rating_before,
            "rating_after": rating_after,
            "rating_delta": rating_delta,
            "leveled_up": leveled_up,
            "old_level": old_level_info,
            "new_level": new_level_info,
            "ranked_up": ranked_up,
            "old_rank": old_rank_info,
            "new_rank": new_rank_info,
            "streak": new_streak,
            "newly_unlocked_achievements": newly_unlocked,
        }

    def _evaluate_achievements(
        self,
        conn: Any,
        user_id: int,
        total_quizzes: int,
        accuracy_pct: float,
        time_taken_sec: int,
        time_limit_sec: int,
        current_streak: int,
        preliminary_level: int,
        rating_after: int,
        mode: str,
    ) -> list[dict[str, Any]]:
        distinct_cats_row = conn.execute(
            "SELECT COUNT(DISTINCT category_id) AS c FROM quiz_sessions WHERE user_id = ? AND status = 'completed' AND category_id IS NOT NULL",
            (user_id,),
        ).fetchone()
        distinct_cats = (distinct_cats_row["c"] if distinct_cats_row else 0) + 1

        speed_ratio = time_taken_sec / max(1, time_limit_sec)
        achievements = conn.execute("SELECT * FROM achievements WHERE is_active = 1").fetchall()
        unlocked_now: list[dict[str, Any]] = []

        for ach in achievements:
            ua = conn.execute(
                "SELECT * FROM user_achievements WHERE user_id = ? AND achievement_id = ?",
                (user_id, ach["id"]),
            ).fetchone()
            if ua and ua["unlocked"]:
                continue

            ctype = ach["criteria_type"]
            target = ach["criteria_target"]
            progress = 0
            achieved = False

            if ctype == "quizzes_completed":
                progress = min(target, total_quizzes)
                achieved = total_quizzes >= target
            elif ctype == "perfect_score":
                progress = 1 if accuracy_pct >= 100.0 else 0
                achieved = accuracy_pct >= 100.0
            elif ctype == "speed_demon":
                ok = accuracy_pct >= 80.0 and speed_ratio <= 0.45
                progress = 1 if ok else 0
                achieved = ok
            elif ctype == "streak_days":
                progress = min(target, current_streak)
                achieved = current_streak >= target
            elif ctype == "categories_played":
                progress = min(target, distinct_cats)
                achieved = distinct_cats >= target
            elif ctype == "level_reached":
                progress = min(target, preliminary_level)
                achieved = preliminary_level >= target
            elif ctype == "rating_reached":
                progress = min(target, rating_after)
                achieved = rating_after >= target
            elif ctype == "daily_challenge":
                progress = 1 if mode == "daily" else 0
                achieved = mode == "daily"
            elif ctype == "ranked_master":
                progress = 1 if (mode == "ranked" and accuracy_pct >= 80.0) else 0
                achieved = mode == "ranked" and accuracy_pct >= 80.0

            if ua is None:
                conn.execute(
                    """
                    INSERT INTO user_achievements (user_id, achievement_id, progress, unlocked, unlocked_at)
                    VALUES (?, ?, ?, ?, CASE WHEN ? = 1 THEN datetime('now') ELSE NULL END)
                    """,
                    (user_id, ach["id"], progress, 1 if achieved else 0, 1 if achieved else 0),
                )
            else:
                conn.execute(
                    """
                    UPDATE user_achievements
                    SET progress = MAX(progress, ?),
                        unlocked = ?,
                        unlocked_at = CASE WHEN ? = 1 THEN datetime('now') ELSE unlocked_at END
                    WHERE id = ?
                    """,
                    (progress, 1 if achieved else 0, 1 if achieved else 0, ua["id"]),
                )

            if achieved:
                item = {
                    "id": ach["id"],
                    "code": ach["code"],
                    "name": ach["name"],
                    "description": ach["description"],
                    "icon": ach["icon"],
                    "badge_color": ach["badge_color"],
                    "xp_reward": ach["xp_reward"],
                }
                unlocked_now.append(item)
                conn.execute(
                    "INSERT INTO activity_logs (user_id, event_type, title, metadata_json) VALUES (?, 'achievement', ?, ?)",
                    (user_id, f"Unlocked Achievement: {ach['name']}", json.dumps(item)),
                )
        return unlocked_now
