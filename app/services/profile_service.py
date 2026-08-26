import json
from typing import Any

from sqlalchemy.orm import Session

from app.models import CandidateProfile, KnowledgeChunk, ResumeDocument, User


FIELD_PRIORITY = [
    ("location", "What is your current location or preferred work location?"),
    ("education", "Which degree or certification best matches your background?"),
    ("experience", "How much experience do you have in the roles you are targeting?"),
    ("skills", "Which technologies or tools are you strongest in?"),
    ("projects", "Which 2-3 projects best demonstrate your work?"),
    ("career_preferences", "Which roles are you most interested in pursuing?"),
]


def _profile_dict(profile: CandidateProfile) -> dict[str, Any]:
    return {
        "user_id": profile.user_id,
        "full_name": profile.user.full_name,
        "email": profile.email or profile.user.email,
        "phone": profile.phone,
        "location": profile.location,
        "current_title": profile.current_title,
        "summary": profile.summary,
        "education": profile.education,
        "experience": profile.experience,
        "skills": profile.skills or [],
        "projects": profile.projects,
        "certifications": profile.certifications or [],
        "career_preferences": profile.career_preferences or {},
        "evidence": profile.evidence or [],
        "preferred_roles": profile.preferred_roles or [],
        "completeness_score": profile.completeness_score,
        "missing_fields": profile.profile_data.get("missing_fields", []) if profile.profile_data else [],
    }


def get_or_create_profile(db: Session, user: User) -> CandidateProfile:
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
    if profile is None:
        profile = CandidateProfile(
            user_id=user.id,
            email=user.email,
            skills=[],
            projects=[],
            certifications=[],
            evidence=[],
            preferred_roles=[],
            profile_data={},
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def calculate_completeness(profile: CandidateProfile) -> tuple[float, list[str]]:
    scoring = {
        "location": bool(profile.location),
        "email": bool(profile.email),
        "phone": bool(profile.phone),
        "education": bool(profile.education and (profile.education != {})),
        "experience": bool(profile.experience and (profile.experience != {})),
        "skills": bool(profile.skills and len(profile.skills) >= 3),
        "projects": bool(profile.projects and len(profile.projects) >= 1),
        "career_preferences": bool(profile.career_preferences and profile.career_preferences.get("target_roles")),
        "evidence": bool(profile.evidence and len(profile.evidence) >= 2),
    }
    max_score = 100
    points = 0
    missing_fields = []
    for key, active in scoring.items():
        if active:
            points += 10
        else:
            missing_fields.append(key)
    score = min(max_score, points)
    profile.completeness_score = score
    profile.profile_data = {"missing_fields": missing_fields}
    return round(score, 2), missing_fields


def apply_parsed_profile(profile: CandidateProfile, parsed: dict) -> CandidateProfile:
    profile.email = parsed.get("email") or profile.email
    profile.phone = parsed.get("phone") or profile.phone
    profile.location = parsed.get("location") or profile.location
    profile.current_title = parsed.get("current_title") or profile.current_title
    profile.summary = parsed.get("summary") or profile.summary
    profile.education = parsed.get("education") or profile.education or []
    profile.experience = parsed.get("experience") or profile.experience or []
    profile.skills = parsed.get("skills") or profile.skills or []
    profile.projects = parsed.get("projects") or profile.projects or []
    profile.certifications = parsed.get("certifications") or profile.certifications or []
    profile.evidence = parsed.get("evidence") or profile.evidence or profile.skills or []
    if not profile.career_preferences:
        profile.career_preferences = parsed.get("career_preferences") or {"target_roles": [], "interests": []}
    return profile


def save_knowledge_chunks(db: Session, user_id: int, profile: CandidateProfile):
    existing = db.query(KnowledgeChunk).filter(KnowledgeChunk.user_id == user_id).all()
    for chunk in existing:
        db.delete(chunk)
    chunks = [
        f"Candidate: {profile.user.full_name}",
        f"Skills: {', '.join(profile.skills or [])}",
        f"Education: {json.dumps(profile.education or [])}",
        f"Experience: {json.dumps(profile.experience or [])}",
        f"Projects: {json.dumps(profile.projects or [])}",
        f"Career interests: {json.dumps(profile.career_preferences or {})}",
    ]
    for content in chunks:
        db.add(KnowledgeChunk(user_id=user_id, content=content, meta_data={"type": "candidate_profile"}, embedding_text=content))
    db.commit()


def generate_gap_questions(profile: CandidateProfile) -> list[dict[str, Any]]:
    missing = profile.profile_data.get("missing_fields", []) if profile.profile_data else []
    priority_map = {key: idx for idx, (key, _) in enumerate(FIELD_PRIORITY)}
    questions = []
    for field, prompt in FIELD_PRIORITY:
        if field in missing:
            questions.append({"id": field, "field": field, "prompt": prompt, "priority": priority_map.get(field, 99)})
    return questions


def apply_gap_answer(profile: CandidateProfile, question_id: str, answer: str):
    value = (answer or "").strip()
    if not value:
        return profile
    if question_id == "location":
        profile.location = value
    elif question_id == "education":
        profile.education = [{"title": value}]
    elif question_id == "experience":
        profile.experience = [{"title": value}]
    elif question_id == "skills":
        profile.skills = [item.strip() for item in value.split(",") if item.strip()]
    elif question_id == "projects":
        profile.projects = [{"title": "Candidate project", "summary": value}]
    elif question_id == "career_preferences":
        profile.career_preferences = {"target_roles": [item.strip() for item in value.split(",") if item.strip()], "interests": [item.strip() for item in value.split(",") if item.strip()]}
    profile.evidence = profile.evidence or profile.skills or []
    return profile


def profile_summary(db: Session, user_id: int) -> dict[str, Any]:
    user = db.query(User).filter(User.id == user_id).first()
    profile = get_or_create_profile(db, user)
    score, missing = calculate_completeness(profile)
    db.commit()
    profile_data = _profile_dict(profile)
    profile_data["missing_fields"] = missing
    return {"profile": profile_data, "questions": generate_gap_questions(profile), "completeness_score": score}
