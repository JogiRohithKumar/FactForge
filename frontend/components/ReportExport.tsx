"use client";
import {useState} from "react";
import EvidenceViewer from "./EvidenceViewer";
type Report={schema_version:number;generated_at:string;investigation:{title:string;id:string};document:{id:string;kind:string;source_url?:string;content_hash:string};claim:{text:string};run:{id:string;status:string;result:unknown};reviews:{id:string;decision:string;rationale:string;account_id:string;created_at:string}[];reviews_truncated:boolean;limitations:string[]};
export default function ReportExport({runId,load}:{runId:string;load:()=>Promise<unknown>}){
 const [busy,setBusy]=useState(false),[error,setError]=useState(""),[report,setReport]=useState<Report|null>(null);
 async function prepare(download:boolean){
  setBusy(true);setError("");
  try{
   const data=await load() as Report;
   if(download){
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
    const a=document.createElement("a");a.href=url;a.download="factforge-"+runId+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
   }else setReport(data);
  }catch(e){setError(e instanceof Error?e.message:"Report unavailable");}finally{setBusy(false);}
 }
 return <div className="space-y-2">
 <h3 className="font-bold">Export evidence report</h3>
 <button type="button" disabled={busy} className="mr-3 underline" onClick={()=>prepare(true)}>Download JSON</button>
 <button type="button" disabled={busy} className="underline" onClick={()=>prepare(false)}>Prepare PDF / print</button>
 {error&&<p role="alert">{error}</p>}
 {report?.run.id===runId&&<div className="report-overlay fixed inset-0 z-50 overflow-auto bg-white p-6 text-black">
 <div className="print:hidden mb-4 space-x-4"><button className="underline" onClick={()=>window.print()}>Print / Save as PDF</button><button className="underline" onClick={()=>setReport(null)}>Close report</button></div>
 <article className="mx-auto max-w-3xl space-y-4">
 <h1 className="text-2xl font-bold">FactForge evidence report</h1><h2 className="text-xl">{report.investigation.title}</h2>
 <p>Generated: {report.generated_at}</p><p>Run: {report.run.id}</p><p>Document: {report.document.kind} · {report.document.id}</p><p className="break-all">Document hash: {report.document.content_hash}</p>{report.document.source_url&&<p className="break-all">Original source: {report.document.source_url}</p>}
 <h3 className="font-bold">Claim</h3><p>{report.claim.text}</p>
 {report.run.result!=null&&<EvidenceViewer result={report.run.result}/>}
 <h3 className="font-bold">Human reviews</h3>{report.reviews.map(r=><section key={r.id} className="border-t py-2"><p>{r.decision} · {r.created_at}</p><p>Reviewer: {r.account_id}</p><p>{r.rationale}</p></section>)}{report.reviews_truncated&&<p>Only the latest 100 reviews are included.</p>}
 <h3 className="font-bold">Limitations</h3>{report.limitations.map(l=><p key={l}>{l}</p>)}
 </article>
 <style jsx global>{`@media print { body * { visibility: hidden; } .report-overlay, .report-overlay * { visibility: visible; color: black !important; } .report-overlay { position: absolute !important; inset: 0 !important; overflow: visible !important; } .report-overlay .print\\:hidden { display: none !important; } }`}</style>
 </div>}
 </div>;
}
