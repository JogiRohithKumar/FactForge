"use client";
import {useState,useEffect} from "react";
import type {FormEvent} from "react";
import EvidenceViewer from "@/components/EvidenceViewer";
type Case={id:string;title:string};
type Doc={id:string;kind:string};
type Claim={id:string;text:string};
type Run={id:string;status:string;result?:unknown};
const base=(process.env.NEXT_PUBLIC_API_URL??"http://localhost:8000")+"/api/v1";
async function api<T>(path:string,token:string,body?:unknown):Promise<T>{
 const headers:Record<string,string>={};
 if(token) headers.Authorization="Bearer "+token;
 if(body!==undefined && !(body instanceof FormData)) headers["Content-Type"]="application/json";
 const r=await fetch(base+path,{headers,cache:"no-store",method:body===undefined?"GET":"POST",body:body===undefined?undefined:body instanceof FormData?body:JSON.stringify(body)});
 if(!r.ok){const data=await r.json().catch(()=>({}));throw new Error(typeof data.detail==="string"?data.detail:"Request failed ("+r.status+")");}
 return r.json();
}
const field="w-full rounded border border-slate-500 bg-slate-900 p-3 text-white";
const button="rounded bg-amber-400 px-4 py-2 font-semibold text-slate-950 disabled:opacity-50";
export default function Home(){
 const [token,setToken]=useState(""),[username,setUsername]=useState(""),[password,setPassword]=useState(""),[register,setRegister]=useState(false);
 const [cases,setCases]=useState<Case[]>([]),[title,setTitle]=useState(""),[query,setQuery]=useState(""),[offset,setOffset]=useState<number|null>(null),[selected,setSelected]=useState<Case|null>(null);
 const [docs,setDocs]=useState<Doc[]>([]),[doc,setDoc]=useState<Doc|null>(null),[claims,setClaims]=useState<Claim[]>([]),[mode,setMode]=useState("text"),[input,setInput]=useState(""),[file,setFile]=useState<File|null>(null);
 const [run,setRun]=useState<Run|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
 useEffect(()=>{
  if(!token||!run||!["queued","running"].includes(run.status))return;
  let cancelled=false;
  const id=run.id;
  const timer=setTimeout(async()=>{
   try{const next=await api<Run>("/evidence/"+id,token);if(!cancelled)setRun(current=>current?.id===id?next:current);}
   catch(e){if(!cancelled)setError(e instanceof Error?e.message:"Progress unavailable; use Refresh status");}
  },2000);
  return ()=>{cancelled=true;clearTimeout(timer);};
 },[token,run]);
 async function action(fn:()=>Promise<void>){setBusy(true);setError("");try{await fn();}catch(e){setError(e instanceof Error?e.message:"Request failed");}finally{setBusy(false);}}
 async function load(t:string,q="",o=0){const r=await api<{items:Case[];next_offset:number|null}>("/investigations?q="+encodeURIComponent(q)+"&offset="+o,t);setCases(old=>o?[...old,...r.items]:r.items);setOffset(r.next_offset);}
 async function login(e:FormEvent){e.preventDefault();await action(async()=>{const body={username,password};if(register)await api("/auth/register","",body);const r=await api<{access_token:string}>("/auth/login","",body);setToken(r.access_token);setPassword("");await load(r.access_token);});}
 async function openCase(c:Case){const r=await api<{items:Doc[]}>("/investigations/"+c.id+"/documents",token);setSelected(c);setDocs(r.items);setDoc(null);setClaims([]);setRun(null);}
 async function openDoc(d:Doc){const r=await api<{claims:Claim[]}>("/documents/"+d.id,token);setDoc(d);setClaims(r.claims);setRun(null);}
 async function ingest(){if(!selected)return;let body:unknown=mode==="url"?{url:input}:{text:input};if(mode==="file"){if(!file)throw new Error("Select a file");const form=new FormData();form.append("file",file);body=form;}const r=await api<{id:string}>("/investigations/"+selected.id+"/documents/"+mode,token,body);await openCase(selected);await openDoc({id:r.id,kind:mode});setInput("");setFile(null);}
 return <main className="min-h-screen bg-slate-950 text-white"><div className="mx-auto max-w-6xl space-y-6 p-6">
 <header className="flex items-center justify-between"><h1 className="text-3xl font-bold">FactForge</h1>{token&&<button className={button} disabled={busy} onClick={()=>action(async()=>{await api("/auth/logout",token,{});setToken("");setCases([]);setSelected(null);setDocs([]);setDoc(null);setClaims([]);setRun(null);})}>Sign out</button>}</header>
 <p className="text-slate-300">Evidence-based investigation workspace. Candidate findings are not final verified facts.</p>
 {error&&<p role="alert" className="rounded border border-red-500 p-3">{error}</p>}
 {!token?<form onSubmit={login} className="mx-auto max-w-md space-y-4 rounded border border-slate-700 p-6"><h2 className="text-xl">{register?"Create account":"Sign in"}</h2><label>Username<input className={field} required minLength={3} maxLength={80} value={username} onChange={e=>setUsername(e.target.value)} autoComplete="username"/></label><label>Password<input className={field} required type="password" minLength={12} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} autoComplete={register?"new-password":"current-password"}/></label><button className={button} disabled={busy}>{register?"Register":"Sign in"}</button><button type="button" className="block underline" onClick={()=>setRegister(!register)}>{register?"Use existing account":"Create an account"}</button></form>:
 <div className="grid gap-6 md:grid-cols-[1fr_2fr]"><aside className="space-y-4"><h2 className="text-xl font-bold">Investigations</h2><form className="space-y-2" onSubmit={e=>{e.preventDefault();void action(async()=>{const c=await api<Case>("/investigations",token,{title});setTitle("");await load(token,query);await openCase(c);});}}><input className={field} aria-label="Investigation title" placeholder="New investigation title" required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/><button className={button} disabled={busy}>Create investigation</button></form><form onSubmit={e=>{e.preventDefault();void action(()=>load(token,query));}} className="space-y-2"><input className={field} aria-label="Search investigations" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search investigations"/><button className={button} disabled={busy}>Search</button></form>{cases.map(c=><button key={c.id} disabled={busy} className="block w-full rounded border border-slate-700 p-3 text-left" onClick={()=>action(()=>openCase(c))}>{c.title}</button>)}{offset!==null&&<button disabled={busy} className={button} onClick={()=>action(()=>load(token,query,offset))}>Load more</button>}</aside>
 <section className="space-y-4">{selected?<><h2 className="text-2xl font-bold">{selected.title}</h2><form className="space-y-3" onSubmit={e=>{e.preventDefault();void action(ingest);}}><label>Source type<select className={field} value={mode} onChange={e=>setMode(e.target.value)}><option value="text">Text</option><option value="url">Article URL</option><option value="file">PDF / DOCX / TXT</option></select></label>{mode==="file"?<input aria-label="Source file" type="file" accept=".pdf,.docx,.txt" required onChange={e=>setFile(e.target.files?.[0]??null)}/>:<textarea aria-label="Source content" className={field} required maxLength={mode==="url"?2048:100000} value={input} onChange={e=>setInput(e.target.value)}/>}<button className={button} disabled={busy}>Extract claims</button></form><h3 className="font-bold">Documents</h3>{docs.map(d=><button key={d.id} disabled={busy} className="block underline" onClick={()=>action(()=>openDoc(d))}>{d.kind} — {d.id.slice(0,8)}</button>)}{doc&&<><h3 className="font-bold">Extracted claims ({claims.length})</h3>{claims.map(c=><article key={c.id} className="space-y-2 rounded border border-slate-700 p-3"><p>{c.text}</p><button className={button} disabled={busy} onClick={()=>action(async()=>setRun(await api<Run>("/documents/"+doc.id+"/claims/"+c.id+"/evidence",token,{})))}>Find evidence</button></article>)}</>}{run&&<section className="space-y-2"><h3 role="status" aria-live="polite">Evidence run: {run.status}</h3><button className={button} disabled={busy} onClick={()=>action(async()=>setRun(await api<Run>("/evidence/"+run.id,token)))}>Refresh status</button>{run.result!=null&&<EvidenceViewer result={run.result}/>}</section>}</>:<p>Select or create an investigation to begin.</p>}</section></div>}
 </div></main>;
}
