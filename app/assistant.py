"""Grounded Q&A assistant answering visitor questions strictly from verified portfolio data."""

from __future__ import annotations

from typing import Any


def answer_portfolio_question(
    question: str,
    profile: dict[str, Any],
    projects: list[dict[str, Any]],
    analytics: dict[str, Any],
) -> dict[str, Any]:
    """Match a visitor question to verified facts from profile, academics, and projects."""
    q = question.strip().lower()
    if not q:
        raise ValueError("Please enter a question to ask.")

    if any(word in q for word in ("cgpa", "sgpa", "gpa", "grade", "marks", "score", "semester", "transcript")):
        sems = profile.get("academics", [])
        sem_lines = ", ".join(f"{s['semester']} ({s['exam_session']}): SGPA {s['sgpa']}" for s in sems)
        return {
            "topic": "Academics & Grades",
            "answer": (
                f"Sharvesh holds a cumulative CGPA of {analytics['cgpa']} across {analytics['total_credits']} "
                f"completed credits ({sem_lines}). He earned {analytics['o_grades']} O grades (Physics & Chemistry Lab, "
                f"Smart Automation Lab) and {analytics['a_plus_grades']} A+ grades across 22 courses."
            ),
            "facts": [
                f"CGPA: {analytics['cgpa']}",
                f"O Grades: {analytics['o_grades']} | A+ Grades: {analytics['a_plus_grades']}",
                sem_lines,
            ],
        }

    if any(word in q for word in ("skill", "tech", "stack", "python", "language", "c ", "ai", "ml", "data")):
        groups = profile.get("skills", [])
        summary = "; ".join(f"{g['category']}: {', '.join(g['items'])}" for g in groups)
        return {
            "topic": "Skills & Tech Stack",
            "answer": (
                f"Sharvesh is pursuing {profile.get('degree')} and builds with Python REST APIs, C programming, "
                f"SQLite/JSON data modeling, Data Science & Statistics, and Smart Automation Technologies."
            ),
            "facts": [summary],
        }

    if any(word in q for word in ("project", "build", "repo", "github", "work", "lab", "automation")):
        titles = [f"{p['title']} ({p['category']})" for p in projects[:6]]
        return {
            "topic": "Projects & Builds",
            "answer": (
                f"There are currently {len(projects)} showcased builds and lab highlights on this portfolio, "
                f"including {'; '.join(titles)}."
            ),
            "facts": titles,
        }

    if any(word in q for word in ("college", "university", "school", "where", "location", "chennai", "degree")):
        return {
            "topic": "Education & Location",
            "answer": (
                f"Sharvesh is studying {profile.get('degree')} at {profile.get('institution')} in "
                f"{profile.get('location')}."
            ),
            "facts": [profile.get("institution", ""), profile.get("degree", ""), profile.get("location", "")],
        }

    if any(word in q for word in ("contact", "hire", "intern", "linkedin", "reach", "connect", "email")):
        links = profile.get("links", {})
        return {
            "topic": "Connect & Contact",
            "answer": (
                "You can reach Sharvesh directly using the contact form below (persisted in SQLite via POST /api/contact), "
                "or connect via LinkedIn and GitHub."
            ),
            "facts": [
                f"LinkedIn: {links.get('linkedin')}",
                f"GitHub: {links.get('github')}",
            ],
        }

    return {
        "topic": "Overview",
        "answer": (
            f"{profile.get('name')} is a {profile.get('degree')} student at {profile.get('institution')} "
            f"with a {analytics['cgpa']} CGPA ({analytics['total_credits']} credits). Try asking about his "
            f"CGPA, skills, projects, college, or how to contact him."
        ),
        "facts": [
            f"CGPA: {analytics['cgpa']}",
            f"Projects: {len(projects)}",
            "Topics: cgpa, skills, projects, college, contact",
        ],
    }
