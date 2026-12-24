"""Automated unit and HTTP end-to-end integration tests for NexusQuiz Platform."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.auth import hash_password, verify_password
from backend.dsa_structures import (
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
from backend.gamification import calculate_rating_delta, compute_level, compute_rank
from server import NexusRequestHandler, create_app


class TestDSAStructures(unittest.TestCase):
    def test_doubly_linked_list_and_move_to_end(self) -> None:
        dll = DoublyLinkedList[str]()
        dll.append("q1")
        dll.append("q2")
        dll.append("q3")
        self.assertEqual(len(dll), 3)
        self.assertEqual(dll.get_at(1).data, "q2")
        self.assertTrue(dll.move_to_end(0))
        self.assertEqual(dll.to_list(), ["q2", "q3", "q1"])

    def test_undo_stack(self) -> None:
        st = UndoStack[int]()
        st.push(10)
        st.push(20)
        self.assertEqual(st.peek(), 20)
        self.assertEqual(st.pop(), 20)
        self.assertEqual(st.pop(), 10)
        self.assertTrue(st.is_empty())

    def test_hash_table_rehash_and_lookup(self) -> None:
        ht = HashTable[int](initial_capacity=8)
        for i in range(40):
            ht.put(f"key_{i}", i * 10)
        self.assertEqual(ht.get("key_0"), 0)
        self.assertEqual(ht.get("key_39"), 390)
        self.assertTrue(ht.delete("key_12"))
        self.assertIsNone(ht.get("key_12"))

    def test_priority_queue_and_merge_sort_and_binary_search(self) -> None:
        pq = PriorityQueue[str](max_heap=True)
        pq.push(15.0, "bronze")
        pq.push(95.0, "grandmaster")
        pq.push(50.0, "gold")
        self.assertEqual(pq.pop(), (95.0, "grandmaster"))

        items = [{"id": 30, "score": 40}, {"id": 10, "score": 95}, {"id": 20, "score": 70}]
        by_score = merge_sort(items, key=lambda x: x["score"], reverse=True)
        self.assertEqual([x["id"] for x in by_score], [10, 20, 30])

        by_id = merge_sort(items, key=lambda x: x["id"])
        found = binary_search_by_id(by_id, 20)
        self.assertIsNotNone(found)
        self.assertEqual(found["score"], 70)

    def test_social_graph_bfs_and_duplicate_detection(self) -> None:
        g = SocialGraph()
        g.add_friendship(1, 2)
        g.add_friendship(2, 3)
        g.add_friendship(3, 4)
        self.assertEqual(g.bfs_shortest_path(1, 4), [1, 2, 3, 4])
        recs = g.recommend_friends(1)
        self.assertEqual(recs[0][0], 3)

        self.assertTrue(
            is_duplicate_question(
                "What is the time complexity of binary search on a sorted array?",
                ["What is the worst-case time complexity of binary search on a sorted array?"],
            )
        )
        shuffled = fisher_yates_shuffle([1, 2, 3, 4, 5])
        self.assertEqual(sorted(shuffled), [1, 2, 3, 4, 5])


class TestGamificationAndAuthCrypto(unittest.TestCase):
    def test_password_hashing(self) -> None:
        h = hash_password("Secret#2026")
        self.assertTrue(verify_password("Secret#2026", h))
        self.assertFalse(verify_password("WrongPass", h))

    def test_level_and_rank_separation(self) -> None:
        self.assertEqual(compute_level(0)["title"], "Beginner")
        self.assertEqual(compute_level(13500)["title"], "Legend")
        self.assertEqual(compute_rank(1000)["rank"], "Bronze")
        self.assertEqual(compute_rank(2550)["rank"], "Grandmaster")
        # Playing easy solo practice should give 0 competitive rating delta
        self.assertEqual(calculate_rating_delta(1400, 1.0, "easy", "solo", 30, 100, 10), 0)


class TestFullStackHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls.tmpdir.name, "test_quiz.db")
        cls.app = create_app(db_path=cls.db_path)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), NexusRequestHandler)
        cls.httpd.app = cls.app  # type: ignore[attr-defined]
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.app["db"].close_all()
        cls.tmpdir.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        url = f"http://127.0.0.1:{self.port}{path}"
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_end_to_end_user_quiz_multiplayer_and_admin(self) -> None:
        # 1. Register new user
        st, reg = self._req("POST", "/api/auth/register", {
            "username": "alice_test",
            "email": "alice@example.com",
            "password": "Password123",
            "display_name": "Alice",
        })
        self.assertEqual(st, 201)
        alice_token = reg["token"]

        # 2. Regular user blocked from admin endpoints
        st, _ = self._req("GET", "/api/admin/overview", token=alice_token)
        self.assertEqual(st, 403)

        # 3. Dashboard loads with categories & daily challenge
        st, dash = self._req("GET", "/api/dashboard", token=alice_token)
        self.assertEqual(st, 200)
        self.assertGreaterEqual(len(dash["categories"]), 13)

        # 4. Start ranked quiz & verify correct_index is NOT exposed (ranked enforces min 8 questions)
        st, qz = self._req("POST", "/api/quiz/start", {"mode": "ranked", "length": 8}, token=alice_token)
        self.assertEqual(st, 201)
        self.assertEqual(len(qz["questions"]), 8)
        self.assertNotIn("correct_index", qz["questions"][0])
        sid = qz["session_id"]

        # 5. Use lifelines (Hint & 50/50)
        st, hint_res = self._req("POST", "/api/quiz/lifeline", {"session_id": sid, "lifeline": "hint", "question_index": 0}, token=alice_token)
        self.assertEqual(st, 200)
        self.assertIn("hint", hint_res)
        st, fifty_res = self._req("POST", "/api/quiz/lifeline", {"session_id": sid, "lifeline": "fifty_fifty", "question_index": 0}, token=alice_token)
        self.assertEqual(st, 200)
        self.assertEqual(len(fifty_res["eliminated_indices"]), 2)

        # 6. Check answer & submit quiz
        st, chk = self._req("POST", "/api/quiz/check-answer", {"session_id": sid, "question_index": 0, "selected_option": 0}, token=alice_token)
        self.assertEqual(st, 200)
        self.assertIn("explanation", chk)

        answers = {str(i): 0 for i in range(8)}
        st, sub = self._req("POST", "/api/quiz/submit", {"session_id": sid, "answers": answers, "time_taken_sec": 35}, token=alice_token)
        self.assertEqual(st, 200)
        self.assertGreater(sub["gamification"]["total_xp_gained"], 0)
        ach_codes = [a["code"] for a in sub["gamification"]["newly_unlocked_achievements"]]
        self.assertIn("first_victory", ach_codes)

        # 7. Dynamic Question Generator
        st, gen = self._req("POST", "/api/quiz/generate", {"category_id": 1, "difficulty": "medium", "count": 2}, token=alice_token)
        self.assertEqual(st, 201)
        self.assertGreaterEqual(gen["generated_count"], 1)

        # 8. Multiplayer private room create & join
        st, room = self._req("POST", "/api/multiplayer/create", {"difficulty": "easy", "question_count": 5}, token=alice_token)
        self.assertEqual(st, 201)
        code = room["room_code"]

        st, guest = self._req("POST", "/api/auth/guest", {})
        self.assertEqual(st, 201)
        guest_token = guest["token"]

        st, joined = self._req("POST", "/api/multiplayer/join", {"room_code": code}, token=guest_token)
        self.assertEqual(st, 200)
        self.assertEqual(len(joined["participants"]), 2)

        # 9. Admin login & question CRUD
        st, adm_login = self._req("POST", "/api/auth/login", {"identifier": "admin", "password": "Admin@123"})
        self.assertEqual(st, 200)
        admin_token = adm_login["token"]

        st, created_q = self._req("POST", "/api/admin/questions", {
            "category_id": 1,
            "question_text": "What is the height of a balanced AVL tree with n nodes?",
            "options": ["O(log n)", "O(n)", "O(n^2)", "O(1)"],
            "correct_index": 0,
            "hint": "Logarithmic height bound.",
            "explanation": "AVL rotations keep tree height O(log n).",
            "difficulty": "medium",
        }, token=admin_token)
        self.assertEqual(st, 201)

        st, q_list = self._req("GET", "/api/admin/questions?search=AVL", token=admin_token)
        self.assertEqual(st, 200)
        self.assertGreaterEqual(q_list["total"], 1)

        # 10. Static SPA assets served cleanly
        for asset in ("/", "/css/styles.css", "/js/app.js"):
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{asset}", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertGreater(len(resp.read()), 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
