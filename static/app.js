const state = {
  profile: null,
  academics: null,
  projects: [],
  activeCategory: "all",
  activeSemesterIndex: 1, // Default to latest Semester 2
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

function renderProfile(profile) {
  state.profile = profile;
  document.getElementById("hero-bio").textContent = profile.bio;
  document.getElementById("stat-cgpa").textContent = Number(profile.cgpa).toFixed(3);
  document.getElementById("stat-credits").textContent = profile.credits_completed;
  document.getElementById("link-github").href = profile.links.github;
  document.getElementById("link-linkedin").href = profile.links.linkedin;
  document.getElementById("link-chatgpt").href = profile.links.chatgpt_profile;
  document.getElementById("hero-json-preview").textContent = JSON.stringify(
    {
      name: profile.name,
      degree: "B.E. CSE (AI & ML)",
      institution: "St. Joseph's Institute of Technology",
      cgpa: profile.cgpa,
      github: profile.handle,
    },
    null,
    2
  );
  renderSkills(profile.skills || []);
}

function renderSkills(skills) {
  const grid = document.getElementById("skills-grid");
  grid.innerHTML = skills
    .map(
      (group) => `
      <article class="skill-card accent-${escapeHtml(group.accent || "coral")}">
        <h3>${escapeHtml(group.category)}</h3>
        <ul>
          ${(group.items || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
      </article>
    `
    )
    .join("");
}

function renderProjectFilters(projects) {
  const categories = ["all", ...new Set(projects.map((p) => p.category).filter(Boolean))];
  const bar = document.getElementById("project-filters");
  bar.innerHTML = categories
    .map(
      (cat) => `
      <button type="button" class="filter-chip ${state.activeCategory === cat ? "active" : ""}" data-category="${escapeHtml(cat)}">
        ${cat === "all" ? "All" : escapeHtml(cat)}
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
    grid.innerHTML = `<div class="project-card"><p>No projects in this category yet.</p></div>`;
    return;
  }

  grid.innerHTML = filtered
    .map(
      (p) => `
      <article class="project-card">
        <div>
          <div class="project-top">
            <span class="tag-badge">${escapeHtml(p.category || "Project")}</span>
            <span class="status-tag">${escapeHtml(p.status || "")}</span>
          </div>
          <h3>${escapeHtml(p.title)}</h3>
          <p>${escapeHtml(p.summary)}</p>
        </div>
        <div>
          <div class="stack-list">
            ${(p.stack || []).map((tech) => `<span class="stack-pill">${escapeHtml(tech)}</span>`).join("")}
          </div>
          ${
            p.url
              ? `<div style="margin-top: 14px;"><a class="project-link" href="${escapeHtml(p.url)}" target="_blank" rel="noopener noreferrer">View Link ↗</a></div>`
              : ""
          }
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
    <div class="acad-kpi"><span>SEMESTER SGPA</span><strong>${Number(current.sgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CUMULATIVE CGPA</span><strong>${Number(current.cgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CREDITS COMPLETED</span><strong>${current.credits_completed} / ${current.credits_registered}</strong></div>
    <div class="acad-kpi"><span>EXAM SESSION</span><strong>${escapeHtml(current.exam_session)}</strong></div>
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
    syncLabel.textContent = "Refreshing GitHub...";
    await fetchJson("/api/github?refresh=true");
  }
  const data = await fetchJson("/api/projects");
  state.projects = data.projects || [];
  syncLabel.textContent = data.github_synced
    ? "● GitHub live-synced"
    : "● Curated + Transcript builds";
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
  setupApiPlayground();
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
    document.getElementById("api-status-pill").textContent = `● PYTHON ${health.python} API LIVE`;
    renderProfile(profile);
    renderAcademics(academics);
    await loadProjects(false);
  } catch (err) {
    document.getElementById("api-status-pill").textContent = "● API OFFLINE";
    console.error(err);
  }
}

init();
