const ROLES = [
  "Distributed Systems Architect",
  "Backend Infrastructure & API Engineer",
  "Off-Chain Privacy & PII Redaction Researcher",
  "Autonomous Agent & Security Systems Builder"
];

const PROJECTS = [
  {
    id: "threat-intel",
    category: "SECURITY PIPELINE",
    title: "Automated Threat Intelligence Aggregator & STIX 2.1 Engine",
    desc: "Aggregates multi-source threat feeds, deduplicates indicators of compromise, and normalizes records into STIX 2.1 format over async PostgreSQL.",
    flow: "OSINT Feeds -> Async Deduplicator -> STIX 2.1 Normalizer -> PostgreSQL + Alembic",
    stack: ["Python", "FastAPI", "Async SQLAlchemy", "PostgreSQL", "Docker Compose"],
    url: "REPLACE_WITH_THREAT_INTEL_REPOSITORY_URL"
  },
  {
    id: "fhir-deid",
    category: "PRIVACY INFRASTRUCTURE",
    title: "Asynchronous FHIR De-Identification Pipeline",
    desc: "Privacy-preserving healthcare data processor executing off-chain PII redaction with Microsoft Presidio across distributed HL7 FHIR workflows.",
    flow: "HL7 FHIR Bundle -> Presidio NER Worker -> Token Masking -> Zero-PII Ledger Hash",
    stack: ["Python", "Microsoft Presidio", "HL7 FHIR", "Async Workers"],
    url: "REPLACE_WITH_FHIR_REDACTION_REPOSITORY_URL"
  },
  {
    id: "valar",
    category: "AUTONOMOUS AGENTS",
    title: "V.A.L.A.R. Autonomous Agent Core",
    desc: "Personal AI command center integrating AWS Bedrock runtime, Model Context Protocol (MCP) tool orchestration, and a FastAPI control plane.",
    flow: "Intent Router -> AWS Bedrock Runtime -> MCP Tool Servers -> FastAPI Core",
    stack: ["AWS Bedrock", "MCP", "FastAPI", "Python"],
    url: "https://github.com/AbdulSalim-4325/VALAR"
  },
  {
    id: "feature-flags",
    category: "CONTROL PLANE",
    title: "Distributed Feature Flag Evaluation API",
    desc: "High-throughput feature flag evaluation engine built for low-latency configuration rollouts, deterministic cohort hashing, and dynamic rule evaluation.",
    flow: "Edge Request -> Consistent Hash Eval -> Redis Rule Cache -> Audit Log",
    stack: ["FastAPI", "Redis", "PostgreSQL", "Consistent Hashing"],
    url: "REPLACE_WITH_FEATURE_FLAG_REPOSITORY_URL"
  },
  {
    id: "webhook-engine",
    category: "ZERO-TRUST DISPATCH",
    title: "Resilient Webhook Delivery & Event Dispatch Engine",
    desc: "Fault-tolerant delivery engine enforcing idempotency keys, HMAC-SHA256 payload signatures, SSRF egress protection, and jittered exponential backoff.",
    flow: "Idempotency Check -> SSRF Egress Guard -> HMAC-SHA256 Sign -> Exponential Backoff",
    stack: ["Python", "HMAC-SHA256", "SSRF Guard", "Retry FSM"],
    url: "REPLACE_WITH_WEBHOOK_REPOSITORY_URL"
  },
  {
    id: "b2b-analytics",
    category: "MULTI-TENANT DATA",
    title: "B2B Feedback Analytics API",
    desc: "Asynchronous analytics backend pairing FastAPI non-blocking database sessions with Redis rollup caching and Celery distributed workers.",
    flow: "Tenant Ingestion -> Async PG Session -> Celery Rollup -> Redis Cache",
    stack: ["FastAPI", "Async PG", "Redis", "Celery"],
    url: "REPLACE_WITH_B2B_ANALYTICS_REPOSITORY_URL"
  }
];

// 0. Pixel-by-Pixel Bloom Portrait Canvas
(function initPortraitBloom() {
  const pCanvas = document.getElementById("portrait-bloom-canvas");
  const frame = document.getElementById("portrait-frame");
  if (!pCanvas || !frame) return;
  const pCtx = pCanvas.getContext("2d");
  const W = pCanvas.width;
  const H = pCanvas.height;
  const COLS = 28;
  const ROWS = 38;
  const PW = W / COLS;
  const PH = H / ROWS;

  const img = new Image();
  img.src = "portrait.jpg";
  let pixels = [];
  let cropCanvas = document.createElement("canvas");
  cropCanvas.width = W;
  cropCanvas.height = H;
  let startTime = 0;

  img.onload = () => {
    const sx = img.width * 0.21;
    const sy = img.height * 0.31;
    const sh = img.height * 0.65;
    const sw = Math.min(img.width - sx, sh * (W / H));
    const cCtx = cropCanvas.getContext("2d");
    cCtx.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);

    const sample = document.createElement("canvas");
    sample.width = COLS;
    sample.height = ROWS;
    const sCtx = sample.getContext("2d");
    sCtx.drawImage(cropCanvas, 0, 0, COLS, ROWS);
    const data = sCtx.getImageData(0, 0, COLS, ROWS).data;

    const cx = COLS * 0.5;
    const cy = ROWS * 0.42;
    const maxD = Math.hypot(cx, ROWS - cy);
    pixels = [];
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const i = (r * COLS + c) * 4;
        const d = Math.hypot(c - cx, (r - cy) * 0.85) / maxD;
        const petal = 0.07 * Math.sin(Math.atan2(r - cy, c - cx) * 5 + d * 4);
        pixels.push({
          x: c * PW,
          y: r * PH,
          rgb: `rgb(${data[i]}, ${data[i + 1]}, ${data[i + 2]})`,
          delay: Math.max(0, d * 1800 + petal * 1000)
        });
      }
    }
    startTime = performance.now();
    requestAnimationFrame(drawBloom);
  };

  function drawBloom(now) {
    const elapsed = (now - startTime) % 9500;
    pCtx.fillStyle = "#080406";
    pCtx.fillRect(0, 0, W, H);

    for (const p of pixels) {
      const t = elapsed - p.delay;
      if (t <= 0) continue;
      const prog = Math.min(1, t / 420);
      const ease = 1 - Math.pow(1 - prog, 3);
      const scale = prog < 0.7 ? ease * 1.15 : 1.15 - (prog - 0.7) * 0.5;

      pCtx.save();
      pCtx.translate(p.x + PW / 2, p.y + PH / 2);
      pCtx.scale(scale, scale);
      if (prog < 0.45) {
        pCtx.fillStyle = `rgba(255, 77, 109, ${0.85 * prog * 2})`;
      } else {
        pCtx.fillStyle = p.rgb;
      }
      pCtx.fillRect(-PW / 2, -PH / 2, PW + 0.5, PH + 0.5);
      pCtx.restore();
    }

    if (elapsed > 2500 && elapsed < 8200) {
      const alpha = elapsed < 3600 ? (elapsed - 2500) / 1100 : elapsed > 7200 ? (8200 - elapsed) / 1000 : 1;
      pCtx.save();
      pCtx.globalAlpha = Math.max(0, Math.min(0.95, alpha));
      pCtx.drawImage(cropCanvas, 0, 0, W, H);
      pCtx.restore();
    }

    // Obsidian & Wine Vignette
    const grad = pCtx.createRadialGradient(W * 0.5, H * 0.44, W * 0.25, W * 0.5, H * 0.46, H * 0.65);
    grad.addColorStop(0, "rgba(0,0,0,0)");
    grad.addColorStop(0.75, "rgba(38,6,14,0.45)");
    grad.addColorStop(1, "rgba(6,4,6,0.92)");
    pCtx.fillStyle = grad;
    pCtx.fillRect(0, 0, W, H);

    requestAnimationFrame(drawBloom);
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
      <div class="project-meta mono"><span>${p.category}</span><span>INSPECT ↗</span></div>
      <h3>${p.title}</h3>
      <p>${p.desc}</p>
    </div>
    <div>
      <div class="project-flow mono">${p.flow}</div>
      <div class="chip-wrap">${p.stack.map((s) => `<span class="chip">${s}</span>`).join("")}</div>
    </div>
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

// 4. Architecture Inspector Modal
const archModal = document.getElementById("arch-modal");
function openProjectModal(p) {
  document.getElementById("modal-tag").textContent = p.category;
  document.getElementById("modal-title").textContent = p.title;
  document.getElementById("modal-desc").textContent = p.desc;
  document.getElementById("modal-flow").textContent = `PIPELINE: ${p.flow}`;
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
  { label: "Section: Live Engineering Telemetry", action: () => location.hash = "#telemetry", tag: "NAV" },
  { label: "Section: Applied Research", action: () => location.hash = "#research", tag: "NAV" },
  ...PROJECTS.map((p) => ({ label: `Inspect: ${p.title}`, action: () => openProjectModal(p), tag: "SYSTEM" }))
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
