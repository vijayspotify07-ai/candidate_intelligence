from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import AssessmentSession, ResumeDocument, User
from app.schemas import (
    AssessmentAnswerRequest,
    AssessmentResponse,
    AssessmentStartRequest,
    GapAnswerRequest,
    RoleSelectionRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
)
from app.services.assessment_service import compute_benchmark, determine_next_question, evaluate_answer, get_question_sequence
from app.services.profile_service import apply_gap_answer, get_or_create_profile, profile_summary, save_knowledge_chunks
from app.services.recommendation_service import recommend_roles
from app.services.resume_parser import extract_text_from_upload, parse_resume_text

settings = get_settings()
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
security = HTTPBearer()

app = FastAPI(title=settings.app_name, version="1.0.0")


Base.metadata.create_all(bind=engine)


def create_access_token(user_id: int) -> str:
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    to_encode = {"sub": str(user_id), "exp": datetime.utcnow() + expires_delta}
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def verify_token(token: str) -> int:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return int(user_id)
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Session = Depends(get_db),
) -> User:
    user_id = verify_token(credentials.credentials)
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": settings.app_name, "status": "running"}


@app.post("/auth/register", response_model=TokenResponse)
def register(user_data: UserCreate, db: Session = Depends(get_db)) -> dict[str, str]:
    existing = db.query(User).filter(User.email == user_data.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="User already exists")
    user = User(
        email=user_data.email.lower(),
        full_name=user_data.full_name,
        password_hash=pwd_context.hash(user_data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    profile = get_or_create_profile(db, user)
    profile.email = user.email
    db.commit()
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/auth/login", response_model=TokenResponse)
def login(user_data: UserLogin, db: Session = Depends(get_db)) -> dict[str, str]:
    user = db.query(User).filter(User.email == user_data.email.lower()).first()
    if not user or not pwd_context.verify(user_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer"}


@app.post("/resume/upload")
def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected")
    extracted_text = extract_text_from_upload(file)
    parsed_profile = parse_resume_text(extracted_text)
    profile = get_or_create_profile(db, current_user)
    profile.email = parsed_profile.get("email") or current_user.email
    profile.phone = parsed_profile.get("phone") or profile.phone
    profile.location = parsed_profile.get("location") or profile.location
    profile.current_title = parsed_profile.get("current_title") or profile.current_title
    profile.summary = parsed_profile.get("summary") or profile.summary
    profile.education = parsed_profile.get("education") or profile.education or []
    profile.experience = parsed_profile.get("experience") or profile.experience or []
    profile.skills = parsed_profile.get("skills") or profile.skills or []
    profile.projects = parsed_profile.get("projects") or profile.projects or []
    profile.certifications = parsed_profile.get("certifications") or profile.certifications or []
    profile.evidence = parsed_profile.get("evidence") or profile.evidence or profile.skills or []
    profile.career_preferences = parsed_profile.get("career_preferences") or profile.career_preferences or {"target_roles": [], "interests": []}
    profile.profile_data = {"missing_fields": []}
    profile.completeness_score = 0.0
    db.add(ResumeDocument(user_id=current_user.id, filename=file.filename, extracted_text=extracted_text, parsed_profile=parsed_profile))
    db.commit()
    profile_summary_data = profile_summary(db, current_user.id)
    save_knowledge_chunks(db, current_user.id, profile)
    db.refresh(profile)
    return {
        "message": "Resume uploaded and parsed successfully",
        "parsed_profile": parsed_profile,
        "completeness": profile_summary_data["completeness_score"],
        "gaps": profile_summary_data["questions"],
    }


@app.get("/profile/me")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    summary = profile_summary(db, current_user.id)
    return summary


@app.get("/profile/gaps")
def get_gaps(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    summary = profile_summary(db, current_user.id)
    return summary


@app.post("/profile/gap-fill")
def fill_gap(
    payload: GapAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    profile = get_or_create_profile(db, current_user)
    apply_gap_answer(profile, payload.question_id, payload.answer)
    db.commit()
    summary = profile_summary(db, current_user.id)
    return {"message": "Gap answered successfully", "updated": summary}


@app.get("/recommendations")
def get_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    profile = get_or_create_profile(db, current_user)
    recommendations = recommend_roles(profile)
    return {"recommendations": recommendations}


@app.post("/profile/role-preferences")
def set_role_preferences(
    payload: RoleSelectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    profile = get_or_create_profile(db, current_user)
    profile.preferred_roles = payload.role_ids
    profile.career_preferences = {"target_roles": payload.role_ids, "interests": payload.role_ids}
    db.commit()
    return {"message": "Role preferences saved", "role_ids": payload.role_ids}


@app.post("/assessments/start")
def start_assessment(
    payload: AssessmentStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    role_ids = payload.role_ids or ["backend-developer"]
    first_question = determine_next_question([], role_ids)
    if first_question is None:
        raise HTTPException(status_code=400, detail="No assessment questions available for selected roles")
    session = AssessmentSession(
        user_id=current_user.id,
        selected_roles=role_ids,
        current_role=role_ids[0],
        current_question_id=first_question["id"],
        score=0.0,
        history=[],
        status="active",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "current_question": {
            "question_id": first_question["id"],
            "role_id": first_question["role_id"],
            "question": first_question["question"],
            "difficulty": first_question["difficulty"],
            "topic": first_question["topic"],
        },
    }


@app.post("/assessments/{session_id}/answer", response_model=AssessmentResponse)
def answer_assessment(
    session_id: int,
    payload: AssessmentAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    session = db.query(AssessmentSession).filter(AssessmentSession.id == session_id, AssessmentSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Assessment session not found")
    question_bank = get_question_sequence(session.selected_roles or [])
    question_lookup = {q["id"]: q for q in question_bank}
    question = question_lookup.get(session.current_question_id)
    if question is None:
        question = determine_next_question(session.history or [], session.selected_roles or [])
        if question is None:
            return {"session_id": session.id, "result": "completed", "score": session.score, "message": "All questions answered", "benchmark": compute_benchmark(session.score, 10)}
    result, score = evaluate_answer(question, payload.answer_text)
    session.history = session.history or []
    session.history.append(
        {
            "question_id": question["id"],
            "role_id": question["role_id"],
            "question": question["question"],
            "answer": payload.answer_text,
            "result": result,
            "score": score,
        }
    )
    if result == "correct":
        session.score += 1.0
    elif result == "partial":
        session.score += 0.5
    session.current_question_id = None
    next_question = determine_next_question(session.history, session.selected_roles or [])
    if next_question:
        session.current_question_id = next_question["id"]
        session.status = "active"
        return {
            "session_id": session.id,
            "result": result,
            "score": round(session.score, 2),
            "message": f"Answer {result}. Next question ready.",
            "next_question": {
                "question_id": next_question["id"],
                "role_id": next_question["role_id"],
                "question": next_question["question"],
                "difficulty": next_question["difficulty"],
                "topic": next_question["topic"],
            },
        }
    session.status = "completed"
    benchmark = compute_benchmark(session.score, max(1.0, float(len(question_bank))))
    return {
        "session_id": session.id,
        "result": result,
        "score": round(session.score, 2),
        "message": "Assessment complete.",
        "benchmark": benchmark,
    }


@app.get("/benchmark")
def get_benchmark(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    session = db.query(AssessmentSession).filter(AssessmentSession.user_id == current_user.id).order_by(AssessmentSession.created_at.desc()).first()
    if not session:
        return {"message": "No assessment session found", "benchmark": {"score": 0, "level": "Needs Improvement"}}
    total_possible = max(1.0, float(len(get_question_sequence(session.selected_roles or []))))
    benchmark = compute_benchmark(session.score, total_possible)
    return {"session_id": session.id, "benchmark": benchmark, "history": session.history or []}
