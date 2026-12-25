import {useState} from 'react';
import evidence from './study110.json';

const percentage=(answers:number, total:number)=>total ? (100*answers/total).toFixed(1)+'%' : '—';
export default function Study110(){
  const [sector,filter]=useState('');
  const [query,search]=useState('');
  const rows=evidence.projects.filter(p=>(!sector||p.sector===sector) && p.repository.toLowerCase().includes(query.trim().toLowerCase()));
  const totals=rows.reduce((a,p)=>({answered:a.answered+p.answered,sites:a.sites+p.operations,
    complete:a.complete+Number(p.status==='complete')}),{answered:0,sites:0,complete:0});
  return <section aria-labelledby="public-sample" className="rounded-xl border border-gray-800 bg-gray-900 p-6">
    <div className="flex flex-wrap justify-between gap-3">
      <h2 className="font-semibold" id="public-sample">Public repository study · 54 pinned revisions</h2>
      <span className="text-xs text-gray-400">Frozen baseline · D103–D106</span>
    </div>
    <p className="my-3 text-sm text-gray-400">Role coverage measures how often the scanner supplied an answer. Accuracy requires separate labels. These repositories are separate from the original 623 operations.</p>
    <div className="grid gap-3 md:grid-cols-3">
      {evidence.sectors.map(s=><button key={s.sector} aria-pressed={sector===s.sector}
        onClick={()=>filter(sector===s.sector?'':s.sector)} className={'rounded-lg text-left border p-4 '+(sector===s.sector?'border-cyan-300':'border-gray-700')}>
        <div className="capitalize text-sm">{s.sector.replace('-',' & ')}</div>
        <div className="mt-1 text-2xl font-semibold tabular-nums">{percentage(s.answered,s.operations)}</div>
        <div className="text-xs text-gray-400">{s.answered}/{s.operations} roles · {s.complete}/18 complete</div>
      </button>)}
    </div>
    <div className="my-4 flex flex-wrap items-center gap-3">
      <input type="search" className="rounded-md bg-gray-800 px-3 py-2 text-sm" aria-label="Find repository" placeholder="Find repository" value={query} onChange={e=>search(e.target.value)}/>
      <button className="text-sm underline" onClick={()=>{filter('');search('')}}>Reset filters</button>
      <span className="text-sm" aria-live="polite">{rows.length} projects · {totals.complete} complete · {totals.answered}/{totals.sites} answered ({percentage(totals.answered,totals.sites)})</span>
    </div>
    <div className="overflow-auto max-h-96">
    <table className="w-full text-right text-xs tabular-nums whitespace-nowrap">
      <thead className="sticky top-0 bg-gray-900"><tr>{['Repository','Result','Worker','Files','Leads','Candidates','Operations','Answered','Unknown','Errors','Excluded¹'].map((label,i)=><th key={label} className={'p-2 '+(i===0?'text-left':'')}>{label}</th>)}</tr></thead>
      <tbody>{rows.map(p=><tr key={p.repository} className="border-t border-gray-800">
        <td className="text-left p-2"><a className="underline" href={'https://github.com/'+p.repository+'/tree/'+p.commit} target="_blank" rel="noreferrer">{p.repository}</a><div className="text-gray-400">{p.language} · {p.commit.slice(0,9)}</div></td>
        <td className="p-2">{p.status.replace(/_/g,' ')}{p.scope==='scoped'?' · Go retry':''}</td><td>{p.runtime}</td>
        {[p.files,p.leads,p.candidates,p.operations,p.answered,p.unknown,p.errors,p.excluded+p.skipped].map((v,i)=><td key={i} className="p-2">{p.snapshot?v:'—'}</td>)}
      </tr>)}</tbody>
    </table></div>
    <p className="mt-3 text-xs text-gray-400">¹ Recorded skips and size exclusions. Go retries exceeded the initial snapshot limit and omit generated and non-Go input. A complete result applies only to the scanner’s supported scope. Zero operations gives no coverage estimate.</p>
  </section>
}
