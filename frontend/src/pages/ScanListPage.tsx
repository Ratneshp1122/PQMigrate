import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import Badge from '@/components/Badge';
import { getScans } from '@/api/scans';
import { ScanRecord } from '@/types';
export default function ScanListPage() {
  const [scans,setScans]=useState<ScanRecord[]>([]); const [error,setError]=useState('');
  useEffect(()=>{let alive=true; const load=()=>getScans().then(s=>{if(alive){setScans(s);setError('');}}).catch(()=>{if(alive)setError('Could not refresh scan history.');});void load();const timer=setInterval(load,5000);return()=>{alive=false;clearInterval(timer);};},[]);
  return <div className="p-8 space-y-6"><div className="flex justify-between"><h1 className="text-3xl font-bold">Analysis history</h1><Link className="bg-cyan-500 text-gray-950 px-4 py-2 rounded-lg font-semibold" to="/scans/new">New analysis</Link></div>{error&&<p className="text-amber-300">{error}</p>}<div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden"><table className="w-full text-left text-sm"><thead className="text-gray-500"><tr><th className="p-4">Source snapshot</th><th>State</th><th>Files</th><th>Leads / candidates / linked</th><th>Answered / eligible (excludes setup)</th><th>Started</th></tr></thead><tbody>{scans.map(s=><tr key={s.id} className="border-t border-gray-800"><td className="p-4"><Link to={`/scans/${s.id}`} className="text-cyan-300">{s.projectName} · #{s.id}</Link></td><td><Badge variant={s.status==='FAILED'?'critical':'pending'}>{s.status}</Badge></td><td>{s.filesScanned}</td><td>{s.coverage ? [s.coverage.inventory,s.coverage.candidates,s.coverage.linked].join(' / ') : 'Pending'}</td>
      <td>{s.coverage?.linked ? s.coverage.answered+' / '+s.coverage.linked : 'N/A'}</td><td className="text-gray-500">{new Date(s.createdAt).toLocaleString()}</td></tr>)}</tbody></table>{!scans.length&&<p className="p-8 text-gray-500">No analyses recorded yet.</p>}</div></div>;
}
