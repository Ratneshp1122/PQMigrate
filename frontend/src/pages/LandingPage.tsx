import { Link } from 'react-router-dom';
import { ArrowDown, ArrowUpRight, Layers, Code2, Fingerprint, GitBranch, FileCheck2, Shield } from 'lucide-react';
import DiveExperience from '@/components/DiveExperience';

function SourcePreview(){
  return <div className="source-preview"><div className="source-preview-frame"><div className="source-preview-title"><span>● ● ●</span><span>application.py</span><Code2 size={13}/></div><pre><span className="preview-comment"># A routine application function</span><span>def authenticate(message):</span><span>    key = load_private_key()</span><span className="preview-active">    signature = key.sign(</span><span>        message, padding, digest</span><span>    )</span><span>    return signature</span></pre><div className="source-preview-footer"><span>CRYPTOGRAPHIC CALL</span><span>↓ FOLLOW THE CODE</span></div></div><div className="source-preview-orbit"/><span className="source-preview-index">01 / THE SOURCE</span></div>;
}

export default function LandingPage(){
  return <div className="editorial-site">
    <header className="site-header"><Link className="wordmark" to="/" aria-label="PQMigrate home"><span className="brand-symbol"><Layers size={22}/></span>PQMigrate<span className="brand-period">.</span></Link><nav aria-label="Main navigation"><a href="#workflow">Walkthrough</a><a href="#architecture">Platform</a><Link className="nav-workspace" to="/overview">Workspace <ArrowUpRight size={15}/></Link></nav></header>
    <main>
      <section className="intro-section">
        <div className="intro-copy"><p className="eyebrow"><span/> EVIDENCE-DRIVEN CRYPTOGRAPHIC MIGRATION.</p><h1>Understand<br/>the cryptography<br/><em>within.</em></h1><p className="intro-description">A clearer view of the code you depend on.<br/>Discover cryptographic operations, understand their purpose, and plan the transition to post-quantum standards.</p><div className="intro-actions"><Link className="solid-link" to="/overview">Open workspace <ArrowUpRight size={17}/></Link><a className="text-link" href="#workflow">Enter the code <ArrowDown size={15}/></a></div><div className="intro-caption"><span className="caption-rule"/>Source-based analysis. Evidence-linked decisions.</div></div>
        <div className="intro-object"><div className="object-index"><span>FIG. 01</span><span>AN APPLICATION, BEFORE ANALYSIS</span></div><SourcePreview/><div className="object-footnote"><span className="small-square"/> Scroll into the source. Follow the operation beneath it.</div></div>
      </section>
      <div className="principle-strip"><span>01 / DISCOVERY</span><span>02 / ROLE ANALYSIS</span><span>03 / MIGRATION ASSESSMENT</span><span>04 / REVIEW &amp; VALIDATION</span></div>
      <DiveExperience/>
      <section className="platform-section" id="architecture"><div className="section-intro"><p className="eyebrow">A CONNECTED WORKFLOW</p><h2>From source evidence<br/><em>to migration decisions.</em></h2><p>Move from a source location to the evidence behind a recommendation. Keep the facts, the rule and the unresolved questions together.</p></div><div className="platform-modules">{[
        {icon:Code2,no:'01',title:'Source analysis',copy:'Inspect supported Python and Go patterns without executing target code.'},
        {icon:Fingerprint,no:'02',title:'Role resolution',copy:'Use identity and context evidence to establish what an operation does.'},
        {icon:GitBranch,no:'03',title:'Migration planning',copy:'Apply versioned rules, record prerequisites and preserve uncertainty.'},
        {icon:FileCheck2,no:'04',title:'Review & reporting',copy:'Inspect decision traces and export JSON, SARIF or a cryptographic inventory.'},
      ].map(m=><article key={m.no}><div className="module-top"><m.icon size={22}/><span>{m.no}</span></div><h3>{m.title}</h3><p>{m.copy}</p></article>)}</div></section>
      <section className="assurance-section"><div className="assurance-seal"><Shield size={27}/></div><div><p className="eyebrow">EVIDENCE BEFORE ACTION</p><h2>Knowing when to ask<br/>for a closer look.</h2></div><div><p>Unsupported conclusions should never become automatic changes. Unknown roles, conflicting evidence and migration blockers remain visible for review.</p><p className="assurance-note">Current migration recommendations are advisory. Remediation requires an appropriately validated transformation.</p><Link className="text-link" to="/overview">Inspect the workspace <ArrowUpRight size={16}/></Link></div></section>
      <section className="closing-section"><p className="eyebrow">FROM INVENTORY TO UNDERSTANDING</p><h2>A considered transition<br/>starts with the source.</h2><Link className="solid-link" to="/scans/new">Start an analysis <ArrowUpRight size={17}/></Link></section>
    </main><footer className="site-footer"><Link className="wordmark" to="/">PQMigrate.</Link><p>Evidence-driven post-quantum migration planning.</p><span>RESEARCH &amp; ENGINEERING / 2026</span></footer>
  </div>;
}
