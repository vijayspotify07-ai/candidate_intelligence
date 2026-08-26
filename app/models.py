from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    profile: Mapped[Optional["CandidateProfile"]] = relationship(back_populates="user")
    resumes: Mapped[list["ResumeDocument"]] = relationship(back_populates="user")
    assessments: Mapped[list["AssessmentSession"]] = relationship(back_populates="user")
    knowledge_chunks: Mapped[list["KnowledgeChunk"]] = relationship(back_populates="user")


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    current_title: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    education: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    experience: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    skills: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, default=list)
    projects: Mapped[Optional[list[dict]]] = mapped_column(JSON, nullable=True, default=list)
    certifications: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, default=list)
    career_preferences: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    evidence: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, default=list)
    preferred_roles: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, default=list)
    completeness_score: Mapped[float] = mapped_column(Float, default=0.0)
    profile_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="profile")


class ResumeDocument(Base):
    __tablename__ = "resume_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    filename: Mapped[str] = mapped_column(String, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_profile: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="resumes")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    meta_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, default=dict)
    embedding_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="knowledge_chunks")


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    selected_roles: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True, default=list)
    current_role: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    current_question_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    history: Mapped[Optional[list[dict]]] = mapped_column(JSON, nullable=True, default=list)
    status: Mapped[str] = mapped_column(String, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="assessments")
