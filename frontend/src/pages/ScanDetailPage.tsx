import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Download, Radio, ShieldCheck, AlertTriangle, Search, ChevronRight } from 'lucide-react';
import { cancelScan, downloadReport, getScan, streamEvents } from '@/api/scans';
import { CanonicalRecord, ScanDetail, ScanEvent } from '@/types';
import EvidenceGraph from '@/components/EvidenceGraph';
const STAGES = ['QUEUED','ACQUIRING','ANALYSING','PLANNING','REPORTING'];
const active = (status: string) => ['QUEUED','RUNNING'].includes(status);
export default function ScanDetailPage() {
  const { id } = useParams(); const [data,setData] = useState<ScanDetail|null>(null);
  const [events,setEvents] = useState<ScanEvent[]>([]); const [error,setError] = useState('');
  const [connected,setConnected] = useState(false); const [selected,setSelected] = useState<string|null>(null);
  const [kind,setKind] = useState('all');
  const [query,setQuery] = useState(''); const [role,setRole] = useState('all');
  useEffect(() => {
    if(!id)return;
    let alive=true, cursor=0, done=false; const controller=new AbortController();
    setData(null);setEvents([]);setSelected(null);
    const load = async () => { try { const d=await getScan(id); if(alive){setData(d);setError('');done=!active(d.scan.status);} } catch {if(alive)setError('Could not load scan evidence. Check your connection or access.');} };
    void load();
    const poll=setInterval(()=>{if(!done)void load();},2000);
    async function connect() {
      while(alive && !done) {
        try {
          setConnected(true);
          await streamEvents(id!,cursor,controller.signal,e=>{
            cursor=Math.max(cursor,e.id);setEvents(old=>[...old.filter(x=>x.id!==e.id),e].slice(-200));
            setData(d=>d?{...d,scan:{...d.scan,stage:e.stage,progressFiles:e.files,progressFindings:e.findings}}:d);
          },()=>{done=true;void load();});
        } catch { /* Polling remains available; no synthetic progress. */ }
        if(alive)setConnected(false);
        if(alive&&!done)await new Promise(resolve=>setTimeout(resolve,2000));
      }
    }
    void connect();return()=>{alive=false;controller.abort();clearInterval(poll);};
  },[id]);
  if(!data)return <div className="p-8">{error || 'Loading analysis…'}</div>;
  const {scan,report,provenance}=data; const records=report.records||[];
  const filtered=records.filter(r=>(kind==='all'||r.finding.detection_type===kind)&&(role==='all'||r.finding.role===role)&&`${r.finding.primitive_name} ${r.finding.location.file_path} ${r.finding.operation}`.toLowerCase().includes(query.toLowerCase()));
  const current=records.find(r=>r.finding.id===selected);
  const coverage = scan.coverage;
  const configured = records.filter(r => r.finding.detection_type === 'linked_operation' && r.finding.operation === 'configure').length;
  const dependencies = report.evidence_graph?.filter(edge => edge.relation === 'inventory_lead').length ?? 0;
  async function exportFile(format:string){try{await downloadReport(id!,format);}catch{setError('Export unavailable. The scan must have an accepted report.');}}
  return <div className="p-8 space-y-6">
    <div className="flex flex-wrap gap-5 justify-between"><div><p className="text-xs text-cyan-400 tracking-widest uppercase">Analysis #{scan.id} · {scan.targetId}</p><h1 className="text-3xl font-bold mt-2">{scan.projectName}</h1><p className="text-gray-400 text-sm mt-2">{scan.status} · Attempt {scan.attempts} · {new Date(scan.createdAt).toLocaleString()}</p></div>
      <div className="flex gap-2 items-start">{['json','sarif','cbom'].map(fmt=><button key={fmt} disabled={!report.records} onClick={()=>exportFile(fmt)} className="flex gap-2 items-center px-3 py-2 border border-gray-700 rounded-lg text-xs uppercase disabled:opacity-30 hover:border-cyan-600"><Download size={14}/>{fmt}</button>)}{active(scan.status)&&<button className="px-3 py-2 border border-red-900 rounded-lg text-red-300 text-xs" onClick={async()=>{await cancelScan(id!);setData(await getScan(id!));}}>Cancel</button>}</div>
    </div>
    {error&&<p role="alert" className="text-amber-300">{error}</p>}
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 space-y-4">
      <div className="flex gap-2 text-xs items-center"><Radio size={14} className={connected?'text-emerald-400':'text-gray-500'}/>{active(scan.status)?connected?'Live worker events connected':'Reconnecting events; status polling available':'Persisted scan evidence'}<span className="ml-auto text-gray-500">{scan.stage}</span></div>
      <div className="flex flex-wrap items-center gap-2">{STAGES.map((s,i)=><div key={s} className="flex items-center gap-2"><span className={`text-xs px-3 py-2 rounded-md ${scan.stage===s?'bg-cyan-400 text-gray-950 font-semibold':'bg-gray-800 text-gray-400'}`}>{s.toLowerCase()}</span>{i<STAGES.length-1&&<ChevronRight size={12} className="text-gray-700"/>}</div>)}</div>
      <div className="flex gap-8 text-sm"><span><strong className="text-cyan-300">{active(scan.status)?scan.progressFiles:scan.filesScanned}</strong> files inspected</span><span><strong className="text-cyan-300">{active(scan.status)?scan.progressFindings:scan.totalFindings}</strong> reported findings</span><span className="text-gray-500">Stage progress; no estimated percentage</span></div>
    </div>
    <div className="border border-gray-800 rounded-xl p-4 text-sm">
      <strong>Saved scan #{scan.id}</strong> · {new Date(scan.createdAt).toLocaleString()} · Source <code>{provenance.source_commit?.slice(0,12) || 'local'}</code> · Engine <code>{provenance.analyzer_tree_sha256?.slice(0,12) || 'unversioned'}</code>
      <p className="mt-1 text-gray-400">A new scanner version does not update a saved report. Start a new analysis of the same revision to compare. Inventory leads, candidates and configurations do not count toward role coverage.</p>
    </div>
    {report.language_inventory && Object.keys(report.language_inventory.files).length>0 &&
      <details className="rounded-xl border border-gray-800 p-4 text-sm">
        <summary>Inventory only · {report.language_inventory.leads.length} possible API references</summary>
        <p>{Object.entries(report.language_inventory.files).map(([lang,count])=>lang+' '+count).join(' · ')} files. Pattern matches require review and do not enter operation coverage.</p>
        {report.language_inventory.leads.slice(0,100).map((lead,i)=><p className="font-mono text-xs" key={i}>{lead.path}:{lead.line} · {lead.api}</p>)}
        {report.language_inventory.leads.length>100&&<p>Showing the first 100. Download JSON for all references.</p>}
      </details>}
    {configured > 0 && <p className="text-sm text-amber-300">{configured} linked observations are configuration sites. A configured algorithm may never run.</p>}
    {dependencies > 0 && <p className="text-sm text-gray-400">{dependencies} cryptographic package leads. Dependency declarations alone do not establish use.</p>}
    {data.report.business_review && <section className="border rounded-xl border-gray-800 p-4 text-sm">
      <h2 className="font-semibold">Business review</h2>
      <p>Priority {data.report.business_review.review_priority} · Business criticality {data.report.business_review.criticality} · Harvest now, decrypt later risk {data.report.business_review.hndl}</p>
      {data.report.business_review.score !== undefined && <p>Review score {data.report.business_review.score}/7 · Confidentiality {data.report.business_review.confidentiality_years ?? 'unknown'} yrs · Migration {data.report.business_review.migration_years ?? 0} yrs · Planning horizon {data.report.business_review.planning_horizon_years ?? 'unknown'} yrs</p>}
      <p>Python / Go files reused {Object.values(data.provenance.local_cache_hits || {}).reduce((a,b)=>a+b,0)}</p>
      <p>Confidentiality operations for review {data.report.business_review.confidentiality_findings.length} · Java / JS / TS / Rust files reused {data.provenance.platform_cache_hits ?? 0}</p>
    </section>}
    {report.evidence_graph && <EvidenceGraph key={scan.id} edges={report.evidence_graph}/>}
    {scan.failureReason&&<div role="alert" className="bg-red-950/30 border border-red-900 p-4 rounded-xl text-red-200"><AlertTriangle className="inline mr-2" size={18}/>{scan.failureReason}. A failed scan does not establish absence of cryptography.</div>}
    {!!report.errors?.length&&<details className="bg-amber-950/20 border border-amber-900 rounded-xl p-4"><summary className="text-amber-300 cursor-pointer">Analysis notes and errors: {report.errors.length}</summary><pre className="text-xs whitespace-pre-wrap mt-3">{report.errors.join('\n')}</pre></details>}
    <div className="grid lg:grid-cols-3 gap-4">
      <div className="p-4 bg-gray-900 rounded-xl border border-gray-800"><p className="text-xs text-gray-500">Roles answered / operations · excludes configurations</p><p className="text-xl font-semibold mt-2">{coverage?.linked ? coverage.answered+' / '+coverage.linked+' ('+(100*coverage.answered/coverage.linked).toFixed(2)+'%)' : 'N/A'}</p><p className="text-xs text-gray-500 mt-1">{coverage && coverage.inventory+' inventory leads, '+coverage.candidates+' candidates, '+coverage.linked+' linked operations'}</p></div>
      <div className="p-4 bg-gray-900 rounded-xl border border-gray-800"><p className="text-xs text-gray-500">Analysis versions</p><p className="font-mono text-xs mt-2">Scanner {report.scanner_version||'pending'}<br/>Rules {report.rules_version||'pending'}</p></div>
      <div className="p-4 bg-gray-900 rounded-xl border border-gray-800"><p className="text-xs text-gray-500">Remediation mode</p><p className="flex items-center gap-2 text-cyan-300 mt-2"><ShieldCheck size={17}/>Advisory only</p><p className="text-xs text-gray-500 mt-1">Human review and prerequisites remain required.</p></div>
    </div>
    <details className="border border-gray-800 rounded-xl p-4 bg-gray-900"><summary className="text-sm cursor-pointer">Source identity and reproducibility</summary><dl className="text-xs mt-4 space-y-3 break-all">{provenance.repository_url&&<><dt className="text-gray-500">Repository / requested revision</dt><dd>{provenance.repository_url} · {provenance.requested_ref}</dd><dt className="text-gray-500">Acquired source commit</dt><dd className="font-mono">{provenance.source_commit}</dd></>}<dt className="text-gray-500">Source snapshot SHA-256</dt><dd className="font-mono">{provenance.snapshot_sha256||'Acquisition pending'}</dd><dt className="text-gray-500">Analyzer tree SHA-256</dt><dd className="font-mono">{provenance.analyzer_tree_sha256||'Pending'}</dd><dt className="text-gray-500">Analyzer Git HEAD / dirty worktree</dt><dd>{provenance.analyzer_git_head||'Unavailable'} / {String(provenance.analyzer_worktree_dirty??'unknown')}</dd><dt className="text-gray-500">Accepted report SHA-256</dt><dd className="font-mono">{scan.reportSha256||'Pending'}</dd><dd className="text-gray-400">{provenance.scope}</dd></dl></details>
    <div className="border border-gray-800 rounded-xl bg-gray-900 overflow-hidden"><div className="p-4 flex flex-wrap gap-3 items-center"><h2 className="font-semibold mr-auto">Cryptographic findings</h2><div className="relative"><Search size={14} className="absolute left-3 top-3 text-gray-500"/><input aria-label="Filter findings" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Primitive, file or operation" className="bg-gray-950 border border-gray-700 rounded-lg py-2 pl-9 pr-3 text-sm"/></div><select aria-label="Evidence type" value={kind} onChange={e=>setKind(e.target.value)} className="bg-gray-950 p-2 rounded-lg text-sm">
        <option value="all">All evidence</option>
        <option value="import_lead">Inventory leads</option>
        <option value="operation_candidate">Operation candidates</option>
        <option value="linked_operation">Linked operations</option>
      </select><select aria-label="Filter role" value={role} onChange={e=>setRole(e.target.value)} className="bg-gray-950 border border-gray-700 rounded-lg p-2 text-sm"><option value="all">All roles</option>{[...new Set(records.map(r=>r.finding.role))].sort().map(r=><option key={r}>{r}</option>)}</select></div>
      <div className="overflow-x-auto"><table className="w-full text-sm text-left"><thead className="text-gray-500 bg-gray-950/30"><tr><th className="p-4">Location</th><th>Primitive</th><th>Operation / role</th><th>Decision</th><th>Evidence</th></tr></thead><tbody>{filtered.map(r=><tr key={r.finding.id} onClick={()=>setSelected(r.finding.id)} className={`border-t border-gray-800 cursor-pointer hover:bg-cyan-950/20 ${selected===r.finding.id?'bg-cyan-950/30':''}`}><td className="p-4 font-mono text-xs text-gray-400 max-w-64 break-all">{r.finding.location.file_path}:{r.finding.location.line_number}</td><td className="text-cyan-200">{r.finding.primitive_name}<div className="text-xs text-gray-500">{r.finding.detection_type.replaceAll('_',' ')}</div></td><td><div>{r.finding.operation}</div><div className={r.finding.role==='unknown'?'text-amber-400 text-xs':'text-gray-500 text-xs'}>{r.finding.role}</div></td><td className="text-xs">{r.plan?.decision_trace?.outcome||'No plan'}</td><td><button aria-label={`Inspect evidence ${r.finding.id}`} className="text-cyan-400 text-xs py-3 pr-4" onClick={()=>setSelected(r.finding.id)}>Inspect →</button></td></tr>)}</tbody></table></div>
      {!filtered.length&&<p className="p-8 text-gray-500">{active(scan.status)?'The worker has not submitted its canonical report yet.':records.length?'No findings match the filters.':'No findings in the accepted scope. This is not a security guarantee.'}</p>}
    </div>
    {current&&<Evidence record={current}/>}
    <details className="border border-gray-800 rounded-xl p-4"><summary className="cursor-pointer text-sm">Persisted worker event timeline ({events.length})</summary><ol className="mt-4 space-y-2 text-xs">{events.map(e=><li key={e.id} className="flex gap-4"><span className="text-gray-600">{new Date(e.timestamp).toLocaleTimeString()}</span><span className="text-cyan-400 w-28">{e.stage}</span><span className="text-gray-400">{e.message} · {e.files} files · {e.findings} findings</span></li>)}</ol></details>
  </div>;
}
function Evidence({record:r}:{record:CanonicalRecord}) {
  const f=r.finding,p=r.plan,source=r.source_evidence;
  return <section className="rounded-xl border border-cyan-900 bg-gray-900 p-6 space-y-5"><div><p className="text-xs text-cyan-400 uppercase tracking-widest">Decision evidence</p><h2 className="text-xl font-semibold mt-2">{f.primitive_name} · {f.operation}</h2><p className="font-mono text-xs text-gray-500 mt-2">{f.location.file_path}:{f.location.line_number} · {f.id}</p></div>
    <div className="grid xl:grid-cols-2 gap-5"><div><h3 className="text-sm font-semibold mb-3">Source excerpt</h3><div className="bg-gray-950 rounded-lg p-4 overflow-x-auto font-mono text-xs">{source && !source.lines.length ? 'Excerpt unavailable' : source?source.lines.map((line,i)=><div key={i} className={`whitespace-pre ${source.start_line+i===f.location.line_number?'text-cyan-200 bg-cyan-950/60':'text-gray-500'}`}><span className="inline-block w-10 select-none">{source.start_line+i}</span>{line||' '}</div>):<pre>{f.location.context_snippet}</pre>}</div><p className="text-xs text-gray-500 mt-2 break-all">File SHA-256: {source?.file_sha256||'Unavailable'}</p></div>
    <div><h3 className="text-sm font-semibold mb-3">Identity, role and decision</h3><dl className="grid grid-cols-2 gap-3 text-sm"><dt className="text-gray-500">Role</dt><dd>{f.role}</dd><dt className="text-gray-500">Evidence classification</dt><dd>{f.confidence}</dd><dt className="text-gray-500">Detection type</dt><dd>{f.detection_type}</dd><dt className="text-gray-500">Protocol context</dt><dd>{f.protocol_context}</dd><dt className="text-gray-500">Rule</dt><dd className="font-mono text-xs">{p?.rule_id||'None'}<br/>{p?.rule_version}</dd><dt className="text-gray-500">Decision</dt><dd>{p?.decision_trace?.outcome||'No plan'}</dd></dl></div></div>
    <div className="border-t border-gray-800 pt-4"><h3 className="font-semibold text-sm">Advisory migration direction</h3><p className="text-cyan-200 mt-2">{p?.target_algorithm||'Insufficient evidence for a target'}</p><p className="text-xs text-gray-500 mt-1">{p?.target_standard}</p><p className="text-sm text-gray-400 mt-3">{p?.intervention_reason}</p><div className="flex gap-2 flex-wrap mt-3">{p?.blocker_codes?.map(b=><span key={b} className="text-xs text-amber-300 bg-amber-950/30 border border-amber-900 rounded px-2 py-1">{b}</span>)}</div></div>
    {!!p?.decision_trace?.unresolved_fields.length&&<p className="text-sm text-amber-300">Unresolved: {p.decision_trace.unresolved_fields.join(', ')}</p>}
    <details><summary className="text-sm text-gray-400 cursor-pointer">Inspect complete canonical record and decision trace</summary><pre className="text-xs text-gray-400 bg-gray-950 p-4 rounded-lg mt-3 overflow-x-auto">{JSON.stringify(r,null,2)}</pre></details>
  </section>;
}
