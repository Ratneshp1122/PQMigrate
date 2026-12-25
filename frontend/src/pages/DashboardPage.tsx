import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PieChart, Pie, Cell, Tooltip, BarChart, Bar, XAxis, YAxis, ResponsiveContainer } from 'recharts';
import Portfolio150 from '../components/Portfolio150';
import Study110 from '../Study110';
import replay from '@/roleReplay.json';
import KpiCard from '@/components/KpiCard';
import Badge from '@/components/Badge';
import { getStats, getRecent } from '@/api/dashboard';
import { DashboardStats, ScanRecord } from '@/types';
const COLORS = ['#536b50', '#a28b60', '#b7b99b', '#8c755b', '#8f9d83', '#ccbea3'];
export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null); const [recent, setRecent] = useState<ScanRecord[]>([]); const [error, setError] = useState('');
  useEffect(() => {
    let alive = true;
    const load = () => Promise.all([getStats(), getRecent()]).then(([s,r]) => { if(alive){setStats(s);setRecent(r);setError('');} }).catch(() => { if(alive)setError('Dashboard unavailable. Check the API connection.'); });
    void load(); const timer = setInterval(load, 5000); return () => { alive = false; clearInterval(timer); };
  }, []);
  if (!stats) return <div className="p-8">{error || 'Loading scan evidence…'}</div>;
  return <div className="p-8 space-y-8">
    <div className="flex justify-between items-start"><div><p className="text-xs text-cyan-400 uppercase tracking-widest">PQMigrate / Workspace</p><h1 className="text-3xl font-bold mt-2">Workspace history</h1><p className="text-gray-400 mt-2">Totals include repeated scans. Open a scan for its own coverage, source revision and engine.</p></div><Link to="/scans/new" className="px-5 py-3 bg-cyan-500 text-gray-950 font-semibold rounded-lg">New analysis</Link></div>
    <Portfolio150 />
    <details><summary className="cursor-pointer">D110 baseline · 54 public projects</summary><Study110 /></details>
    <section aria-labelledby="replay-title" className="rounded-xl border border-gray-800 bg-gray-900 p-6">
      <div className="flex flex-wrap justify-between gap-2">
        <h2 id="replay-title" className="font-semibold">Role coverage on pinned sources</h2>
        <span className="text-xs text-gray-400">D70s → D100R · Engine {replay.engine.slice(0, 12)}</span>
      </div>
      <p className="mt-2 text-sm text-gray-400">The original cohort tracks the same 623 operations. The 129 new roles came from test, example or other excluded paths. Vault is evaluated separately.</p>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-sm text-right tabular-nums">
          <thead className="text-gray-400"><tr><th className="text-left py-2">Scope</th><th>D70s</th><th>D100R</th><th>Coverage</th><th>Unanswered</th></tr></thead>
          <tbody>{replay.rows.map(({label, total, before, answered, revision}) =>
            <tr key={label} className="border-t border-gray-800">
              <th scope="row" className="py-3 text-left font-medium">{label} <span className="text-xs text-gray-400 font-mono">{revision}</span></th>
              <td className="px-2">{before} / {total}</td><td>{answered} / {total}</td>
              <td className="px-2 font-semibold text-cyan-300">{(100 * answered / total).toFixed(2)}%</td><td>{total - answered}</td>
            </tr>)}</tbody>
        </table>
      </div>
      <div className="mt-4 grid gap-4 md:grid-cols-2 text-sm text-gray-400">
        <div><h3 className="font-semibold text-cyan-300">Production candidates</h3>
          <p className="mt-1">These subsets exclude recognizable tests, examples, fixtures and vendor paths. They overlap the full scans. File paths alone cannot show what runs in production.</p>
        </div>
        <div><h3 className="font-semibold text-cyan-300">Source checks · D100R</h3>
          <p className="mt-1">{replay.audit.supported} of {replay.audit.total} new answers have checked source locations. All {replay.audit.pending} await independent review.</p>
        </div>
      </div>
      <p className="mt-3 text-xs text-gray-400">Coverage counts assigned roles, including those pending review. Workspace totals below include repeated scans.</p>
    </section>
    <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
      <KpiCard title="Inventory leads" value={stats.inventory}/>
      <KpiCard title="Operation candidates" value={stats.candidates}/>
      <KpiCard title="Linked operations" value={stats.linked}/>
      <KpiCard title="Role coverage" value={stats.linked ? Math.round(100*stats.answered/stats.linked)+'%' : 'N/A'}
        subtitle={stats.answered+' of '+stats.linked+' linked operations across scans'}/>
    </div>
    {error && <p role="alert" className="text-amber-300">{error} Showing the last successful refresh.</p>}
    <div className="grid grid-cols-2 xl:grid-cols-4 gap-4"><KpiCard title="Scans" value={stats.totalScans} borderColor="blue"/><KpiCard title="Reported findings" value={stats.totalFindings} borderColor="green"/><KpiCard title="Unanswered operations" value={stats.unknownRoleCount} borderColor="purple"/><KpiCard title="Planner abstentions" value={stats.abstentionCount} borderColor="red"/></div>
    <div className="rounded-xl border border-gray-800 bg-gray-900 px-5 py-4 text-sm text-gray-400"><span className="text-cyan-300">{stats.activeScans} active jobs</span> · {stats.recommendationCount} advisory recommendations · Aggregate counts include repeated scans. These are output counts, not measured accuracy or confirmed vulnerabilities.</div>
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6"><h2 className="font-semibold">Roles for linked operations</h2>{stats.linked ? <div className="h-72"><ResponsiveContainer><PieChart><Pie data={stats.roleDistribution} dataKey="count" nameKey="name" innerRadius={65} outerRadius={100}>{stats.roleDistribution.map((_,i) => <Cell key={i} fill={COLORS[i%COLORS.length]}/>)}</Pie><Tooltip contentStyle={{background:'#fcfaf4',border:'1px solid #d6d1c3',color:'#334532'}}/></PieChart></ResponsiveContainer></div> : <p className="py-20 text-gray-500 text-center">No linked operations yet.</p>}<div className="flex gap-4 flex-wrap text-xs text-gray-400">{stats.roleDistribution.map((r,i)=><span key={r.name} style={{color:COLORS[i%COLORS.length]}}>{r.name}: {r.count}</span>)}</div></div>
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6"><h2 className="font-semibold mb-4">Most reported primitives</h2><div className="h-72"><ResponsiveContainer><BarChart data={stats.topPrimitives.slice(0,7)} layout="vertical" margin={{left:10}}><XAxis type="number" allowDecimals={false} stroke="#8d8f7c"/><YAxis dataKey="name" type="category" width={145} stroke="#727864" tick={{fontSize:11}}/><Tooltip contentStyle={{background:'#fcfaf4',border:'1px solid #d6d1c3',color:'#334532'}}/><Bar dataKey="count" fill="#6b805d" radius={[0,5,5,0]}/></BarChart></ResponsiveContainer></div></div>
    </div>
    <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden"><h2 className="font-semibold p-5 border-b border-gray-800">Recent analyses</h2><table className="w-full text-sm text-left"><thead className="text-gray-500"><tr><th className="p-4">Source snapshot</th><th>State</th><th>Findings</th><th>Started</th></tr></thead><tbody>{recent.map(s=><tr key={s.id} className="border-t border-gray-800"><td className="p-4"><Link className="text-cyan-300" to={`/scans/${s.id}`}>{s.projectName}</Link><p className="text-xs text-gray-500 mt-1">{s.githubUrl}</p></td><td><Badge variant={s.status==='FAILED'?'critical':'pending'}>{s.status}</Badge></td><td>{s.totalFindings}</td><td className="text-gray-500">{new Date(s.createdAt).toLocaleString()}</td></tr>)}</tbody></table>{!recent.length&&<p className="p-8 text-gray-500">No scans yet. Start with an approved source snapshot.</p>}</div>
  </div>;
}
