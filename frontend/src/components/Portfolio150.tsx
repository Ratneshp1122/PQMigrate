import { useState } from 'react';
import portfolio from '../study150.json';
const percent = (a:number,b:number) => b ? (100*a/b).toFixed(2)+'%' : '—';

export default function Portfolio150() {
  const [filter,setFilter]=useState('');
  const [sector,setSector]=useState('');
  const rows=portfolio.projects.filter(r=>(!sector||sector===r.sector)&&r.repository.toLowerCase().includes(filter.toLowerCase().trim()));
  const totals=rows.reduce((a,r)=>({ops:a.ops+r.operations,answers:a.answers+r.answers,before:a.before+r.before,
    partial:a.partial+Number(r.status!=='complete'),errors:a.errors+r.errors}),{ops:0,answers:0,before:0,partial:0,errors:0});
  return <section className="rounded-xl border border-gray-800 bg-gray-900 p-6 space-y-5" aria-label="Migration portfolio">
    <header><div className="text-xs uppercase tracking-widest text-gray-400">D150 · Pinned study · Internal review</div>
      <h2 className="text-xl font-semibold mt-1">Migration readiness</h2>
      <p className="text-sm text-gray-400">All 54 repositories · No verified deployment inventory. Role coverage does not measure correctness or quantum readiness.</p>
    </header>
    <div className="grid md:grid-cols-3 gap-4 text-sm">
      <div className="rounded-lg bg-gray-800 p-4"><h3 className="font-semibold mb-3">Mapper 2.0 · review directions</h3>
        {Object.entries(portfolio.targets).map(([k,v])=><div key={k} className="flex justify-between gap-3 py-1"><span>{k}</span><strong>{v}</strong></div>)}
        <p className="mt-3 text-gray-400">Review direction only. No approved replacements.</p></div>
      <div className="rounded-lg bg-gray-800 p-4"><h3 className="font-semibold mb-3">Readiness by layer</h3>
        {Object.entries(portfolio.layers).map(([k,v])=><div key={k} className="flex justify-between gap-2 py-1"><span className="capitalize">{k} · {v.count}</span><span>{v.least}</span></div>)}
        <p className="mt-3 text-gray-400">{portfolio.scheduling.blocked} blocked · {portfolio.scheduling.ready} ready. Missing owners, verification and rollback evidence.</p></div>
      <div className="rounded-lg bg-gray-800 p-4"><h3 className="font-semibold mb-3">Patcher 2.0 · local fixture</h3>
        <p>ML-DSA-65 · {portfolio.lab.interop.signature_bytes} B signature</p><p>ML-KEM-768 · {portfolio.lab.interop.ciphertext_bytes} B ciphertext</p>
        <p className="mt-3">Rollback {portfolio.lab.rollback?'verified':'unverified'} · approval {portfolio.lab.approval}</p><p className="mt-3 text-gray-400">No repository writes. Independent review pending.</p></div>
    </div>
    <div className="flex flex-wrap gap-3 items-center"><input aria-label="Search D150 projects" className="rounded bg-gray-800 p-2" placeholder="Search projects" value={filter} onChange={e=>setFilter(e.target.value)}/>
      <select aria-label="Sector" className="rounded bg-gray-800 p-2" value={sector} onChange={e=>setSector(e.target.value)}><option value="">All sectors</option>{Array.from(new Set(portfolio.projects.map(r=>r.sector))).map(s=><option key={s}>{s}</option>)}</select>
      <span className="text-sm" aria-live="polite">{rows.length} projects · {totals.answers}/{totals.ops} answered ({percent(totals.answers,totals.ops)}) · D110 {totals.before} · {totals.partial} partial · {totals.errors} errors</span></div>
    <div className="max-h-80 overflow-auto"><table className="text-sm w-full text-right whitespace-nowrap">
      <thead className="sticky top-0 bg-gray-900"><tr>{['Project','Status','Files','D110','D150','Operations','Unknown','Errors','Hints'].map((h,i)=><th key={h} className={'p-2 '+(i?'':'text-left')}>{h}</th>)}</tr></thead>
      <tbody>{rows.map(r=><tr key={r.repository} className="border-t border-gray-800">
        <td className="text-left py-2"><a className="underline" href={'https://github.com/'+r.repository+'/tree/'+r.revision} target="_blank" rel="noreferrer">{r.repository}</a></td>
        {[r.status,r.files,r.before,r.answers,r.operations,r.operations-r.answers,r.errors,r.hints].map((v,i)=><td key={i} className="px-2">{v}</td>)}</tr>)}</tbody></table></div>
    <p className="text-xs text-gray-400">Partial runs include syntax errors, oversized files and the two scoped Go retries. Hints are review leads. No ML prediction or wrapper hint counts as a role answer.</p>
  </section>
}
