# TalentFlow AI

TalentFlow AI is an operational copilot for high-volume hiring drives—not merely a resume scorer. It helps talent teams screen candidates, move stages, surface bottlenecks, draft candidate communication, and report progress.

## Features

- A polished, local Streamlit control room with pipeline metrics and **Attention Required** alerts.
- PDF batch processing, structured fact extraction, transparent candidate-to-JD scoring, and duplicate handling.
- Candidate detail, stage tracking, interview/feedback visibility, email drafting/logging, CSV/XLSX export, and hiring-drive report.
- Ten clearly labelled synthetic demo candidates, so the entire product works without credentials.
- Optional Mistral configuration through environment variables. The deterministic fallback stays available if a live provider is not configured.
- `n8n/talentflow_workflow.json` is an importable starting workflow: webhook → application processing → follow-up check → attention item.

## Architecture

`Streamlit UI → repository/data API → SQLite` provides the operational state. `app/services/ai.py` contains reusable resume extraction, job matching, email, and report chains. The fallback implementations use Pydantic schemas and remain conservative: they distinguish extracted content from screening interpretation and never invent resume facts. The included LangChain/Mistral dependencies make it straightforward to replace these fallbacks with a configured `ChatMistralAI` structured-output chain in production.

SQLite tables: `jobs`, `candidates`, `candidate_evaluations`, `applications`, `interviews`, `communications`, `attention_items`.

## Run locally

```powershell
cd 'D:\TalentFlow AI'
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

To use Mistral later, add `MISTRAL_API_KEY` to `.env`; never commit that file. Demo mode needs no key and is the recommended first run.

## n8n

In n8n, choose **Import from File**, select `n8n/talentflow_workflow.json`, then set `TALENTFLOW_API_URL` for a deployed API adapter. The JSON demonstrates the orchestration contract; Streamlit is the MVP UI and does not expose HTTP API routes itself. For production, place a FastAPI adapter in front of the repository methods and secure webhook access.

## Production considerations

Use authenticated users/roles, encrypted PII storage, retention policies, human review before decisions, audit logs, rate limiting, object storage for resumes, consent-aware email delivery, and an API service for n8n. AI scoring must assist recruiters—not make automated employment decisions.

## Loom demo flow (60–90 seconds)

1. Open **Control Room** and describe the actionable Attention Required panel.
2. Open **Candidates**, filter by score/stage, and export the live pipeline.
3. Open **Candidate Detail**, show extracted facts, the transparent score rationale, and move a candidate stage.
4. Open **Email Center**, generate/edit an interview invitation, then use **Send Test Email** (safe mock mode).
5. Open **Hiring Report** to demonstrate recruiter/founder-ready summary.
6. Finally use **Upload Resumes** to batch process real PDF resumes.

## Tests

```powershell
pytest -q
```
