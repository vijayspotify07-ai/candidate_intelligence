from typing import Any

ROLE_LIBRARY = [
    {
        "id": "backend-developer",
        "title": "Backend Developer",
        "keywords": ["python", "sql", "postgres", "fastapi", "api", "docker", "redis", "aws", "microservices", "backend"],
    },
    {
        "id": "full-stack-developer",
        "title": "Full Stack Developer",
        "keywords": ["react", "javascript", "typescript", "python", "node", "sql", "api", "frontend", "backend"],
    },
    {
        "id": "data-analyst",
        "title": "Data Analyst",
        "keywords": ["sql", "python", "excel", "power bi", "tableau", "data analysis", "analytics"],
    },
    {
        "id": "machine-learning-engineer",
        "title": "Machine Learning Engineer",
        "keywords": ["python", "machine learning", "ml", "pytorch", "tensorflow", "nlp", "data analysis", "statistics"],
    },
    {
        "id": "devops-engineer",
        "title": "DevOps Engineer",
        "keywords": ["linux", "docker", "kubernetes", "aws", "ci/cd", "git", "bash", "cloud"],
    },
]


def recommend_roles(profile: Any) -> list[dict[str, Any]]:
    skills = {skill.lower().strip() for skill in (profile.skills or [])}
    experience_items = profile.experience or []
    total_matches = 0
    role_scores = []
    for role in ROLE_LIBRARY:
        keywords = {keyword.lower().strip() for keyword in role["keywords"]}
        overlap = skills & keywords
        score = len(overlap) * 18
        if overlap:
            score += min(20, len(experience_items) * 4)
        if profile.education and profile.education != []:
            score += 10
        if profile.projects and len(profile.projects) >= 1:
            score += 5
        role_scores.append(
            {
                "role_id": role["id"],
                "title": role["title"],
                "score": round(min(score, 100), 2),
                "reasons": [
                    f"Matches {', '.join(sorted(overlap)[:3]) or 'core role keywords'}",
                    "Strong candidate profile evidence" if profile.skills else "Profile needs more detail",
                ],
            }
        )
    role_scores.sort(key=lambda item: item["score"], reverse=True)
    return role_scores[:5]
