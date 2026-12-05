"""Local, deterministic graph-assisted retrieval. No inference of clinical rules."""
import json, re, math, hashlib
from pathlib import Path
from collections import Counter, defaultdict
import networkx as nx

ENGINE_VERSION = '0.1.2'

STOP=set('the a an of and or in to for with is are be should may can what when how do does about patients patient cancer dental oral recommendations recommendation please me tell from on at by as it this that during'.split())
ALIASES={'anc':['neutrophil','neutropenia'],'hsct':['hct','transplantation'],'hct':['hsct','transplantation'],'radiotherapy':['radiation'],'rt':['radiation'],'dry':['xerostomia','hyposalivation'],'mouthwash':['rinse'],'platelets':['platelet','thrombocytopenia'],'brushing':['brush','toothbrush'],'children':['pediatric','paediatric'],'chemo':['chemotherapy'],'chx':['chlorhexidine']}
# Lexical variants only: these do not encode clinical recommendations.
WORD_FORMS = {word: canonical for canonical, words in {
    'brush': ['brush', 'brushing', 'brushes', 'brushed', 'toothbrush', 'toothbrushes', 'toothbrushing'],
    'floss': ['floss', 'flossing', 'flossed', 'flosses'],
}.items() for word in words}
STOP.update('my your their our child could would advice need want know use using explain'.split())

def tokens(text):
    return [WORD_FORMS.get(t, t) for t in re.findall(r'[a-z0-9]+',text.lower()) if t not in STOP and len(t)>1]

def load_dataset(path=None):
    return json.loads(Path(path or Path(__file__).parent/'data/guideline_recommendations.json').read_text())

class EvidenceEngine:
    def __init__(self,data):
        self.data=data; self.records={r['record_id']:r for r in data['records']}
        self.issues={i['issue_id']:i for i in data['recommendations_that_appear_inconsistent_within_a_guideline']}
        self.graph=nx.Graph(); self.tf={}; self.df=Counter(); self.length={}
        for rid,r in self.records.items():
            self.graph.add_node(rid,kind='recommendation',label=rid)
            sid=r['source_id'];self.graph.add_node(sid,kind='source',label=sid)
            self.graph.add_edge(sid,rid,relation='supports')
            for condition in r['oral_condition_or_risk_addressed'].split(', '):
                if condition=='not stated':continue
                cid='condition:'+condition.lower();self.graph.add_node(cid,kind='condition',label=condition)
                self.graph.add_edge(rid,cid,relation='addresses')
            context=r['cancer_therapy_treatment_phase_or_clinical_context']
            cid='context:'+hashlib.sha256(context.encode()).hexdigest()[:14]
            self.graph.add_node(cid,kind='context',label=context)
            self.graph.add_edge(rid,cid,relation='has_context')
            # Weight action twice. Do not index broad supporting paragraphs as primary evidence.
            text=' '.join([r['recommended_action']]*2+[r['section_heading'],context,r['oral_condition_or_risk_addressed'],r['patient_group']])
            self.tf[rid]=Counter(tokens(text));self.df.update(self.tf[rid].keys());self.length[rid]=sum(self.tf[rid].values())
        for iid,i in self.issues.items():
            self.graph.add_node(iid,kind='issue',label=i['title'])
            for rid in i['record_ids']:
                if rid in self.records:self.graph.add_edge(iid,rid,relation='potential_tension')
        self.avg=sum(self.length.values())/len(self.records)
        self.fingerprint=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

    def permitted(self,r,source_ids=(),pediatric_only=False,include_flagged=True,types=()):
        # Explicit pediatric source set; this is not a pediatric applicability classification.
        return (not source_ids or r['source_id'] in source_ids) and (not pediatric_only or r['source_id'] in {'S01','S03','S14'}) and (include_flagged or r['extraction_status']!='needs_human_review') and (not types or r['recommendation_type'] in types)

    def search(self,query,k=10,source_ids=(),pediatric_only=False,include_flagged=True,types=(),use_graph=True):
        query=query.strip()[:2000];base=set(tokens(query));expanded=set(base)
        for t in base:expanded.update(tokens(' '.join(ALIASES.get(t,[]))))
        allowed={rid for rid,r in self.records.items() if self.permitted(r,source_ids,pediatric_only,include_flagged,types)}
        scores={};coverage={}
        for rid in allowed:
            tf=self.tf[rid];score=0;matched=expanded & tf.keys()
            for t in matched:
                idf=math.log(1+(len(self.records)-self.df[t]+.5)/(self.df[t]+.5))
                score+=idf*tf[t]*2.5/(tf[t]+1.5*(.25+.75*self.length[rid]/self.avg))*(1 if t in base else .55)
            # Count lexical alternatives toward coverage. For basic hygiene questions,
            # a direct action match remains eligible despite conversational wording.
            groups=[{t} | set(tokens(' '.join(ALIASES.get(t,[])))) for t in base]
            covered=sum(bool(group & tf.keys()) for group in groups)
            hygiene=base & {'brush','floss'}
            direct=hygiene & set(tokens(self.records[rid]['recommended_action']))
            enough=covered>=min(2,max(1,math.ceil(len(base)/2))) or bool(direct)
            if score>0 and enough:scores[rid]=score;coverage[rid]=sorted(matched)
        if not scores:return {'query':query,'results':[],'issues':[],'related':[],'mode':'extractive','dataset_sha256':self.fingerprint,'engine_version':ENGINE_VERSION}
        seeds=sorted(scores,key=lambda rid:(-scores[rid],rid))[:5];boost=defaultdict(float);paths=defaultdict(list)
        if use_graph:
            for seed in seeds:
                for middle in self.graph.neighbors(seed):
                    kind=self.graph.nodes[middle]['kind']
                    if kind not in {'condition','issue'}:continue
                    for target in self.graph.neighbors(middle):
                        if target==seed or target not in scores:continue
                        boost[target]+=scores[seed]*(.12 if kind=='issue' else .03)
                        paths[target].append([seed,middle,target])
        ordered=sorted(scores,key=lambda rid:(-(scores[rid]+min(boost[rid],scores[rid]*.3)),rid))[:k]
        results=[{'record':self.records[rid],'lexical_score':round(scores[rid],4),'graph_boost':round(min(boost[rid],scores[rid]*.3),4),'matched_terms':coverage[rid],'graph_paths':paths[rid][:4]} for rid in ordered]
        issues=[i for i in self.issues.values() if set(i['record_ids'])&set(ordered)]
        related=[]
        for i in issues:
            for rid in i['record_ids']:
                if rid not in ordered and rid in allowed and len(related)<12 and rid not in [r['record_id'] for r in related]:related.append(self.records[rid])
        return {'query':query,'results':results,'issues':issues,'related':related,'mode':'extractive','dataset_sha256':self.fingerprint,'filters':{'source_ids':list(source_ids),'pediatric_only':pediatric_only,'include_flagged':include_flagged,'types':list(types),'use_graph':use_graph},'engine_version':ENGINE_VERSION}

    def subgraph_dot(self,rid):
        nodes={rid};nodes.update(self.graph.neighbors(rid))
        for n in list(nodes):
            if self.graph.nodes[n]['kind']=='issue':nodes.update(list(self.graph.neighbors(n))[:5])
        lines=['graph Evidence { rankdir=LR; node [fontname="Arial", style=filled, fillcolor="#eaf2f8"];']
        for n in sorted(nodes):
            d=self.graph.nodes[n];label=d['label'];label=label[:100]+'…' if len(label)>100 else label
            lines.append(f'{json.dumps(n)} [label={json.dumps(label)}, shape={"box" if d["kind"]=="recommendation" else "ellipse"}];')
        for a,b,d in self.graph.subgraph(nodes).edges(data=True):lines.append(f'{json.dumps(a)} -- {json.dumps(b)} [label={json.dumps(d["relation"])}];')
        return '\n'.join(lines+['}'])

def answer_markdown(packet):
    if not packet['results']:return 'No sufficiently matching evidence was retrieved from the selected sources. Try a specific condition, intervention or laboratory term. This does not establish that the guidelines contain no relevant recommendation.'
    lines=['### Source-based extractive answer','Each item is an extracted recommendation, not a reconciled clinical rule.']
    for hit in packet['results'][:6]:
        r=hit['record'];lines.extend(['',f"**[{r['record_id']}] {r['source_id']} · PDF p. {r['page_number']['pdf_page']}**",r['recommended_action'],f"Population: {r['patient_group']}. Review status: {r['extraction_status']}."])
    if packet['issues']:
        lines+=['','### Linked within-guideline tensions']
        for i in packet['issues']:lines += [f"- **{i['issue_id']}: {i['title']}** — {i['explanation']}"]
    return '\n'.join(lines)
