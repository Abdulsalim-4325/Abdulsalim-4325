/*! Abdul Salim Portfolio — Interactive Engine
 * Obsidian & Wine-Red Glassmorphic Experience
 * Fine white-pixel portrait bloom • Neural canvas • Live telemetry • Command palette
 */
(function () {
  "use strict";

  // ------------------------------------------------------------------
  // Configuration
  // ------------------------------------------------------------------
  const ROLES = [
    "Distributed Systems Architect",
    "Backend Infrastructure & API Engineer",
    "Off-Chain Privacy & PII Redaction Researcher",
    "Autonomous Agent & Security Systems Builder"
  ];

  const PROJECTS = [
    {
      id: "threat-intel",
      title: "Threat Intelligence Aggregator & STIX 2.1 Engine",
      desc: "Aggregates multi-source threat feeds, deduplicates indicators, and normalizes records into STIX 2.1 format using Python, FastAPI, Async SQLAlchemy, PostgreSQL, Alembic, and Docker Compose.",
      stack: ["Python", "FastAPI", "Async SQLAlchemy", "PostgreSQL", "Alembic", "Docker Compose"],
      url: "REPLACE_WITH_THREAT_INTEL_REPOSITORY_URL",
      image: "assets/projects/threat-intel.svg",
      type: "security"
    },
    {
      id: "valar",
      title: "V.A.L.A.R. Autonomous Agent Core",
      desc: "Personal AI command center and autonomous agent core integrating AWS Bedrock runtime, Model Context Protocol (MCP), and a FastAPI backend (Amazon Developer Hackathon).",
      stack: ["AWS Bedrock", "MCP", "FastAPI", "Python"],
      url: "https://github.com/AbdulSalim-4325/VALAR",
      image: "assets/projects/valar.svg",
      type: "ai"
    },
    {
      id: "fhir-deid",
      title: "Asynchronous FHIR De-Identification",
      desc: "Privacy-aware healthcare data pipeline executing off-chain Microsoft Presidio PII redaction and empirical latency evaluation across distributed HL7 FHIR frameworks.",
      stack: ["Python", "Microsoft Presidio", "HL7 FHIR", "Async Workers", "Differential Privacy"],
      url: "REPLACE_WITH_FHIR_REDACTION_REPOSITORY_URL",
      image: "assets/projects/fhir-deid.svg",
      type: "privacy"
    },
    {
      id: "feature-flags",
      title: "Distributed Feature Flag Evaluation API",
      desc: "High-performance distributed feature flag evaluation platform designed for low-latency configuration rollouts and dynamic rule management.",
      stack: ["FastAPI", "Redis", "PostgreSQL", "Consistent Hashing", "Canary Rollouts"],
      url: "REPLACE_WITH_FEATURE_FLAG_REPOSITORY_URL",
      image: "assets/projects/feature-flags.svg",
      type: "platform"
    },
    {
      id: "webhook-engine",
      title: "Resilient Webhook Engine",
      desc: "Fault-tolerant event dispatch engine incorporating idempotency keys, HMAC-SHA256 signature verification, SSRF protection, and exponential backoff retries.",
      stack: ["Python", "HMAC-SHA256", "SSRF Guard", "Exponential Backoff", "Idempotency"],
      url: "REPLACE_WITH_WEBHOOK_REPOSITORY_URL",
      image: "assets/projects/webhook-engine.svg",
      type: "backend"
    },
    {
      id: "b2b-analytics",
      title: "B2B Feedback Analytics API",
      desc: "Multi-tenant analytics backend featuring FastAPI, asynchronous database sessions, Redis caching, and Celery background workers.",
      stack: ["FastAPI", "Async PostgreSQL", "Redis", "Celery"],
      url: "REPLACE_WITH_B2B_ANALYTICS_REPOSITORY_URL",
      image: "assets/projects/b2b-analytics.svg",
      type: "analytics"
    }
  ];

  const TELEMETRY_CANDIDATES = ["assets/telemetry.json", "../assets/telemetry.json"];

  // ------------------------------------------------------------------
  // State
  // ------------------------------------------------------------------
  let reducedMotion = false;
  let roleIdx = 0;
  let roleTimer = null;
  let portraitRaf = null;
  let portraitStart = 0;
  let revealObserver = null;

  // ------------------------------------------------------------------
  // Helpers
  // ------------------------------------------------------------------
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const prefersReduced = () =>
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

  // ------------------------------------------------------------------
  // Hero: fine white-pixel portrait bloom + complete portrait
  // ------------------------------------------------------------------
  (function initFineWhitePortrait() {
    const pCanvas = $("#portrait-bloom-canvas");
    const frame = $("#portrait-frame");
    if (!pCanvas || !frame) return;

    const pCtx = pCanvas.getContext("2d");
    const W = pCanvas.width;
    const H = pCanvas.height;
    const COLS = 72;
    const ROWS = 72;
    const PW = W / COLS;
    const PH = H / ROWS;

    const img = new Image();
    img.src = "portrait.jpg";
    const cropCanvas = document.createElement("canvas");
    cropCanvas.width = W;
    cropCanvas.height = H;
    const cCtx = cropCanvas.getContext("2d");

    let sketchPixels = [];
    let startTime = 0;
    let drawn = false;

    img.onload = () => {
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
          const gy = (lum[Math.min(ROWS - 1, r + 1)][c] - lum[Math.max(0, r - 1)][c]) * 0.5;
          const edge = Math.hypot(gx, gy);
          if (l < 0.04 && edge < 0.03) continue;

          const alpha = Math.min(1, Math.max(0.18, edge * 2.9 + l * 0.8));
          const contourBias = edge > 0.06 ? 0 : 1200;
          const delay = (r / ROWS) * 1700 + (c / COLS) * 470 + contourBias;
          sketchPixels.push({
            x: c * PW + 0.4,
            y: r * PH + 0.4,
            w: Math.max(1.2, PW - 0.9),
            h: Math.max(1.2, PH - 0.9),
            alpha,
            delay
          });
        }
      }

      if (!reducedMotion) {
        startTime = performance.now();
        requestAnimationFrame(drawFrame);
      } else {
        // Static complete portrait when motion is reduced
        pCtx.clearRect(0, 0, W, H);
        pCtx.drawImage(cropCanvas, 0, 0, W, H);
      }
    };

    function drawFrame(now) {
      if (!startTime) startTime = now;
      const elapsed = (now - startTime) % 12000;
      pCtx.clearRect(0, 0, W, H);

      let portraitAlpha = 0;
      if (elapsed > 3400 && elapsed < 10500) {
        portraitAlpha =
          elapsed < 5200 ? (elapsed - 3400) / 1800
          : elapsed > 9400 ? (10500 - elapsed) / 1100
          : 1;
      }

      if (portraitAlpha > 0) {
        pCtx.save();
        pCtx.globalAlpha = clamp(portraitAlpha, 0, 1);
        pCtx.drawImage(cropCanvas, 0, 0, W, H);
        pCtx.restore();
        drawn = true;
      }

      if (!reducedMotion) {
        const sketchFade = elapsed > 4700 ? Math.max(0.04, 1 - (elapsed - 4700) / 1500) : 1;
        const cycleOut = elapsed > 9700 ? Math.max(0, 1 - (elapsed - 9700) / 900) : 1;
        for (const p of sketchPixels) {
          const t = elapsed - p.delay;
          if (t <= 0) continue;
          const pop = Math.min(1, t / 170);
          pCtx.fillStyle = `rgba(255, 255, 255, ${p.alpha * pop * sketchFade * cycleOut})`;
          pCtx.fillRect(p.x, p.y, p.w, p.h);
        }
        portraitRaf = requestAnimationFrame(drawFrame);
      }
    }

    frame.addEventListener("click", () => {
      startTime = performance.now();
      drawn = false;
      if (portraitRaf) cancelAnimationFrame(portraitRaf);
      if (!reducedMotion) requestAnimationFrame(drawFrame);
    });
  })();

  // ------------------------------------------------------------------
  // Role transition
  // ------------------------------------------------------------------
  (function initRoleTransition() {
    const roleEl = $("#role-display");
    if (!roleEl) return;

    function setRole(index) {
      roleEl.textContent = ROLES[index];
      roleEl.classList.remove("switching");
      void roleEl.offsetHeight; // reflow
      roleEl.classList.add("switching");
    }

    function cycle() {
      roleIdx = (roleIdx + 1) % ROLES.length;
      setRole(roleIdx);
    }

    if (reducedMotion) {
      roleEl.textContent = ROLES[0];
      roleEl.classList.remove("switching");
      return;
    }

    setRole(0);
    roleTimer = setInterval(cycle, 3100);
  })();

  // ------------------------------------------------------------------
  // Project cards (keyboard accessible)
  // ------------------------------------------------------------------
  (function renderProjects() {
    const grid = $("#projects-grid");
    if (!grid) return;

    grid.innerHTML = PROJECTS.map((p, i) => {
      const chips = p.stack.map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join("");
      return `
        <article class="glass-card spotlight" role="listitem" tabindex="0"
                 aria-label="${escapeHtml(p.title)}. ${escapeHtml(p.desc)} Open project details."
                 data-project-id="${p.id}">
          <span class="card-index mono">PROJECT ${String(i + 1).padStart(2, "0")}</span>
          <h3>${escapeHtml(p.title)}</h3>
          <p>${escapeHtml(p.desc)}</p>
          <div class="chip-wrap">${chips}</div>
          <span class="card-open mono">View details ═━═</span>
        </article>
      `;
    }).join("");

    function openProject(p) {
      const modal = $("#arch-modal");
      const titleEl = $("#modal-title");
      const descEl = $("#modal-desc");
      const stackEl = $("#modal-stack");
      const linkEl = $("#modal-link");

      titleEl.textContent = p.title;
      descEl.textContent = p.desc;
      stackEl.innerHTML = p.stack.map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join("");
      linkEl.href = p.url;
      linkEl.textContent = p.url.startsWith("REPLACE_WITH") ? "Repository coming soon" : "Open Repository ↗";

      modal.hidden = false;
      modal.setAttribute("aria-modal", "true");
      document.body.style.overflow = "hidden";
      const closeBtn = $("#modal-close");
      const trap = () => closeBtn.focus();
      setTimeout(trap, 50);
    }

    $$("#projects-grid article").forEach((card) => {
      const pid = card.getAttribute("data-project-id");
      const project = PROJECTS.find((p) => p.id === pid);
      if (!project) return;

      card.addEventListener("click", () => openProject(project));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openProject(project);
        }
      });
    });
  })();

  // ------------------------------------------------------------------
  // Modals
  // ------------------------------------------------------------------
  (function initModals() {
    const archModal = $("#arch-modal");
    const cmdModal = $("#cmd-modal");
    const closeBtn = $("#modal-close");

    function close(modal) {
      modal.hidden = true;
      modal.removeAttribute("aria-modal");
      document.body.style.overflow = "";
    }

    closeBtn.addEventListener("click", () => close(archModal));
    archModal.addEventListener("click", (e) => {
      if (e.target === archModal) close(archModal);
    });

    // Command palette
    const cmdTrigger = $("#cmd-trigger");
    const cmdInput = $("#cmd-input");
    const cmdList = $("#cmd-list");

    const COMMANDS = [
      { label: "Tech Stack", href: "#stack", tag: "NAV" },
      { label: "Selected Work", href: "#systems", tag: "NAV" },
      { label: "Engineering Activity", href: "#telemetry", tag: "NAV" },
      { label: "Research", href: "#research", tag: "NAV" },
      ...PROJECTS.map((p) => ({
        label: p.title,
        action: () => {
          const project = p;
          const modal = $("#arch-modal");
          const titleEl = $("#modal-title");
          const descEl = $("#modal-desc");
          const stackEl = $("#modal-stack");
          const linkEl = $("#modal-link");
          titleEl.textContent = project.title;
          descEl.textContent = project.desc;
          stackEl.innerHTML = project.stack.map((s) => `<span class="chip">${escapeHtml(s)}</span>`).join("");
          linkEl.href = project.url;
          linkEl.textContent = project.url.startsWith("REPLACE_WITH") ? "Repository coming soon" : "Open Repository ↗";
          modal.hidden = false;
          modal.setAttribute("aria-modal", "true");
          document.body.style.overflow = "hidden";
          setTimeout(() => $("#modal-close").focus(), 50);
        },
        tag: "WORK"
      }))
    ];

    function renderCommands(filter = "") {
      const q = filter.toLowerCase();
      cmdList.innerHTML = "";
      let shown = 0;
      COMMANDS.filter((c) => c.label.toLowerCase().includes(q)).forEach((c) => {
        const li = document.createElement("li");
        li.role = "option";
        li.id = `cmd-${shown}`;
        li.innerHTML = `<span>${escapeHtml(c.label)}</span><span class="wine-text">${c.tag}</span>`;
        li.addEventListener("click", () => {
          cmdModal.hidden = true;
          if (c.action) c.action();
          else if (c.href) { location.hash = c.href; }
        });
        cmdList.appendChild(li);
        shown++;
      });
      if (shown === 0) {
        const li = document.createElement("li");
        li.className = "cmd-empty";
        li.textContent = "No matches";
        cmdList.appendChild(li);
      }
    }

    cmdTrigger.addEventListener("click", () => {
      renderCommands();
      cmdModal.hidden = false;
      cmdModal.setAttribute("aria-modal", "true");
      document.body.style.overflow = "hidden";
      cmdInput.value = "";
      cmdInput.focus();
      setTimeout(() => {
        const first = cmdList.querySelector('[role="option"]');
        if (first) first.setAttribute("aria-selected", "true");
      }, 50);
    });

    cmdInput.addEventListener("input", (e) => renderCommands(e.target.value));
    cmdModal.addEventListener("click", (e) => {
      if (e.target === cmdModal) { cmdModal.hidden = true; cmdModal.removeAttribute("aria-modal"); document.body.style.overflow = ""; }
    });
    window.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        renderCommands();
        cmdModal.hidden = false;
        cmdModal.setAttribute("aria-modal", "true");
        document.body.style.overflow = "hidden";
        cmdInput.value = "";
        cmdInput.focus();
      }
      if (e.key === "Escape") {
        archModal.hidden = true;
        archModal.removeAttribute("aria-modal");
        cmdModal.hidden = true;
        cmdModal.removeAttribute("aria-modal");
        document.body.style.overflow = "";
      }
    });
  })();

  // ------------------------------------------------------------------
  // Live telemetry streak (from generated JSON, with SVG fallback)
  // ------------------------------------------------------------------
  (function initTelemetry() {
    const streakCount = $("#live-streak-count");
    const streakDetail = $("#streak-detail");
    const streakFill = $("#streak-fill");
    if (!streakCount) return;

    async function loadTelemetry() {
      let data = null;
      let lastError = null;

      for (const url of TELEMETRY_CANDIDATES) {
        try {
          const res = await fetch(url, { cache: "no-store" });
          if (res.ok) {
            data = await res.json();
            break;
          }
        } catch (exc) {
          lastError = exc;
        }
      }

      if (data && data.github) {
        const gh = data.github;
        streakCount.textContent = gh.cur_streak || "—";
        streakDetail.textContent = `Total contributions: ${gh.total_contribs || 0} · Repos: ${gh.repos || 0}`;
        if (streakFill) {
          const pct = clamp(((gh.cur_streak || 0) / 14) * 100, 0, 100);
          streakFill.style.width = `${pct}%`;
        }
        return;
      }

      // Fallback: nothing wired; keep defaults but mark as snapshot
      streakDetail.textContent = streakDetail.textContent || "Telemetry snapshot";
    }

    loadTelemetry();
  })();

  // ------------------------------------------------------------------
  // Section reveal on scroll
  // ------------------------------------------------------------------
  (function initRevealObserver() {
    const reduced = prefersReduced();
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            if (!reduced) observer.unobserve(entry.target);
          } else if (!reduced) {
            entry.target.classList.remove("is-visible");
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -80px 0px" }
    );

    $$(".spotlight, .glass-card, .stack-card, .stat-card, .research-card").forEach((el) => {
      el.classList.add("reveal");
      observer.observe(el);
    });

    revealObserver = observer;
  })();

  // ------------------------------------------------------------------
  // Background neural canvas
  // ------------------------------------------------------------------
  (function initNeuralCanvas() {
    const canvas = $("#neural-canvas");
    const ctx = canvas.getContext("2d");
    if (!canvas || !ctx) return;

    let nodes = [];
    let width, height;

    function resize() {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      nodes = Array.from({ length: 26 }, () => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.28,
        vy: (Math.random() - 0.5) * 0.28
      }));
    }

    function animate() {
      if (reducedMotion) {
        ctx.clearRect(0, 0, width, height);
        return;
      }
      ctx.clearRect(0, 0, width, height);
      nodes.forEach((n, i) => {
        n.x += n.vx;
        n.y += n.vy;
        if (n.x < 0 || n.x > width) n.vx *= -1;
        if (n.y < 0 || n.y > height) n.vy *= -1;

        ctx.fillStyle = "rgba(255, 77, 109, 0.42)";
        ctx.beginPath();
        ctx.arc(n.x, n.y, 1.6, 0, Math.PI * 2);
        ctx.fill();

        for (let j = i + 1; j < nodes.length; j++) {
          const m = nodes[j];
          const d = Math.hypot(n.x - m.x, n.y - m.y);
          if (d < 150) {
            ctx.strokeStyle = `rgba(196, 30, 58, ${(1 - d / 150) * 0.16})`;
            ctx.lineWidth = 0.7;
            ctx.beginPath();
            ctx.moveTo(n.x, n.y);
            ctx.lineTo(m.x, m.y);
            ctx.stroke();
          }
        }
      });
      requestAnimationFrame(animate);
    }

    window.addEventListener("resize", resize);
    resize();
    animate();
  })();

  // ------------------------------------------------------------------
  // Active nav link by scroll position
  // ------------------------------------------------------------------
  (function initActiveNav() {
    const links = $$(".nav-links a[data-nav]");
    if (!links.length) return;

    function update() {
      const fromTop = window.scrollY + 120;
      let current = null;
      links.forEach((link) => {
        const id = link.getAttribute("data-nav");
        const el = document.getElementById(id);
        if (el && el.offsetTop <= fromTop && el.offsetTop + el.offsetHeight > fromTop) {
          current = link;
        }
      });
      links.forEach((l) => l.removeAttribute("aria-current"));
      if (current) current.setAttribute("aria-current", "location");
    }

    window.addEventListener("scroll", update, { passive: true });
    update();
  })();

  // ------------------------------------------------------------------
  // Reduced motion watcher
  // ------------------------------------------------------------------
  window.matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", (e) => {
    reducedMotion = e.matches;
    document.body.style.overflow = "";
    if (roleTimer) { clearInterval(roleTimer); roleTimer = null; }
    const roleEl = $("#role-display");
    if (roleEl) {
      roleEl.textContent = reducedMotion ? ROLES[0] : ROLES[roleIdx];
      roleEl.classList.remove("switching");
    }
    if (!reducedMotion && !roleTimer) {
      roleTimer = setInterval(() => {
        roleIdx = (roleIdx + 1) % ROLES.length;
        const roleEl = $("#role-display");
        if (roleEl) roleEl.textContent = ROLES[roleIdx];
      }, 3100);
    }
    const observer = revealObserver;
    if (observer) {
      $$(".spotlight, .glass-card, .stack-card, .stat-card, .research-card").forEach((el) => {
        el.classList.remove("reveal", "is-visible");
        el.style.opacity = "1";
        el.style.transform = "none";
      });
    }
  });

  // ------------------------------------------------------------------
  // Escape HTML
  // ------------------------------------------------------------------
  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  // ------------------------------------------------------------------
  // Boot
  // ------------------------------------------------------------------
  reducedMotion = prefersReduced();
})();