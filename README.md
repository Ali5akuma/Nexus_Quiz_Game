# NexusQuiz — Competitive CS & DSA Learning Platform

Upgraded from the original C++ console quiz application (`dsa code.cpp.txt`) into a full-stack competitive quiz platform with persistent SQLite storage, secure authentication, Elo-based ranking, 13 CS categories, analytics, multiplayer rooms, and an admin console.

## Quick Start

1. **Run the Full-Stack Platform (Python 3.11+ standard library only — zero external installs required):**
   ```powershell
   python server.py
   ```
2. Open your browser to: **http://127.0.0.1:8080**

### Demo Credentials
- **Player Account:** `fakhar` / `Quiz@123`
- **Admin Account:** `admin` / `Admin@123`
- Or register a new account / enter **Guest Mode** directly on the login screen.

*(Optional)* Set `GEMINI_API_KEY` in the server environment to enable live Gemini AI question synthesis alongside the built-in algorithmic synthesizer, duplicate filter, and schema validator.

## Architecture & DSA Mapping

| Component | Location | Responsibility |
| :--- | :--- | :--- |
| **Upgraded C++ Engine** | `cpp/quiz_engine.cpp` | Preserves & upgrades `dsa code.cpp.txt` (`DoublyLinkedList`, `stack`, `vector`, `string`, 30 original questions) + adds `HashTable`, `PriorityQueue`, `SocialGraph`, `MergeSort`, `BinarySearch`, bug fixes. |
| **Backend DSA Core** | `backend/dsa_structures.py` | Live `DoublyLinkedList`, `UndoStack`, `HashTable`, `PriorityQueue`, `SocialGraph` (BFS), `MergeSort`, `BinarySearch`, `Fisher-Yates`, and Jaccard duplicate detection. |
| **SQLite Schema** | `backend/database.py` | Normalized 18-table relational database (`users`, `sessions`, `user_profiles`, `categories`, `questions`, `quiz_sessions`, `quiz_answers`, `user_statistics`, `user_ratings`, `achievements`, `user_achievements`, `leaderboards`, `daily_challenges`, `question_bookmarks`, `question_reports`, `friends`, `multiplayer_rooms`, `multiplayer_participants`). |
| **Auth & Security** | `backend/auth.py` | Salted PBKDF2-HMAC-SHA256 (`180,000` iterations), `HttpOnly; SameSite=Lax` cookies, remembered sessions, guest mode, password change. |
| **Gamification** | `backend/gamification.py` | Separate XP Levels (1–9: Beginner → Legend) and Competitive Elo Ranks (Bronze → Grandmaster), streaks, and 13 achievements. |
| **Quiz & Admin Engine** | `backend/quiz_engine.py` | Dynamic question selection, server-side option shuffling & answer validation, lifelines (`hint`, `fifty_fifty`, `skip`, `undo`), analytics, and Admin RBAC CRUD. |
| **Multiplayer** | `backend/multiplayer.py` | Private 6-char room codes, live lobby readiness, synchronized match questions, and room scoreboards. |
| **Modern Web Frontend** | `frontend/` | Glassmorphic Dark + Light theme SPA, Web Audio API sound effects, custom SVG charts, live DSA Inspector, Quiz Arena, Leaderboards with Top-3 Podium, and Admin Console. |

## Running Automated Tests

```powershell
python -m unittest tests/test_platform.py -v
```
