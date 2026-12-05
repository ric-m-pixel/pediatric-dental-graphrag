from pathlib import Path
import json, io, hashlib
import pandas as pd
import streamlit as st
from engine import EvidenceEngine, load_dataset, answer_markdown, ENGINE_VERSION
from private_store import load_private_corpus, password_matches, auth_stamp

st.set_page_config(page_title='Oral Oncology Evidence Lab',page_icon='🔎',layout='wide')
st.markdown('''<style>.stApp{background:#f6f9fc}h1,h2,h3{color:#132c46}div[data-testid="stMetric"]{background:white;border:1px solid #dce5ed;padding:18px;border-radius:12px}blockquote{border-left:3px solid #168b83!important;background:#edf7f5;padding:12px!important}section[data-testid="stSidebar"]{background:#edf2f7}.stButton>button[kind="primary"]{background:#086f69;border-color:#086f69}</style>''',unsafe_allow_html=True)
# Fail closed before loading evidence, rendering navigation, or offering downloads.
try:
    app_password = st.secrets.get('APP_PASSWORD', '')
except FileNotFoundError:
    app_password = ''
if not isinstance(app_password, str) or len(app_password) < 16:
    st.title('Private Evidence Lab')
    st.info('Owner setup required: add the supplied private settings to Streamlit Secrets. Evidence stays locked until an access password is configured.')
    st.stop()
if st.session_state.get('authenticated_for') != auth_stamp(app_password):
    st.session_state.pop('packet', None)
    st.title('Private Evidence Lab')
    with st.form('private_login'):
        st.text_input('Research access password', type='password', key='login_password')
        login = st.form_submit_button('Unlock evidence')
    if login:
        entered = st.session_state.pop('login_password', '')
        if password_matches(entered, app_password):
            st.session_state['authenticated_for'] = auth_stamp(app_password)
            st.rerun()
        else:
            st.error('Incorrect access password.')
    st.stop()
if st.sidebar.button('Lock session'):
    st.session_state.clear()
    st.rerun()

@st.cache_resource(max_entries=4)
def engine_from_bytes(raw, engine_version):return EvidenceEngine(json.loads(raw))
with st.sidebar:
    st.title('Evidence Lab')
    st.caption('PEDIATRIC ORAL ONCOLOGY')
    page=st.radio('Workspace',['Ask the evidence','Evidence library','Inconsistencies','Methods & export'])
    st.divider()
    st.caption(f'Retrieval engine · {ENGINE_VERSION}')
    st.write('Source wording and qualifiers remain visible. No external clinical recommendations or language model are used.')
    uploaded=st.file_uploader('Load extraction JSON',type=['json'],help='Processed in this app session. Use the extraction file from this project.')
path=Path(__file__).parent/'data/guideline_recommendations.json'
if uploaded:
    raw=uploaded.getvalue()
    st.sidebar.caption('Session upload active')
elif 'knowledge_base' in st.secrets:
    try:
        raw=load_private_corpus(st.secrets['knowledge_base'])
    except ValueError as ex:
        st.error(str(ex));st.stop()
    st.sidebar.success('Private knowledge base loaded automatically')
elif path.exists():
    raw=path.read_bytes()
else:
    st.info('Owner setup required: the private knowledge base file is missing.')
    st.stop()
try:
    if len(raw)>20_000_000:raise ValueError('File must be under 20 MB.')
    e=engine_from_bytes(raw, ENGINE_VERSION)
except (ValueError,KeyError,TypeError) as ex:
    st.error('The extraction JSON is invalid or incompatible. Load the original project extraction file.');st.stop()
st.title('Oral Oncology Evidence Lab')
st.caption('Trace every answer to its guideline. Explore the evidence without merging its uncertainties.')
a,b,c,d=st.columns(4)
a.metric('Recommendation records',len(e.records));b.metric('Source documents',len(e.data['source_manifest']));c.metric('Review flags',sum(r['extraction_status']=='needs_human_review' for r in e.records.values()));d.metric('Potential tensions',len(e.issues))
st.caption('Extractive prototype · source-based results · not a validated clinical decision system')

def record_panel(r):
    st.markdown(f"**{r['record_id']} · {r['guideline_title']} ({r['publication_year']})**")
    st.caption(f"PDF page {r['page_number']['pdf_page']} · Printed page {r['page_number']['printed_page']} · {r['section_heading']}")
    st.write(r['recommended_action'])
    st.write('**Source population:** '+r['patient_group']+' | **Age:** '+r['age_range'])
    st.write('**Clinical context:** '+r['cancer_therapy_treatment_phase_or_clinical_context'])
    if r['extraction_status']=='needs_human_review':st.warning(r['ambiguity_or_extraction_note'])
    st.markdown('**Exact supporting passage**');st.text(r['exact_supporting_passage'])
    with st.expander('Timing, thresholds, strength and complete record'):
        st.json(r)

if page=='Ask the evidence':
    with st.form('query_form'):
        query=st.text_input('Research question',placeholder='e.g. What do the guidelines state about platelet counts before dental procedures?')
        cols=st.columns(3)
        pediatric=cols[0].checkbox('Pediatric-focused sources only',value=True,help='Restricts to S01, S03 and S14. This is a source filter, not an automated judgment of applicability.')
        flagged=cols[1].checkbox('Include records requiring review',value=True)
        graph=cols[2].checkbox('Use graph connections',value=True)
        k=st.slider('Evidence records to retrieve',5,25,10)
        submitted=st.form_submit_button('Retrieve evidence',type='primary')
    st.caption('Try: chlorhexidine mucositis · platelet count extraction · fluoride · orthodontic timing · CAR T cytopenia')
    if submitted:
        st.session_state['packet']=e.search(query,k,pediatric_only=pediatric,include_flagged=flagged,use_graph=graph)
    packet=st.session_state.get('packet')
    if packet and packet.get('engine_version') != ENGINE_VERSION:
        st.session_state.pop('packet', None)
        packet=None
        st.info('The search engine has updated. Please submit your question again.')
    if packet and packet.get('dataset_sha256')==e.fingerprint:
        st.markdown(answer_markdown(packet))
        st.caption('The short answer reproduces extracted action statements. Exact PDF passages and complete qualifiers follow below. Ranking scores indicate retrieval relevance, not certainty.')
        evidence,network,related=st.tabs(['Source evidence','Graph & retrieval trace','Linked tension context'])
        with evidence:
            for hit in packet['results']:
                r=hit['record']
                with st.expander(f"{r['record_id']} · {r['recommended_action'][:110]}"):
                    record_panel(r)
        with network:
            if packet['results']:
                rid=st.selectbox('Inspect a record',[h['record']['record_id'] for h in packet['results']])
                st.graphviz_chart(e.subgraph_dot(rid),width='stretch')
                hit=next(h for h in packet['results'] if h['record']['record_id']==rid)
                st.json({k:v for k,v in hit.items() if k!='record'})
                st.caption('Connections express provenance, shared labels or flagged tensions. They are not causal or diagnostic relationships.')
        with related:
            for issue in packet['issues']:
                st.subheader(issue['title']);st.write(issue['explanation'])
                st.caption('All referenced record IDs: '+', '.join(issue['record_ids']))
            for r in packet['related']:
                with st.expander('Related context: '+r['record_id']):record_panel(r)
            if not packet['issues']:st.info('No pre-flagged within-guideline tension was linked to these retrieved records. This does not prove consistency.')
        st.download_button('Download this evidence packet',json.dumps(packet,ensure_ascii=False,indent=2),'evidence_packet.json','application/json')
        st.download_button('Download extractive answer',answer_markdown(packet),'extractive_answer.md','text/markdown')
elif page=='Evidence library':
    sources=st.multiselect('Source documents',[m['source_id'] for m in e.data['source_manifest']],format_func=lambda s:next(m['file'] for m in e.data['source_manifest'] if m['source_id']==s))
    search=st.text_input('Filter action statements')
    review=st.checkbox('Only records requiring review')
    rows=[r for r in e.records.values() if (not sources or r['source_id'] in sources) and search.lower() in r['recommended_action'].lower() and (not review or r['extraction_status']=='needs_human_review')]
    st.write(f'{len(rows)} matching records')
    st.dataframe(pd.DataFrame([{k:r[k] for k in ['record_id','source_id','recommendation_type','recommended_action','extraction_status']} for r in rows]),hide_index=True,width='stretch')
    if rows:record_panel(e.records[st.selectbox('Open complete record',[r['record_id'] for r in rows])])
elif page=='Inconsistencies':
    st.header('Within-guideline tensions')
    st.write('These are extraction findings for adjudication. Conditional exceptions and differences in indication must not be counted automatically as confirmed contradictions.')
    for issue in e.issues.values():
        with st.expander(f"{issue['issue_id']} · {issue['source_id']} · {issue['title']}"):
            st.caption(issue['classification']);st.write(issue['explanation'])
            for rid in issue['record_ids']:
                if rid in e.records:
                    r=e.records[rid];st.write(f"**{rid} · PDF p. {r['page_number']['pdf_page']}**");st.write(r['recommended_action'])
            st.json(issue)
    st.download_button('Export inconsistency findings',json.dumps(list(e.issues.values()),ensure_ascii=False,indent=2),'inconsistency_findings.json','application/json')
else:
    st.header('Methods & reproducibility')
    st.write('This version is a graph-assisted extractive retrieval baseline. It does not yet use an LLM, vector embeddings, Neo4j, or an automatic clinical reasoning system.')
    st.markdown('''1. Read the supplied extraction JSON; preserve every source record and qualifier.
2. Build a property graph linking recommendations, source documents, condition labels, clinical-context labels and flagged tensions.
3. Retrieve candidate records with BM25-style lexical ranking and a small declared alias dictionary.
4. Traverse recommendation–condition/issue–recommendation connections to rerank lexically relevant evidence. Related tension records are shown separately, subject to the same filters.
5. Compose extractive answers from stored action statements, with full supporting passages and identifiers available for inspection.
6. Abstain when no candidate passes the lexical matching rule. This rule is heuristic and not a validated relevance threshold.''')
    st.info('The 11 potential tensions are corpus/extraction findings. They are not evidence of model accuracy. Retrieval performance requires an independently adjudicated question set, relevance labels and comparison with the graph-disabled baseline.')
    st.write(f'Graph: {e.graph.number_of_nodes()} nodes and {e.graph.number_of_edges()} edges.')
    st.code(e.fingerprint,language=None)
    st.write('No questions or results are written to a server database. Downloads preserve query, filters, scores, graph paths and dataset fingerprint. The corpus is loaded from private deployment settings into server memory after password authentication. Lock the session when finished. Downloaded exports contain research evidence.')
    st.download_button('Export graph nodes and edges',json.dumps({'nodes':[{'id':n,**d} for n,d in e.graph.nodes(data=True)],'edges':[{'source':a,'target':b,**d} for a,b,d in e.graph.edges(data=True)]},ensure_ascii=False),'evidence_graph.json','application/json')
    st.download_button('Download source manifest',json.dumps(e.data['source_manifest'],ensure_ascii=False,indent=2),'source_manifest.json','application/json')
    with st.expander('Extraction limitations and unreadable sections'):st.json(e.data['sections_that_could_not_be_read_or_searched'])
