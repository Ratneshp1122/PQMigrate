import { useMemo, useState } from 'react';
import snapshot from './evidence100.json';
import './evidence100.css';

type View = { title:string; note:string; columns:string[]; rows:string[][] };
const views:View[]=snapshot.views;

export default function EvidencePage(){
  const [selected,set]=useState(0);
  const [query,filter]=useState('');
  const [page,go]=useState(0);
  const view=views[selected];
  const rows=useMemo(()=>view.rows.filter(row=>row.join(' ').toLowerCase().includes(query.trim().toLowerCase())),[view,query]);
  const choose=(i:number)=>{set(i);filter('');go(0)};
  return <article className="e100">
    <header><span>RESEARCH  /  {snapshot.id.slice(0,10)}</span>
      <h1>Migration evidence</h1>
      <p>Frozen development study · Local validation only · Release on hold</p></header>
    <div className="stat100">{snapshot.cards.map(([label,value])=><section key={label}><small>{label}</small><strong>{value}</strong></section>)}</div>
    <div className="grid100">
      <nav aria-label="Evidence views">{views.map((v,i)=><button key={v.title} aria-pressed={selected===i} onClick={()=>choose(i)}>{String(i+1).padStart(2,'0')}　{v.title}</button>)}</nav>
      <section><h2>{view.title}</h2><p>{view.note}</p>
        <div className="filters100"><input aria-label="Filter rows" value={query} placeholder="Filter this view" onChange={e=>{filter(e.target.value);go(0)}}/>
        <span aria-live="polite">{rows.length} records</span></div>
        <div style={{overflowX:'auto'}}><table><thead><tr>{view.columns.map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.slice(page*12,page*12+12).map((row,i)=><tr key={i}>{row.map((v,j)=><td key={j}>{/^\d+(\.\d+)?%$/.test(v)&&<meter aria-label={view.columns[j]} value={parseFloat(v)} max={100}/>}{v}</td>)}</tr>)}</tbody></table></div>
        {!rows.length&&<p>No matching records</p>}
        {rows.length>12&&<div className="filters100"><button disabled={!page} onClick={()=>go(page-1)}>Previous</button>Page {page+1} of {Math.ceil(rows.length/12)}<button disabled={(page+1)*12>=rows.length} onClick={()=>go(page+1)}>Next</button></div>}
        <details><summary>Evidence and scope</summary><p>{snapshot.scope}</p><pre>{JSON.stringify(snapshot.references,null,2)}</pre></details>
      </section>
    </div></article>
}
