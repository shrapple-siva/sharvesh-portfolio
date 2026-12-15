const state = {
  profile: null,
  academics: null,
  analytics: null,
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

function renderProfile(profile) {
  state.profile = profile;
  document.getElementById("hero-bio").textContent = profile.bio;
  document.getElementById("link-github").href = profile.links.github;
  document.getElementById("link-linkedin").href = profile.links.linkedin;
  if (profile.email) {
    const heroEmail = document.getElementById("hero-email");
    const contactEmail = document.getElementById("contact-email-link");
    if (heroEmail) heroEmail.textContent = profile.email;
    if (contactEmail) {
      contactEmail.href = `mailto:${profile.email}`;
      contactEmail.textContent = `${profile.email} ↗`;
    }
  }

  renderExperience(profile.internships || [], profile.certifications || []);

  const grid = document.getElementById("skills-grid");
  grid.innerHTML = (profile.skills || [])
    .map(
      (group) => `
      <article class="skill-card">
        <h3>${escapeHtml(group.category)}</h3>
        <ul>
          ${(group.items || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
      </article>
    `
    )
    .join("");
}

function renderExperience(internships, certifications) {
  const countBadge = document.getElementById("internships-count-badge");
  if (countBadge) {
    countBadge.textContent = `${internships.length} Internships`;
  }

  const list = document.getElementById("experience-list");
  if (list) {
    list.innerHTML = internships
      .map((item) => {
        const isDone = String(item.status || "").toLowerCase() === "completed";
        const statusCls = isDone ? "badge-amber" : "badge-emerald";
        const details = Object.entries(item.details || {});
        return `
          <article class="exp-card ${isDone ? "is-completed" : ""}">
            <div class="exp-top">
              <div>
                <span class="mono-label">${escapeHtml(item.domain || "Engineering")} &bull; ${escapeHtml(item.mode || "")}</span>
                <h3>${escapeHtml(item.role)}</h3>
                <div class="exp-org">${escapeHtml(item.organization)}</div>
              </div>
              <div class="exp-meta-badges">
                <span class="stack-pill">${escapeHtml(item.period)}</span>
                <span class="${statusCls}">${escapeHtml(item.status)}</span>
              </div>
            </div>
            <p class="exp-summary">${escapeHtml(item.summary)}</p>
            ${
              details.length
                ? `<div class="exp-details-grid">
                    ${details
                      .map(
                        ([k, v]) => `<span class="exp-detail-chip"><strong>${escapeHtml(k)}:</strong> ${escapeHtml(v)}</span>`
                      )
                      .join("")}
                  </div>`
                : ""
            }
            <div class="stack-list">
              ${(item.tags || []).map((tag) => `<span class="stack-pill">${escapeHtml(tag)}</span>`).join("")}
            </div>
          </article>
        `;
      })
      .join("");
  }

  const certGrid = document.getElementById("certifications-grid");
  if (certGrid) {
    certGrid.innerHTML = certifications
      .map(
        (c) => `
        <article class="cert-card">
          <span class="mono-label">${escapeHtml(c.issued)}</span>
          <h4>${escapeHtml(c.title)}</h4>
          <small>${escapeHtml(c.issuer)}${c.credential_id ? ` &bull; ID ${escapeHtml(c.credential_id)}` : ""}</small>
        </article>
      `
      )
      .join("");
  }
}

function renderAnalytics(analytics) {
  state.analytics = analytics;
  document.getElementById("kpi-cgpa").textContent = Number(analytics.cgpa).toFixed(3);
  document.getElementById("kpi-credits").textContent = `${analytics.total_credits} / ${analytics.total_credits}`;
  document.getElementById("kpi-top-grades").textContent = analytics.o_grades + analytics.a_plus_grades;
  document.getElementById("total-weighted-points").textContent = `${analytics.total_weighted_points} / ${analytics.total_credits} Weighted`;

  document.getElementById("domain-bars").innerHTML = (analytics.domain_scores || [])
    .map(
      (d) => `
      <div>
        <div class="domain-row-top">
          <span>${escapeHtml(d.domain)}</span>
          <strong>${Number(d.average_points).toFixed(2)} / 10</strong>
        </div>
        <div class="bar-track">
          <div class="bar-fill" style="width: ${Math.min(100, d.average_points * 10)}%"></div>
        </div>
      </div>
    `
    )
    .join("");

  const maxCount = Math.max(1, ...(analytics.grade_distribution || []).map((g) => g.count));
  document.getElementById("grade-chart").innerHTML = (analytics.grade_distribution || [])
    .map(
      (g) => `
      <div class="grade-bar-row">
        <code>${escapeHtml(g.grade)}</code>
        <div class="bar-track">
          <div class="bar-fill" style="width: ${(g.count / maxCount) * 100}%"></div>
        </div>
        <span>${g.count} courses</span>
      </div>
    `
    )
    .join("");

  updateSimulator();
}

function updateSimulator() {
  if (!state.analytics) return;
  const sgpa = Number(document.getElementById("sim-sgpa").value);
  const credits = Number(document.getElementById("sim-credits").value);
  document.getElementById("sim-sgpa-val").textContent = sgpa.toFixed(2);
  document.getElementById("sim-credits-val").textContent = credits;

  const basePoints = state.analytics.total_weighted_points;
  const baseCredits = state.analytics.total_credits;
  const projected = (basePoints + sgpa * credits) / (baseCredits + credits);
  const delta = projected - state.analytics.cgpa;

  document.getElementById("sim-projected-cgpa").textContent = projected.toFixed(3);
  const sign = delta >= 0 ? "+" : "";
  document.getElementById("sim-delta").textContent = `${sign}${delta.toFixed(3)} change across ${baseCredits + credits} total credits`;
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
  document.getElementById("transcript-sem-title").textContent = `${current.semester} — ${current.exam_session}`;
  document.getElementById("academic-summary").innerHTML = `
    <div class="acad-kpi"><span>SGPA</span><strong>${Number(current.sgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CGPA</span><strong>${Number(current.cgpa).toFixed(3)}</strong></div>
    <div class="acad-kpi"><span>CREDITS</span><strong>${current.credits_completed} / ${current.credits_registered}</strong></div>
  `;

  document.getElementById("grades-tbody").innerHTML = current.courses
    .map((c) => {
      const cls = c.grade === "O" ? "grade-O" : c.grade === "A+" ? "grade-Aplus" : c.grade === "A" ? "grade-A" : "grade-other";
      return `
        <tr>
          <td><code>${escapeHtml(c.code)}</code></td>
          <td>${escapeHtml(c.name)}</td>
          <td>${c.credits}</td>
          <td>${c.points}</td>
          <td><span class="grade-badge ${cls}">${escapeHtml(c.grade)}</span></td>
        </tr>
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

  grid.innerHTML = filtered
    .map(
      (p) => `
      <article class="project-card">
        <div>
          <div class="project-top">
            <span class="mono-label">${escapeHtml(p.category || "Project")}</span>
            <span class="badge-amber">${escapeHtml(p.status || "")}</span>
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
              ? `<div style="margin-top: 12px;"><a class="project-link" href="${escapeHtml(p.url)}" target="_blank" rel="noopener noreferrer">Open Repository &nearr;</a></div>`
              : ""
          }
        </div>
      </article>
    `
    )
    .join("");
}

async function loadProjects(forceRefresh = false) {
  const syncLabel = document.getElementById("github-sync-status");
  if (forceRefresh) {
    syncLabel.textContent = "SYNCING GITHUB...";
    await fetchJson("/api/github?refresh=true");
  }
  const data = await fetchJson("/api/projects");
  state.projects = data.projects || [];
  syncLabel.textContent = data.github_synced ? "GITHUB LIVE-SYNCED" : "CURATED + TRANSCRIPT";
  renderProjectFilters(state.projects);
  renderProjects();
}

async function askAssistant(question) {
  const outTopic = document.querySelector(".ask-topic");
  const outText = document.getElementById("ask-answer-text");
  const outFacts = document.getElementById("ask-facts-list");
  outText.textContent = "Querying Python backend...";
  try {
    const res = await fetchJson("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    outTopic.textContent = res.topic || "Verified Fact";
    outText.textContent = res.answer;
    outFacts.innerHTML = (res.facts || []).map((f) => `<li>${escapeHtml(f)}</li>`).join("");
  } catch (err) {
    outTopic.textContent = "Error";
    outText.textContent = err.message;
    outFacts.innerHTML = "";
  }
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

function playLaptopIntro() {
  const intro = document.getElementById("laptop-intro");
  const caption = document.getElementById("intro-caption");
  if (!intro) return;

  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    intro.classList.add("is-done");
    return;
  }

  intro.classList.remove("is-done", "phase-open", "phase-zoom");
  if (caption) caption.textContent = "Opening Sharvesh's Engineering Workspace...";

  const timers = [];
  const finishIntro = () => {
    timers.forEach((id) => clearTimeout(id));
    intro.classList.add("is-done");
  };

  document.getElementById("skip-intro-btn")?.addEventListener("click", finishIntro, { once: true });

  timers.push(
    setTimeout(() => {
      intro.classList.add("phase-open");
      if (caption) caption.textContent = "Booting Python API & Verified Portfolio...";
    }, 180)
  );

  timers.push(
    setTimeout(() => {
      intro.classList.add("phase-zoom");
      if (caption) caption.textContent = "Entering Portfolio...";
    }, 1950)
  );

  timers.push(
    setTimeout(() => {
      intro.classList.add("is-done");
    }, 2680)
  );
}

function setupScrollReveal() {
  const targets = document.querySelectorAll(".section, .hero-telemetry, .hero-left");
  targets.forEach((el) => el.classList.add("reveal-on-scroll"));

  if (!("IntersectionObserver" in window)) {
    targets.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.1 }
  );

  targets.forEach((el) => observer.observe(el));
}

function executeChatAction(action, btnEl) {
  if (action.type === "scroll" && action.target) {
    const el = document.querySelector(action.target);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
      el.classList.add("section-highlight");
      setTimeout(() => el.classList.remove("section-highlight"), 1400);
    }
    return;
  }

  if (action.type === "semester") {
    state.activeSemesterIndex = Number(action.target || 0);
    if (state.academics) renderAcademics(state.academics);
    const el = document.querySelector("#analytics");
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }

  if (action.type === "print") {
    window.print();
    return;
  }

  if (action.type === "copy" && action.target) {
    navigator.clipboard?.writeText(action.target).catch(() => {});
    if (btnEl) btnEl.textContent = "Copied ✓";
    return;
  }

  if (action.type === "url" && action.target) {
    if (action.target.startsWith("/api/resume.json")) {
      window.location.href = action.target;
    } else {
      window.open(action.target, "_blank", "noopener,noreferrer");
    }
  }
}

function setupShrappleChatbot() {
  const toggle = document.getElementById("shrapple-toggle");
  const panel = document.getElementById("shrapple-panel");
  const closeBtn = document.getElementById("shrapple-close");
  const form = document.getElementById("shrapple-form");
  const input = document.getElementById("shrapple-input");
  const messages = document.getElementById("shrapple-messages");
  if (!toggle || !panel || !form || !messages) return;

  const setOpen = (isOpen) => {
    panel.hidden = !isOpen;
    toggle.setAttribute("aria-expanded", String(isOpen));
    if (isOpen) input.focus();
  };

  toggle.addEventListener("click", () => setOpen(panel.hidden));
  closeBtn?.addEventListener("click", () => setOpen(false));

  function appendUserMessage(text) {
    const row = document.createElement("div");
    row.className = "chat-msg user";
    row.innerHTML = `<div class="chat-bubble">${escapeHtml(text)}</div>`;
    messages.appendChild(row);
    messages.scrollTop = messages.scrollHeight;
  }

  function appendBotMessage(data) {
    const row = document.createElement("div");
    row.className = "chat-msg bot";
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble";

    const label = document.createElement("strong");
    label.textContent = `${data.bot || "Shrapple2.0"} • ${data.topic || "Solution"}`;
    bubble.appendChild(label);

    const p = document.createElement("p");
    p.textContent = data.answer;
    bubble.appendChild(p);

    if (Array.isArray(data.actions) && data.actions.length) {
      const actionBar = document.createElement("div");
      actionBar.className = "chat-actions";
      data.actions.forEach((act) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chat-action-btn";
        b.textContent = act.label;
        b.addEventListener("click", () => executeChatAction(act, b));
        actionBar.appendChild(b);
      });
      bubble.appendChild(actionBar);
    }

    row.appendChild(bubble);
    messages.appendChild(row);
    messages.scrollTop = messages.scrollHeight;
  }

  async function sendToShrapple(text) {
    const clean = text.trim();
    if (!clean) return;
    appendUserMessage(clean);
    input.value = "";
    try {
      const res = await fetchJson("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: clean }),
      });
      appendBotMessage(res);
    } catch (err) {
      appendBotMessage({ bot: "Shrapple2.0", topic: "Notice", answer: err.message, actions: [] });
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendToShrapple(input.value);
  });

  document.querySelectorAll("#shrapple-suggestions button").forEach((btn) => {
    btn.addEventListener("click", () => sendToShrapple(btn.dataset.msg));
  });
}

function setupOtpExchange() {
  const reqForm = document.getElementById("otp-request-form");
  const verForm = document.getElementById("otp-verify-form");
  const unlockedBox = document.getElementById("otp-unlocked-box");
  const feedback = document.getElementById("otp-feedback");
  const sentNote = document.getElementById("otp-sent-note");
  const badge = document.getElementById("otp-service-badge");
  if (!reqForm || !verForm || !unlockedBox) return;

  let activePhone = "";

  fetchJson("/api/phone/status")
    .then((status) => {
      if (badge) {
        badge.textContent = status.enabled ? "SMS OTP READY" : "SETUP PENDING";
      }
    })
    .catch(() => {});

  reqForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    feedback.className = "form-feedback";
    feedback.textContent = "Sending OTP...";
    const name = document.getElementById("otp-visitor-name").value;
    const phone = document.getElementById("otp-visitor-phone").value;
    try {
      const res = await fetchJson("/api/phone/request-otp", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, phone }),
      });
      activePhone = phone;
      reqForm.hidden = true;
      verForm.hidden = false;
      sentNote.textContent = `6-digit OTP sent to ${res.masked_phone}. Valid for 5 minutes.`;
      feedback.textContent = "";
      document.getElementById("otp-code-input").focus();
    } catch (err) {
      feedback.classList.add("err");
      feedback.textContent = err.message;
    }
  });

  verForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    feedback.className = "form-feedback";
    feedback.textContent = "Verifying OTP...";
    const otp = document.getElementById("otp-code-input").value;
    try {
      const res = await fetchJson("/api/phone/verify-otp", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ phone: activePhone, otp }),
      });
      verForm.hidden = true;
      unlockedBox.hidden = false;
      document.getElementById("sharvesh-phone-display").textContent = res.sharvesh_phone;
      feedback.classList.add("ok");
      feedback.textContent = res.message;
    } catch (err) {
      feedback.classList.add("err");
      feedback.textContent = err.message;
    }
  });

  document.getElementById("otp-change-number")?.addEventListener("click", () => {
    verForm.hidden = true;
    reqForm.hidden = false;
    feedback.textContent = "";
  });

  document.getElementById("copy-sharvesh-phone")?.addEventListener("click", (e) => {
    const num = document.getElementById("sharvesh-phone-display").textContent;
    navigator.clipboard?.writeText(num).catch(() => {});
    e.target.textContent = "Copied ✓";
  });
}

function setupControls() {
  setupOtpExchange();
  setupShrappleChatbot();
  document.getElementById("replay-intro-btn")?.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: "instant" });
    playLaptopIntro();
  });
  document.getElementById("print-resume-btn").addEventListener("click", () => window.print());
  document.getElementById("sim-sgpa").addEventListener("input", updateSimulator);
  document.getElementById("sim-credits").addEventListener("input", updateSimulator);
  document.getElementById("refresh-github-btn").addEventListener("click", () => loadProjects(true).catch(() => {}));

  document.querySelectorAll(".prompt-pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("ask-input").value = btn.dataset.q;
      askAssistant(btn.dataset.q);
    });
  });

  document.getElementById("ask-form").addEventListener("submit", (e) => {
    e.preventDefault();
    askAssistant(document.getElementById("ask-input").value);
  });

  const endpoints = document.querySelectorAll(".endpoint-btn");
  endpoints.forEach((btn) => {
    btn.addEventListener("click", () => {
      endpoints.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      runApiPlayground(btn.dataset.endpoint);
    });
  });
  runApiPlayground("/api/experience");

  const form = document.getElementById("contact-form");
  const feedback = document.getElementById("contact-feedback");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedback.className = "form-feedback";
    feedback.textContent = "Sending via Python API...";
    try {
      const result = await fetchJson("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: form.name.value,
          email: form.email.value,
          subject: form.subject.value,
          message: form.message.value,
        }),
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
  playLaptopIntro();
  setupScrollReveal();
  setupControls();

  try {
    const [health, profile, academics, analytics, metrics] = await Promise.all([
      fetchJson("/api/health"),
      fetchJson("/api/profile"),
      fetchJson("/api/academics"),
      fetchJson("/api/analytics"),
      fetchJson("/api/metrics"),
    ]);
    document.getElementById("api-status-pill").textContent = `● PYTHON ${health.python} ENGINE`;
    document.getElementById("kpi-requests").textContent = metrics.api_requests;
    document.getElementById("uptime-pill").textContent = `UP ${metrics.uptime_seconds}s`;
    renderProfile(profile);
    renderAcademics(academics);
    renderAnalytics(analytics);
    await loadProjects(false);
    await askAssistant("Tell me about Sharvesh's current and past internships.");
  } catch (err) {
    document.getElementById("api-status-pill").textContent = "● API OFFLINE";
    console.error(err);
  }
}

init();
