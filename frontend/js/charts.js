// Custom lightweight SVG Charts (no external CDN script required)

export function renderWeeklyChart(data) {
  if (!data || !data.length) {
    return `<p class="muted small">Complete a quiz to see your 7-day performance trend.</p>`;
  }
  const width = 560;
  const height = 190;
  const padL = 34;
  const padR = 16;
  const padT = 18;
  const padB = 28;
  const chartW = width - padL - padR;
  const chartH = height - padT - padB;

  const maxXp = Math.max(100, ...data.map((d) => d.xp || 0));
  const barW = Math.max(18, Math.floor((chartW / data.length) * 0.45));
  const stepX = chartW / data.length;

  const bars = data.map((d, i) => {
    const x = padL + i * stepX + (stepX - barW) / 2;
    const h = Math.max(4, Math.round(((d.xp || 0) / maxXp) * chartH));
    const y = padT + chartH - h;
    const accY = padT + chartH - Math.round(((d.avg_acc || 0) / 100) * chartH);
    const cx = padL + i * stepX + stepX / 2;
    return { d, x, y, h, cx, accY };
  });

  const linePoints = bars.map((b) => `${b.cx},${b.accY}`).join(" ");

  return `
    <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;" role="img" aria-label="Weekly XP and Accuracy chart">
      <defs>
        <linearGradient id="xpBarGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.95"/>
          <stop offset="100%" stop-color="#6366f1" stop-opacity="0.35"/>
        </linearGradient>
      </defs>
      ${[0, 50, 100].map((pct) => {
        const gy = padT + chartH - (pct / 100) * chartH;
        return `<line x1="${padL}" y1="${gy}" x2="${width - padR}" y2="${gy}" stroke="rgba(148,163,184,0.14)" stroke-dasharray="4 4"/>
                <text x="4" y="${gy + 4}" fill="#64748b" font-size="10" font-family="JetBrains Mono">${pct}%</text>`;
      }).join("")}
      ${bars.map((b) => `
        <g>
          <rect x="${b.x}" y="${b.y}" width="${barW}" height="${b.h}" rx="6" fill="url(#xpBarGrad)">
            <title>${b.d.date}: ${b.d.xp} XP, ${b.d.avg_acc}% accuracy (${b.d.quizzes} quizzes)</title>
          </rect>
          <text x="${b.cx}" y="${height - 8}" text-anchor="middle" fill="#94a3b8" font-size="10.5" font-family="JetBrains Mono">${b.d.label}</text>
        </g>
      `).join("")}
      <polyline fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" points="${linePoints}" />
      ${bars.map((b) => `
        <circle cx="${b.cx}" cy="${b.accY}" r="4" fill="#10b981" stroke="#060913" stroke-width="1.5">
          <title>${b.d.date}: ${b.d.avg_acc}% accuracy</title>
        </circle>
      `).join("")}
    </svg>
    <div style="display:flex;gap:18px;justify-content:flex-end;font-size:0.78rem;color:var(--text-secondary);margin-top:6px;">
      <span><span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:#38bdf8;margin-right:5px;"></span>XP Earned</span>
      <span><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#10b981;margin-right:5px;"></span>Accuracy %</span>
    </div>
  `;
}

export function renderCategoryBars(categories) {
  const played = categories.filter((c) => c.quizzes > 0);
  if (!played.length) {
    return `<p class="muted small">Play quizzes across categories to populate your accuracy breakdown.</p>`;
  }
  return `
    <div style="display:flex;flex-direction:column;gap:12px;">
      ${played.map((c) => `
        <div>
          <div style="display:flex;justify-content:space-between;font-size:0.86rem;margin-bottom:5px;">
            <span style="font-weight:600;">${escapeHtml(c.name)} <span class="muted small">(${c.quizzes} quiz${c.quizzes > 1 ? "zes" : ""})</span></span>
            <span class="mono" style="font-weight:700;color:${c.color || "#38bdf8"};">${c.avg_accuracy}%</span>
          </div>
          <div class="progress-track">
            <div class="progress-fill" style="width:${Math.min(100, c.avg_accuracy)}%;background:${c.color || "var(--grad-primary)"};"></div>
          </div>
        </div>
      `).join("")}
    </div>
  `;
}

function escapeHtml(str) {
  return String(str ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}
