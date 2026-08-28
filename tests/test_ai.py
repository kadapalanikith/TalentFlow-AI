from app.models.schemas import CandidateProfile
from app.services.ai import evaluate_candidate, extract_profile, generate_email
def test_scoring_prefers_required_skills():
    p=CandidateProfile(name='Demo',skills=['Python','SQL','Data Analysis'],experience=2)
    assert evaluate_candidate(p,['Python','SQL','Data Analysis'],[],1).match_score >= 80
def test_profile_does_not_invent_email():
    assert extract_profile('Jamie Doe\nPython developer with 2 years experience').email == ''
def test_email_is_personalized():
    subject, body=generate_email({'name':'Avery'}, {'title':'Analyst'}, 'Screening invitation')
    assert 'Avery' in body and 'Analyst' in subject
