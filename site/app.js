const ROLES = [
  "Distributed Systems Architect",
  "Backend Infrastructure & API Engineer",
  "Off-Chain Privacy & PII Redaction Researcher",
  "Autonomous Agent & Security Systems Builder"
];

const PROJECTS = [
  {
    id: "threat-intel",
    category: "SECURITY · STIX 2.1",
    title: "Automated Threat Intelligence Aggregator & STIX 2.1 Engine",
    desc: "Aggregates threat data and normalizes records into STIX 2.1 format using Python, FastAPI, PostgreSQL, Async SQLAlchemy, Alembic, and Docker Compose.",
    stack: ["Python", "FastAPI", "Async SQLAlchemy", "PostgreSQL", "Docker Compose"],
    url: "REPLACE_WITH_THREAT_INTEL_REPOSITORY_URL"
  },
  {
    id: "fhir-deid",
    category: "PRIVACY · HL7 FHIR",
    title: "Asynchronous FHIR De-Identification",
    desc: "Privacy-aware healthcare data processing and empirical latency evaluations of off-chain PII redaction using Microsoft Presidio in distributed FHIR frameworks.",
    stack: ["Python", "Microsoft Presidio", "HL7 FHIR", "Async Workers"],
    url: "REPLACE_WITH_FHIR_REDACTION_REPOSITORY_URL"
  },
  {
    id: "valar",
    category: "AUTONOMOUS AGENTS",
    title: "V.A.L.A.R. Autonomous Agent Core",
    desc: "Personal AI command center and autonomous agent core integrating AWS Bedrock runtime, Model Context Protocol (MCP), and a FastAPI backend.",
    stack: ["AWS Bedrock", "MCP", "FastAPI", "Python"],
    url: "https://github.com/AbdulSalim-4325/VALAR"
  },
  {
    id: "feature-flags",
    category: "LOW-LATENCY CONTROL",
    title: "Distributed Feature Flag Evaluation API",
    desc: "High-performance distributed feature flag evaluation platform designed for low-latency configuration rollouts and dynamic rule management.",
    stack: ["FastAPI", "Redis", "PostgreSQL", "Consistent Hashing"],
    url: "REPLACE_WITH_FEATURE_FLAG_REPOSITORY_URL"
  },
  {
    id: "webhook-engine",
    category: "ZERO-TRUST DISPATCH",
    title: "Resilient Webhook Engine",
    desc: "Resilient delivery and event dispatch engine incorporating idempotency keys, HMAC-SHA256 signature verification, SSRF protection, and exponential backoff retries.",
    stack: ["Python", "HMAC-SHA256", "SSRF Guard", "Backoff Retry"],
    url: "REPLACE_WITH_WEBHOOK_REPOSITORY_URL"
  },
  {
    id: "b2b-analytics",
    category: "MULTI-TENANT DATA",
    title: "B2B Feedback Analytics API",
    desc: "Multi-tenant analytics backend featuring FastAPI, asynchronous database sessions, Redis caching, and Celery background workers.",
    stack: ["FastAPI", "Async PG", "Redis", "Celery"],
    url: "REPLACE_WITH_B2B_ANALYTICS_REPOSITORY_URL"
  }
];

// 0. White-Pixel Paper-Sketch -> Full Portrait Transition Canvas
(function initWhitePixelPortrait() {
  const pCanvas = document.getElementById("portrait-bloom-canvas");
  const frame = document.getElementById("portrait-frame");
  if (!pCanvas || !frame) return;
  const pCtx = pCanvas.getContext("2d");
  const W = pCanvas.width;
  const H = pCanvas.height;
  const COLS = 44;
  const ROWS = 52;
  const PW = W / COLS;
  const PH = H / ROWS;

  const img = new Image();
  img.src = "portrait.jpg";
  let sketchPixels = [];
  const cropCanvas = document.createElement("canvas");
  cropCanvas.width = W;
  cropCanvas.height = H;
  let startTime = 0;

  img.onload = () => {
    const sy = img.height * 0.02;
    const sh = img.height - sy;
    const sw = Math.min(img.width, sh * (W / H));
    const sx = Math.max(0, (img.width - sw) / 2);

    const cCtx = cropCanvas.getContext("2d");
    cCtx.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);

    const sample = document.createElement("canvas");
    sample.width = COLS;
    sample.height = ROWS;
    const sCtx = sample.getContext("2d");
    sCtx.drawImage(cropCanvas, 0, 0, COLS, ROWS);
    const data = sCtx.getImageData(0, 0, COLS, ROWS).data;

    const lum = Array.from({ length: ROWS }, (_, r) =>
      Array.from({ length: COLS }, (_, c) => {
        const i = (r * COLS + c) * 4;
        return (0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]) / 255;
      })
    );

    sketchPixels = [];
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const l = lum[r][c];
        const gx = (lum[r][Math.min(COLS - 1, c + 1)] - lum[r][Math.max(0, c - 1)]) * 0.5;
        const gy = (lum[Math.min(ROWS - 1, r + 1)][c] - lum[Math.max(0, r - 1)][c]) * 0.5;
        const edge = Math.hypot(gx, gy);
        if (l < 0.055 && edge < 0.045) continue;

        const alpha = Math.min(1, Math.max(0.24, edge * 2.4 + l * 0.72));
        const contourBias = edge > 0.08 ? 0 : 1200;
        const delay = (r / ROWS) * 1600 + (c / COLS) * 450 + contourBias;
        sketchPixels.push({
          x: c * PW + 0.4,
          y: r * PH + 0.4,
          w: Math.max(1.5, PW - 0.8),
          h: Math.max(1.5, PH - 0.8),
          alpha,
          delay
        });
      }
    }
    startTime = performance.now();
    requestAnimationFrame(drawFrame);
  };

  function drawFrame(now) {
    const elapsed = (now - startTime) % 10500;
    pCtx.fillStyle = "#040406";
    pCtx.fillRect(0, 0, W, H);

    // Subtle wine-red rim glow behind subject
    const rim = pCtx.createRadialGradient(W * 0.5, H * 0.42, W * 0.08, W * 0.5, H * 0.44, H * 0.58);
    rim.addColorStop(0, "rgba(196, 30, 58, 0.34)");
    rim.addColorStop(0.65, "rgba(92, 10, 24, 0.14)");
    rim.addColorStop(1, "rgba(4, 4, 6, 0)");
    pCtx.fillStyle = rim;
    pCtx.fillRect(0, 0, W, H);

    // Phase 2: Full high-res portrait fade-in over white sketch
    let portraitAlpha = 0;
    if (elapsed > 3500 && elapsed < 9600) {
      portraitAlpha = elapsed < 5200 ? (elapsed - 3500) / 1700 : elapsed > 8600 ? (9600 - elapsed) / 1000 : 1;
    }

    if (portraitAlpha > 0) {
      pCtx.save();
      pCtx.globalAlpha = Math.max(0, Math.min(0.98, portraitAlpha));
      pCtx.drawImage(cropCanvas, 0, 0, W, H);
      pCtx.restore();
    }

    // Phase 1: Crisp white pixels drawing pixel by pixel like ink on paper
    const sketchFade = elapsed > 4600 ? Math.max(0.06, 1 - (elapsed - 4600) / 1400) : 1;
    const cycleOut = elapsed > 9300 ? Math.max(0, 1 - (elapsed - 9300) / 800) : 1;
    for (const p of sketchPixels) {
      const t = elapsed - p.delay;
      if (t <= 0) continue;
      const pop = Math.min(1, t / 180);
      pCtx.fillStyle = `rgba(255, 255, 255, ${p.alpha * pop * sketchFade * cycleOut})`;
      pCtx.fillRect(p.x, p.y, p.w, p.h);
    }

    requestAnimationFrame(drawFrame);
  }

  frame.addEventListener("click", () => {
    startTime = performance.now();
  });
})();

// 1. Left-side Role Transition Cycle
const roleEl = document.getElementById("role-display");
let roleIdx = 0;
setInterval(() => {
  roleEl.classList.add("switching");
  setTimeout(() => {
    roleIdx = (roleIdx + 1) % ROLES.length;
    roleEl.textContent = ROLES[roleIdx];
    roleEl.classList.remove("switching");
  }, 320);
}, 3100);

// 2. Render Project Cards
const grid = document.getElementById("projects-grid");
PROJECTS.forEach((p) => {
  const card = document.createElement("article");
  card.className = "glass-card spotlight project-card";
  card.innerHTML = `
    <div>
      <div class="project-meta mono"><span>${p.category}</span><span>VIEW ↗</span></div>
      <h3>${p.title}</h3>
      <p>${p.desc}</p>
    </div>
    <div class="chip-wrap">${p.stack.map((s) => `<span class="chip">${s}</span>`).join("")}</div>
  `;
  card.addEventListener("click", () => openProjectModal(p));
  grid.appendChild(card);
});

// 3. Mouse-tracking Glass Spotlight
document.querySelectorAll(".spotlight").forEach((el) => {
  el.addEventListener("mousemove", (e) => {
    const rect = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - rect.left}px`);
    el.style.setProperty("--my", `${e.clientY - rect.top}px`);
  });
});

// 4. Project Modal
const archModal = document.getElementById("arch-modal");
function openProjectModal(p) {
  document.getElementById("modal-tag").textContent = p.category;
  document.getElementById("modal-title").textContent = p.title;
  document.getElementById("modal-desc").textContent = p.desc;
  document.getElementById("modal-stack").innerHTML = p.stack.map((s) => `<span class="chip">${s}</span>`).join("");
  document.getElementById("modal-link").href = p.url;
  archModal.hidden = false;
}
document.getElementById("modal-close").addEventListener("click", () => { archModal.hidden = true; });
archModal.addEventListener("click", (e) => { if (e.target === archModal) archModal.hidden = true; });

// 5. Command Palette (Cmd+K / Ctrl+K)
const cmdModal = document.getElementById("cmd-modal");
const cmdInput = document.getElementById("cmd-input");
const cmdList = document.getElementById("cmd-list");

const COMMANDS = [
  { label: "Section: Engineering Manifesto", action: () => location.hash = "#manifesto", tag: "NAV" },
  { label: "Section: Tech Stack Matrix", action: () => location.hash = "#stack", tag: "NAV" },
  { label: "Section: Selected Work", action: () => location.hash = "#systems", tag: "NAV" },
  { label: "Section: Live Engineering Telemetry", action: () => location.hash = "#telemetry", tag: "NAV" },
  { label: "Section: Applied Research", action: () => location.hash = "#research", tag: "NAV" },
  ...PROJECTS.map((p) => ({ label: `Project: ${p.title}`, action: () => openProjectModal(p), tag: "WORK" }))
];

function renderCommands(filter = "") {
  const q = filter.toLowerCase();
  cmdList.innerHTML = "";
  COMMANDS.filter((c) => c.label.toLowerCase().includes(q)).forEach((c) => {
    const li = document.createElement("li");
    li.innerHTML = `<span>${c.label}</span><span class="wine-text">${c.tag}</span>`;
    li.addEventListener("click", () => { cmdModal.hidden = true; c.action(); });
    cmdList.appendChild(li);
  });
}

document.getElementById("cmd-trigger").addEventListener("click", () => {
  renderCommands();
  cmdModal.hidden = false;
  cmdInput.focus();
});
cmdInput.addEventListener("input", (e) => renderCommands(e.target.value));
cmdModal.addEventListener("click", (e) => { if (e.target === cmdModal) cmdModal.hidden = true; });
window.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    renderCommands();
    cmdModal.hidden = false;
    cmdInput.focus();
  }
  if (e.key === "Escape") {
    archModal.hidden = true;
    cmdModal.hidden = true;
  }
});

// 6. Subtle Neural Wine-Red Node Canvas
const canvas = document.getElementById("neural-canvas");
const ctx = canvas.getContext("2d");
let nodes = [];
function resizeCanvas() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  nodes = Array.from({ length: 34 }, () => ({
    x: Math.random() * canvas.width,
    y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 0.35,
    vy: (Math.random() - 0.5) * 0.35
  }));
}
function animateCanvas() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  nodes.forEach((n, i) => {
    n.x += n.vx; n.y += n.vy;
    if (n.x < 0 || n.x > canvas.width) n.vx *= -1;
    if (n.y < 0 || n.y > canvas.height) n.vy *= -1;
    ctx.fillStyle = "rgba(255, 77, 109, 0.45)";
    ctx.beginPath();
    ctx.arc(n.x, n.y, 1.6, 0, Math.PI * 2);
    ctx.fill();
    for (let j = i + 1; j < nodes.length; j++) {
      const m = nodes[j];
      const d = Math.hypot(n.x - m.x, n.y - m.y);
      if (d < 150) {
        ctx.strokeStyle = `rgba(196, 30, 58, ${(1 - d / 150) * 0.22})`;
        ctx.lineWidth = 0.8;
        ctx.beginPath();
        ctx.moveTo(n.x, n.y);
        ctx.lineTo(m.x, m.y);
        ctx.stroke();
      }
    }
  });
  requestAnimationFrame(animateCanvas);
}
window.addEventListener("resize", resizeCanvas);
resizeCanvas();
animateCanvas();
