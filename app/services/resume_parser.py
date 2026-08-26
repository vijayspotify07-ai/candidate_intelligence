import io
import re
from typing import Any

from fastapi import UploadFile


SKILL_KEYWORDS = {
    "python",
    "sql",
    "postgres",
    "mysql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "fastapi",
    "flask",
    "django",
    "react",
    "node",
    "javascript",
    "typescript",
    "java",
    "c#",
    "go",
    "machine learning",
    "ml",
    "pytorch",
    "tensorflow",
    "nlp",
    "data analysis",
    "tableau",
    "power bi",
    "excel",
    "linux",
    "ci/cd",
    "git",
    "rest",
    "api",
    "microservices",
    "spark",
}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def extract_text_from_upload(file: UploadFile) -> str:
    filename = (file.filename or "").lower()
    file.file.seek(0)
    raw = file.file.read()
    if filename.endswith(".pdf"):
        try:
            from PyPDF2 import PdfReader

            reader = PdfReader(io.BytesIO(raw))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages)
        except Exception:
            return raw.decode("utf-8", errors="ignore")
    return raw.decode("utf-8", errors="ignore")


def _extract_email(text: str) -> str | None:
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if match:
        return match.group(0)
    return None


def _extract_phone(text: str) -> str | None:
    match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)\d{3}[-.\s]?\d{4}", text)
    if match:
        return match.group(0)
    return None


def _extract_name(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:12]:
        if not any(token in line.lower() for token in ["education", "experience", "projects", "skills", "contact"]):
            if re.search(r"[A-Za-z]", line) and "@" not in line:
                return line
    return None


def _extract_skills(text: str) -> list[str]:
    lower = text.lower()
    found = []
    for skill in sorted(SKILL_KEYWORDS, key=len, reverse=True):
        if skill in lower:
            found.append(skill)
    return found


def _extract_education(text: str) -> list[dict[str, str]]:
    education = []
    for match in re.finditer(r"(?:B\.Tech|BTech|BS|BSc|Bachelor|M\.Tech|MTech|MS|MSc|Diploma|PhD)[^\n]{0,120}", text, flags=re.IGNORECASE):
        education.append({"title": match.group(0).strip()})
    if not education:
        education = [{"title": "Education details not explicitly listed"}]
    return education


def _extract_experience(text: str) -> list[dict[str, str]]:
    experiences = []
    for match in re.finditer(r"(?:Software Engineer|Data Analyst|Backend Developer|Frontend Developer|Intern|Engineer|Analyst|Developer)[^\n]{0,160}", text, flags=re.IGNORECASE):
        experiences.append({"title": match.group(0).strip()})
    if not experiences:
        experiences = [{"title": "Experience details were not clearly listed"}]
    return experiences


def _extract_projects(text: str) -> list[dict[str, str]]:
    projects = []
    for match in re.finditer(r"(?:Project|Projects)[^\n]{0,200}", text, flags=re.IGNORECASE):
        projects.append({"title": match.group(0).strip()})
    if not projects:
        projects = [{"title": "Project details were not clearly listed"}]
    return projects


def _extract_certifications(text: str) -> list[str]:
    certs = re.findall(r"(?:certification|certificate|aws certified|azure|google cloud)[^\n]{0,120}", text, flags=re.IGNORECASE)
    return [item.strip() for item in certs][:10]


def parse_resume_text(text: str) -> dict[str, Any]:
    summary = _normalize(text)
    profile = {
        "full_name": _extract_name(summary) or "",
        "email": _extract_email(summary),
        "phone": _extract_phone(summary),
        "location": "",
        "current_title": "",
        "summary": summary[:800],
        "education": _extract_education(summary),
        "experience": _extract_experience(summary),
        "skills": _extract_skills(summary),
        "projects": _extract_projects(summary),
        "certifications": _extract_certifications(summary),
        "career_preferences": {"target_roles": [], "interests": []},
        "evidence": _extract_skills(summary),
    }
    if "location" in summary.lower():
        loc_match = re.search(r"location\s*[:\-]?\s*([^\n]+)", summary, flags=re.IGNORECASE)
        if loc_match:
            profile["location"] = loc_match.group(1).strip()
    if "linkedin" in summary.lower():
        profile["summary"] = "Resume imported successfully. Candidate profile requires final validation."
    return profile
