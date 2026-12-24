import { api } from "./api.js";
import { renderCategoryBars, renderWeeklyChart } from "./charts.js";
import {
  AVATAR_PRESETS,
  closeModal,
  esc,
  iconSvg,
  openModal,
  renderAvatar,
  renderDashboardSkeleton,
  renderRankBadge,
  showToast,
} from "./components.js";
import { DoublyLinkedList, UndoStack } from "./dsa_client.js";
import { sound } from "./sound.js";

const state = {
  user: null,
  categories: [],
  route: "dashboard",
  authMode: "login",
  dashboardData: null,
  activeQuiz: null,
  lastResult: null,
  lbScope: "global",
  lbCategoryId: null,
  mpRoom: null,
  mpPollTimer: null,
  adminTab: "questions",
  adminSearch: "",
  adminCatId: "",
  adminDiff: "",
  adminPage: 1,
};

const root = document.getElementById("app-root");

async function bootstrap() {
  try {
    const [meRes, catRes] = await Promise.all([api.get("/api/auth/me"), api.get("/api/categories")]);
    state.categories = catRes.categories || [];
    if (meRes.authenticated && meRes.user) {
      setCurrentUser(meRes.user);
      state.route = "dashboard";
    } else {
      state.user = null;
      state.route = "auth";
    }
  } catch (err) {
    state.route = "auth";
  }
  render();
}

function setCurrentUser(user) {
  state.user = user;
  if (user && user.profile) {
    document.documentElement.setAttribute("data-theme", user.profile.theme || "dark");
    sound.setMuted(!user.profile.sound_enabled);
  }
}

function stopTimers() {
  if (state.activeQuiz && state.activeQuiz.timerId) {
    clearInterval(state.activeQuiz.timerId);
    state.activeQuiz.timerId = null;
  }
  if (state.mpPollTimer) {
    clearInterval(state.mpPollTimer);
    state.mpPollTimer = null;
  }
}

function navigate(route) {
  if (state.route === "quiz" && route !== "quiz") {
    stopTimers();
    state.activeQuiz = null;
  }
  if (route !== "multiplayer" && state.mpPollTimer) {
    clearInterval(state.mpPollTimer);
    state.mpPollTimer = null;
  }
  state.route = route;
  render();
}

function render() {
  if (!state.user || state.route === "auth") {
    renderAuthView();
    return;
  }
  renderShell();
}

// ===========================================================================
// 1. AUTHENTICATION & LANDING VIEW
// ===========================================================================

function renderAuthView() {
  const isLogin = state.authMode === "login";
  root.innerHTML = `
    <div class="auth-shell fade-in">
      <div class="auth-hero">
        <span class="badge badge-violet">Competitive CS & DSA Platform</span>
        <h1 style="margin-top:14px;">Master Algorithms & Tech.<br/><span class="gradient-text">Climb the Ranks.</span></h1>
        <p class="muted" style="font-size:1.05rem;max-width:560px;">
          Built on real Data Structures (Doubly Linked Lists, Undo Stacks, Hash Tables, Priority Queues, and Social Graphs) with Elo-inspired competitive ranks, daily gauntlets, and private multiplayer rooms.
        </p>
        <div class="hero-pills">
          <span class="badge">13 CS Categories</span>
          <span class="badge badge-easy">9 XP Levels</span>
          <span class="badge badge-hard">Bronze → Grandmaster</span>
          <span class="badge badge-violet">Private Multiplayer</span>
        </div>
        <div class="feature-mini-grid">
          <div class="card">
            <h4 style="color:var(--accent-cyan);">Dual Progression</h4>
            <p class="muted small" style="margin:6px 0 0;">XP levels reward consistency while competitive Elo ratings prevent easy-quiz rank farming.</p>
          </div>
          <div class="card">
            <h4 style="color:var(--accent-violet);">Lifelines & Undo Stack</h4>
            <p class="muted small" style="margin:6px 0 0;">Hint, 50/50, Skip, and LIFO Undo traversal powered by DoublyLinkedList & Stack.</p>
          </div>
        </div>
      </div>

      <div class="card" style="padding:28px;">
        <div style="display:flex;align-items:center;gap:12px;margin-bottom:20px;">
          <div class="brand-mark">NQ</div>
          <div>
            <h2 style="font-size:1.3rem;">NexusQuiz Arena</h2>
            <p class="muted small" style="margin:0;">Sign in to track XP, ranks, and achievements</p>
          </div>
        </div>

        <div class="auth-tabs">
          <button class="auth-tab ${isLogin ? "active" : ""}" id="tab-login">Sign In</button>
          <button class="auth-tab ${!isLogin ? "active" : ""}" id="tab-register">Create Account</button>
        </div>

        ${isLogin ? `
          <form id="login-form">
            <div class="field">
              <label for="login-id">Username or Email</label>
              <input class="input" id="login-id" required placeholder="e.g. fakhar or fakhar@nexusquiz.dev" />
            </div>
            <div class="field">
              <label for="login-pw">Password</label>
              <input class="input" id="login-pw" type="password" required placeholder="Enter password" />
            </div>
            <label style="display:flex;align-items:center;gap:8px;font-size:0.88rem;color:var(--text-secondary);margin-bottom:16px;cursor:pointer;">
              <input type="checkbox" id="login-remember" checked /> Remember my login session (30 days)
            </label>
            <button class="btn btn-primary btn-lg" type="submit" style="width:100%;">Sign In to Arena</button>
          </form>
          <div style="display:flex;gap:8px;margin-top:14px;">
            <button class="btn btn-ghost btn-sm" id="demo-player-btn" style="flex:1;">Demo Player (fakhar)</button>
            <button class="btn btn-ghost btn-sm" id="demo-admin-btn" style="flex:1;">Demo Admin</button>
          </div>
        ` : `
          <form id="register-form">
            <div class="field">
              <label for="reg-user">Unique Username</label>
              <input class="input" id="reg-user" required placeholder="3-24 chars (letters, numbers, _)" />
            </div>
            <div class="field">
              <label for="reg-email">Email Address</label>
              <input class="input" id="reg-email" type="email" required placeholder="you@university.edu" />
            </div>
            <div class="field">
              <label for="reg-display">Display Name</label>
              <input class="input" id="reg-display" placeholder="How others see you" />
            </div>
            <div class="field">
              <label for="reg-pw">Password (min 6 characters)</label>
              <input class="input" id="reg-pw" type="password" required minlength="6" placeholder="Create strong password" />
            </div>
            <button class="btn btn-primary btn-lg" type="submit" style="width:100%;">Create Competitive Profile</button>
          </form>
        `}

        <div style="display:flex;align-items:center;gap:12px;margin:18px 0;">
          <hr style="flex:1;border:none;border-top:1px solid var(--border-subtle);" />
          <span class="muted small">OR</span>
          <hr style="flex:1;border:none;border-top:1px solid var(--border-subtle);" />
        </div>
        <button class="btn btn-ghost" id="guest-btn" style="width:100%;">Continue as Guest (Instant Play)</button>
      </div>
    </div>
  `;

  root.querySelector("#tab-login").addEventListener("click", () => { state.authMode = "login"; renderAuthView(); });
  root.querySelector("#tab-register").addEventListener("click", () => { state.authMode = "register"; renderAuthView(); });

  const loginForm = root.querySelector("#login-form");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await api.post("/api/auth/login", {
          identifier: root.querySelector("#login-id").value,
          password: root.querySelector("#login-pw").value,
          remember_me: root.querySelector("#login-remember").checked,
        });
        setCurrentUser(res.user);
        showToast(`Welcome back, ${res.user.profile.display_name}!`, "success");
        navigate("dashboard");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
    root.querySelector("#demo-player-btn").addEventListener("click", () => {
      root.querySelector("#login-id").value = "fakhar";
      root.querySelector("#login-pw").value = "Quiz@123";
    });
    root.querySelector("#demo-admin-btn").addEventListener("click", () => {
      root.querySelector("#login-id").value = "admin";
      root.querySelector("#login-pw").value = "Admin@123";
    });
  }

  const regForm = root.querySelector("#register-form");
  if (regForm) {
    regForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const res = await api.post("/api/auth/register", {
          username: root.querySelector("#reg-user").value,
          email: root.querySelector("#reg-email").value,
          display_name: root.querySelector("#reg-display").value,
          password: root.querySelector("#reg-pw").value,
          remember_me: true,
        });
        setCurrentUser(res.user);
        showToast("Account created! Welcome to NexusQuiz!", "success");
        navigate("dashboard");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  root.querySelector("#guest-btn").addEventListener("click", async () => {
    try {
      const res = await api.post("/api/auth/guest", {});
      setCurrentUser(res.user);
      showToast("Entered Guest Mode. Progress is saved for this session.", "info");
      navigate("dashboard");
    } catch (err) {
      showToast(err.message, "error");
    }
  });
}

// ===========================================================================
// 2. MAIN APP SHELL (SIDEBAR + TOPBAR + ROUTER)
// ===========================================================================

function renderShell() {
  const u = state.user;
  const g = u.gamification;
  const navItems = [
    { id: "dashboard", label: "Dashboard", icon: "home" },
    { id: "play", label: "Play & Modes", icon: "play" },
    { id: "leaderboards", label: "Leaderboards", icon: "trophy" },
    { id: "achievements", label: "Achievements", icon: "award" },
    { id: "analytics", label: "Analytics & DSA", icon: "chart" },
    { id: "multiplayer", label: "Multiplayer & Friends", icon: "users" },
    { id: "profile", label: "Profile & Bookmarks", icon: "user" },
  ];
  if (u.role === "admin") {
    navItems.push({ id: "admin", label: "Admin Console", icon: "shield" });
  }

  root.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar" id="app-sidebar">
        <div class="brand-logo">
          <div class="brand-mark">NQ</div>
          <div>
            <div style="font-family:var(--font-display);font-weight:700;font-size:1.08rem;">NexusQuiz</div>
            <div class="muted small" style="font-size:0.74rem;">Competitive CS Arena</div>
          </div>
        </div>

        <nav class="nav-list">
          ${navItems.map((item) => `
            <button class="nav-item ${state.route === item.id ? "active" : ""}" data-route="${item.id}">
              ${iconSvg(item.icon)}
              <span>${item.label}</span>
            </button>
          `).join("")}
        </nav>

        <div class="card" style="padding:14px;">
          <div style="display:flex;align-items:center;gap:10px;">
            ${renderAvatar(u.profile.avatar, u.profile.display_name)}
            <div style="min-width:0;">
              <div style="font-weight:700;font-size:0.9rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(u.profile.display_name)}</div>
              <div class="muted small" style="font-size:0.76rem;">Lv.${g.level} ${esc(g.level_title)}</div>
            </div>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-top:10px;">
            ${renderRankBadge(g.competitive_rank)}
            <span class="mono small" style="font-weight:700;">${g.rating} RP</span>
          </div>
          <button class="btn btn-ghost btn-sm" id="logout-btn" style="width:100%;margin-top:10px;">Sign Out</button>
        </div>
      </aside>

      <div class="main-area">
        <header class="topbar">
          <div style="display:flex;align-items:center;gap:10px;">
            <button class="btn btn-ghost btn-sm mobile-menu-btn" id="mobile-menu-toggle">☰</button>
            <h3 style="font-size:1.1rem;" id="topbar-title">${getRouteTitle(state.route)}</h3>
          </div>
          <div class="topbar-right">
            <span class="badge badge-hard" title="Current Winning Streak">🔥 ${u.stats.current_streak}d Streak</span>
            <span class="badge" title="Total XP">⚡ ${g.xp} XP</span>
            <button class="btn btn-ghost btn-sm" id="theme-toggle-btn" title="Toggle Dark/Light Theme">
              ${u.profile.theme === "light" ? "🌙 Dark" : "☀️ Light"}
            </button>
            <button class="btn btn-ghost btn-sm" id="sound-toggle-btn" title="Toggle Sound Effects">
              ${sound.muted ? "🔇 Muted" : "🔊 Sound"}
            </button>
          </div>
        </header>

        <main class="page-content" id="page-content"></main>
      </div>
    </div>
  `;

  root.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      root.querySelector("#app-sidebar").classList.remove("open");
      navigate(btn.dataset.route);
    });
  });

  root.querySelector("#mobile-menu-toggle").addEventListener("click", () => {
    root.querySelector("#app-sidebar").classList.toggle("open");
  });

  root.querySelector("#logout-btn").addEventListener("click", async () => {
    stopTimers();
    await api.post("/api/auth/logout", {}).catch(() => {});
    state.user = null;
    navigate("auth");
  });

  root.querySelector("#theme-toggle-btn").addEventListener("click", async () => {
    const nextTheme = state.user.profile.theme === "dark" ? "light" : "dark";
    try {
      const res = await api.put("/api/profile", { theme: nextTheme });
      setCurrentUser(res.user);
      renderShell();
    } catch (err) {
      document.documentElement.setAttribute("data-theme", nextTheme);
    }
  });

  root.querySelector("#sound-toggle-btn").addEventListener("click", async () => {
    const nextSound = sound.muted;
    sound.setMuted(!nextSound);
    try {
      const res = await api.put("/api/profile", { sound_enabled: nextSound });
      setCurrentUser(res.user);
    } catch (_) {}
    renderShell();
  });

  const content = root.querySelector("#page-content");
  switch (state.route) {
    case "dashboard": renderDashboard(content); break;
    case "play": renderPlayHub(content); break;
    case "quiz": renderQuizArena(content); break;
    case "results": renderResultsView(content); break;
    case "leaderboards": renderLeaderboardsView(content); break;
    case "achievements": renderAchievementsView(content); break;
    case "analytics": renderAnalyticsView(content); break;
    case "multiplayer": renderMultiplayerView(content); break;
    case "profile": renderProfileView(content); break;
    case "admin": renderAdminView(content); break;
    default: renderDashboard(content);
  }
}

function getRouteTitle(route) {
  const map = {
    dashboard: "Command Dashboard",
    play: "Quiz Modes & Custom Builder",
    quiz: "Live Quiz Arena",
    results: "Match Results & Answer Review",
    leaderboards: "Competitive Leaderboards",
    achievements: "Achievements & Rewards",
    analytics: "Performance Analytics & DSA Inspector",
    multiplayer: "Multiplayer & Social Graph",
    profile: "Player Profile & Bookmarks",
    admin: "Administrator Console",
  };
  return map[route] || "NexusQuiz";
}

// ===========================================================================
// 3. MAIN PERSONALIZED DASHBOARD
// ===========================================================================

async function renderDashboard(container) {
  container.innerHTML = renderDashboardSkeleton();
  try {
    const data = await api.get("/api/dashboard");
    const me = await api.get("/api/auth/me");
    if (me.user) setCurrentUser(me.user);
    state.dashboardData = data;

    const u = state.user;
    const g = u.gamification;
    const s = u.stats;
    const lp = data.level_progress;
    const rp = data.rank_progress;
    const dc = data.daily_challenge;

    container.innerHTML = `
      <div class="fade-in">
        <!-- Hero Welcome Banner -->
        <div class="card" style="margin-bottom:20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:18px;background:linear-gradient(125deg,rgba(56,189,248,0.16),rgba(168,85,247,0.12) 60%,var(--bg-card));">
          <div style="display:flex;align-items:center;gap:16px;">
            ${renderAvatar(u.profile.avatar, u.profile.display_name, true)}
            <div>
              <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                <h2 style="font-size:1.55rem;">Welcome back, ${esc(u.profile.display_name)}!</h2>
                ${renderRankBadge(g.competitive_rank)}
                ${u.is_guest ? `<span class="badge badge-hard">Guest Session</span>` : ""}
              </div>
              <p class="muted small" style="margin:4px 0 10px;">
                Level ${lp.level} <strong>${esc(lp.title)}</strong> • ${g.xp} XP ${lp.next_level_xp ? `(${lp.next_level_xp - g.xp} XP to Level ${lp.level + 1})` : "(Max Level!)"}
              </p>
              <div class="progress-track" style="max-width:340px;">
                <div class="progress-fill" style="width:${lp.progress_pct}%;"></div>
              </div>
            </div>
          </div>
          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-lg" id="dash-quick-play">▶ Quick Ranked Match</button>
            <button class="btn btn-ghost btn-lg" id="dash-all-modes">Explore All Modes</button>
          </div>
        </div>

        <!-- 4 KPI Cards -->
        <div class="kpi-grid">
          <div class="card">
            <div class="muted small">Competitive Rating</div>
            <div class="kpi-value" style="color:${rp.color};">${g.rating} <span style="font-size:0.9rem;">RP</span></div>
            <div class="muted small">${rp.next_rank ? `${rp.next_rank_rating - g.rating} RP to ${rp.next_rank}` : "Peak Division Reached"}</div>
          </div>
          <div class="card">
            <div class="muted small">Quizzes & Answers</div>
            <div class="kpi-value">${s.total_quizzes}</div>
            <div class="muted small">${s.total_correct} / ${s.total_questions_answered} correct answers</div>
          </div>
          <div class="card">
            <div class="muted small">Overall Accuracy</div>
            <div class="kpi-value" style="color:var(--accent-emerald);">${s.overall_accuracy}%</div>
            <div class="muted small">Best Quiz: ${s.best_accuracy}%</div>
          </div>
          <div class="card">
            <div class="muted small">Winning Streak</div>
            <div class="kpi-value" style="color:var(--accent-amber);">🔥 ${s.current_streak} Days</div>
            <div class="muted small">Longest Streak: ${s.longest_streak} days</div>
          </div>
        </div>

        <!-- Daily Challenge + Weekly Chart -->
        <div class="grid-dashboard" style="margin-bottom:20px;">
          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
              <div>
                <h3>Weekly Performance</h3>
                <p class="muted small" style="margin:2px 0 0;">XP earned & daily average accuracy (last 7 days)</p>
              </div>
              <button class="btn btn-ghost btn-sm" id="dash-view-analytics">Full Analytics →</button>
            </div>
            ${renderWeeklyChart(data.weekly_chart)}
          </div>

          <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;background:linear-gradient(155deg,rgba(245,158,11,0.14),var(--bg-card));border-color:rgba(245,158,11,0.32);">
            <div>
              <span class="badge badge-hard">Daily Gauntlet • +${dc.bonus_xp} Bonus XP</span>
              <h3 style="margin-top:12px;font-size:1.3rem;">${esc(dc.title)}</h3>
              <p class="muted small" style="margin-top:8px;">${esc(dc.description)}</p>
            </div>
            <div style="margin-top:18px;">
              ${dc.completed_today
                ? `<div class="badge badge-easy" style="padding:8px 14px;">✓ Completed Today (${dc.today_accuracy}% accuracy)</div>`
                : `<button class="btn btn-amber" id="start-daily-btn" style="width:100%;">Accept Daily Challenge</button>`
              }
            </div>
          </div>
        </div>

        <!-- Recommended Quizzes + Recent Activity + Leaderboard Preview -->
        <div class="grid-3" style="margin-bottom:24px;">
          <div class="card">
            <h3 style="margin-bottom:12px;">Recommended For You</h3>
            <div style="display:flex;flex-direction:column;gap:10px;">
              ${data.recommended_quizzes.map((rec) => `
                <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px;border-radius:10px;background:rgba(148,163,184,0.07);">
                  <div style="min-width:0;">
                    <div style="font-weight:700;font-size:0.9rem;">${esc(rec.name)}</div>
                    <div class="muted small" style="font-size:0.78rem;">${esc(rec.reason)}</div>
                  </div>
                  <button class="btn btn-primary btn-sm rec-start-btn" data-cat="${rec.category_id}" data-diff="${rec.suggested_difficulty}">Play</button>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="card">
            <h3 style="margin-bottom:12px;">Recent Activity</h3>
            ${data.recent_activity.length ? `
              <div style="display:flex;flex-direction:column;gap:10px;">
                ${data.recent_activity.slice(0, 5).map((act) => `
                  <div style="padding:9px 10px;border-radius:10px;background:rgba(148,163,184,0.06);border-left:3px solid var(--accent-cyan);">
                    <div style="font-size:0.86rem;font-weight:600;">${esc(act.title)}</div>
                    <div class="muted small" style="font-size:0.74rem;">${esc(act.created_at)}</div>
                  </div>
                `).join("")}
              </div>
            ` : `<p class="muted small">No activity yet — start your first quiz!</p>`}
          </div>

          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
              <h3>Top Players</h3>
              <button class="btn btn-ghost btn-sm" id="dash-view-lb">Full Table →</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:8px;">
              ${data.leaderboard_preview.map((p) => `
                <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 10px;border-radius:10px;background:${p.is_current_user ? "rgba(56,189,248,0.16)" : "rgba(148,163,184,0.06)"};">
                  <div style="display:flex;align-items:center;gap:10px;min-width:0;">
                    <span class="mono" style="font-weight:700;width:22px;">#${p.position}</span>
                    ${renderAvatar(p.avatar, p.display_name)}
                    <div style="min-width:0;">
                      <div style="font-weight:600;font-size:0.88rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(p.display_name)}</div>
                      <div class="muted small" style="font-size:0.74rem;">${esc(p.competitive_rank)}</div>
                    </div>
                  </div>
                  <span class="mono small" style="font-weight:700;color:var(--accent-cyan);">${p.rating}</span>
                </div>
              `).join("")}
            </div>
          </div>
        </div>

        <!-- Available Categories Grid -->
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
          <h3>Explore 13 Computer Science Categories</h3>
          <span class="muted small">Click any category to launch a quiz</span>
        </div>
        <div class="category-grid">
          ${data.categories.map((cat) => `
            <div class="card card-interactive category-card" data-cat-id="${cat.id}">
              <div class="category-accent" style="background:${cat.color};"></div>
              <div style="display:flex;justify-content:space-between;align-items:start;gap:8px;">
                <h4 style="font-size:1rem;">${esc(cat.name)}</h4>
                <span class="mono small muted">${cat.question_count}Q</span>
              </div>
              <p class="muted small" style="margin:8px 0 0;font-size:0.8rem;">${esc(cat.description)}</p>
            </div>
          `).join("")}
        </div>
      </div>
    `;

    container.querySelector("#dash-quick-play").addEventListener("click", () => launchQuiz({ mode: "ranked", difficulty: "mixed", length: 10 }));
    container.querySelector("#dash-all-modes").addEventListener("click", () => navigate("play"));
    container.querySelector("#dash-view-analytics").addEventListener("click", () => navigate("analytics"));
    container.querySelector("#dash-view-lb").addEventListener("click", () => navigate("leaderboards"));
    const dailyBtn = container.querySelector("#start-daily-btn");
    if (dailyBtn) dailyBtn.addEventListener("click", () => launchQuiz({ mode: "daily" }));

    container.querySelectorAll(".rec-start-btn").forEach((btn) => {
      btn.addEventListener("click", () => launchQuiz({ mode: "category", category_id: Number(btn.dataset.cat), difficulty: btn.dataset.diff, length: 8 }));
    });
    container.querySelectorAll(".category-card").forEach((card) => {
      card.addEventListener("click", () => launchQuiz({ mode: "category", category_id: Number(card.dataset.catId), difficulty: "mixed", length: 8 }));
    });
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">Failed to load dashboard: ${esc(err.message)}</p></div>`;
  }
}

// ===========================================================================
// 4. PLAY HUB & DYNAMIC/AI QUESTION GENERATOR
// ===========================================================================

function renderPlayHub(container) {
  const modes = [
    { id: "solo", title: "Solo Practice", badge: "Relaxed", desc: "Learn at your pace with full explanations, 2 Undos, and customizable difficulty." },
    { id: "ranked", title: "Ranked Mode", badge: "Competitive", desc: "Elo stakes enabled! Climb from Bronze to Grandmaster on Medium-Expert questions." },
    { id: "daily", title: "Daily Challenge", badge: "+150 XP", desc: "Today's featured gauntlet shared across all players." },
    { id: "time_attack", title: "Time Attack", badge: "60s Blitz", desc: "Race a tight 60-second clock for speed-efficiency XP bonuses." },
    { id: "survival", title: "Survival Mode", badge: "High Risk", desc: "One wrong answer ends the run! No skips allowed — how far can you go?" },
    { id: "category", title: "Category Mastery", badge: "Focused", desc: "Drill a specific CS domain to eliminate weak spots." },
  ];

  container.innerHTML = `
    <div class="fade-in">
      <div class="grid-3" style="margin-bottom:22px;">
        ${modes.map((m) => `
          <div class="card card-interactive mode-card" data-mode="${m.id}" style="cursor:pointer;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
              <h3 style="font-size:1.12rem;">${m.title}</h3>
              <span class="badge">${m.badge}</span>
            </div>
            <p class="muted small" style="margin:0;">${m.desc}</p>
          </div>
        `).join("")}
      </div>

      <div class="grid-2">
        <div class="card">
          <h3 style="margin-bottom:14px;">Custom Quiz Builder</h3>
          <form id="custom-quiz-form">
            <div class="field">
              <label>Game Mode</label>
              <select id="cq-mode">
                <option value="custom">Custom Quiz</option>
                <option value="solo">Solo Practice</option>
                <option value="ranked">Ranked Mode</option>
                <option value="time_attack">Time Attack (60s)</option>
                <option value="survival">Survival Mode (Sudden Death)</option>
              </select>
            </div>
            <div class="field">
              <label>Category</label>
              <select id="cq-cat">
                <option value="">Mixed Topics (All 13 Categories)</option>
                ${state.categories.map((c) => `<option value="${c.id}">${esc(c.name)} (${c.question_count}Q)</option>`).join("")}
              </select>
            </div>
            <div class="grid-2">
              <div class="field">
                <label>Difficulty</label>
                <select id="cq-diff">
                  <option value="mixed">Mixed</option>
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                  <option value="expert">Expert</option>
                </select>
              </div>
              <div class="field">
                <label>Question Count</label>
                <select id="cq-len">
                  <option value="5">5 Questions</option>
                  <option value="8" selected>8 Questions</option>
                  <option value="10">10 Questions</option>
                  <option value="15">15 Questions</option>
                </select>
              </div>
            </div>
            <button class="btn btn-primary btn-lg" type="submit" style="width:100%;">Launch Custom Quiz</button>
          </form>
        </div>

        <div class="card">
          <span class="badge badge-violet">Backend Question Generator</span>
          <h3 style="margin-top:10px;margin-bottom:8px;">Dynamic / AI Question Synthesis</h3>
          <p class="muted small" style="margin-bottom:16px;">
            Generates fresh questions through the secure backend API (using Gemini if configured on server, or algorithmic CS synthesis fallback) with schema validation & Jaccard duplicate detection.
          </p>
          <form id="gen-q-form">
            <div class="field">
              <label>Target Category</label>
              <select id="gen-cat">
                ${state.categories.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
              </select>
            </div>
            <div class="grid-2">
              <div class="field">
                <label>Difficulty</label>
                <select id="gen-diff">
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                  <option value="easy">Easy</option>
                </select>
              </div>
              <div class="field">
                <label>Count</label>
                <input class="input" id="gen-count" type="number" min="1" max="8" value="3" />
              </div>
            </div>
            <button class="btn btn-emerald" type="submit" style="width:100%;">Generate & Add to Question Bank</button>
          </form>
          <div id="gen-result" class="muted small" style="margin-top:12px;"></div>
        </div>
      </div>
    </div>
  `;

  container.querySelectorAll(".mode-card").forEach((card) => {
    card.addEventListener("click", () => {
      const m = card.dataset.mode;
      if (m === "daily") launchQuiz({ mode: "daily" });
      else if (m === "category") {
        const firstCat = state.categories[0]?.id;
        launchQuiz({ mode: "category", category_id: firstCat, difficulty: "mixed", length: 8 });
      } else {
        launchQuiz({ mode: m, difficulty: m === "ranked" ? "mixed" : "mixed", length: 10 });
      }
    });
  });

  container.querySelector("#custom-quiz-form").addEventListener("submit", (e) => {
    e.preventDefault();
    launchQuiz({
      mode: container.querySelector("#cq-mode").value,
      category_id: container.querySelector("#cq-cat").value || null,
      difficulty: container.querySelector("#cq-diff").value,
      length: Number(container.querySelector("#cq-len").value),
    });
  });

  container.querySelector("#gen-q-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const resEl = container.querySelector("#gen-result");
    resEl.textContent = "Generating and running duplicate checks...";
    try {
      const res = await api.post("/api/quiz/generate", {
        category_id: Number(container.querySelector("#gen-cat").value),
        difficulty: container.querySelector("#gen-diff").value,
        count: Number(container.querySelector("#gen-count").value),
      });
      resEl.innerHTML = `<span style="color:var(--accent-emerald);">✓ Generated ${res.generated_count} new question(s) via <strong>${esc(res.provider)}</strong> (${res.duplicates_filtered} duplicate(s) filtered).</span>`;
      const catRes = await api.get("/api/categories");
      state.categories = catRes.categories || [];
    } catch (err) {
      resEl.innerHTML = `<span style="color:var(--accent-rose);">${esc(err.message)}</span>`;
    }
  });
}

// ===========================================================================
// 5. LIVE QUIZ ARENA (DoublyLinkedList + UndoStack + Lifelines + Timer)
// ===========================================================================

async function launchQuiz(payload) {
  try {
    const data = await api.post("/api/quiz/start", payload);
    startQuizState(data);
  } catch (err) {
    showToast(err.message, "error");
  }
}

function startQuizState(data) {
  stopTimers();
  const dll = new DoublyLinkedList();
  let firstNode = null;
  data.questions.forEach((q, i) => {
    const node = dll.append(q);
    if (i === 0) firstNode = node;
  });

  state.activeQuiz = {
    sessionId: data.session_id,
    mode: data.mode,
    totalQuestions: data.total_questions,
    timeLimit: data.time_limit_sec,
    timeRemaining: data.time_limit_sec,
    startedAtMs: Date.now(),
    dll,
    currentNode: firstNode,
    undoStack: new UndoStack(),
    lifelines: data.lifelines,
    answers: {},
    statuses: {}, // index -> 'correct' | 'wrong' | 'skipped'
    eliminatedByIdx: {},
    hintsByIdx: {},
    feedback: null,
    streak: 0,
    score: 0,
    timerId: null,
  };

  state.activeQuiz.timerId = setInterval(() => {
    if (!state.activeQuiz) return;
    state.activeQuiz.timeRemaining = Math.max(0, state.activeQuiz.timeRemaining - 1);
    const pill = document.getElementById("quiz-timer-pill");
    if (pill) {
      pill.textContent = formatTime(state.activeQuiz.timeRemaining);
      pill.classList.toggle("urgent", state.activeQuiz.timeRemaining <= 15);
    }
    if (state.activeQuiz.timeRemaining > 0 && state.activeQuiz.timeRemaining <= 10) {
      sound.playTick();
    }
    if (state.activeQuiz.timeRemaining <= 0) {
      showToast("Time's up! Submitting your quiz...", "info");
      finishActiveQuiz();
    }
  }, 1000);

  navigate("quiz");
}

function formatTime(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function renderQuizArena(container) {
  const qz = state.activeQuiz;
  if (!qz || !qz.currentNode) {
    container.innerHTML = `<div class="card"><p>No active quiz session.</p><button class="btn btn-primary" id="go-play-btn">Choose a Quiz</button></div>`;
    container.querySelector("#go-play-btn").addEventListener("click", () => navigate("play"));
    return;
  }

  const q = qz.currentNode.question;
  const idx = q.index;
  const answeredCount = Object.keys(qz.answers).length;
  const progressPct = Math.round(((idx + (qz.feedback ? 1 : 0)) / qz.totalQuestions) * 100);
  const eliminated = qz.eliminatedByIdx[idx] || [];
  const hintText = qz.hintsByIdx[idx];
  const fb = qz.feedback;

  container.innerHTML = `
    <div class="quiz-arena fade-in">
      <div class="quiz-hud">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <span class="badge">${esc(qz.mode.replace("_", " "))}</span>
          <span class="badge badge-${esc(q.difficulty)}">${esc(q.difficulty)}</span>
          <span class="badge badge-violet">${esc(q.category_name)}</span>
          <span class="badge badge-hard">🔥 Streak ${qz.streak}</span>
        </div>
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="mono small" style="font-weight:700;">Score: ${qz.score}/${answeredCount}</span>
          <span class="timer-pill ${qz.timeRemaining <= 15 ? "urgent" : ""}" id="quiz-timer-pill">${formatTime(qz.timeRemaining)}</span>
        </div>
      </div>

      <!-- Progress & DoublyLinkedList Node Strip -->
      <div class="progress-track" style="margin-bottom:10px;">
        <div class="progress-fill" style="width:${progressPct}%;"></div>
      </div>
      <div class="dll-strip" title="Doubly Linked List Question Nodes">
        ${qz.dll.toArray().map((nodeQ) => {
          const st = qz.statuses[nodeQ.index] || "";
          const isCurr = nodeQ.index === idx ? "current" : "";
          return `<div class="dll-node ${st} ${isCurr}">${nodeQ.index + 1}</div>`;
        }).join(`<span class="muted small">⇄</span>`)}
      </div>

      <!-- Question Card -->
      <div class="card" style="padding:26px;">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:14px;">
          <span class="muted small mono">Question ${idx + 1} of ${qz.totalQuestions}</span>
          <div style="display:flex;gap:8px;">
            <button class="btn btn-ghost btn-sm" id="bookmark-q-btn">${q.bookmarked ? "★ Bookmarked" : "☆ Bookmark"}</button>
            <button class="btn btn-ghost btn-sm" id="report-q-btn">⚑ Report</button>
          </div>
        </div>

        <h2 style="font-size:1.35rem;line-height:1.38;">${esc(q.text)}</h2>

        ${hintText ? `
          <div style="margin-top:14px;padding:12px 14px;border-radius:10px;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.35);font-size:0.9rem;">
            <strong>💡 Hint:</strong> ${esc(hintText)}
          </div>
        ` : ""}

        <div class="options-grid">
          ${q.options.map((opt, optIdx) => {
            let cls = "";
            if (eliminated.includes(optIdx)) cls += " eliminated";
            if (fb) {
              if (optIdx === fb.correct_option) cls += " correct";
              else if (optIdx === qz.answers[idx]) cls += " wrong";
            } else if (qz.answers[idx] === optIdx) {
              cls += " selected";
            }
            return `
              <button class="option-btn ${cls}" data-opt="${optIdx}" ${fb || eliminated.includes(optIdx) ? "disabled" : ""}>
                <span class="opt-key">${optIdx + 1}</span>
                <span>${esc(opt)}</span>
              </button>
            `;
          }).join("")}
        </div>

        ${fb ? `
          <div class="fade-in" style="margin-top:18px;padding:14px 16px;border-radius:12px;background:${fb.is_correct ? "rgba(16,185,129,0.14)" : "rgba(244,63,94,0.14)"};border:1px solid ${fb.is_correct ? "var(--accent-emerald)" : "var(--accent-rose)"};">
            <div style="font-weight:700;margin-bottom:4px;">${fb.is_correct ? "✓ Correct Answer!" : "✕ Incorrect"}</div>
            <div class="small">${esc(fb.explanation || "Review this concept in your post-quiz breakdown.")}</div>
          </div>
          <div style="display:flex;justify-content:flex-end;margin-top:16px;">
            <button class="btn btn-primary btn-lg" id="next-q-btn">
              ${qz.currentNode.next ? "Next Question →" : "Finish & View Results →"}
            </button>
          </div>
        ` : ""}

        <!-- Lifelines Bar -->
        <div class="lifeline-bar">
          <button class="btn btn-ghost btn-sm" id="ll-hint" ${qz.lifelines.hint_remaining <= 0 || fb ? "disabled" : ""}>
            💡 Hint (${qz.lifelines.hint_remaining})
          </button>
          <button class="btn btn-ghost btn-sm" id="ll-fifty" ${qz.lifelines.fifty_remaining <= 0 || fb ? "disabled" : ""}>
            ✂️ 50/50 (${qz.lifelines.fifty_remaining})
          </button>
          <button class="btn btn-ghost btn-sm" id="ll-skip" ${qz.lifelines.skip_remaining <= 0 || fb ? "disabled" : ""}>
            ⏭ Skip (${qz.lifelines.skip_remaining})
          </button>
          <button class="btn btn-ghost btn-sm" id="ll-undo" ${qz.lifelines.undo_remaining <= 0 || qz.undoStack.size() === 0 ? "disabled" : ""}>
            ↩ Undo (${qz.lifelines.undo_remaining})
          </button>
          <button class="btn btn-danger btn-sm" id="quit-quiz-btn" style="margin-left:auto;">Submit Early</button>
        </div>
      </div>
    </div>
  `;

  container.querySelectorAll(".option-btn").forEach((btn) => {
    btn.addEventListener("click", () => handleSelectOption(Number(btn.dataset.opt)));
  });

  const nextBtn = container.querySelector("#next-q-btn");
  if (nextBtn) {
    nextBtn.addEventListener("click", () => {
      qz.feedback = null;
      if (qz.currentNode.next) {
        qz.currentNode = qz.currentNode.next;
        renderQuizArena(container);
      } else {
        finishActiveQuiz();
      }
    });
  }

  container.querySelector("#ll-hint").addEventListener("click", () => triggerLifeline("hint", container));
  container.querySelector("#ll-fifty").addEventListener("click", () => triggerLifeline("fifty_fifty", container));
  container.querySelector("#ll-skip").addEventListener("click", () => triggerLifeline("skip", container));
  container.querySelector("#ll-undo").addEventListener("click", () => triggerLifeline("undo", container));
  container.querySelector("#quit-quiz-btn").addEventListener("click", finishActiveQuiz);

  container.querySelector("#bookmark-q-btn").addEventListener("click", async () => {
    try {
      const res = await api.post("/api/bookmarks/toggle", { question_id: q.question_id });
      q.bookmarked = res.bookmarked;
      showToast(res.bookmarked ? "Question bookmarked!" : "Bookmark removed.", "info");
      renderQuizArena(container);
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelector("#report-q-btn").addEventListener("click", () => {
    openModal("Report Question Issue", `
      <form id="report-form">
        <div class="field">
          <label>Describe the issue (typo, wrong answer, unclear wording)</label>
          <textarea id="report-reason" rows="3" required placeholder="Explain what looks wrong..."></textarea>
        </div>
        <button class="btn btn-primary" type="submit">Submit Report</button>
      </form>
    `);
    document.getElementById("report-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api.post("/api/questions/report", {
          question_id: q.question_id,
          reason: document.getElementById("report-reason").value,
        });
        closeModal();
        showToast("Thank you! Report sent to admins.", "success");
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });
}

async function handleSelectOption(optIdx) {
  const qz = state.activeQuiz;
  if (!qz || qz.feedback) return;
  const q = qz.currentNode.question;
  const idx = q.index;

  try {
    const res = await api.post("/api/quiz/check-answer", {
      session_id: qz.sessionId,
      question_index: idx,
      selected_option: optIdx,
    });
    const prevWasCorrect = qz.statuses[idx] === "correct";
    qz.undoStack.push({ node: qz.currentNode, prevAnswer: qz.answers[idx], prevStatus: qz.statuses[idx] });
    qz.answers[idx] = optIdx;
    qz.statuses[idx] = res.is_correct ? "correct" : "wrong";

    if (res.is_correct) {
      if (!prevWasCorrect) qz.score++;
      qz.streak++;
      sound.playCorrect();
    } else {
      if (prevWasCorrect) qz.score = Math.max(0, qz.score - 1);
      qz.streak = 0;
      sound.playWrong();
      if (qz.mode === "survival") {
        showToast("Survival Mode: Wrong answer ended your run!", "error");
        qz.feedback = res;
        renderQuizArena(document.getElementById("page-content"));
        setTimeout(() => finishActiveQuiz(), 1100);
        return;
      }
    }
    qz.feedback = res;
    renderQuizArena(document.getElementById("page-content"));
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function triggerLifeline(type, container) {
  const qz = state.activeQuiz;
  if (!qz) return;
  const idx = qz.currentNode.question.index;

  if (type === "undo") {
    const prev = qz.undoStack.pop();
    if (!prev) return;
    try {
      const res = await api.post("/api/quiz/lifeline", { session_id: qz.sessionId, lifeline: "undo", question_index: idx });
      qz.lifelines = res.lifelines;
      qz.currentNode = prev.node;
      qz.feedback = null;
      sound.playLifeline();
      showToast("Backtracked via UndoStack (LIFO).", "info");
      renderQuizArena(container);
    } catch (err) {
      showToast(err.message, "error");
    }
    return;
  }

  try {
    const res = await api.post("/api/quiz/lifeline", { session_id: qz.sessionId, lifeline: type, question_index: idx });
    qz.lifelines = res.lifelines;
    sound.playLifeline();
    if (type === "hint") {
      qz.hintsByIdx[idx] = res.hint;
    } else if (type === "fifty_fifty") {
      qz.eliminatedByIdx[idx] = res.eliminated_indices || [];
    } else if (type === "skip") {
      qz.statuses[idx] = "skipped";
      qz.feedback = null;
      if (qz.currentNode.next) {
        qz.currentNode = qz.currentNode.next;
      } else {
        await finishActiveQuiz();
        return;
      }
    }
    renderQuizArena(container);
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function finishActiveQuiz() {
  const qz = state.activeQuiz;
  if (!qz) return;
  const elapsed = Math.max(1, Math.round((Date.now() - qz.startedAtMs) / 1000));
  stopTimers();

  try {
    const result = await api.post("/api/quiz/submit", {
      session_id: qz.sessionId,
      answers: qz.answers,
      time_taken_sec: elapsed,
    });
    state.lastResult = result;
    state.activeQuiz = null;
    const me = await api.get("/api/auth/me");
    if (me.user) setCurrentUser(me.user);
    sound.playFanfare();
    navigate("results");
  } catch (err) {
    showToast(err.message, "error");
  }
}

// ===========================================================================
// 6. RESULTS & DETAILED ANSWER REVIEW VIEW
// ===========================================================================

function renderResultsView(container) {
  const r = state.lastResult;
  if (!r) {
    navigate("dashboard");
    return;
  }
  const g = r.gamification;
  const deltaColor = g.rating_delta > 0 ? "var(--accent-emerald)" : (g.rating_delta < 0 ? "var(--accent-rose)" : "var(--text-secondary)");
  const deltaStr = g.rating_delta >= 0 ? `+${g.rating_delta}` : `${g.rating_delta}`;

  container.innerHTML = `
    <div class="fade-in" style="max-width:960px;margin:0 auto;">
      ${g.leveled_up ? `
        <div class="card" style="margin-bottom:16px;background:linear-gradient(120deg,rgba(56,189,248,0.22),rgba(168,85,247,0.22));border-color:var(--accent-cyan);">
          <h3>🎉 LEVEL UP! You reached Level ${g.new_level.level}: ${esc(g.new_level.title)}!</h3>
        </div>
      ` : ""}
      ${g.ranked_up ? `
        <div class="card" style="margin-bottom:16px;background:linear-gradient(120deg,rgba(251,191,36,0.22),rgba(244,63,94,0.18));border-color:var(--accent-amber);">
          <h3>🏆 RANK PROMOTION! Welcome to ${esc(g.new_rank.rank)} Division!</h3>
        </div>
      ` : ""}

      <div class="card" style="margin-bottom:20px;padding:28px;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:20px;">
          <div>
            <span class="badge">${esc(r.mode.replace("_", " "))} Complete</span>
            <h1 style="font-size:2.4rem;margin:10px 0 4px;">${r.score} / ${r.total_questions} <span style="font-size:1.3rem;color:var(--accent-cyan);">(${r.accuracy}%)</span></h1>
            <p class="muted small">Completed in ${r.time_taken_sec} seconds</p>
          </div>
          <div style="display:flex;gap:14px;flex-wrap:wrap;">
            <div class="card" style="padding:14px 18px;text-align:center;">
              <div class="muted small">XP Earned</div>
              <div class="kpi-value" style="font-size:1.5rem;color:var(--accent-cyan);">+${g.total_xp_gained}</div>
            </div>
            <div class="card" style="padding:14px 18px;text-align:center;">
              <div class="muted small">Rating Change</div>
              <div class="kpi-value" style="font-size:1.5rem;color:${deltaColor};">${deltaStr} RP</div>
              <div class="muted small">${g.rating_after} RP (${esc(g.new_rank.rank)})</div>
            </div>
          </div>
        </div>

        <div class="grid-2" style="margin-top:20px;">
          <div>
            <h4 style="margin-bottom:10px;">Performance by Difficulty</h4>
            ${Object.entries(r.difficulty_breakdown || {}).map(([diff, d]) => `
              <div style="display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--border-subtle);">
                <span class="badge badge-${diff}">${diff}</span>
                <span class="mono">${d.correct} / ${d.total}</span>
              </div>
            `).join("")}
          </div>
          <div>
            <h4 style="margin-bottom:10px;">Coaching Insights</h4>
            <ul style="margin:0;padding-left:18px;color:var(--text-secondary);font-size:0.9rem;">
              ${(r.suggestions || []).map((tip) => `<li style="margin-bottom:6px;">${esc(tip)}</li>`).join("")}
            </ul>
          </div>
        </div>

        ${(g.newly_unlocked_achievements || []).length ? `
          <div style="margin-top:20px;padding-top:16px;border-top:1px solid var(--border-subtle);">
            <h4 style="margin-bottom:10px;">🏅 Newly Unlocked Achievements</h4>
            <div style="display:flex;flex-wrap:wrap;gap:10px;">
              ${g.newly_unlocked_achievements.map((a) => `
                <div class="badge badge-hard" style="padding:8px 14px;">★ ${esc(a.name)} (+${a.xp_reward} XP)</div>
              `).join("")}
            </div>
          </div>
        ` : ""}

        <div style="display:flex;gap:12px;margin-top:22px;flex-wrap:wrap;">
          <button class="btn btn-primary" id="res-play-again">Play Another Quiz</button>
          <button class="btn btn-ghost" id="res-dashboard">Back to Dashboard</button>
          <button class="btn btn-ghost" id="res-lb">View Leaderboards</button>
        </div>
      </div>

      <h3 style="margin-bottom:12px;">Detailed Answer Review</h3>
      <div style="display:flex;flex-direction:column;gap:12px;">
        ${r.review.map((item) => `
          <div class="card" style="border-left:4px solid ${item.is_correct ? "var(--accent-emerald)" : "var(--accent-rose)"};">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
              <div style="display:flex;gap:8px;align-items:center;">
                <span class="mono small muted">#${item.index + 1}</span>
                <span class="badge badge-${item.difficulty}">${item.difficulty}</span>
                <span class="small muted">${esc(item.category_name)}</span>
              </div>
              <span class="badge ${item.is_correct ? "badge-easy" : "badge-expert"}">${item.is_correct ? "Correct" : "Incorrect"}</span>
            </div>
            <div style="font-weight:600;margin-bottom:8px;">${esc(item.text)}</div>
            <div class="small" style="margin-bottom:6px;">
              Your Answer: <strong>${item.selected_option !== null ? esc(item.options[item.selected_option]) : "Unanswered / Skipped"}</strong>
              ${!item.is_correct ? ` • Correct Answer: <strong style="color:var(--accent-emerald);">${esc(item.options[item.correct_option])}</strong>` : ""}
            </div>
            <div class="muted small">💡 ${esc(item.explanation)}</div>
          </div>
        `).join("")}
      </div>
    </div>
  `;

  container.querySelector("#res-play-again").addEventListener("click", () => navigate("play"));
  container.querySelector("#res-dashboard").addEventListener("click", () => navigate("dashboard"));
  container.querySelector("#res-lb").addEventListener("click", () => navigate("leaderboards"));
}

// ===========================================================================
// 7. LEADERBOARDS (GLOBAL / WEEKLY / MONTHLY / FRIENDS / CATEGORY + PODIUM)
// ===========================================================================

async function renderLeaderboardsView(container) {
  container.innerHTML = renderDashboardSkeleton();
  try {
    const query = state.lbScope === "category" && state.lbCategoryId
      ? `/api/leaderboards?scope=category&category_id=${state.lbCategoryId}`
      : `/api/leaderboards?scope=${state.lbScope}`;
    const data = await api.get(query);
    const entries = data.entries || [];
    const top3 = entries.slice(0, 3);
    const podiumOrder = [top3[1], top3[0], top3[2]].filter(Boolean);

    container.innerHTML = `
      <div class="fade-in">
        <div class="card" style="margin-bottom:20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;">
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            ${["global", "weekly", "monthly", "friends", "category"].map((sc) => `
              <button class="btn ${state.lbScope === sc ? "btn-primary" : "btn-ghost"} btn-sm lb-scope-btn" data-scope="${sc}">
                ${sc.charAt(0).toUpperCase() + sc.slice(1)}
              </button>
            `).join("")}
          </div>
          ${state.lbScope === "category" ? `
            <select id="lb-cat-select" style="max-width:260px;">
              ${state.categories.map((c) => `<option value="${c.id}" ${Number(state.lbCategoryId) === c.id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}
            </select>
          ` : `<span class="badge badge-violet">Sorted via ${esc(data.algorithm)}</span>`}
        </div>

        ${podiumOrder.length ? `
          <div class="podium-grid">
            ${podiumOrder.map((p) => `
              <div class="card podium-card podium-${p.position}">
                <div style="font-size:1.5rem;margin-bottom:8px;">${p.position === 1 ? "👑 #1" : (p.position === 2 ? "🥈 #2" : "🥉 #3")}</div>
                <div style="display:flex;justify-content:center;margin-bottom:10px;">${renderAvatar(p.avatar, p.display_name, true)}</div>
                <h4 style="font-size:1.08rem;">${esc(p.display_name)}</h4>
                <div class="muted small">@${esc(p.username)} • Lv.${p.level}</div>
                <div style="margin:10px 0;">${renderRankBadge(p.competitive_rank)}</div>
                <div class="mono" style="font-weight:700;font-size:1.1rem;color:var(--accent-cyan);">${p.rating} RP • ${p.xp} XP</div>
                <div class="muted small">${p.accuracy}% accuracy</div>
              </div>
            `).join("")}
          </div>
        ` : ""}

        <div class="card">
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Pos</th><th>Player</th><th>Level</th><th>Rank</th><th>Rating</th><th>XP</th><th>Accuracy</th><th>Quizzes</th>
                </tr>
              </thead>
              <tbody>
                ${entries.length ? entries.map((p) => `
                  <tr class="${p.is_current_user ? "row-me" : ""}">
                    <td class="mono" style="font-weight:700;">#${p.position}</td>
                    <td>
                      <div style="display:flex;align-items:center;gap:10px;">
                        ${renderAvatar(p.avatar, p.display_name)}
                        <div>
                          <div style="font-weight:600;">${esc(p.display_name)} ${p.is_current_user ? `<span class="badge">You</span>` : ""}</div>
                          <div class="muted small">@${esc(p.username)}</div>
                        </div>
                      </div>
                    </td>
                    <td>Lv.${p.level}</td>
                    <td>${renderRankBadge(p.competitive_rank)}</td>
                    <td class="mono" style="font-weight:700;">${p.rating}</td>
                    <td class="mono">${p.xp}</td>
                    <td class="mono">${p.accuracy}%</td>
                    <td class="mono">${p.quizzes_played}</td>
                  </tr>
                `).join("") : `<tr><td colspan="8" class="muted">No ranked records for this filter yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    container.querySelectorAll(".lb-scope-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.lbScope = btn.dataset.scope;
        if (state.lbScope === "category" && !state.lbCategoryId && state.categories.length) {
          state.lbCategoryId = state.categories[0].id;
        }
        renderLeaderboardsView(container);
      });
    });
    const catSel = container.querySelector("#lb-cat-select");
    if (catSel) {
      catSel.addEventListener("change", () => {
        state.lbCategoryId = Number(catSel.value);
        renderLeaderboardsView(container);
      });
    }
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">${esc(err.message)}</p></div>`;
  }
}

// ===========================================================================
// 8. ACHIEVEMENTS VIEW
// ===========================================================================

async function renderAchievementsView(container) {
  container.innerHTML = renderDashboardSkeleton();
  try {
    const res = await api.get("/api/achievements");
    const list = res.achievements || [];
    const unlockedCount = list.filter((a) => a.unlocked).length;

    container.innerHTML = `
      <div class="fade-in">
        <div class="card" style="margin-bottom:20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
          <div>
            <h3>Trophy Vault</h3>
            <p class="muted small" style="margin:4px 0 0;">Unlocked ${unlockedCount} of ${list.length} competitive & mastery badges</p>
          </div>
          <div class="progress-track" style="max-width:280px;">
            <div class="progress-fill" style="width:${Math.round((unlockedCount / Math.max(1, list.length)) * 100)}%;"></div>
          </div>
        </div>

        <div class="grid-3">
          ${list.map((a) => {
            const pct = Math.min(100, Math.round((a.progress / Math.max(1, a.criteria_target)) * 100));
            return `
              <div class="card" style="opacity:${a.unlocked ? "1" : "0.72"};border-color:${a.unlocked ? a.badge_color : "var(--border-subtle)"};">
                <div style="display:flex;justify-content:space-between;align-items:start;margin-bottom:10px;">
                  <span class="badge" style="background:${a.badge_color}22;color:${a.badge_color};">${a.unlocked ? "✓ Unlocked" : "Locked"}</span>
                  <span class="mono small" style="font-weight:700;color:var(--accent-amber);">+${a.xp_reward} XP</span>
                </div>
                <h4 style="font-size:1.05rem;">${esc(a.name)}</h4>
                <p class="muted small" style="margin:6px 0 12px;">${esc(a.description)}</p>
                <div class="progress-track">
                  <div class="progress-fill" style="width:${pct}%;background:${a.badge_color};"></div>
                </div>
                <div class="muted small mono" style="margin-top:6px;">${a.progress} / ${a.criteria_target}</div>
              </div>
            `;
          }).join("")}
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">${esc(err.message)}</p></div>`;
  }
}

// ===========================================================================
// 9. ANALYTICS & DSA ENGINE INSPECTOR VIEW
// ===========================================================================

async function renderAnalyticsView(container) {
  container.innerHTML = renderDashboardSkeleton();
  try {
    const [an, dsa] = await Promise.all([api.get("/api/analytics"), api.get("/api/dsa/diagnostics")]);
    const s = an.summary || {};

    container.innerHTML = `
      <div class="fade-in">
        <div class="kpi-grid">
          <div class="card">
            <div class="muted small">Strongest Category</div>
            <div style="font-weight:700;font-size:1.15rem;margin:6px 0;">${an.strongest_category ? esc(an.strongest_category.name) : "—"}</div>
            <div class="muted small">${an.strongest_category ? `${an.strongest_category.avg_accuracy}% avg` : "Play more quizzes"}</div>
          </div>
          <div class="card">
            <div class="muted small">Weakest Category</div>
            <div style="font-weight:700;font-size:1.15rem;margin:6px 0;">${an.weakest_category ? esc(an.weakest_category.name) : "—"}</div>
            <div class="muted small">${an.weakest_category ? `${an.weakest_category.avg_accuracy}% avg` : "Play more quizzes"}</div>
          </div>
          <div class="card">
            <div class="muted small">Best Score</div>
            <div class="kpi-value">${s.best_score || 0}</div>
            <div class="muted small">Best Accuracy: ${s.best_accuracy || 0}%</div>
          </div>
          <div class="card">
            <div class="muted small">Avg Completion Time</div>
            <div class="kpi-value">${Math.round(s.avg_time_sec || 0)}s</div>
            <div class="muted small">Across ${s.total_quizzes || 0} quizzes</div>
          </div>
        </div>

        <div class="grid-2" style="margin-bottom:20px;">
          <div class="card">
            <h3 style="margin-bottom:14px;">Accuracy by Category</h3>
            ${renderCategoryBars(an.category_accuracy || [])}
          </div>
          <div class="card">
            <h3 style="margin-bottom:14px;">Difficulty-Wise Performance</h3>
            ${(an.difficulty_performance || []).length ? an.difficulty_performance.map((d) => `
              <div style="margin-bottom:12px;">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px;">
                  <span class="badge badge-${d.difficulty}">${d.difficulty}</span>
                  <span class="mono small">${d.correct}/${d.answered} (${d.accuracy}%)</span>
                </div>
                <div class="progress-track"><div class="progress-fill" style="width:${d.accuracy}%;"></div></div>
              </div>
            `).join("") : `<p class="muted small">Answer questions to unlock difficulty telemetry.</p>`}
            <hr style="border:none;border-top:1px solid var(--border-subtle);margin:16px 0;"/>
            <h4>Personalized Recommendations</h4>
            <ul class="muted small" style="padding-left:18px;margin-top:8px;">
              ${an.recommendations.map((r) => `<li style="margin-bottom:6px;">${esc(r)}</li>`).join("")}
            </ul>
          </div>
        </div>

        <!-- DSA Architecture Live Diagnostics -->
        <div class="card" style="margin-bottom:20px;">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
            <div>
              <h3>Live Data Structures & Algorithms Engine</h3>
              <p class="muted small" style="margin:2px 0 0;">Real runtime telemetry from the backend & C++ core structures</p>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <span class="badge">HashTable Load: ${dsa.hash_table_stats.load_factor}</span>
              <span class="badge badge-easy">BinarySearch: ${dsa.binary_search_demo.total_sorted_records} sorted Qs</span>
              <span class="badge badge-violet">SocialGraph: ${dsa.social_graph.total_nodes} nodes / ${dsa.social_graph.total_edges} edges</span>
            </div>
          </div>
          <div class="grid-3">
            ${dsa.structures.map((st) => `
              <div style="padding:12px;border-radius:12px;background:rgba(148,163,184,0.06);border:1px solid var(--border-subtle);">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                  <strong>${esc(st.name)}</strong>
                  <span class="mono small" style="color:var(--accent-cyan);">${esc(st.complexity)}</span>
                </div>
                <p class="muted small" style="margin:0;">${esc(st.role)}</p>
              </div>
            `).join("")}
          </div>
        </div>

        <!-- Match History -->
        <div class="card">
          <h3 style="margin-bottom:12px;">Recent Quiz History</h3>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Mode</th><th>Category</th><th>Difficulty</th><th>Score</th><th>Accuracy</th><th>XP</th><th>Rating Δ</th><th>Date</th></tr></thead>
              <tbody>
                ${(an.recent_sessions || []).length ? an.recent_sessions.map((qs) => `
                  <tr>
                    <td>${esc(qs.mode)}</td>
                    <td>${esc(qs.category_name)}</td>
                    <td><span class="badge badge-${qs.difficulty}">${esc(qs.difficulty)}</span></td>
                    <td class="mono">${qs.score}/${qs.total_questions}</td>
                    <td class="mono">${qs.accuracy}%</td>
                    <td class="mono">+${qs.xp_earned}</td>
                    <td class="mono">${qs.rating_delta >= 0 ? "+" : ""}${qs.rating_delta}</td>
                    <td class="small muted">${esc(qs.completed_at)}</td>
                  </tr>
                `).join("") : `<tr><td colspan="8" class="muted">No completed matches yet.</td></tr>`}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">${esc(err.message)}</p></div>`;
  }
}

// ===========================================================================
// 10. MULTIPLAYER PRIVATE ROOMS & FRIENDS SOCIAL GRAPH
// ===========================================================================

async function renderMultiplayerView(container) {
  try {
    const friendsData = await api.get("/api/friends");
    const room = state.mpRoom;

    container.innerHTML = `
      <div class="fade-in grid-2">
        <!-- Multiplayer Lobby / Room -->
        <div class="card">
          <h3>Private Multiplayer Arena</h3>
          <p class="muted small" style="margin:6px 0 16px;">Create a room and share the 6-character code, or join a friend's room.</p>

          ${!room ? `
            <form id="mp-create-form" style="margin-bottom:18px;">
              <div class="grid-2">
                <div class="field">
                  <label>Category</label>
                  <select id="mp-cat">
                    <option value="">Mixed Topics</option>
                    ${state.categories.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("")}
                  </select>
                </div>
                <div class="field">
                  <label>Difficulty</label>
                  <select id="mp-diff">
                    <option value="mixed">Mixed</option>
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>
              </div>
              <button class="btn btn-primary" type="submit" style="width:100%;">Create Private Room</button>
            </form>

            <form id="mp-join-form" style="display:flex;gap:8px;">
              <input class="input mono" id="mp-join-code" placeholder="Enter Room Code (e.g. A7K9P2)" maxlength="8" style="text-transform:uppercase;" required />
              <button class="btn btn-emerald" type="submit">Join Room</button>
            </form>
          ` : renderRoomLobbyHtml(room)}
        </div>

        <!-- Friends & SocialGraph Recommendations -->
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
            <div>
              <h3>Friends Network</h3>
              <p class="muted small" style="margin:2px 0 0;">Connected SocialGraph cluster: ${friendsData.network_size} player(s)</p>
            </div>
          </div>

          <form id="add-friend-form" style="display:flex;gap:8px;margin-bottom:16px;">
            <input class="input" id="friend-username-input" placeholder="Add friend by username..." required />
            <button class="btn btn-primary" type="submit">Add</button>
          </form>

          <h4 style="margin-bottom:8px;">Your Friends (${friendsData.friends.length})</h4>
          <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:18px;">
            ${friendsData.friends.length ? friendsData.friends.map((f) => `
              <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 10px;border-radius:10px;background:rgba(148,163,184,0.07);">
                <div style="display:flex;align-items:center;gap:10px;">
                  ${renderAvatar(f.avatar, f.display_name)}
                  <div>
                    <div style="font-weight:600;font-size:0.9rem;">${esc(f.display_name)}</div>
                    <div class="muted small">@${esc(f.username)} • ${f.rating} RP</div>
                  </div>
                </div>
                <button class="btn btn-ghost btn-sm remove-friend-btn" data-id="${f.id}">Remove</button>
              </div>
            `).join("") : `<p class="muted small">No friends added yet.</p>`}
          </div>

          <h4 style="margin-bottom:8px;">Suggested Players (SocialGraph BFS)</h4>
          <div style="display:flex;flex-direction:column;gap:8px;">
            ${friendsData.recommendations.map((rec) => `
              <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 10px;border-radius:10px;background:rgba(148,163,184,0.05);">
                <div style="display:flex;align-items:center;gap:10px;">
                  ${renderAvatar(rec.avatar, rec.display_name)}
                  <div>
                    <div style="font-weight:600;font-size:0.88rem;">${esc(rec.display_name)}</div>
                    <div class="muted small">${rec.mutual_friends > 0 ? `${rec.mutual_friends} mutual friend(s)` : `${rec.competitive_rank} • ${rec.rating} RP`}</div>
                  </div>
                </div>
                <button class="btn btn-ghost btn-sm quick-add-friend" data-user="${esc(rec.username)}">+ Add</button>
              </div>
            `).join("")}
          </div>
        </div>
      </div>
    `;

    const createForm = container.querySelector("#mp-create-form");
    if (createForm) {
      createForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          state.mpRoom = await api.post("/api/multiplayer/create", {
            category_id: container.querySelector("#mp-cat").value || null,
            difficulty: container.querySelector("#mp-diff").value,
            question_count: 8,
          });
          startRoomPolling(container);
          renderMultiplayerView(container);
        } catch (err) { showToast(err.message, "error"); }
      });
      container.querySelector("#mp-join-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          state.mpRoom = await api.post("/api/multiplayer/join", { room_code: container.querySelector("#mp-join-code").value });
          startRoomPolling(container);
          renderMultiplayerView(container);
        } catch (err) { showToast(err.message, "error"); }
      });
    } else {
      bindRoomEvents(container);
      startRoomPolling(container);
    }

    container.querySelector("#add-friend-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api.post("/api/friends/add", { username: container.querySelector("#friend-username-input").value });
        showToast("Friend added!", "success");
        renderMultiplayerView(container);
      } catch (err) { showToast(err.message, "error"); }
    });
    container.querySelectorAll(".quick-add-friend").forEach((b) => {
      b.addEventListener("click", async () => {
        await api.post("/api/friends/add", { username: b.dataset.user });
        showToast(`Added @${b.dataset.user}`, "success");
        renderMultiplayerView(container);
      });
    });
    container.querySelectorAll(".remove-friend-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        await api.del(`/api/friends/${b.dataset.id}`);
        renderMultiplayerView(container);
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">${esc(err.message)}</p></div>`;
  }
}

function renderRoomLobbyHtml(room) {
  return `
    <div style="padding:14px;border-radius:12px;background:rgba(56,189,248,0.1);border:1px solid rgba(56,189,248,0.35);margin-bottom:14px;">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div>
          <div class="muted small">Room Code</div>
          <div class="mono" style="font-size:1.65rem;font-weight:700;letter-spacing:0.12em;">${esc(room.room_code)}</div>
        </div>
        <span class="badge">${esc(room.status)}</span>
      </div>
      <div class="muted small" style="margin-top:6px;">${esc(room.category_name)} • ${esc(room.difficulty)} • ${room.question_count} Questions</div>
    </div>

    <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:16px;">
      ${room.participants.map((p, i) => `
        <div style="display:flex;justify-content:space-between;align-items:center;padding:9px 12px;border-radius:10px;background:rgba(148,163,184,0.07);">
          <div style="display:flex;align-items:center;gap:10px;">
            <span class="mono small muted">#${i + 1}</span>
            ${renderAvatar(p.avatar, p.display_name)}
            <div>
              <div style="font-weight:600;font-size:0.9rem;">${esc(p.display_name)}</div>
              <div class="muted small">${p.finished ? `Finished: ${p.correct_count} correct (${p.time_taken_sec}s)` : (p.is_ready ? "Ready" : "Waiting")}</div>
            </div>
          </div>
          <span class="mono" style="font-weight:700;">${p.score} pts</span>
        </div>
      `).join("")}
    </div>

    <div style="display:flex;gap:10px;flex-wrap:wrap;">
      ${room.status === "waiting" ? `<button class="btn btn-ghost" id="mp-ready-btn">Toggle Ready</button>` : ""}
      ${room.is_host && room.status === "waiting" ? `<button class="btn btn-primary" id="mp-start-btn">Start Match</button>` : ""}
      ${room.status === "active" ? `<button class="btn btn-emerald" id="mp-enter-quiz-btn">Enter Live Match →</button>` : ""}
      <button class="btn btn-danger btn-sm" id="mp-leave-btn" style="margin-left:auto;">Leave Lobby</button>
    </div>
  `;
}

function bindRoomEvents(container) {
  const readyBtn = container.querySelector("#mp-ready-btn");
  if (readyBtn) {
    readyBtn.addEventListener("click", async () => {
      state.mpRoom = await api.post("/api/multiplayer/ready", { room_code: state.mpRoom.room_code });
      renderMultiplayerView(container);
    });
  }
  const startBtn = container.querySelector("#mp-start-btn");
  if (startBtn) {
    startBtn.addEventListener("click", async () => {
      state.mpRoom = await api.post("/api/multiplayer/start", { room_code: state.mpRoom.room_code });
      renderMultiplayerView(container);
    });
  }
  const enterBtn = container.querySelector("#mp-enter-quiz-btn");
  if (enterBtn) {
    enterBtn.addEventListener("click", async () => {
      try {
        const quizData = await api.post("/api/multiplayer/quiz", { room_code: state.mpRoom.room_code });
        startQuizState(quizData);
      } catch (err) { showToast(err.message, "error"); }
    });
  }
  container.querySelector("#mp-leave-btn").addEventListener("click", () => {
    clearInterval(state.mpPollTimer);
    state.mpPollTimer = null;
    state.mpRoom = null;
    renderMultiplayerView(container);
  });
}

function startRoomPolling(container) {
  if (state.mpPollTimer) clearInterval(state.mpPollTimer);
  state.mpPollTimer = setInterval(async () => {
    if (state.route !== "multiplayer" || !state.mpRoom) {
      clearInterval(state.mpPollTimer);
      state.mpPollTimer = null;
      return;
    }
    try {
      state.mpRoom = await api.get(`/api/multiplayer/room/${state.mpRoom.room_code}`);
      renderMultiplayerView(container);
    } catch (_) {}
  }, 3500);
}

// ===========================================================================
// 11. PROFILE, AVATARS, PASSWORD CHANGE & BOOKMARKS
// ===========================================================================

async function renderProfileView(container) {
  const u = state.user;
  let bookmarks = [];
  try {
    const bm = await api.get("/api/bookmarks");
    bookmarks = bm.bookmarks || [];
  } catch (_) {}

  container.innerHTML = `
    <div class="fade-in grid-2">
      <div class="card">
        <div style="display:flex;align-items:center;gap:16px;margin-bottom:20px;">
          ${renderAvatar(u.profile.avatar, u.profile.display_name, true)}
          <div>
            <h3>${esc(u.profile.display_name)}</h3>
            <div class="muted small">@${esc(u.username)} • ${esc(u.email || "Guest Account")}</div>
            <div style="margin-top:6px;">${renderRankBadge(u.gamification.competitive_rank)} <span class="badge">Lv.${u.gamification.level} ${esc(u.gamification.level_title)}</span></div>
          </div>
        </div>

        <form id="profile-form">
          <div class="field">
            <label>Display Name</label>
            <input class="input" id="prof-display" value="${esc(u.profile.display_name)}" required />
          </div>
          <div class="field">
            <label>Bio</label>
            <textarea id="prof-bio" rows="2">${esc(u.profile.bio)}</textarea>
          </div>
          <div class="field">
            <label>Select Avatar Preset (or paste HTTPS image URL below)</label>
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px;">
              ${Object.entries(AVATAR_PRESETS).map(([key, p]) => `
                <button type="button" class="btn btn-ghost btn-sm avatar-pick-btn" data-avatar="${key}" style="border-color:${u.profile.avatar === key ? "var(--accent-cyan)" : "var(--border-subtle)"};">
                  ${p.label}
                </button>
              `).join("")}
            </div>
            <input class="input" id="prof-avatar" value="${esc(u.profile.avatar)}" />
          </div>
          <button class="btn btn-primary" type="submit">Save Profile Changes</button>
        </form>

        ${!u.is_guest ? `
          <hr style="border:none;border-top:1px solid var(--border-subtle);margin:22px 0;" />
          <h4 style="margin-bottom:12px;">Change Password</h4>
          <form id="pw-form">
            <div class="field"><label>Current Password</label><input class="input" id="pw-curr" type="password" required /></div>
            <div class="field"><label>New Password</label><input class="input" id="pw-new" type="password" minlength="6" required /></div>
            <button class="btn btn-ghost" type="submit">Update Password</button>
          </form>
        ` : ""}
      </div>

      <div class="card">
        <h3 style="margin-bottom:12px;">Bookmarked Questions (${bookmarks.length})</h3>
        ${bookmarks.length ? `
          <div style="display:flex;flex-direction:column;gap:12px;">
            ${bookmarks.map((b) => `
              <div style="padding:12px;border-radius:12px;background:rgba(148,163,184,0.06);border:1px solid var(--border-subtle);">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                  <span class="badge badge-${b.difficulty}">${b.difficulty}</span>
                  <button class="btn btn-ghost btn-sm unbookmark-btn" data-id="${b.id}">Remove</button>
                </div>
                <div style="font-weight:600;font-size:0.92rem;margin-bottom:4px;">${esc(b.question_text)}</div>
                <div class="small" style="color:var(--accent-emerald);">Answer: ${esc(b.options[b.correct_index])}</div>
                <div class="muted small" style="margin-top:4px;">${esc(b.explanation)}</div>
              </div>
            `).join("")}
          </div>
        ` : `<p class="muted small">Bookmark tricky questions during a quiz to revise them here anytime.</p>`}
      </div>
    </div>
  `;

  container.querySelectorAll(".avatar-pick-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      container.querySelector("#prof-avatar").value = btn.dataset.avatar;
    });
  });

  container.querySelector("#profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.put("/api/profile", {
        display_name: container.querySelector("#prof-display").value,
        bio: container.querySelector("#prof-bio").value,
        avatar: container.querySelector("#prof-avatar").value,
      });
      setCurrentUser(res.user);
      showToast("Profile updated!", "success");
      renderShell();
    } catch (err) { showToast(err.message, "error"); }
  });

  const pwForm = container.querySelector("#pw-form");
  if (pwForm) {
    pwForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api.post("/api/auth/change-password", {
          current_password: container.querySelector("#pw-curr").value,
          new_password: container.querySelector("#pw-new").value,
        });
        pwForm.reset();
        showToast("Password changed successfully!", "success");
      } catch (err) { showToast(err.message, "error"); }
    });
  }

  container.querySelectorAll(".unbookmark-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api.post("/api/bookmarks/toggle", { question_id: Number(btn.dataset.id) });
      renderProfileView(container);
    });
  });
}

// ===========================================================================
// 12. ADMIN DASHBOARD (RBAC PROTECTED)
// ===========================================================================

async function renderAdminView(container) {
  container.innerHTML = renderDashboardSkeleton();
  try {
    const overview = await api.get("/api/admin/overview");
    const st = overview.stats;

    container.innerHTML = `
      <div class="fade-in">
        <div class="kpi-grid">
          <div class="card"><div class="muted small">Registered Users</div><div class="kpi-value">${st.total_users}</div></div>
          <div class="card"><div class="muted small">Active Questions</div><div class="kpi-value">${st.total_questions}</div></div>
          <div class="card"><div class="muted small">Completed Quizzes</div><div class="kpi-value">${st.total_completed_quizzes}</div></div>
          <div class="card"><div class="muted small">Pending Reports</div><div class="kpi-value" style="color:var(--accent-amber);">${st.pending_reports}</div></div>
        </div>

        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;">
          ${["questions", "users", "reports", "categories"].map((t) => `
            <button class="btn ${state.adminTab === t ? "btn-primary" : "btn-ghost"} btn-sm admin-tab-btn" data-tab="${t}">
              ${t.charAt(0).toUpperCase() + t.slice(1)}
            </button>
          `).join("")}
        </div>

        <div id="admin-tab-body"></div>
      </div>
    `;

    container.querySelectorAll(".admin-tab-btn").forEach((b) => {
      b.addEventListener("click", () => {
        state.adminTab = b.dataset.tab;
        renderAdminView(container);
      });
    });

    const body = container.querySelector("#admin-tab-body");
    if (state.adminTab === "questions") await renderAdminQuestions(body);
    else if (state.adminTab === "users") await renderAdminUsers(body);
    else if (state.adminTab === "reports") await renderAdminReports(body);
    else await renderAdminCategories(body);
  } catch (err) {
    container.innerHTML = `<div class="card"><p style="color:var(--accent-rose);">${esc(err.message)}</p></div>`;
  }
}

async function renderAdminQuestions(body) {
  const qs = new URLSearchParams({
    search: state.adminSearch,
    category_id: state.adminCatId,
    difficulty: state.adminDiff,
    page: String(state.adminPage),
  });
  const data = await api.get(`/api/admin/questions?${qs.toString()}`);

  body.innerHTML = `
    <div class="card">
      <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:space-between;align-items:center;margin-bottom:16px;">
        <div style="display:flex;flex-wrap:wrap;gap:8px;flex:1;">
          <input class="input" id="adm-search" placeholder="Search questions..." value="${esc(state.adminSearch)}" style="max-width:240px;" />
          <select id="adm-cat" style="max-width:200px;">
            <option value="">All Categories</option>
            ${state.categories.map((c) => `<option value="${c.id}" ${String(state.adminCatId) === String(c.id) ? "selected" : ""}>${esc(c.name)}</option>`).join("")}
          </select>
          <select id="adm-diff" style="max-width:140px;">
            <option value="">All Diff</option>
            ${["easy", "medium", "hard", "expert"].map((d) => `<option value="${d}" ${state.adminDiff === d ? "selected" : ""}>${d}</option>`).join("")}
          </select>
          <button class="btn btn-ghost btn-sm" id="adm-filter-btn">Apply</button>
        </div>
        <button class="btn btn-primary btn-sm" id="adm-add-q-btn">+ Add Question</button>
      </div>

      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>ID</th><th>Category</th><th>Diff</th><th>Question</th><th>Actions</th></tr></thead>
          <tbody>
            ${data.items.map((q) => `
              <tr>
                <td class="mono">#${q.id}</td>
                <td class="small">${esc(q.category_name)}</td>
                <td><span class="badge badge-${q.difficulty}">${q.difficulty}</span></td>
                <td>${esc(q.question_text)}</td>
                <td>
                  <div style="display:flex;gap:6px;">
                    <button class="btn btn-ghost btn-sm adm-edit-q" data-q='${esc(JSON.stringify(q))}'>Edit</button>
                    <button class="btn btn-danger btn-sm adm-del-q" data-id="${q.id}">Delete</button>
                  </div>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:14px;">
        <span class="muted small">Page ${data.page} of ${data.total_pages} (${data.total} total)</span>
        <div style="display:flex;gap:8px;">
          <button class="btn btn-ghost btn-sm" id="adm-prev-pg" ${data.page <= 1 ? "disabled" : ""}>Prev</button>
          <button class="btn btn-ghost btn-sm" id="adm-next-pg" ${data.page >= data.total_pages ? "disabled" : ""}>Next</button>
        </div>
      </div>
    </div>
  `;

  body.querySelector("#adm-filter-btn").addEventListener("click", () => {
    state.adminSearch = body.querySelector("#adm-search").value;
    state.adminCatId = body.querySelector("#adm-cat").value;
    state.adminDiff = body.querySelector("#adm-diff").value;
    state.adminPage = 1;
    renderAdminQuestions(body);
  });
  body.querySelector("#adm-prev-pg").addEventListener("click", () => { state.adminPage--; renderAdminQuestions(body); });
  body.querySelector("#adm-next-pg").addEventListener("click", () => { state.adminPage++; renderAdminQuestions(body); });
  body.querySelector("#adm-add-q-btn").addEventListener("click", () => openQuestionModal(null, body));
  body.querySelectorAll(".adm-edit-q").forEach((b) => {
    b.addEventListener("click", () => openQuestionModal(JSON.parse(b.dataset.q), body));
  });
  body.querySelectorAll(".adm-del-q").forEach((b) => {
    b.addEventListener("click", async () => {
      await api.del(`/api/admin/questions/${b.dataset.id}`);
      showToast("Question deleted.", "info");
      renderAdminQuestions(body);
    });
  });
}

function openQuestionModal(existing, body) {
  const q = existing || { category_id: state.categories[0]?.id || 1, difficulty: "medium", question_text: "", options: ["", "", "", ""], correct_index: 0, hint: "", explanation: "" };
  openModal(existing ? `Edit Question #${q.id}` : "Create Question", `
    <form id="adm-q-form">
      <div class="grid-2">
        <div class="field">
          <label>Category</label>
          <select id="mq-cat">${state.categories.map((c) => `<option value="${c.id}" ${c.id === q.category_id ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>
        </div>
        <div class="field">
          <label>Difficulty</label>
          <select id="mq-diff">${["easy", "medium", "hard", "expert"].map((d) => `<option value="${d}" ${d === q.difficulty ? "selected" : ""}>${d}</option>`).join("")}</select>
        </div>
      </div>
      <div class="field"><label>Question Text</label><textarea id="mq-text" rows="2" required>${esc(q.question_text)}</textarea></div>
      ${[0, 1, 2, 3].map((i) => `
        <div class="field"><label>Option ${i + 1}</label><input class="input" id="mq-opt-${i}" value="${esc(q.options[i] || "")}" required /></div>
      `).join("")}
      <div class="field">
        <label>Correct Option (1-4)</label>
        <select id="mq-corr">${[0, 1, 2, 3].map((i) => `<option value="${i}" ${i === q.correct_index ? "selected" : ""}>Option ${i + 1}</option>`).join("")}</select>
      </div>
      <div class="field"><label>Hint</label><input class="input" id="mq-hint" value="${esc(q.hint)}" /></div>
      <div class="field"><label>Explanation</label><textarea id="mq-expl" rows="2">${esc(q.explanation)}</textarea></div>
      <button class="btn btn-primary" type="submit" style="width:100%;">${existing ? "Save Changes" : "Create Question"}</button>
    </form>
  `);
  document.getElementById("adm-q-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      category_id: Number(document.getElementById("mq-cat").value),
      difficulty: document.getElementById("mq-diff").value,
      question_text: document.getElementById("mq-text").value,
      options: [0, 1, 2, 3].map((i) => document.getElementById(`mq-opt-${i}`).value),
      correct_index: Number(document.getElementById("mq-corr").value),
      hint: document.getElementById("mq-hint").value,
      explanation: document.getElementById("mq-expl").value,
    };
    try {
      if (existing) await api.put(`/api/admin/questions/${q.id}`, payload);
      else await api.post("/api/admin/questions", payload);
      closeModal();
      showToast("Question saved!", "success");
      renderAdminQuestions(body);
    } catch (err) { showToast(err.message, "error"); }
  });
}

async function renderAdminUsers(body) {
  const res = await api.get("/api/admin/users");
  body.innerHTML = `
    <div class="card">
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Username</th><th>Email</th><th>Role</th><th>Rank / Rating</th><th>Quizzes</th><th>Status</th><th>Action</th></tr></thead>
          <tbody>
            ${res.users.map((u) => `
              <tr>
                <td><strong>${esc(u.username)}</strong></td>
                <td class="small muted">${esc(u.email)}</td>
                <td><span class="badge">${esc(u.role)}</span></td>
                <td>${esc(u.competitive_rank)} (${u.rating})</td>
                <td class="mono">${u.total_quizzes}</td>
                <td>${u.is_active ? `<span class="badge badge-easy">Active</span>` : `<span class="badge badge-expert">Suspended</span>`}</td>
                <td>
                  ${u.id !== state.user.id ? `<button class="btn btn-ghost btn-sm toggle-user-btn" data-id="${u.id}" data-active="${u.is_active ? "1" : "0"}">${u.is_active ? "Suspend" : "Activate"}</button>` : "—"}
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
  body.querySelectorAll(".toggle-user-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      await api.put(`/api/admin/users/${b.dataset.id}`, { is_active: b.dataset.active !== "1" });
      renderAdminUsers(body);
    });
  });
}

async function renderAdminReports(body) {
  const res = await api.get("/api/admin/reports");
  body.innerHTML = `
    <div class="card">
      <h3 style="margin-bottom:12px;">Reported Questions Queue</h3>
      ${res.reports.length ? res.reports.map((rep) => `
        <div style="padding:12px;border-radius:12px;background:rgba(148,163,184,0.06);margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="badge">${esc(rep.status)}</span>
            <span class="muted small">Reported by @${esc(rep.reporter)}</span>
          </div>
          <div style="font-weight:600;margin:6px 0;">Q#${rep.question_id}: ${esc(rep.question_text)}</div>
          <div class="muted small" style="margin-bottom:8px;">Reason: ${esc(rep.reason)}</div>
          ${rep.status === "pending" ? `
            <div style="display:flex;gap:8px;">
              <button class="btn btn-emerald btn-sm resolve-rep-btn" data-id="${rep.id}" data-status="resolved">Mark Resolved</button>
              <button class="btn btn-ghost btn-sm resolve-rep-btn" data-id="${rep.id}" data-status="dismissed">Dismiss</button>
            </div>
          ` : ""}
        </div>
      `).join("") : `<p class="muted small">No reports submitted yet.</p>`}
    </div>
  `;
  body.querySelectorAll(".resolve-rep-btn").forEach((b) => {
    b.addEventListener("click", async () => {
      await api.put(`/api/admin/reports/${b.dataset.id}`, { status: b.dataset.status });
      renderAdminReports(body);
    });
  });
}

async function renderAdminCategories(body) {
  body.innerHTML = `
    <div class="grid-2">
      <div class="card">
        <h3 style="margin-bottom:12px;">Add New Category</h3>
        <form id="adm-cat-form">
          <div class="field"><label>Name</label><input class="input" id="ac-name" required /></div>
          <div class="field"><label>Slug</label><input class="input" id="ac-slug" required placeholder="e.g. cloud-computing" /></div>
          <div class="field"><label>Description</label><input class="input" id="ac-desc" /></div>
          <div class="field"><label>Accent Color</label><input class="input" id="ac-color" type="color" value="#38bdf8" /></div>
          <button class="btn btn-primary" type="submit">Create Category</button>
        </form>
      </div>
      <div class="card">
        <h3 style="margin-bottom:12px;">Active Categories (${state.categories.length})</h3>
        <div style="display:flex;flex-direction:column;gap:8px;">
          ${state.categories.map((c) => `
            <div style="display:flex;justify-content:space-between;padding:8px 10px;border-radius:8px;background:rgba(148,163,184,0.06);">
              <span>${esc(c.name)}</span>
              <span class="mono small muted">${c.question_count} Qs</span>
            </div>
          `).join("")}
        </div>
      </div>
    </div>
  `;
  body.querySelector("#adm-cat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post("/api/admin/categories", {
        name: body.querySelector("#ac-name").value,
        slug: body.querySelector("#ac-slug").value,
        description: body.querySelector("#ac-desc").value,
        color: body.querySelector("#ac-color").value,
      });
      const catRes = await api.get("/api/categories");
      state.categories = catRes.categories || [];
      showToast("Category created!", "success");
      renderAdminCategories(body);
    } catch (err) { showToast(err.message, "error"); }
  });
}

// Global keyboard shortcuts inside Quiz Arena (1-4 answer, Enter next)
window.addEventListener("keydown", (e) => {
  if (state.route !== "quiz" || !state.activeQuiz) return;
  if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
  if (["1", "2", "3", "4"].includes(e.key) && !state.activeQuiz.feedback) {
    const idx = Number(e.key) - 1;
    const qIdx = state.activeQuiz.currentNode.question.index;
    if (!(state.activeQuiz.eliminatedByIdx[qIdx] || []).includes(idx)) {
      handleSelectOption(idx);
    }
  } else if (e.key === "Enter" && state.activeQuiz.feedback) {
    document.getElementById("next-q-btn")?.click();
  }
});

bootstrap();
