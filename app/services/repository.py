from __future__ import annotations
import sqlite3, json
from pathlib import Path
from datetime import datetime, timedelta
from app.models.schemas import AttentionItem

DB = Path("talentflow.db")
def conn():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c
def now(): return datetime.now().strftime("%Y-%m-%d %H:%M")
def init_db():
    c=conn(); c.executescript('''CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, title TEXT, description TEXT, required_skills TEXT, preferred_skills TEXT, min_experience REAL, education TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY, name TEXT, email TEXT, phone TEXT, education TEXT, experience REAL, skills TEXT, projects TEXT, summary TEXT, source TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS candidate_evaluations(id INTEGER PRIMARY KEY, candidate_id INTEGER, job_id INTEGER, match_score INTEGER, matched_skills TEXT, missing_skills TEXT, strengths TEXT, gaps TEXT, recommendation TEXT, reasoning TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, candidate_id INTEGER, job_id INTEGER, stage TEXT, next_action TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS interviews(id INTEGER PRIMARY KEY, candidate_id INTEGER, scheduled_at TEXT, status TEXT, interviewer TEXT, feedback_status TEXT);
CREATE TABLE IF NOT EXISTS communications(id INTEGER PRIMARY KEY, candidate_id INTEGER, type TEXT, subject TEXT, body TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS attention_items(id INTEGER PRIMARY KEY, candidate_id INTEGER, severity TEXT, issue TEXT, recommended_action TEXT, resolved INTEGER DEFAULT 0, created_at TEXT);'''); c.commit(); c.close()
def rows(sql, params=()):
    c=conn(); result=[dict(r) for r in c.execute(sql, params).fetchall()]; c.close(); return result
def one(sql, params=()):
    r=rows(sql,params); return r[0] if r else None
def execute(sql, params=()):
    c=conn(); c.execute(sql,params); c.commit(); c.close()
def get_job(): return one("SELECT * FROM jobs ORDER BY id DESC LIMIT 1")
def save_job(data):
    execute("INSERT INTO jobs(title,description,required_skills,preferred_skills,min_experience,education,created_at) VALUES(?,?,?,?,?,?,?)", (data['title'],data['description'],data['required_skills'],data['preferred_skills'],data['min_experience'],data['education'],now()))
def candidates():
 return rows('''SELECT c.*, e.match_score,e.matched_skills,e.missing_skills,e.strengths,e.gaps,e.recommendation,e.reasoning,a.stage,a.next_action,i.status interview_status,i.feedback_status FROM candidates c JOIN candidate_evaluations e ON e.candidate_id=c.id JOIN applications a ON a.candidate_id=c.id LEFT JOIN interviews i ON i.candidate_id=c.id ORDER BY e.match_score DESC''')
def candidate(cid): return one("SELECT * FROM candidates WHERE id=?",(cid,))
def candidate_full(cid):
 return one('''SELECT c.*,e.match_score,e.matched_skills,e.missing_skills,e.strengths,e.gaps,e.recommendation,e.reasoning,a.stage,a.next_action,i.scheduled_at,i.status interview_status,i.interviewer,i.feedback_status FROM candidates c JOIN candidate_evaluations e ON e.candidate_id=c.id JOIN applications a ON a.candidate_id=c.id LEFT JOIN interviews i ON i.candidate_id=c.id WHERE c.id=?''',(cid,))
def communications(cid): return rows("SELECT * FROM communications WHERE candidate_id=? ORDER BY id DESC",(cid,))
def attention(): return rows("SELECT a.*,c.name FROM attention_items a JOIN candidates c ON c.id=a.candidate_id WHERE a.resolved=0 ORDER BY CASE severity WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END")
def update_stage(cid, stage): execute("UPDATE applications SET stage=?,updated_at=? WHERE candidate_id=?",(stage,now(),cid)); refresh_attention()
def log_email(cid, typ, subject, body, status): execute("INSERT INTO communications(candidate_id,type,subject,body,status,created_at) VALUES(?,?,?,?,?,?)",(cid,typ,subject,body,status,now()))
def resolve_attention(aid): execute("UPDATE attention_items SET resolved=1 WHERE id=?",(aid,))
def add_candidate(profile, evaluation, job_id, stage="Applied", next_action="Review application"):
    if profile.email and one("SELECT id FROM candidates WHERE email=?",(profile.email,)): raise ValueError("A candidate with this email already exists.")
    c=conn(); cur=c.execute("INSERT INTO candidates(name,email,phone,education,experience,skills,projects,summary,source,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(profile.name,profile.email,profile.phone,"; ".join(profile.education),profile.experience,", ".join(profile.skills),"; ".join(profile.projects),profile.summary,"upload",now())); cid=cur.lastrowid
    c.execute("INSERT INTO candidate_evaluations(candidate_id,job_id,match_score,matched_skills,missing_skills,strengths,gaps,recommendation,reasoning,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(cid,job_id,evaluation.match_score,", ".join(evaluation.matched_skills),", ".join(evaluation.missing_skills),"; ".join(evaluation.strengths),"; ".join(evaluation.gaps),evaluation.recommendation,evaluation.reasoning,now()))
    c.execute("INSERT INTO applications(candidate_id,job_id,stage,next_action,updated_at) VALUES(?,?,?,?,?)",(cid,job_id,stage,next_action,now()));c.commit();c.close(); return cid
def refresh_attention():
    execute("DELETE FROM attention_items WHERE resolved=0",())
    for c in candidates():
        issue=None; action=None; sev="medium"
        if c['stage']=="Shortlisted" and not c['interview_status']: issue,action,sev="Shortlisted candidate has no interview slot","Schedule an interview","high"
        elif c['stage']=="Interview" and c['interview_status']=="Scheduled" and c['feedback_status'] in ("Pending",None): issue,action,sev="Interview is missing interviewer feedback","Request feedback from interviewer","high"
        elif c['stage'] in ("Applied","Screening") and not any(x for x in communications(c['id'])): issue,action,sev="Candidate has not received a response","Send a personalized status update","low"
        elif c['stage']=="Offer": issue,action,sev="Offer candidate has pending action","Confirm offer status and follow up","medium"
        if issue: execute("INSERT INTO attention_items(candidate_id,severity,issue,recommended_action,created_at) VALUES(?,?,?,?,?)",(c['id'],sev,issue,action,now()))
def load_demo():
    if get_job(): return
    save_job({'title':'Data & AI Analyst','description':'Own analytics workflows and practical AI automation for a fast-moving talent team.','required_skills':'Python, SQL, Data Analysis, Communication','preferred_skills':'Streamlit, Tableau, AWS, Machine Learning','min_experience':1,'education':'Bachelor degree or equivalent practical experience'})
    job=get_job(); samples=[
('Aarav Mehta','aarav.demo@example.com',3,'Python, SQL, Data Analysis, Tableau, AWS','Interview','Prepare interview panel'),('Zoya Khan','zoya.demo@example.com',2,'Python, SQL, Data Analysis, Streamlit','Shortlisted','Schedule technical interview'),('Rohan Iyer','rohan.demo@example.com',4,'Python, SQL, Machine Learning, AWS, Communication','Interview','Await interview feedback'),('Maya Patel','maya.demo@example.com',1,'SQL, Data Analysis, Excel, Communication','Screening','Invite to screening'),('Dev Shah','dev.demo@example.com',2,'Python, React, JavaScript, Docker','Applied','Review transferable skills'),('Isha Rao','isha.demo@example.com',3,'Python, SQL, Tableau, Communication','Offer','Confirm offer acceptance'),('Kabir Singh','kabir.demo@example.com',0,'Excel, Communication','Applied','Send polite update'),('Ananya Das','ananya.demo@example.com',2,'Python, SQL, Data Analysis, AWS','Test','Review assessment result'),('Vikram Nair','vikram.demo@example.com',5,'Java, Kubernetes, AWS, Docker','Screening','Discuss data experience'),('Sara Ali','sara.demo@example.com',1,'Python, SQL, Streamlit, Data Analysis','Shortlisted','Book recruiter call')]
    from app.models.schemas import CandidateProfile
    from app.services.ai import evaluate_candidate
    for name,email,exp,skills,stage,next_action in samples:
        p=CandidateProfile(name=name,email=email,experience=exp,skills=skills.split(', '),education=['Synthetic demo profile — B.Tech'],summary='Synthetic demo candidate.'); e=evaluate_candidate(p,job['required_skills'].split(', '),job['preferred_skills'].split(', '),job['min_experience']); add_candidate(p,e,job['id'],stage,next_action)
    c=conn(); ids={r['name']:r['id'] for r in c.execute('SELECT id,name FROM candidates')}; c.execute("INSERT INTO interviews(candidate_id,scheduled_at,status,interviewer,feedback_status) VALUES(?,?,?,?,?)",(ids['Aarav Mehta'],'2026-08-30 10:00','Scheduled','Priya Sharma','Pending'));c.execute("INSERT INTO interviews(candidate_id,scheduled_at,status,interviewer,feedback_status) VALUES(?,?,?,?,?)",(ids['Rohan Iyer'],'2026-08-27 14:00','Completed','Rahul Verma','Pending'));c.commit();c.close(); refresh_attention()
