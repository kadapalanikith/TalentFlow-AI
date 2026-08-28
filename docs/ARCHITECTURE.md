# TalentFlow AI Architecture

```text
Resume PDFs / Demo data
        ↓
PDF parser → Resume extraction chain → CandidateProfile
        ↓                              ↓
Job configuration → JD matching chain → CandidateEvaluation
        ↓
SQLite operational model
  ├─ pipeline and candidate detail
  ├─ interview and feedback tracking
  ├─ attention rules and priority queue
  ├─ communication history / email drafts
  └─ recruiter / founder report
```

## Boundaries

- **UI (`app.py`)**: Streamlit views and user interactions only.
- **AI service (`app/services/ai.py`)**: reusable extraction, matching, email, and reporting functions. It uses LangChain `ChatMistralAI.with_structured_output()` when `MISTRAL_API_KEY` is configured; deterministic Pydantic-validated fallbacks make offline demonstration reliable.
- **Repository (`app/services/repository.py`)**: all SQLite persistence, sample data, pipeline updates, and attention-rule evaluation.
- **Models (`app/models/schemas.py`)**: structured contracts shared by chains and persistence.
- **Automation (`n8n/`)**: a portable webhook-led workflow example. In production, a small authenticated API adapter exposes repository actions to n8n.

## Attention rule examples

| Trigger | Severity | Recommended action |
|---|---|---|
| Shortlisted candidate has no interview | High | Schedule interview |
| Scheduled/completed interview has pending feedback | High | Request interviewer feedback |
| Applied/screening candidate has no communication | Low | Send personalized update |
| Candidate is at offer stage | Medium | Confirm offer status |

## Responsible AI

Scores are a transparent screening aid. The system presents extracted facts separately from interpretation, never invents missing resume information in fallback mode, and requires human review for every employment decision.
