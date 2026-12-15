"""Shrapple2.0 grounded assistant and solution-directing engine for Sharvesh's portfolio."""

from __future__ import annotations

from typing import Any


def answer_portfolio_question(
    question: str,
    profile: dict[str, Any],
    projects: list[dict[str, Any]],
    analytics: dict[str, Any],
) -> dict[str, Any]:
    """Answer visitor questions and return direct navigation/action solutions."""
    q = question.strip().lower()
    if not q:
        raise ValueError("Please enter a message for Shrapple2.0.")

    links = profile.get("links", {})
    email = profile.get("email", "")

    if any(word in q for word in ("resume", "cv", "pdf", "download", "print")):
        return {
            "bot": "Shrapple2.0",
            "topic": "Resume & Export",
            "answer": (
                "You can download Sharvesh's machine-readable JSON resume right now or open the print-optimized "
                "PDF resume layout directly."
            ),
            "facts": [
                "Format 1: Structured JSON Resume (/api/resume.json)",
                "Format 2: Print-ready PDF layout via browser print",
            ],
            "actions": [
                {"label": "Download JSON Resume", "type": "url", "target": "/api/resume.json?download=true"},
                {"label": "Print / Save PDF", "type": "print", "target": ""},
                {"label": "Inspect Resume JSON", "type": "scroll", "target": "#api-console"},
            ],
        }

    if any(word in q for word in ("intern", "experience", "ten", "entrepreneurship", "persevex", "big bucks", "work")):
        internships = profile.get("internships", [])
        lines = [
            f"{item['role']} at {item['organization']} ({item['period']}, {item['status']})"
            for item in internships
        ]
        return {
            "bot": "Shrapple2.0",
            "topic": "Internships & Experience",
            "answer": (
                "Sharvesh is currently an AI Engineer Intern at The Entrepreneurship Network (TEN) on a 3-month "
                "Artificial Intelligence track, an ongoing Machine Learning trainee/intern at Persevex (Dec 2026 – Mar 2027), "
                "and previously completed an offline Java Internship at Big Bucks Innovation in Chennai (June 2026)."
            ),
            "facts": lines,
            "actions": [
                {"label": "Jump to Experience", "type": "scroll", "target": "#experience"},
                {"label": "Download Resume JSON", "type": "url", "target": "/api/resume.json?download=true"},
            ],
        }

    if any(word in q for word in ("certif", "course", "cloud", "agentic", "infosys")):
        certs = profile.get("certifications", [])
        lines = [f"{c['title']} — {c['issuer']} ({c['issued']})" for c in certs]
        return {
            "bot": "Shrapple2.0",
            "topic": "Certifications & Workshops",
            "answer": (
                f"Sharvesh holds {len(certs)} verified certifications and technical trainings covering Agentic AI, "
                "Cloud Computing, Networking & Web Technology, and Frontend Development."
            ),
            "facts": lines,
            "actions": [
                {"label": "View Certifications", "type": "scroll", "target": "#experience"},
                {"label": "View Skills", "type": "scroll", "target": "#skills"},
            ],
        }

    if any(word in q for word in ("sem 1", "semester 1", "nov 2025", "first semester")):
        sem1 = profile.get("academics", [{}])[0]
        return {
            "bot": "Shrapple2.0",
            "topic": "Semester 1 Transcript",
            "answer": (
                f"In Semester 1 ({sem1.get('exam_session')}), Sharvesh earned an SGPA of {sem1.get('sgpa')} "
                f"across {sem1.get('credits_completed')} credits, including an O grade in Physics & Chemistry Lab and A+ in C Programming."
            ),
            "facts": sem1.get("highlights", []),
            "actions": [
                {"label": "Open Semester 1 Table", "type": "semester", "target": "0"},
                {"label": "Try GPA Simulator", "type": "scroll", "target": "#analytics"},
            ],
        }

    if any(word in q for word in ("cgpa", "sgpa", "gpa", "grade", "marks", "score", "semester", "transcript", "simulat")):
        sems = profile.get("academics", [])
        sem_lines = ", ".join(f"{s['semester']} ({s['exam_session']}): SGPA {s['sgpa']}" for s in sems)
        return {
            "bot": "Shrapple2.0",
            "topic": "Academics & GPA Analytics",
            "answer": (
                f"Sharvesh holds a cumulative CGPA of {analytics['cgpa']} across {analytics['total_credits']} "
                f"completed credits ({sem_lines}), with {analytics['o_grades']} O grades and {analytics['a_plus_grades']} A+ grades. "
                "You can also test future Semester 3 targets in the interactive GPA Simulator."
            ),
            "facts": [
                f"CGPA: {analytics['cgpa']} ({analytics['total_weighted_points']} / {analytics['total_credits']} weighted)",
                f"O Grades: {analytics['o_grades']} | A+ Grades: {analytics['a_plus_grades']}",
            ],
            "actions": [
                {"label": "Open Analytics & Simulator", "type": "scroll", "target": "#analytics"},
                {"label": "Switch to Sem 1", "type": "semester", "target": "0"},
                {"label": "Switch to Sem 2", "type": "semester", "target": "1"},
            ],
        }

    if any(word in q for word in ("skill", "tech", "stack", "python", "language", "java", "c ", "ai", "ml", "data")):
        groups = profile.get("skills", [])
        summary = [f"{g['category']}: {', '.join(g['items'])}" for g in groups]
        return {
            "bot": "Shrapple2.0",
            "topic": "Skills & Tech Stack",
            "answer": (
                f"Sharvesh is pursuing {profile.get('degree')} and builds with Python REST APIs, Java, C programming, "
                "JavaScript/HTML5/CSS3, SQLite/JSON modeling, Data Science & Statistics, and Smart Automation."
            ),
            "facts": summary,
            "actions": [
                {"label": "Jump to Skills Matrix", "type": "scroll", "target": "#skills"},
                {"label": "Explore Projects", "type": "scroll", "target": "#projects"},
            ],
        }

    if any(word in q for word in ("project", "build", "repo", "github", "lab", "automation")):
        titles = [f"{p['title']} ({p['category']})" for p in projects[:5]]
        return {
            "bot": "Shrapple2.0",
            "topic": "Projects & GitHub",
            "answer": (
                f"There are {len(projects)} showcased builds and lab highlights, plus live GitHub synchronization "
                f"from @{profile.get('handle')}."
            ),
            "facts": titles,
            "actions": [
                {"label": "Jump to Projects", "type": "scroll", "target": "#projects"},
                {"label": "Open GitHub", "type": "url", "target": links.get("github", "")},
            ],
        }

    if any(word in q for word in ("api", "endpoint", "backend", "json", "server", "code")):
        return {
            "bot": "Shrapple2.0",
            "topic": "Python REST API",
            "answer": (
                "This portfolio runs on a live Python 3.14 HTTP server with SQLite persistence, academic analytics, "
                "GitHub sync, and JSON resume endpoints. You can inspect every live JSON response in the API Console."
            ),
            "facts": [
                "GET /api/experience • GET /api/analytics • GET /api/resume.json",
                "POST /api/chat • POST /api/contact",
            ],
            "actions": [
                {"label": "Open API Console", "type": "scroll", "target": "#api-console"},
                {"label": "View /api/health", "type": "url", "target": "/api/health"},
            ],
        }

    if any(word in q for word in ("phone", "mobile", "number", "call", "whatsapp", "otp")):
        return {
            "bot": "Shrapple2.0",
            "topic": "OTP Phone Exchange",
            "answer": (
                "For privacy, Sharvesh's phone number is shared automatically once you verify your own Indian mobile "
                "number with a 6-digit SMS OTP."
            ),
            "facts": [
                "Step 1: Enter your name & 10-digit mobile number",
                "Step 2: Confirm the 6-digit OTP sent via SMS to unlock Sharvesh's number",
            ],
            "actions": [
                {"label": "Verify Phone via OTP", "type": "scroll", "target": "#phone-exchange-card"},
                {"label": "Send Email / Message", "type": "scroll", "target": "#contact"},
            ],
        }

    if any(word in q for word in ("contact", "hire", "linkedin", "reach", "connect", "email", "message")):
        return {
            "bot": "Shrapple2.0",
            "topic": "Connect & Contact",
            "answer": (
                f"You can email Sharvesh directly at {email}, request his phone number via SMS OTP verification, "
                "message him using the SQLite contact form, or connect on LinkedIn and GitHub."
            ),
            "facts": [
                f"Email: {email}",
                f"LinkedIn: {links.get('linkedin')}",
                f"GitHub: {links.get('github')}",
            ],
            "actions": [
                {"label": "Request Phone (OTP)", "type": "scroll", "target": "#phone-exchange-card"},
                {"label": "Jump to Contact Form", "type": "scroll", "target": "#contact"},
                {"label": "Copy Email", "type": "copy", "target": email},
                {"label": "Open LinkedIn", "type": "url", "target": links.get("linkedin", "")},
            ],
        }

    if any(word in q for word in ("college", "university", "school", "where", "location", "chennai", "degree")):
        return {
            "bot": "Shrapple2.0",
            "topic": "Education & Location",
            "answer": (
                f"Sharvesh is studying {profile.get('degree')} ({profile.get('study_period')}) at "
                f"{profile.get('institution')} in {profile.get('location')}."
            ),
            "facts": [profile.get("institution", ""), profile.get("degree", ""), profile.get("location", "")],
            "actions": [
                {"label": "View Transcript", "type": "scroll", "target": "#analytics"},
                {"label": "View Experience", "type": "scroll", "target": "#experience"},
            ],
        }

    return {
        "bot": "Shrapple2.0",
        "topic": "Shrapple2.0 Navigator",
        "answer": (
            f"I'm Shrapple2.0, {profile.get('name')}'s portfolio assistant. Tell me what you're looking for — "
            "internships, CGPA/grades, AI/Python projects, resume download, or contacting Sharvesh — and I'll direct you right to it."
        ),
        "facts": [
            f"Current Role: AI Engineer Intern @ TEN | CGPA: {analytics['cgpa']}",
            f"Showcased Builds: {len(projects)} | Internships: {len(profile.get('internships', []))}",
        ],
        "actions": [
            {"label": "Internships", "type": "scroll", "target": "#experience"},
            {"label": "GPA & Analytics", "type": "scroll", "target": "#analytics"},
            {"label": "Projects", "type": "scroll", "target": "#projects"},
            {"label": "Contact Sharvesh", "type": "scroll", "target": "#contact"},
        ],
    }
