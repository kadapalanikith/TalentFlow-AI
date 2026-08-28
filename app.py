import streamlit as st, pandas as pd, io
from pypdf import PdfReader
from dotenv import load_dotenv
from app.services import repository as repo
from app.services.ai import extract_profile,evaluate_candidate,generate_email,build_report

load_dotenv()

st.set_page_config(page_title='TalentFlow AI',page_icon='✦',layout='wide')
st.markdown('''<style>.stApp{background:#f7f8fc;color:#172033}.block-container{padding-top:1.7rem}.metric-card{background:white;border:1px solid #e7eaf1;border-radius:14px;padding:1rem}.badge{padding:3px 9px;border-radius:99px;font-size:12px;font-weight:600;background:#eef2ff;color:#4338ca}.attention{background:#fff;border-left:4px solid #ef4444;border-radius:8px;padding:10px;margin-bottom:8px}</style>''',unsafe_allow_html=True)
repo.init_db(); repo.load_demo()
job=repo.get_job(); all_candidates=repo.candidates(); open_attention=repo.attention()
with st.sidebar:
 st.title('✦ TALENTFLOW'); st.caption('AI hiring-drive copilot'); page=st.radio('Workspace',['Control Room','Candidates','Candidate Detail','Email Center','Hiring Report','Configure Drive','Upload Resumes']); st.divider(); st.success('● Demo mode active'); st.caption('All sample people are synthetic.')
def render_metrics():
 stages=[c['stage'] for c in all_candidates]; cols=st.columns(5)
 for col,label,value in zip(cols,['Total candidates','Shortlisted','Interviews','Offers','Pending actions'],[len(all_candidates),stages.count('Shortlisted'),stages.count('Interview'),stages.count('Offer'),len(open_attention)]): col.metric(label,value)
if page=='Control Room':
 st.title('Hiring drive control room'); st.caption(f"{job['title']} · continuously answering what the team needs to do next."); render_metrics(); st.subheader('Attention required')
 if open_attention:
  for item in open_attention:
   icon={'high':'🔴','medium':'🟠','low':'🟡'}[item['severity']]; a,b=st.columns([8,1]); a.markdown(f"<div class='attention'>{icon} <b>{item['name']}</b> — {item['issue']}<br/><small>Next: {item['recommended_action']}</small></div>",unsafe_allow_html=True); 
   if b.button('Resolve',key=f"r{item['id']}"): repo.resolve_attention(item['id']);st.rerun()
 else: st.success('No open operational issues.')
 st.subheader('Pipeline'); pipeline=pd.DataFrame(all_candidates).groupby('stage').size().reindex(['Applied','Screening','Shortlisted','Test','Interview','Offer','Rejected'],fill_value=0); st.bar_chart(pipeline)
 st.subheader('Priority queue'); st.dataframe(pd.DataFrame(all_candidates)[['name','match_score','recommendation','stage','next_action']].head(8),hide_index=True,use_container_width=True)
elif page=='Candidates':
 st.title('Candidate pipeline'); render_metrics(); df=pd.DataFrame(all_candidates); col1,col2,col3=st.columns(3); score=col1.slider('Minimum match score',0,100,0); rec=col2.multiselect('Recommendation',['Strong Match','Review','Not Recommended']); stage=col3.multiselect('Stage',['Applied','Screening','Shortlisted','Test','Interview','Offer','Rejected']); filtered=df[df.match_score>=score];
 if rec: filtered=filtered[filtered.recommendation.isin(rec)]
 if stage: filtered=filtered[filtered.stage.isin(stage)]
 st.dataframe(filtered[['name','email','match_score','recommendation','skills','stage','interview_status','feedback_status','next_action']],hide_index=True,use_container_width=True,column_config={'match_score':st.column_config.ProgressColumn('Match score',min_value=0,max_value=100)})
 st.download_button('Export CSV',filtered.to_csv(index=False).encode(),file_name='talentflow_candidates.csv',mime='text/csv')
 buf=io.BytesIO(); filtered.to_excel(buf,index=False); st.download_button('Export Excel',buf.getvalue(),file_name='talentflow_candidates.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
elif page=='Candidate Detail':
 st.title('Candidate detail'); lookup={f"{c['name']} · {c['match_score']}%":c['id'] for c in all_candidates}; choice=st.selectbox('Select candidate',lookup); c=repo.candidate_full(lookup[choice]);
 left,right=st.columns([2,1]); left.subheader(c['name']); left.caption(f"{c['email']} · {c['phone'] or 'No phone extracted'}"); left.write(c['summary']); left.markdown(f"**Education:** {c['education'] or 'Not extracted'}  \n**Experience:** {c['experience']} years (extracted)  \n**Skills:** {c['skills']}"); right.metric('AI match score',f"{c['match_score']}%"); right.markdown(f"<span class='badge'>{c['recommendation']}</span>",unsafe_allow_html=True)
 st.divider(); x,y=st.columns(2); x.markdown('**Matched skills**\n\n'+(c['matched_skills'] or 'None')); y.markdown('**Skill gaps**\n\n'+(c['missing_skills'] or 'None'))
 st.markdown('**Strengths**\n\n'+c['strengths']); st.markdown('**Screening rationale**\n\n'+c['reasoning']);
 newstage=st.selectbox('Hiring stage',['Applied','Screening','Shortlisted','Test','Interview','Offer','Rejected'],index=['Applied','Screening','Shortlisted','Test','Interview','Offer','Rejected'].index(c['stage']));
 if st.button('Update stage'): repo.update_stage(c['id'],newstage);st.success('Stage updated.');st.rerun()
 st.subheader('Interview'); st.write(f"{c['interview_status'] or 'No interview scheduled'} · {c['scheduled_at'] or ''} · Feedback: {c['feedback_status'] or '—'}")
 st.subheader('Communication history'); history=repo.communications(c['id']); st.dataframe(pd.DataFrame(history)[['type','subject','status','created_at']] if history else pd.DataFrame({'Status':['No communications yet']}),hide_index=True,use_container_width=True)
elif page=='Email Center':
 st.title('Personalized email center'); st.info('Emails are generated and logged locally. “Send Test Email” is a safe mock operation unless email integration is configured.'); lookup={c['name']:c for c in all_candidates}; selected=st.selectbox('Candidate',lookup); typ=st.selectbox('Template',['Screening invitation','Interview invitation','Interview reminder','Missing information','Rejection','Offer communication','Follow-up']); subj,body=generate_email(lookup[selected],job,typ); subject=st.text_input('Subject',subj); body=st.text_area('Preview / edit',body,height=260); a,b=st.columns(2)
 if a.button('Generate Email'): st.success('Personalized draft refreshed.')
 if b.button('Send Test Email'): repo.log_email(lookup[selected]['id'],typ,subject,body,'Test sent (mock)');st.success('Test email logged in safe demo mode.')
elif page=='Hiring Report':
 st.title('Hiring drive report'); report=build_report(all_candidates,open_attention); st.markdown(report); st.download_button('Download report (Markdown)',report.encode(),file_name='hiring_drive_report.md')
elif page=='Configure Drive':
 st.title('Configure hiring drive');
 with st.form('job'):
  title=st.text_input('Job title',job['title']); desc=st.text_area('Job description',job['description']); required=st.text_input('Required skills',job['required_skills']); preferred=st.text_input('Preferred skills',job['preferred_skills']); exp=st.number_input('Minimum experience',0.0,20.0,float(job['min_experience'])); edu=st.text_input('Education requirements',job['education']); submit=st.form_submit_button('Create updated drive')
  if submit: repo.save_job({'title':title,'description':desc,'required_skills':required,'preferred_skills':preferred,'min_experience':exp,'education':edu});st.success('New hiring drive created.');st.rerun()
else:
 st.title('Upload & screen resumes'); st.caption('PDF only. Invalid files are isolated so one bad resume never stops the batch.'); uploads=st.file_uploader('Upload resume PDFs',type=['pdf'],accept_multiple_files=True)
 if st.button('Process resumes',disabled=not uploads):
  good=0; errors=[]
  for upload in uploads:
   try:
    reader=PdfReader(upload); text='\n'.join(p.extract_text() or '' for p in reader.pages)
    if len(text.strip())<30: raise ValueError('PDF contains no extractable text')
    p=extract_profile(text); e=evaluate_candidate(p,job['required_skills'].split(','),job['preferred_skills'].split(','),job['min_experience']); repo.add_candidate(p,e,job['id']);good+=1
   except Exception as exc: errors.append(f"{upload.name}: {exc}")
  repo.refresh_attention(); st.success(f'Processed {good} resume(s).')
  if errors: st.warning('Skipped files:\n\n'+'\n'.join(errors))
