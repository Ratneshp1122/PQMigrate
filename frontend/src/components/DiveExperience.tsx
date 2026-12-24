import { useEffect, useRef, useState } from 'react';
import { ArrowDown, ArrowUpRight, Pause, Play } from 'lucide-react';
import { Link } from 'react-router-dom';

type V = { x:number; y:number; z:number };
type Screen = { x:number; y:number; depth:number; scale:number };
type Mode = 'signature'|'transport';
const clamp=(x:number,a=0,b=1)=>Math.max(a,Math.min(b,x));
const mix=(a:number,b:number,t:number)=>a+(b-a)*t;
const smooth=(a:number,b:number,x:number)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t);};
const vector=(x:number,y:number,z:number):V=>({x,y,z});
const sub=(a:V,b:V)=>vector(a.x-b.x,a.y-b.y,a.z-b.z);
const dot=(a:V,b:V)=>a.x*b.x+a.y*b.y+a.z*b.z;
const cross=(a:V,b:V)=>vector(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);
const unit=(a:V)=>{const n=Math.hypot(a.x,a.y,a.z)||1;return vector(a.x/n,a.y/n,a.z/n);};
const lerpV=(a:V,b:V,t:number)=>vector(mix(a.x,b.x,t),mix(a.y,b.y,t),mix(a.z,b.z,t));
const chapters=[
  {label:'Source code',title:'Start at the application.',copy:'An ordinary source file. Follow the highlighted call into the cryptography beneath it.'},
  {label:'Cryptographic call',title:'Enter the function.',copy:'The camera moves into the call itself. Its key, arguments and context establish what the operation is intended to do.'},
  {label:'Semantic role',title:'Follow its purpose.',copy:'Signing authenticates a message. Key transport carries a secret used by a separate data cipher. The migration direction depends on that distinction.'},
  {label:'Inside the operation',title:'Examine the construction.',copy:'Follow a simplified cryptographic pipeline, from the input and encoding to the public-key operation and its output.'},
  {label:'Binary representation',title:'Beneath the abstraction.',copy:'Messages, keys and outputs are encoded as bits. The camera follows their binary representation deeper into the system.'},
  {label:'Migration agent',title:'Assemble a proposed change.',copy:'An illustrative agent identifies the classical interface and assembles a post-quantum migration direction with its review requirements.'},
  {label:'Post-quantum direction',title:'A different mathematical foundation.',copy:'The lattice-inspired scene represents a proposed standardized migration direction. It is conceptual geometry, not a quantum-state encryption implementation.'},
];
const stops=[0,.14,.28,.41,.55,.72,.9];
const cameraStops=[
  {p:0,pos:vector(0,5,45),look:vector(0,0,0)},
  {p:.14,pos:vector(-1,1,22),look:vector(-1,-1,0)},
  {p:.25,pos:vector(-1,-1,6),look:vector(-1,-1,-15)},
  {p:.34,pos:vector(-8,7,-12),look:vector(0,0,-40)},
  {p:.46,pos:vector(9,2,-32),look:vector(11,0,-49)},
  {p:.56,pos:vector(11,0,-63),look:vector(11,0,-100)},
  {p:.7,pos:vector(11,0,-136),look:vector(11,0,-178)},
  {p:.82,pos:vector(18,7,-171),look:vector(11,0,-207)},
  {p:1,pos:vector(13,5,-205),look:vector(11,0,-239)},
];
function cameraAt(p:number){let i=0;while(i<cameraStops.length-2&&p>cameraStops[i+1].p)i++;const a=cameraStops[i],b=cameraStops[i+1];const t=smooth(a.p,b.p,p);return {pos:lerpV(a.pos,b.pos,t),look:lerpV(a.look,b.look,t)};}

function renderScene(ctx:CanvasRenderingContext2D,w:number,h:number,p:number,mode:Mode,time:number,still:boolean){
  ctx.clearRect(0,0,w,h);
  const camera=cameraAt(p),forward=unit(sub(camera.look,camera.pos));
  const right=unit(cross(forward,vector(0,1,0))),up=cross(right,forward);
  const focal=Math.min(w*.95,h*1.05),cy=h*(w<650?.43:.45);
  function project(point:V):Screen|null {const d=sub(point,camera.pos),z=dot(d,forward);if(z<.65)return null;return{x:w/2+dot(d,right)*focal/z,y:cy-dot(d,up)*focal/z,depth:z,scale:focal/z};}
  function line(a:V,b:V,color:string,alpha=1,width=1){const aa=project(a),bb=project(b);if(!aa||!bb)return;ctx.save();ctx.globalAlpha=clamp(alpha);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(aa.x,aa.y);ctx.lineTo(bb.x,bb.y);ctx.stroke();ctx.restore();}
  function dotAt(point:V,radius:number,color:string,alpha=1){const a=project(point);if(!a)return;const r=clamp(radius*a.scale,.7,12);ctx.save();ctx.globalAlpha=clamp(alpha);ctx.fillStyle=color;ctx.beginPath();ctx.arc(a.x,a.y,r,0,Math.PI*2);ctx.fill();ctx.restore();}
  function label(point:V,text:string,color='#40543e',size=11,alpha=1){const a=project(point);if(!a)return;ctx.save();ctx.globalAlpha=clamp(alpha);ctx.textAlign='center';ctx.fillStyle=color;ctx.font=`${size}px "Courier New",monospace`;ctx.fillText(text,a.x,a.y);ctx.restore();}
  function panel(center:V,width:number,height:number,title:string,rows:string[],highlight:number,alpha:number,proposal=false){
    if(alpha<.005)return;
    const tl=project(vector(center.x-width/2,center.y+height/2,center.z)),tr=project(vector(center.x+width/2,center.y+height/2,center.z)),bl=project(vector(center.x-width/2,center.y-height/2,center.z));
    if(!tl||!tr||!bl)return;
    ctx.save();ctx.globalAlpha=clamp(alpha);ctx.transform((tr.x-tl.x)/760,(tr.y-tl.y)/760,(bl.x-tl.x)/460,(bl.y-tl.y)/460,tl.x,tl.y);
    ctx.shadowColor='#35442d22';ctx.shadowBlur=35;ctx.shadowOffsetY=18;ctx.fillStyle=proposal?'#e7ecde':'#fbf8ed';ctx.fillRect(0,0,760,460);ctx.shadowBlur=0;ctx.shadowOffsetY=0;
    ctx.strokeStyle='#9aa38a';ctx.lineWidth=1;ctx.strokeRect(0,0,760,460);
    ctx.fillStyle='#e4e7d8';ctx.fillRect(0,0,760,54);ctx.fillStyle='#67785a';[22,39,56].forEach(x=>{ctx.beginPath();ctx.arc(x,27,4,0,7);ctx.fill();});
    ctx.font='12px "Courier New",monospace';ctx.fillStyle='#526349';ctx.fillText(title,86,32);ctx.fillStyle='#8c9279';ctx.fillText(proposal?'MIGRATION PROPOSAL':'APPLICATION / SOURCE',550,32);
    rows.forEach((text,i)=>{const y=99+i*36;if(i===highlight){ctx.fillStyle='#d4dfbe';ctx.fillRect(1,y-25,758,36);ctx.fillStyle='#6c8050';ctx.fillRect(1,y-25,4,36);}ctx.fillStyle='#9d9d83';ctx.font='13px "Courier New",monospace';ctx.fillText(String(i+1).padStart(2,'0'),22,y);ctx.fillStyle=i===highlight?'#304c35':text.startsWith('+')?'#3e6240':text.startsWith('-')?'#a16f50':'#66735a';ctx.font=`${i===highlight?'bold ':''}17px "Courier New",monospace`;ctx.fillText(text,64,y);});
    ctx.strokeStyle='#d8dbc9';ctx.beginPath();ctx.moveTo(18,420);ctx.lineTo(740,420);ctx.stroke();ctx.font='10px "Courier New",monospace';ctx.fillStyle='#7e876e';ctx.fillText(proposal?'HUMAN REVIEW REQUIRED / NOT APPLIED':'ILLUSTRATIVE SOURCE / STATIC ANALYSIS',24,440);ctx.restore();
  }
  // A shared perspective grid remains behind the whole journey; every scene inhabits one world.
  const floorAlpha=.15*(1-smooth(.46,.65,p));
  for(let x=-40;x<=40;x+=4)line(vector(x,-10,12),vector(x,-10,-170),'#aeb598',floorAlpha);
  for(let z=8;z>=-170;z-=8)line(vector(-40,-10,z),vector(40,-10,z),'#aeb598',floorAlpha);

  // The final lattice is physically behind the binary corridor, so the camera reaches it naturally.
  const latticeAlpha=smooth(.63,.78,p);
  if(latticeAlpha>.001){
    const angle=(still?0:time*.000025)+(p-.7)*1.8;
    function lattice(i:number,j:number,k:number):V {const x=i*2.1,y=j*2.1,z=k*2.1;const wave=Math.sin(i*.55+j*.38+p*4)*.55;return vector(11+x*Math.cos(angle)-z*Math.sin(angle),y+wave,-233+x*Math.sin(angle)+z*Math.cos(angle));}
    const points:V[]=[];
    for(let i=-5;i<=5;i++)for(let j=-4;j<=4;j++)for(let k=-4;k<=4;k++){
      const a=lattice(i,j,k);points.push(a);
      if(i<5)line(a,lattice(i+1,j,k),'#738a60',latticeAlpha*.16);
      if(j<4&&k%2===0)line(a,lattice(i,j+1,k),'#9caa83',latticeAlpha*.16);
      if(k<4&&i%2===0)line(a,lattice(i,j,k+1),'#a28c59',latticeAlpha*.12);
    }
    points.sort((a,b)=>(project(b)?.depth||0)-(project(a)?.depth||0)).forEach((a,i)=>dotAt(a,i%17===0?.09:.035,i%17===0?'#a68b51':'#647d51',latticeAlpha*.72));
    // A continuous orbital trace suggests a high-dimensional diagram, without claiming a Hilbert-space construction.
    for(let ring=0;ring<3;ring++)for(let t=0;t<100;t++){
      const a=t/100*Math.PI*2,b=(t+1)/100*Math.PI*2;
      const orbit=(q:number)=>vector(11+13*Math.cos(q),8*Math.sin(q+ring*.7),-233+8*Math.sin(q+ring*1.1));
      line(orbit(a),orbit(b),'#9d8a5b',latticeAlpha*.2);
    }
    label(vector(11,-12,-233),'LATTICE-INSPIRED STATE-SPACE VISUAL','#70815d',9,latticeAlpha);
  }

  const graphAlpha=smooth(.2,.3,p)*(1-smooth(.48,.56,p));
  if(graphAlpha>.001){
    const names=mode==='signature'?['MESSAGE','DIGEST','ENCODING','RSA PRIVATE OP.','SIGNATURE']:['SESSION KEY','CONTENT CIPHER','OAEP ENCODING','RSA PUBLIC OP.','WRAPPED KEY'];
    const positions=names.map((_,i)=>vector(-12+i*8,Math.sin(i*.8)*1.3,-34-i*5));
    positions.forEach((a,i)=>{if(i<4){line(a,positions[i+1],'#80916b',graphAlpha,.9);const t=still?.5:(time*.0004+i*.2)%1;dotAt(lerpV(a,positions[i+1],t),.14,'#a68b50',graphAlpha);}
      const r=2.1;for(let q=0;q<4;q++){const x=q===0||q===3?-r:r,y=q<2?r:-r;const nq=(q+1)%4,nx=nq===0||nq===3?-r:r,ny=nq<2?r:-r;line(vector(a.x+x,a.y+y,a.z),vector(a.x+nx,a.y+ny,a.z),'#7e9067',graphAlpha,1.2);line(vector(a.x+x,a.y+y,a.z),vector(a.x+x,a.y+y,a.z-1.2),'#9aa284',graphAlpha*.7);}
      dotAt(a,.34,i===3?'#a78d55':'#687f55',graphAlpha);label(vector(a.x,a.y-3.3,a.z),names[i],'#455e40',10,graphAlpha);label(vector(a.x,a.y+.8,a.z),i===3?'RSA':String(i+1).padStart(2,'0'),'#51664b',12,graphAlpha);if(i===3)label(vector(a.x,a.y-4.5,a.z),mode==='signature'?'s = EM^d mod n':'c = EM^e mod n','#8b805b',9,graphAlpha);
    });
    label(vector(3,-7,-43),mode==='signature'?'ENCODE → SIGN → VERIFY':'ENCODE → WRAP → RECOVER THE KEY','#8d917a',9,graphAlpha);
  }

  const bitsAlpha=smooth(.42,.52,p)*(1-smooth(.77,.87,p));
  if(bitsAlpha>.001){
    const bits=[];
    for(let ring=0;ring<30;ring++)for(let j=0;j<14;j++){
      const angle=j/14*Math.PI*2+ring*.37;const radius=5.4+((j*7+ring*3)%9)*.8;
      const pos=vector(11+Math.cos(angle)*radius,Math.sin(angle)*radius,-68-ring*4.5);
      const a=project(pos);if(a&&a.x>-80&&a.x<w+80&&a.y>-80&&a.y<h+80)bits.push({a,bit:(j+ring*3)%2});
    }
    bits.sort((a,b)=>b.a.depth-a.a.depth).forEach(({a,bit})=>{ctx.save();ctx.globalAlpha=bitsAlpha*clamp(1-a.depth/130,.08,.8);ctx.fillStyle=bit?'#586f4c':'#a78f5c';ctx.font=`${clamp(a.scale*.5,8,58)}px "Courier New",monospace`;ctx.fillText(String(bit),a.x,a.y);ctx.restore();});
    for(let i=0;i<8;i++){const a=i*Math.PI/4;line(vector(11+Math.cos(a)*6,Math.sin(a)*6,-68),vector(11+Math.cos(a)*6,Math.sin(a)*6,-198),'#b5b99b',bitsAlpha*.12);}
  }

  const sourceAlpha=1-smooth(.205,.285,p);
  const sourceRows=mode==='signature'?['from crypto_provider import load_key','','def authenticate(message):','    key = load_private_key()','    signature = key.sign(message, ...)','    return signature','','# Public-key verification follows']:['from crypto_provider import load_key','','session_key = random_key()','ciphertext = aes_gcm(session_key, data)','wrapped_key = public_key.encrypt(','    session_key, OAEP(...)',')','# Recipient recovers the payload key'];
  panel(vector(0,0,0),27,16,'application.py',sourceRows,4,sourceAlpha);
  const roleAlpha=smooth(.23,.29,p)*(1-smooth(.37,.43,p));
  label(vector(-1,6,-24),mode==='signature'?'ROLE: DIGITAL SIGNATURE':'ROLE: KEY TRANSPORT','#6b7958',16,roleAlpha);
  label(vector(-1,4.5,-24),mode==='signature'?'PRIVATE KEY · SIGN · PUBLIC VERIFICATION':'SESSION KEY · WRAPPING · PAYLOAD CIPHER','#9b8a61',9,roleAlpha);

  // A small technical assistant enters the same world and changes the proposal interface.
  const botAlpha=smooth(.7,.77,p),replace=smooth(.77,.88,p);
  if(botAlpha>.001){
    const bot=vector(mix(31,w<650?15:18,smooth(.7,.82,p)),3.4+(still?0:Math.sin(time*.0015)*.15),-199);
    const b=project(bot);if(b){const s=clamp(b.scale*.075,.65,3.1);ctx.save();ctx.translate(b.x,b.y);ctx.scale(s,s);ctx.globalAlpha=botAlpha;
      ctx.strokeStyle='#596f4e';ctx.fillStyle='#e0e4d2';ctx.lineWidth=1.3;ctx.beginPath();ctx.roundRect(-23,-28,46,34,8);ctx.fill();ctx.stroke();
      ctx.fillStyle='#48613f';ctx.beginPath();ctx.roundRect(-16,-20,32,18,5);ctx.fill();ctx.fillStyle='#f5eed6';ctx.fillRect(-10,-14,5,5);ctx.fillRect(5,-14,5,5);
      ctx.strokeStyle='#8e794e';ctx.beginPath();ctx.moveTo(0,-28);ctx.lineTo(0,-39);ctx.stroke();ctx.fillStyle='#a99052';ctx.beginPath();ctx.arc(0,-41,3,0,7);ctx.fill();
      ctx.fillStyle='#6b805a';ctx.beginPath();ctx.roundRect(-16,12,32,25,6);ctx.fill();ctx.strokeStyle='#6b805a';ctx.lineWidth=5;ctx.beginPath();ctx.moveTo(-17,17);ctx.lineTo(-34,26);ctx.lineTo(-43,17);ctx.moveTo(17,17);ctx.lineTo(29,30);ctx.stroke();ctx.fillStyle='#c1b080';ctx.beginPath();ctx.arc(-44,16,4,0,7);ctx.fill();ctx.fillStyle='#485e42';ctx.fillRect(-12,38,8,8);ctx.fillRect(4,38,8,8);ctx.restore();
      line(vector(bot.x-3.5,bot.y-1.3,bot.z),vector(11,0,-209),'#a58b52',botAlpha*.7,1.2);
      label(vector(bot.x,bot.y-6,bot.z),'MIGRATION AGENT','#7b8267',8,botAlpha);
    }
    const portal=vector(11,0,-211);
    for(let i=0;i<60;i++){
      const angle=i/60*Math.PI*2,angle2=(i+1)/60*Math.PI*2;
      line(vector(portal.x+6.2*Math.cos(angle),portal.y+6.2*Math.sin(angle),portal.z),vector(portal.x+6.2*Math.cos(angle2),portal.y+6.2*Math.sin(angle2),portal.z),replace>.7?'#6c8652':'#a68d5a',botAlpha*.65,1.3);
    }
    label(vector(11,1,-210),replace>.6?(mode==='signature'?'ML-DSA':'ML-KEM + AEAD'):'RSA INTERFACE',replace>.6?'#4d7045':'#9a7950',18,botAlpha*(1-smooth(.9,.96,p)));
    label(vector(11,-1,-210),replace>.6?'PROPOSED DIRECTION / REVIEW REQUIRED':'CLASSICAL CONSTRUCTION','#7a8669',8,botAlpha*(1-smooth(.9,.96,p)));
  }
  const proposalAlpha=smooth(.88,.96,p);
  panel(vector(11,0,-243),24,14,'migration-proposal.diff',mode==='signature'?['Signature interface assessment','','- RSA signing provider','+ ML-DSA / SLH-DSA assessment','','  Verifier compatibility: review','  Encoding and key lifecycle: review','  Apply only after validation']:['Key-establishment assessment','','- RSA key-transport interface','+ ML-KEM + authenticated encryption','','  Protocol integration: review','  Peer authentication: review','  Apply only after validation'],3,proposalAlpha,true);
}

export default function DiveExperience(){
  const section=useRef<HTMLElement>(null),canvas=useRef<HTMLCanvasElement>(null),target=useRef(0),modeRef=useRef<Mode>('signature');
  const [progress,setProgress]=useState(0),[mode,setMode]=useState<Mode>('signature'),[reduced,setReduced]=useState(false),[paused,setPaused]=useState(false);
  const pausedRef=useRef(false);
  const phase=stops.reduce((n,s,i)=>progress>=s?i:n,0);
  useEffect(()=>{modeRef.current=mode;},[mode]);
  useEffect(()=>{pausedRef.current=paused;},[paused]);
  useEffect(()=>{
    const media=window.matchMedia('(prefers-reduced-motion: reduce)');const change=()=>setReduced(media.matches);change();media.addEventListener('change',change);return()=>media.removeEventListener('change',change);
  },[]);
  useEffect(()=>{
    const el=canvas.current,container=section.current;if(!el||!container)return;const context=el.getContext('2d');if(!context)return;
    let frame=0,current=0,alive=true,visible=false,lastUi=-1,width=0,height=0;
    const resize=()=>{const rect=el.getBoundingClientRect();width=rect.width;height=rect.height;const dpr=Math.min(window.devicePixelRatio||1,2);el.width=width*dpr;el.height=height*dpr;context.setTransform(dpr,0,0,dpr,0,0);};
    const update=()=>{const rect=container.getBoundingClientRect();target.current=clamp(-rect.top/Math.max(1,rect.height-window.innerHeight));};
    const draw=(time:number)=>{if(!alive)return;if(visible&&!document.hidden){current=reduced?target.current:mix(current,target.current,.13);if(Math.abs(current-target.current)<.0001)current=target.current;renderScene(context,width,height,current,modeRef.current,time,reduced||pausedRef.current);if(Math.abs(lastUi-current)>.003){lastUi=current;setProgress(current);}}frame=requestAnimationFrame(draw);};
    const observer=new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;},{rootMargin:'100px'});observer.observe(container);
    const sizing=new ResizeObserver(resize);sizing.observe(el);resize();update();frame=requestAnimationFrame(draw);
    window.addEventListener('scroll',update,{passive:true});window.addEventListener('resize',update);
    return()=>{alive=false;cancelAnimationFrame(frame);observer.disconnect();sizing.disconnect();window.removeEventListener('scroll',update);window.removeEventListener('resize',update);};
  },[reduced]);
  function jump(i:number){if(!section.current)return;const r=section.current.getBoundingClientRect();window.scrollTo({top:window.scrollY+r.top+(section.current.offsetHeight-window.innerHeight)*(stops[i]+.012),behavior:reduced?'auto':'smooth'});}
  return <>
    <section id="workflow" ref={section} className={`dive-experience ${reduced?'dive-reduced':''}`} aria-label="Continuous journey into cryptographic source code">
      <div className="dive-viewport">
        <canvas ref={canvas} aria-label="Scroll-driven 3D illustration: source code, cryptographic function, role, operation, binary tunnel, migration agent and lattice-inspired proposal" role="img"/>
        <div className="dive-vignette"/>
        <div className="dive-top"><div><span className="dive-live-dot"/><span>INSIDE THE CODE</span><small>INTERACTIVE WALKTHROUGH / ILLUSTRATIVE</small></div><div className="dive-mode" aria-label="Example operation"><button aria-pressed={mode==='signature'} onClick={()=>setMode('signature')}>Signature</button><button aria-pressed={mode==='transport'} onClick={()=>setMode('transport')}>Key transport</button><button className="dive-pause" onClick={()=>setPaused(!paused)} aria-label={paused?'Resume ambient motion':'Pause ambient motion'}>{paused?<Play size={12}/>:<Pause size={12}/>}</button></div></div>
        <div className="dive-depth"><span>DEPTH</span><b>{String(Math.round(progress*100)).padStart(3,'0')}</b><i style={{height:`${progress*100}%`}}/></div>
        <div className="dive-caption"><span className="eyebrow">{String(phase+1).padStart(2,'0')} / {chapters[phase].label}</span><h2>{chapters[phase].title}</h2><p>{chapters[phase].copy}</p>{phase===6&&<Link to="/scans/new">Open the real analysis workspace <ArrowUpRight size={13}/></Link>}</div>
        {phase>=5&&<div className="dive-concept-note">Lattice / state-space imagery is conceptual. PQC does not require a quantum computer. No automatic transformation is demonstrated.</div>}
        <div className="dive-bottom"><div className="dive-steps" aria-label="Journey navigation">{chapters.map((c,i)=><button key={c.label} onClick={()=>jump(i)} aria-label={`Go to ${c.label}`} aria-current={phase===i?'step':undefined} className={phase===i?'active':''}><i/><span>{String(i+1).padStart(2,'0')}</span></button>)}</div><span>SCROLL TO CONTINUE <ArrowDown size={12}/></span></div>
      </div>
    </section>
    {reduced&&<section className="reduced-chapters" aria-label="Complete journey without animation">{chapters.map((c,i)=><article key={c.label}><p className="eyebrow">{i+1} / {c.label}</p><h2>{c.title}</h2><p>{c.copy}</p></article>)}</section>}
  </>;
}
