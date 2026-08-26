import re
from typing import Any

QUESTION_BANK = {
    "backend-developer": [
        {
            "id": "backend-1",
            "role_id": "backend-developer",
            "difficulty": "foundation",
            "topic": "api-fundamentals",
            "question": "What is the purpose of HTTP status codes in a REST API?",
            "answer_keywords": ["request", "response", "status", "client", "server"],
        },
        {
            "id": "backend-2",
            "role_id": "backend-developer",
            "difficulty": "intermediate",
            "topic": "database",
            "question": "Explain how transactions help maintain data integrity in a database-backed API.",
            "answer_keywords": ["transaction", "atomic", "rollback", "consistency", "database"],
        },
        {
            "id": "backend-3",
            "role_id": "backend-developer",
            "difficulty": "advanced",
            "topic": "system-design",
            "question": "How would you improve API performance when a service becomes a bottleneck under heavy read traffic?",
            "answer_keywords": ["cache", "redis", "database", "query", "latency", "scaling"],
        },
    ],
    "full-stack-developer": [
        {
            "id": "fullstack-1",
            "role_id": "full-stack-developer",
            "difficulty": "foundation",
            "topic": "frontend-backend",
            "question": "How do front-end state and back-end data sources differ in a web application?",
            "answer_keywords": ["ui", "state", "request", "api", "server"],
        },
        {
            "id": "fullstack-2",
            "role_id": "full-stack-developer",
            "difficulty": "intermediate",
            "topic": "auth",
            "question": "Why is authentication usually separated from authorization in application design?",
            "answer_keywords": ["user", "permissions", "access", "roles", "authorization"],
        },
    ],
    "data-analyst": [
        {
            "id": "data-1",
            "role_id": "data-analyst",
            "difficulty": "foundation",
            "topic": "sql",
            "question": "What does an INNER JOIN do compared to a LEFT JOIN?",
            "answer_keywords": ["matching", "rows", "null", "left", "join"],
        },
        {
            "id": "data-2",
            "role_id": "data-analyst",
            "difficulty": "intermediate",
            "topic": "business-intelligence",
            "question": "How would you validate that a dashboard metric is trustworthy before presenting it to stakeholders?",
            "answer_keywords": ["data quality", "source", "outliers", "validation", "metric"],
        },
    ],
    "machine-learning-engineer": [
        {
            "id": "ml-1",
            "role_id": "machine-learning-engineer",
            "difficulty": "foundation",
            "topic": "ml-basics",
            "question": "What is the difference between overfitting and underfitting?",
            "answer_keywords": ["train", "generalize", "variance", "bias", "validation"],
        },
        {
            "id": "ml-2",
            "role_id": "machine-learning-engineer",
            "difficulty": "intermediate",
            "topic": "evaluation",
            "question": "Why is a validation set important when choosing a model?",
            "answer_keywords": ["evaluate", "generalization", "selection", "metrics", "overfitting"],
        },
    ],
    "devops-engineer": [
        {
            "id": "devops-1",
            "role_id": "devops-engineer",
            "difficulty": "foundation",
            "topic": "containers",
            "question": "What is the value of containerization in a deployment pipeline?",
            "answer_keywords": ["consistency", "environment", "dependency", "docker", "deployment"],
        },
        {
            "id": "devops-2",
            "role_id": "devops-engineer",
            "difficulty": "intermediate",
            "topic": "ci-cd",
            "question": "Why are CI pipelines valuable before production deployment?",
            "answer_keywords": ["automated", "tests", "quality", "build", "validation"],
        },
    ],
}


def get_question_sequence(role_ids: list[str]) -> list[dict[str, Any]]:
    sequence = []
    for role_id in role_ids:
        sequence.extend(QUESTION_BANK.get(role_id, []))
    return sequence


def evaluate_answer(question: dict[str, Any], answer_text: str) -> tuple[str, float]:
    normalized = re.sub(r"[^a-z0-9\s]", " ", (answer_text or "").lower())
    keywords = [kw.lower() for kw in question.get("answer_keywords", [])]
    if not keywords:
        return ("correct" if normalized.strip() else "incorrect", 1.0 if normalized.strip() else 0.0)
    hit_count = 0
    for kw in keywords:
        if kw in normalized:
            hit_count += 1
    score = hit_count / max(len(keywords), 1)
    if score >= 0.75:
        result = "correct"
    elif score >= 0.4:
        result = "partial"
    else:
        result = "incorrect"
    return result, round(score, 2)


def determine_next_question(history: list[dict[str, Any]], role_ids: list[str]) -> dict[str, Any] | None:
    used_ids = {entry.get("question_id") for entry in history if entry.get("question_id")}
    questions = get_question_sequence(role_ids)
    for question in questions:
        if question["id"] not in used_ids:
            return question
    return None


def compute_benchmark(session_score: float, total_possible: float) -> dict[str, Any]:
    ratio = (session_score / total_possible) * 100 if total_possible else 0.0
    if ratio >= 80:
        level = "Intermediate Potential"
    elif ratio >= 65:
        level = "Strong Entry-Level"
    elif ratio >= 45:
        level = "Entry-Level Ready"
    elif ratio >= 25:
        level = "Foundation"
    else:
        level = "Needs Improvement"
    return {
        "score": round(ratio, 2),
        "level": level,
        "summary": "Candidate shows measurable capability evidence with role-specific improvement opportunities.",
    }
