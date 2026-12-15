const state = {
  profile: null,
  academics: null,
  projects: [],
  activeCategory: "all",
  activeSemesterIndex: 1,
};

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function startNeuralCanvas() {
  const canvas = document.getElementById("neural-bg");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  let width = 0;
  let height = 0;
  let nodes = [];

  function resize() {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
    const count = Math.min(48, Math.max(22, Math.floor((width * height) / 34000)));
    nodes = Array.from({ length: count }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 0.35,
      vy: (Math.random() - 0.5) * 0.35,
      r: Math.random() * 1.6 + 1,
    }));
  }

  function frame() {
    ctx.clearRect(0, 0, width, height);
    for (let i = 0; i < nodes.length; i += 1) {
      const a = nodes[i];
      a.x += a.vx;
      a.y += a.vy;
      if (a.x < 0 || a.x > width) a.vx *= -1;
      if (a.y < 0 || a.y > height) a.vy *= -1;

      ctx.beginPath();
      ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
      ctx.fillStyle = i % 3 === 0 ? "rgba(168, 85, 247, 0.55)" : "rgba(34, 211, 238, 0.55)";
      ctx.fill();

      for (let j = i + 1; j < nodes.length; j += 1) {
        const b = nodes[j];
        const dx = a.x - b.x;
        const dy = a.y - b.y;
        const dist = Math.hypot(dx, dy);
        if (dist < 145) {
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.strokeStyle = `rgba(34, 211, 238, ${(1 - dist / 145) * 0.14})`;
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(frame);
  }

  resize();
  window.addEventListener("resize", resize);
  frame();
}

function setupScrollEffects() {
  const bar = document.getElementById("scroll-progress");
  const links = Array.from(document.querySelectorAll(".nav-link"));
  const sections = links
    .map((l) => document.querySelector(l.getAttribute("href")))
    .filter(Boolean);

  function onScroll() {
    const scrollTop = window.scrollY;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    if (bar && docHeight > 0) {
      bar.style.width = `${Math.min(100, (scrollTop / docHeight) * 100)}%`;
    }
    let currentId = "home";
    for (const sec of sections) {
      if (sec.offsetTop - 130 <= scrollTop) {
        currentId = sec.id;
      }
    }
    links.forEach((link) => {
      link.classList.toggle("active", link.getAttribute("href") === `#${currentId}`);
    });
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

function renderProfile(profile) {
  state.profile = profile;
  document.getElementById("hero-bio").textContent = profile.bio;
  document.getElementById("hero-cgpa-badge").textContent = Number(profile.cgpa).toFixed(3);
  document.getElementById("hero-credits-badge").textContent = `${profile.credits_completed} Credits • SJIT`;
  document.getElementById("link-github").href = profile.links.github;
  document.getElementById("link-github-icon").href = profile.links.github;
  document.getElementById("link-linkedin").href = profile.links.linkedin;
  document.getElementById("link-chatgpt").href = profile.links.chatgpt_profile;
  renderSkills(profile.skills || []);
}

function renderSkills(skills) {
  const container = document.getElementById("skills-grid");
  container.innerHTML = skills
    .map((group, idx) => {
      const iconClass = idx % 2 === 0 ? "icon-cyan" : "icon-violet";
      const items = group.items || [];
      return `
        <div>
          <div class="skill-group-head">
            <h3>${escapeHtml(group.category)}</h3>
            <span class="count-pill">${items.length} Skills</span>
          </div>
          <div class="skill-cards-row">
            ${items
              .map(
                (item, i) => `
              <article class="glass-card skill-item-card">
                <div class="pillar-icon ${iconClass}">0${i + 1}</div>
                <div>
                  <strong>${escapeHtml(item)}</strong>
                  <span>Verified engineering capability</span>
                </div>
              </article>
            `
              )
              .join("")}
          </div>
        </div>
      `;
    })
    .join("");
}

function renderProjectFilters(projects) {
  const categories = ["all", ...new Set(projects.map((p) => p.category).filter(Boolean))];
  const bar = document.getElementById("project-filters");
  bar.innerHTML = categories
    .map(
      (cat) => `
      <button type="button" class="filter-chip ${state.activeCategory === cat ? "active" : ""}" data-category="${escapeHtml(cat)}">
        ${cat === "all" ? "All Projects" : escapeHtml(cat)}
      </button>
    `
    )
    .join("");

  bar.querySelectorAll(".filter-chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeCategory = btn.dataset.category;
      renderProjectFilters(state.projects);
      renderProjects();
    });
  });
}

function renderProjects() {
  const grid = document.getElementById("projects-grid");
  const filtered =
    state.activeCategory === "all"
      ? state.projects
      : state.projects.filter((p) => p.category === state.activeCategory);

  if (!filtered.length) {
    grid.innerHTML = `<div class="glass-card"><p>No projects in this category yet.</p></div>`;
    return;
  }

  grid.innerHTML = filtered
    .map(
      (p) => `
      <article class="glass-card project-card">
        <div>
          <div class="project-meta">
            <span class="project-cat">${escapeHtml(p.category || "Engineering")}</span>
            <span class="project-status">${escapeHtml(p.status || "Built")}</span>
          </div>
          <h3>${escapeHtml(p.title)}</h3>
          <p>${escapeHtml(p.summary)}</p>
        </div>
        <div>
          <div class="stack-list">
            ${(p.stack || []).map((tech) => `<span class="stack-pill">${escapeHtml(tech)}</span>`).join("")}
          </div>
          <div class="project-footer" style="margin-top: 14px;">
            ${
              p.url
                ? `<a class="project-link" href="${escapeHtml(p.url)}" target="_blank" rel="noopener noreferrer">Browse Code &rarr;</a>`
                : `<span class="project-source">Verified Coursework</span>`
            }
            <span class="project-source">${escapeHtml(p.source || "curated")}</span>
          </div>
        </div>
      </article>
    `
    )
    .join("");
}

function gradeBadgeClass(grade) {
  if (grade === "O") return "grade-O";
  if (grade === "A+") return "grade-Aplus";
  if (grade === "A") return "grade-A";
  return "grade-other";
}

function renderAcademics(academics) {
  state.academics = academics;
  document.getElementById("academics-institution").textContent = `${academics.institution} — ${academics.degree}`;
  document.getElementById("degree-title").textContent = academics.degree;

  const tabs = document.getElementById("semester-tabs");
  tabs.innerHTML = academics.semesters
    .map(
      (sem, idx) => `
      <button type="button" class="sem-tab ${idx === state.activeSemesterIndex ? "active" : ""}" data-sem="${idx}">
        ${escapeHtml(sem.semester)} (${escapeHtml(sem.exam_session)})
      </button>
    `
    )
    .join("");

  tabs.querySelectorAll(".sem-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSemesterIndex = Number(btn.dataset.sem);
      renderAcademics(state.academics);
    });
  });

  const current = academics.semesters[state.activeSemesterIndex] || academics.semesters[0];
  document.getElementById("academic-summary").innerHTML = `
    <div class="acad-kpi"><span>SGPA</span><strong>${Number(current.sgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CGPA</span><strong>${Number(current.cgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CREDITS</span><strong>${current.credits_completed} / ${current.credits_registered}</strong></div>
  `;

  document.getElementById("grades-tbody").innerHTML = current.courses
    .map(
      (c) => `
      <tr>
        <td><code>${escapeHtml(c.code)}</code></td>
        <td>${escapeHtml(c.name)}</td>
        <td>${c.credits}</td>
        <td>${c.points}</td>
        <td><span class="grade-badge ${gradeBadgeClass(c.grade)}">${escapeHtml(c.grade)}</span></td>
      </tr>
    `
    )
    .join("");
}

async function loadProjects(forceGithubRefresh = false) {
  const syncLabel = document.getElementById("github-sync-status");
  if (forceGithubRefresh) {
    syncLabel.textContent = "Syncing GitHub...";
    await fetchJson("/api/github?refresh=true");
  }
  const data = await fetchJson("/api/projects");
  state.projects = data.projects || [];
  syncLabel.textContent = data.github_synced
    ? "GitHub live-synced"
    : "Curated + Transcript builds";
  renderProjectFilters(state.projects);
  renderProjects();
}

async function runApiPlayground(endpoint) {
  const out = document.getElementById("api-output");
  const urlLabel = document.getElementById("api-current-url");
  const codeBadge = document.getElementById("api-status-code");
  urlLabel.textContent = endpoint;
  out.textContent = "Loading...";
  try {
    const res = await fetch(endpoint);
    codeBadge.textContent = `${res.status} ${res.statusText}`;
    const json = await res.json();
    out.textContent = JSON.stringify(json, null, 2);
  } catch (err) {
    codeBadge.textContent = "ERROR";
    out.textContent = String(err);
  }
}

function setupApiPlayground() {
  const buttons = document.querySelectorAll(".endpoint-btn");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      buttons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      runApiPlayground(btn.dataset.endpoint);
    });
  });
  runApiPlayground("/api/health");
}

function setupCliModal() {
  const modal = document.getElementById("cli-modal");
  const input = document.getElementById("cli-input");
  const history = document.getElementById("cli-history");

  function openModal() {
    modal.hidden = false;
    input.focus();
  }

  function closeModal() {
    modal.hidden = true;
  }

  function printLine(text, isCyan = false) {
    const p = document.createElement("p");
    if (isCyan) p.className = "cli-cyan";
    p.textContent = text;
    history.appendChild(p);
    history.scrollTop = history.scrollHeight;
  }

  document.getElementById("open-cli-btn").addEventListener("click", openModal);
  document.getElementById("open-cli-inline").addEventListener("click", openModal);
  document.getElementById("close-cli-btn").addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  window.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (modal.hidden) openModal();
      else closeModal();
    } else if (e.key === "Escape" && !modal.hidden) {
      closeModal();
    }
  });

  document.getElementById("cli-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const cmd = input.value.trim().toLowerCase();
    if (!cmd) return;
    printLine(`sharvesh@ai-lab:~$ ${cmd}`, true);
    input.value = "";

    if (cmd === "clear") {
      history.innerHTML = "";
      return;
    }
    if (cmd === "help") {
      printLine("Commands: help, about, skills, projects, academics, health, github, contact, clear");
      return;
    }
    if (cmd === "about") {
      printLine(state.profile ? `${state.profile.name} — ${state.profile.degree}\n${state.profile.bio}` : "Profile loading...");
      return;
    }
    if (cmd === "skills") {
      const list = (state.profile?.skills || []).map((g) => `• ${g.category}: ${g.items.join(", ")}`).join("\n");
      printLine(list || "No skills loaded.");
      return;
    }
    if (cmd === "projects") {
      const list = state.projects.map((p) => `• ${p.title} [${p.category}]`).join("\n");
      printLine(list || "No projects loaded.");
      return;
    }
    if (cmd === "academics") {
      const sems = (state.academics?.semesters || []).map((s) => `• ${s.semester} (${s.exam_session}): SGPA ${s.sgpa}, CGPA ${s.cgpa}`).join("\n");
      printLine(sems || "No academics loaded.");
      return;
    }
    if (cmd === "health") {
      const health = await fetchJson("/api/health");
      printLine(JSON.stringify(health, null, 2));
      return;
    }
    if (cmd === "github") {
      printLine(`GitHub: ${state.profile?.links?.github || "https://github.com/shrapple-siva"}`);
      return;
    }
    if (cmd === "contact") {
      closeModal();
      document.getElementById("contact").scrollIntoView({ behavior: "smooth" });
      return;
    }
    printLine(`Unknown command '${cmd}'. Type 'help' for available commands.`);
  });
}

function setupContactForm() {
  const form = document.getElementById("contact-form");
  const feedback = document.getElementById("contact-feedback");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedback.className = "form-feedback";
    feedback.textContent = "Sending via Python API...";
    const payload = {
      name: form.name.value,
      email: form.email.value,
      subject: form.subject.value,
      message: form.message.value,
    };
    try {
      const result = await fetchJson("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      feedback.classList.add("ok");
      feedback.textContent = `${result.message} (ID #${result.submission.id})`;
      form.reset();
    } catch (err) {
      feedback.classList.add("err");
      feedback.textContent = err.message;
    }
  });
}

async function init() {
  document.getElementById("year").textContent = new Date().getFullYear();
  startNeuralCanvas();
  setupScrollEffects();
  setupApiPlayground();
  setupCliModal();
  setupContactForm();

  document.getElementById("refresh-github-btn").addEventListener("click", () => {
    loadProjects(true).catch(() => {});
  });

  try {
    const [health, profile, academics] = await Promise.all([
      fetchJson("/api/health"),
      fetchJson("/api/profile"),
      fetchJson("/api/academics"),
    ]);
    document.getElementById("api-status-pill").innerHTML = `<span class="pulse-dot"></span><span>PYTHON ${escapeHtml(health.python)} API LIVE</span>`;
    renderProfile(profile);
    renderAcademics(academics);
    await loadProjects(false);
  } catch (err) {
    document.getElementById("api-status-pill").innerHTML = `<span>API OFFLINE</span>`;
    console.error(err);
  }
}

init();
