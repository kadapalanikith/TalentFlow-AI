from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal

class CandidateProfile(BaseModel):
    name: str = "Unknown candidate"
    email: str = ""
    phone: str = ""
    education: list[str] = Field(default_factory=list)
    experience: float = 0
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    summary: str = ""

class CandidateEvaluation(BaseModel):
    match_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendation: Literal["Strong Match", "Review", "Not Recommended"]
    reasoning: str

class AttentionItem(BaseModel):
    candidate_id: int
    severity: Literal["high", "medium", "low"]
    issue: str
    recommended_action: str
