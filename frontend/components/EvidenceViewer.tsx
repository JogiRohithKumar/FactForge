type Citation={url:string;quote:string;stance:string;model_score:number;integrity_valid:boolean;scope_flags?:string[];source_profile?:{credibility?:string}};
type Assessment={verdict?:string;candidate_verdict?:string;reason?:string;citations?:Citation[];components?:Assessment[];claim?:string};
type Result={search_status?:string;assessment?:Assessment;records?:{url:string;status:string;excerpt?:string}[]};
function safeUrl(value:string){try{const u=new URL(value);return ["https:","http:"].includes(u.protocol)&&!u.username&&!u.password?u.href:undefined;}catch{return undefined;}}
function label(value?:string){return (value??"unavailable").replace(/_/g," ");}
function AssessmentView({assessment:a}:{assessment:Assessment}){
 return <div className="space-y-3 rounded border border-slate-600 p-4">
 {a.claim&&<h4 className="font-semibold">{a.claim}</h4>}
 <p>Final automated verdict: <strong>{label(a.verdict)}</strong></p>
 <p>Candidate assessment: <strong>{label(a.candidate_verdict)}</strong></p>
 <p className="text-sm text-slate-300">{a.reason}</p>
 {(a.citations??[]).map((c,i)=><article key={i} className="space-y-2 border-t border-slate-700 pt-3">
 <p className="font-semibold">{label(c.stance)} · model score {(c.model_score*100).toFixed(1)}%</p>
 <blockquote className="border-l-2 border-amber-400 pl-3">{c.quote}</blockquote>
 {safeUrl(c.url)?<a className="break-all underline" href={safeUrl(c.url)} target="_blank" rel="noopener noreferrer">{c.url}</a>:<p className="break-all">{c.url}</p>}
 <p className="text-sm">Citation integrity: {c.integrity_valid?"validated":"not validated"} · Source credibility: {label(c.source_profile?.credibility)}</p>
 {!!c.scope_flags?.length&&<p className="text-amber-300">Scope warnings: {c.scope_flags.map(label).join(", ")}</p>}
 </article>)}
 {!a.citations?.length&&<p>No qualifying citations returned.</p>}
 {a.components?.map((part,i)=><AssessmentView key={i} assessment={part}/>)}
 </div>;
}
export default function EvidenceViewer({result}:{result:unknown}){
 const r=result as Result;
 return <section className="space-y-4"><h3 className="text-xl font-semibold">Evidence assessment</h3>
 <p>Search status: {label(r.search_status)}</p>
 <p className="text-sm text-amber-300">Model scores are not calibrated truth probabilities. Candidate assessments require independent source review.</p>
 {r.assessment?<AssessmentView assessment={r.assessment}/>:<p>No assessment available.</p>}
 <details><summary>Retrieved sources ({r.records?.length??0})</summary>{r.records?.map((record,i)=><article key={i} className="space-y-2 border-b border-slate-700 py-3"><p className="break-all">{record.url}</p><p>{record.status}</p><p className="whitespace-pre-wrap">{record.excerpt}</p></article>)}</details>
 </section>;
}
