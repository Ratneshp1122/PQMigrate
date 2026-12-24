import { useMemo, useState } from 'react';

type Edge = { source:string; relation:string; target:string };

export function neighbors(edges: Edge[], node: string, query: string) {
  const search = query.trim().toLowerCase();
  return edges.filter(e => (!node || e.source===node || e.target===node) &&
    [e.source,e.target,e.relation].some(s => s.toLowerCase().includes(search)));
}

export default function EvidenceGraph({edges}:{edges:Edge[]}) {
  const [path,setPath]=useState<string[]>([]);
  const [query,setQuery]=useState('');
  const [page,setPage]=useState(0);
  const node=path.at(-1) || '';
  const matches=useMemo(()=>neighbors(edges,node,query),[edges,node,query]);
  const pages=Math.max(1,Math.ceil(matches.length/12));
  function focus(next:string[]) { setPath(next); setQuery(''); setPage(0); }
  function vertex(value:string) {
    return <button title={value} disabled={value===node}
      className="text-left break-all rounded-lg border border-gray-700 p-3 hover:border-cyan-600 disabled:bg-cyan-950 disabled:text-cyan-200"
      onClick={()=>focus([...path,value])}>{value}</button>;
  }
  return <details className="rounded-xl border border-gray-800 p-4">
    <summary className="cursor-pointer">Evidence graph ({edges.length} relationships)</summary>
    <p className="text-sm my-3">Select a node to see its neighbours. Imports and package declarations indicate possible dependencies. Runtime use requires separate evidence.</p>
    <div className="flex flex-wrap gap-3 items-center text-sm">
      <button onClick={()=>focus([])}>All nodes</button>
      <button disabled={!node} onClick={()=>focus(path.slice(0,-1))}>Back</button>
      <input className="flex-1 min-w-40 rounded border border-gray-700 bg-gray-950 px-3 py-2"
        aria-label="Filter graph" placeholder="Search files, algorithms or relationships" value={query}
        onChange={e=>{setQuery(e.target.value);setPage(0)}}/>
    </div>
    {node && <p className="mt-3 text-sm break-all">Selected node · {node}</p>}
    <div className="my-4 space-y-2 max-h-96 overflow-auto">
      {matches.slice(page*12,page*12+12).map((e,i)=>
        <div key={i} className="grid sm:grid-cols-[1fr_12rem_1fr] items-center text-xs font-mono">
          {vertex(e.source)}<span className="text-center py-2 break-all">→ {e.relation} →</span>{vertex(e.target)}
        </div>)}
      {!matches.length && <p>No matching relationships</p>}
    </div>
    <div className="flex justify-between text-sm">
      <button disabled={page===0} onClick={()=>setPage(page-1)}>Previous</button>
      <span aria-live="polite">{matches.length} links · {page+1} / {pages}</span>
      <button disabled={page+1>=pages} onClick={()=>setPage(page+1)}>Next</button>
    </div>
  </details>;
}
