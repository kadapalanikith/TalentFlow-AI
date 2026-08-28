"""Reusable AI chains with deterministic fallbacks for safe demo operation."""
from __future__ import annotations
import os, re
from collections import Counter
from app.models.schemas import CandidateProfile, CandidateEvaluation

SKILL_ALIASES = {"js": "javascript", "py": "python", "postgres": "postgresql", "ml": "machine learning"}

def _mistral_structured_output(schema, system_prompt: str, user_prompt: str):
    """Optional LangChain structured-output execution; failures deliberately fall back.

    Keeping this behind an environment gate means the portfolio demo is dependable
    without keys while production deployments can use Mistral through LangChain.
    """
    if not os.getenv("MISTRAL_API_KEY"):
        return None
    try:
        from langchain_mistralai import ChatMistralAI
        llm = ChatMistralAI(model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"), temperature=0)
        chain = llm.with_structured_output(schema)
        return chain.invoke(f"{system_prompt}\n\n{user_prompt}")
    except Exception:
        return None

def normalize_skills(values: list[str]) -> list[str]:
    seen = set(); output = []
    for value in values:
        item = SKILL_ALIASES.get(value.strip().lower(), value.strip().lower())
        if item and item not in seen: seen.add(item); output.append(item)
    return output

def extract_profile(text: str) -> CandidateProfile:
    """Resume extraction chain fallback: extracts only directly observable content."""
    live = _mistral_structured_output(CandidateProfile, "Extract only facts explicitly stated in this resume. Leave uncertain fields empty.", text[:18000])
    if live:
        return live
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"(?:\+?\d[\d\s()-]{8,}\d)", text)
    name = lines[0] if lines else "Unknown candidate"
    known = ["python", "sql", "java", "javascript", "react", "aws", "docker", "kubernetes", "excel", "tableau", "power bi", "machine learning", "data analysis", "recruiting", "communication", "streamlit", "postgresql", "pandas"]
    found = [skill for skill in known if re.search(rf"\b{re.escape(skill)}\b", text, re.I)]
    years = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years|yrs)", text, re.I)]
    education = [line for line in lines if any(word in line.lower() for word in ["bachelor", "master", "b.tech", "b.e.", "mba", "university", "college"])]
    return CandidateProfile(name=name[:80], email=email.group() if email else "", phone=phone.group() if phone else "", education=education[:3], experience=max(years, default=0), skills=normalize_skills(found), summary="Extracted from uploaded resume; verify facts before making a decision.")

def evaluate_candidate(profile: CandidateProfile, required: list[str], preferred: list[str], minimum_experience: float) -> CandidateEvaluation:
    """Candidate-to-JD matching chain fallback. It makes no claims beyond provided facts."""
    live = _mistral_structured_output(CandidateEvaluation, "Evaluate only the supplied extracted candidate facts against the job requirements. Do not infer missing facts. Return a screening aid, not a hiring decision.", f"Candidate: {profile.model_dump_json()}\nRequired skills: {required}\nPreferred skills: {preferred}\nMinimum experience: {minimum_experience}")
    if live:
        return live
    skills = set(normalize_skills(profile.skills)); req = set(normalize_skills(required)); pref = set(normalize_skills(preferred))
    matched = sorted(skills & (req | pref)); missing = sorted(req - skills)
    skill_score = (len(skills & req) / max(len(req), 1)) * 70
    preferred_score = (len(skills & pref) / max(len(pref), 1)) * 15 if pref else 0
    exp_score = 15 if profile.experience >= minimum_experience else max(0, 15 * profile.experience / max(minimum_experience, 1))
    score = round(min(100, skill_score + preferred_score + exp_score))
    recommendation = "Strong Match" if score >= 75 else "Review" if score >= 45 else "Not Recommended"
    strengths = [f"Evidence of {s}" for s in matched[:4]] or ["No matching skills were confidently extracted"]
    gaps = [f"No evidence of {s} found in the resume" for s in missing[:4]]
    reasoning = f"Score is based on {len(matched)} matched skills and {profile.experience:g} years of extracted experience. This is a screening aid, not an automated hiring decision."
    return CandidateEvaluation(match_score=score, matched_skills=matched, missing_skills=missing, strengths=strengths, gaps=gaps, recommendation=recommendation, reasoning=reasoning)

def generate_email(candidate: dict, job: dict, template: str) -> tuple[str, str]:
    name = candidate.get("name", "there").split()[0]; title = job.get("title", "the role")
    subjects = {"Screening invitation": f"Next step: {title} at TalentFlow", "Interview invitation": f"Interview invitation — {title}", "Interview reminder": f"Reminder: your {title} interview", "Missing information": "A quick update needed for your application", "Rejection": f"Update on your {title} application", "Offer communication": f"Offer update — {title}", "Follow-up": f"Following up on your {title} application"}
    bodies = {
        "Screening invitation": f"Hi {name},\n\nThanks for your interest in the {title} role. Based on your application, we’d like to invite you to a short screening conversation. Please reply with a few times that work for you this week.\n\nBest,\nTalentFlow Hiring Team",
        "Interview invitation": f"Hi {name},\n\nWe’re pleased to invite you to interview for the {title} role. Please use the scheduling link or reply with your availability.\n\nBest,\nTalentFlow Hiring Team",
        "Interview reminder": f"Hi {name},\n\nA friendly reminder about your upcoming interview for {title}. Please let us know if you need to reschedule.\n\nBest,\nTalentFlow Hiring Team",
        "Missing information": f"Hi {name},\n\nTo continue with your application for {title}, could you please share the requested information at your earliest convenience?\n\nBest,\nTalentFlow Hiring Team",
        "Rejection": f"Hi {name},\n\nThank you for the time you invested in the {title} process. We’ve decided to move forward with candidates whose experience is more closely aligned with our current needs. We appreciate your interest and wish you well.\n\nBest,\nTalentFlow Hiring Team",
        "Offer communication": f"Hi {name},\n\nWe’re excited to share that we’d like to move forward with an offer for the {title} role. Our team will send the details shortly.\n\nBest,\nTalentFlow Hiring Team",
        "Follow-up": f"Hi {name},\n\nWe wanted to share a quick update on your application for {title}. Our team is reviewing the next steps and will be in touch soon.\n\nBest,\nTalentFlow Hiring Team"}
    return subjects[template], bodies[template]

def build_report(candidates: list[dict], attention: list[dict]) -> str:
    recs = Counter(c["recommendation"] for c in candidates); stages = Counter(c["stage"] for c in candidates)
    top_skills = Counter(s for c in candidates for s in c["skills"].split(", ") if s).most_common(5)
    return f"""## Hiring Drive Summary\n\n**Candidates screened:** {len(candidates)}  
**Strong matches:** {recs['Strong Match']} · **Review:** {recs['Review']} · **Not recommended:** {recs['Not Recommended']}\n\n### Pipeline\nApplied: {stages['Applied']} · Screening: {stages['Screening']} · Shortlisted: {stages['Shortlisted']} · Test: {stages['Test']} · Interview: {stages['Interview']} · Offer: {stages['Offer']}\n\n### Operational issues\n{len(attention)} open actions require recruiter attention. Prioritize high-severity interview feedback and candidate-confirmation issues.\n\n### Top skills\n{', '.join(skill for skill, _ in top_skills) or 'No skills recorded'}\n\n### Recommended next actions\n1. Close high-severity feedback gaps today.\n2. Schedule shortlisted candidates without a slot.\n3. Send a personalized update to candidates waiting for a next step.\n"""
