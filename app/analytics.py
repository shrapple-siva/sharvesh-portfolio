"""Academic analytics and structured resume builders derived from verified transcript data."""

from __future__ import annotations

from collections import Counter
from typing import Any

DOMAIN_MAP = {
    "Labs & Hands-On": {"BS4108", "GE4110", "CS4209", "BE4201"},
    "CS, Data & Automation": {"GE4109", "CS4201", "BE4252", "SD4112"},
    "Math & Sciences": {"MA4102", "PH4103", "CY4104", "MA4202", "PH4251", "GE4204", "GE4106"},
    "Communication & Aptitude": {"HS4101", "GE4151", "SD4111", "HS4201", "GE4251", "SD4210", "SD4211"},
}

GRADE_ORDER = ["O", "A+", "A", "B+", "C"]


def compute_academic_analytics(profile: dict[str, Any]) -> dict[str, Any]:
    """Compute grade distribution, domain averages, and exact credit-weighted totals."""
    semesters = profile.get("academics", [])
    all_courses: list[dict[str, Any]] = []
    for sem in semesters:
        all_courses.extend(sem.get("courses", []))

    grade_counts = Counter(course.get("grade", "") for course in all_courses)
    grade_distribution = [
        {"grade": grade, "count": grade_counts.get(grade, 0)}
        for grade in GRADE_ORDER
        if grade_counts.get(grade, 0) > 0
    ]

    total_credits = sum(int(c.get("credits", 0)) for c in all_courses)
    total_grade_points = sum(int(c.get("credits", 0)) * int(c.get("points", 0)) for c in all_courses)

    domain_scores = []
    for domain, codes in DOMAIN_MAP.items():
        matched = [c for c in all_courses if c.get("code") in codes]
        if not matched:
            continue
        avg_points = sum(float(c.get("points", 0)) for c in matched) / len(matched)
        domain_scores.append(
            {
                "domain": domain,
                "average_points": round(avg_points, 2),
                "course_count": len(matched),
                "top_course": max(matched, key=lambda c: int(c.get("points", 0))).get("name"),
            }
        )

    trajectory = [
        {
            "semester": sem.get("semester"),
            "session": sem.get("exam_session"),
            "sgpa": sem.get("sgpa"),
            "cgpa": sem.get("cgpa"),
            "credits": sem.get("credits_completed"),
        }
        for sem in semesters
    ]

    return {
        "total_courses": len(all_courses),
        "total_credits": total_credits,
        "total_weighted_points": total_grade_points,
        "cgpa": round(total_grade_points / total_credits, 3) if total_credits else 0.0,
        "o_grades": grade_counts.get("O", 0),
        "a_plus_grades": grade_counts.get("A+", 0),
        "grade_distribution": grade_distribution,
        "domain_scores": domain_scores,
        "trajectory": trajectory,
    }


def build_json_resume(profile: dict[str, Any], projects: list[dict[str, Any]]) -> dict[str, Any]:
    """Generate a machine-readable JSON resume from live portfolio data."""
    return {
        "schema": "https://jsonresume.org/schema/v1",
        "basics": {
            "name": profile.get("name"),
            "label": profile.get("degree"),
            "email": profile.get("email"),
            "location": profile.get("location"),
            "summary": profile.get("bio"),
            "profiles": [
                {"network": "GitHub", "username": profile.get("handle"), "url": profile.get("links", {}).get("github")},
                {"network": "LinkedIn", "url": profile.get("links", {}).get("linkedin")},
            ],
        },
        "work": [
            {
                "name": item.get("organization"),
                "position": item.get("role"),
                "period": item.get("period"),
                "location": item.get("mode"),
                "status": item.get("status"),
                "summary": item.get("summary"),
                "highlights": item.get("tags", []),
            }
            for item in profile.get("internships", [])
        ],
        "education": [
            {
                "institution": profile.get("institution"),
                "area": "Computer Science and Engineering (AI & ML)",
                "studyType": "B.E.",
                "period": profile.get("study_period"),
                "score": f"CGPA {profile.get('cgpa')} ({profile.get('credits_completed')} credits completed)",
                "semesters": profile.get("academics", []),
            }
        ],
        "certificates": profile.get("certifications", []),
        "skills": [
            {"name": group.get("category"), "keywords": group.get("items", [])}
            for group in profile.get("skills", [])
        ],
        "projects": [
            {
                "name": proj.get("title"),
                "description": proj.get("summary"),
                "keywords": proj.get("stack", []),
                "url": proj.get("url") or None,
                "status": proj.get("status"),
            }
            for proj in projects
        ],
    }
