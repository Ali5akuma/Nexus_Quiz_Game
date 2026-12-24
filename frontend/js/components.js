// Reusable UI Components: Avatars, Icons, Badges, Toasts, Modals, Skeletons

export const AVATAR_PRESETS = {
  "avatar-1": { label: "Cyber Fox", bg: "linear-gradient(135deg,#38bdf8,#6366f1)", glyph: "CF" },
  "avatar-2": { label: "Nova", bg: "linear-gradient(135deg,#a855f7,#ec4899)", glyph: "NV" },
  "avatar-3": { label: "Algo Knight", bg: "linear-gradient(135deg,#10b981,#0ea5e9)", glyph: "AK" },
  "avatar-4": { label: "Sentinel", bg: "linear-gradient(135deg,#f43f5e,#f59e0b)", glyph: "SN" },
  "avatar-5": { label: "Quantum", bg: "linear-gradient(135deg,#06b6d4,#3b82f6)", glyph: "QT" },
  "avatar-6": { label: "Binary", bg: "linear-gradient(135deg,#84cc16,#10b981)", glyph: "01" },
  "avatar-crown": { label: "Grand", bg: "linear-gradient(135deg,#fbbf24,#f97316)", glyph: "AD" },
  "avatar-guest": { label: "Guest", bg: "linear-gradient(135deg,#64748b,#334155)", glyph: "GS" },
};

export function esc(str) {
  return String(str ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

export function renderAvatar(avatarKey, displayName = "U", large = false) {
  const cls = large ? "avatar avatar-lg" : "avatar";
  if (avatarKey && (avatarKey.startsWith("http://") || avatarKey.startsWith("https://"))) {
    return `<div class="${cls}"><img src="${esc(avatarKey)}" alt="${esc(displayName)} avatar"/></div>`;
  }
  const preset = AVATAR_PRESETS[avatarKey] || {
    bg: "linear-gradient(135deg,#38bdf8,#a855f7)",
    glyph: (displayName || "U").slice(0, 2).toUpperCase(),
  };
  return `<div class="${cls}" style="background:${preset.bg};">${esc(preset.glyph)}</div>`;
}

export function renderRankBadge(rankName) {
  const safe = esc(rankName || "Bronze");
  return `<span class="badge rank-${safe}" style="border:1px solid;">${safe}</span>`;
}

export function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  if (!container) return;
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(8px)";
    setTimeout(() => el.remove(), 220);
  }, 3400);
}

export function openModal(title, bodyHtml) {
  const portal = document.getElementById("modal-portal");
  portal.innerHTML = `
    <div class="card modal-card">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;">
        <h3>${esc(title)}</h3>
        <button class="btn btn-ghost btn-sm" id="modal-close-btn" aria-label="Close modal">✕</button>
      </div>
      <div>${bodyHtml}</div>
    </div>
  `;
  portal.classList.remove("hidden");
  portal.querySelector("#modal-close-btn").addEventListener("click", closeModal);
  portal.addEventListener("click", (e) => {
    if (e.target === portal) closeModal();
  }, { once: true });
}

export function closeModal() {
  const portal = document.getElementById("modal-portal");
  portal.classList.add("hidden");
  portal.innerHTML = "";
}

export function renderDashboardSkeleton() {
  return `
    <div class="kpi-grid">
      <div class="skeleton" style="height:110px;"></div>
      <div class="skeleton" style="height:110px;"></div>
      <div class="skeleton" style="height:110px;"></div>
      <div class="skeleton" style="height:110px;"></div>
    </div>
    <div class="grid-dashboard">
      <div class="skeleton" style="height:280px;"></div>
      <div class="skeleton" style="height:280px;"></div>
    </div>
  `;
}

export function iconSvg(name) {
  const paths = {
    home: '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    play: '<polygon points="5 3 19 12 5 21 5 3"/>',
    trophy: '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
    award: '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>',
    chart: '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    user: '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/>',
    flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    bookmark: '<path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/>',
  };
  return `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;">${paths[name] || paths.cpu}</svg>`;
}
