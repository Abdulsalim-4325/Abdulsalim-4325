const ROLES = [
  "Distributed Systems Architect",
  "Backend Infrastructure & API Engineer",
  "Off-Chain Privacy & PII Redaction Researcher",
  "Autonomous Agent & Security Systems Builder"
];

const PROJECTS = [
  {
    title: "Threat Intelligence Aggregator & STIX 2.1 Engine",
    desc: "Aggregates multi-source threat feeds, deduplicates indicators, and normalizes records into STIX 2.1 format using Python, FastAPI, Async SQLAlchemy, PostgreSQL, Alembic, and Docker Compose.",
    stack: ["Python", "FastAPI", "Async SQLAlchemy", "PostgreSQL", "Docker"],
    url: "REPLACE_WITH_THREAT_INTEL_REPOSITORY_URL"
  },
  {
    title: "V.A.L.A.R. Autonomous Agent Core",
    desc: "Personal AI command center and autonomous agent core integrating AWS Bedrock runtime, Model Context Protocol (MCP), and a FastAPI backend.",
    stack: ["AWS Bedrock", "MCP", "FastAPI", "Python"],
    url: "https://github.com/AbdulSalim-4325/VALAR"
  },
  {
    title: "Asynchronous FHIR De-Identification",
    desc: "Privacy-aware healthcare data pipeline executing off-chain Microsoft Presidio PII redaction and empirical latency evaluation across distributed HL7 FHIR frameworks.",
    stack: ["Python", "Microsoft Presidio", "HL7 FHIR", "Async Workers"],
    url: "REPLACE_WITH_FHIR_REDACTION_REPOSITORY_URL"
  },
  {
    title: "Distributed Feature Flag Evaluation API",
    desc: "High-performance distributed feature flag evaluation platform designed for low-latency configuration rollouts and dynamic rule management.",
    stack: ["FastAPI", "Redis", "PostgreSQL", "Consistent Hashing"],
    url: "REPLACE_WITH_FEATURE_FLAG_REPOSITORY_URL"
  },
  {
    title: "Resilient Webhook Engine",
    desc: "Fault-tolerant event dispatch engine incorporating idempotency keys, HMAC-SHA256 signature verification, SSRF protection, and exponential backoff retries.",
    stack: ["Python", "HMAC-SHA256", "SSRF Guard", "Exponential Backoff"],
    url: "REPLACE_WITH_WEBHOOK_REPOSITORY_URL"
  },
  {
    title: "B2B Feedback Analytics API",
    desc: "Multi-tenant analytics backend featuring FastAPI, asynchronous database sessions, Redis caching, and Celery background workers.",
    stack: ["FastAPI", "Async PG", "Redis", "Celery"],
    url: "REPLACE_WITH_B2B_ANALYTICS_REPOSITORY_URL"
  }
];

// Fine 68x68 White-Pixel Paper-Sketch -> Complete Portrait Canvas
(function initFineWhitePortrait() {
  const pCanvas = document.getElementById("portrait-bloom-canvas");
  const frame = document.getElementById("portrait-frame");
  if (!pCanvas || !frame) return;
  const pCtx = pCanvas.getContext("2d");
  const W = pCanvas.width;
  const H = pCanvas.height;
  const COLS = 68;
  const ROWS = 68;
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
    const cCtx = cropCanvas.getContext("2d");
    cCtx.drawImage(img, 0, 0, img.width, img.height, 0, 0, W, H);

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
        const gy = (lum[Math.min(ROWS - 1, r + 1)][c] - lum[max0(r - 1)][c]) * 0.5;
        const edge = Math.hypot(gx, gy);
        if (l < 0.045 && edge < 0.04) continue;

        const alpha = Math.min(1, Math.max(0.22, edge * 2.7 + l * 0.78));
        const contourBias = edge > 0.07 ? 0 : 1200;
        const delay = (r / ROWS) * 1600 + (c / COLS) * 450 + contourBias;
        sketchPixels.push({
          x: c * PW + 0.4,
          y: r * PH + 0.4,
          w: Math.max(1.2, PW - 0.8),
          h: Math.max(1.2, PH - 0.8),
          alpha,
          delay
        });
      }
    }
    startTime = performance.now();
    requestAnimationFrame(drawFrame);
  };

  function max0(v) { return v < 0 ? 0 : v; }

  function drawFrame(now) {
    const elapsed = (now - startTime) % 11000;
    pCtx.clearRect(0, 0, W, H);

    let portraitAlpha = 0;
    if (elapsed > 3300 && elapsed < 10000) {
      portraitAlpha = elapsed < 5100 ? (elapsed - 3300) / 1800 : elapsed > 9000 ? (10000 - elapsed) / 1000 : 1;
    }

    if (portraitAlpha > 0) {
      pCtx.save();
      pCtx.globalAlpha = Math.max(0, Math.min(1, portraitAlpha));
      pCtx.drawImage(cropCanvas, 0, 0, W, H);
      pCtx.restore();
    }

    const sketchFade = elapsed > 4600 ? Math.max(0.05, 1 - (elapsed - 4600) / 1400) : 1;
    const cycleOut = elapsed > 9600 ? Math.max(0, 1 - (elapsed - 9600) / 800) : 1;
    for (const p of sketchPixels) {
      const t = elapsed - p.delay;
      if (t <= 0) continue;
      const pop = Math.min(1, t / 160);
      pCtx.fillStyle = `rgba(255, 255, 255, ${p.alpha * pop * sketchFade * cycleOut})`;
      pCtx.fillRect(p.x, p.y, p.w, p.h);
    }

    requestAnimationFrame(drawFrame);
  }

  frame.addEventListener("click", () => { startTime = performance.now(); });
})();

// Role Transition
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

// Render Project Cards
const grid = document.getElementById("projects-grid");
PROJECTS.forEach((p) => {
  const card = document.createElement("article");
  card.className = "glass-card spotlight";
  card.innerHTML = `
    <h3>${p.title}</h3>
    <p>${p.desc}</p>
    <div class="chip-wrap">${p.stack.map((s) => `<span class="chip">${s}</span>`).join("")}</div>
  `;
  card.addEventListener("click", () => openProjectModal(p));
  grid.appendChild(card);
});

document.querySelectorAll(".spotlight").forEach((el) => {
  el.addEventListener("mousemove", (e) => {
    const rect = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - rect.left}px`);
    el.style.setProperty("--my", `${e.clientY - rect.top}px`);
  });
});

const archModal = document.getElementById("arch-modal");
function openProjectModal(p) {
  document.getElementById("modal-title").textContent = p.title;
  document.getElementById("modal-desc").textContent = p.desc;
  document.getElementById("modal-stack").innerHTML = p.stack.map((s) => `<span class="chip">${s}</span>`).join("");
  document.getElementById("modal-link").href = p.url;
  archModal.hidden = false;
}
document.getElementById("modal-close").addEventListener("click", () => { archModal.hidden = true; });
archModal.addEventListener("click", (e) => { if (e.target === archModal) archModal.hidden = true; });

const cmdModal = document.getElementById("cmd-modal");
const cmdInput = document.getElementById("cmd-input");
const cmdList = document.getElementById("cmd-list");
const COMMANDS = [
  { label: "Tech Stack", action: () => location.hash = "#stack", tag: "NAV" },
  { label: "Selected Work", action: () => location.hash = "#systems", tag: "NAV" },
  { label: "Engineering Activity", action: () => location.hash = "#telemetry", tag: "NAV" },
  { label: "Research", action: () => location.hash = "#research", tag: "NAV" },
  ...PROJECTS.map((p) => ({ label: p.title, action: () => openProjectModal(p), tag: "WORK" }))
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
  renderCommands(); cmdModal.hidden = false; cmdInput.focus();
});
cmdInput.addEventListener("input", (e) => renderCommands(e.target.value));
cmdModal.addEventListener("click", (e) => { if (e.target === cmdModal) cmdModal.hidden = true; });
window.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault(); renderCommands(); cmdModal.hidden = false; cmdInput.focus();
  }
  if (e.key === "Escape") { archModal.hidden = true; cmdModal.hidden = true; }
});

const canvas = document.getElementById("neural-canvas");
const ctx = canvas.getContext("2d");
let nodes = [];
function resizeCanvas() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  nodes = Array.from({ length: 30 }, () => ({
    x: Math.random() * canvas.width, y: Math.random() * canvas.height,
    vx: (Math.random() - 0.5) * 0.3, vy: (Math.random() - 0.5) * 0.3
  }));
}
function animateCanvas() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  nodes.forEach((n, i) => {
    n.x += n.vx; n.y += n.vy;
    if (n.x < 0 || n.x > canvas.width) n.vx *= -1;
    if (n.y < 0 || n.y > canvas.height) n.vy *= -1;
    ctx.fillStyle = "rgba(255, 77, 109, 0.40)";
    ctx.beginPath(); ctx.arc(n.x, n.y, 1.5, 0, Math.PI * 2); ctx.fill();
    for (let j = i + 1; j < nodes.length; j++) {
      const m = nodes[j], d = Math.hypot(n.x - m.x, n.y - m.y);
      if (d < 150) {
        ctx.strokeStyle = `rgba(196, 30, 58, ${(1 - d / 150) * 0.18})`;
        ctx.lineWidth = 0.8; ctx.beginPath(); ctx.moveTo(n.x, n.y); ctx.lineTo(m.x, m.y); ctx.stroke();
      }
    }
  });
  requestAnimationFrame(animateCanvas);
}
window.addEventListener("resize", resizeCanvas);
resizeCanvas();
animateCanvas();
