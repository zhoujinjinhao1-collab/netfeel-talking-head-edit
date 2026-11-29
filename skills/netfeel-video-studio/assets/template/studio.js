/* Parameterized semantic motion; no topic, school, source or timing is baked in. */
const studioBase=window.renderAt,stPerson=document.getElementById('person');
const stWrap=document.createElement('div');stWrap.id='st-person';stPerson.before(stWrap);stWrap.appendChild(stPerson);
const stBG=document.createElement('div');stBG.id='st-bg';document.getElementById('stage').insertBefore(stBG,document.getElementById('shade'));
const stArt=document.createElement('div');stArt.id='st-art';document.getElementById('stage').insertBefore(stArt,document.getElementById('graphic'));
const stMedia=document.createElement('div');stMedia.id='st-media';document.getElementById('stage').insertBefore(stMedia,document.getElementById('graphic'));
const stC=x=>Math.max(0,Math.min(1,x)),stE=x=>1-Math.pow(1-stC(x),4),stR=(t,a,d=.25)=>stE((t-a)/d);
const stB=(t,a)=>{const p=stC((t-a)/.4);return p===1?1:1-Math.exp(-8*p)*Math.cos(11*p)};
const stEsc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const stPop=(t,a,r=0)=>`opacity:${stR(t,a,.1)};transform:rotate(${r}deg) scale(${.6+.4*stB(t,a)});`;
const stRise=(t,a,r=0)=>`opacity:${stR(t,a)};transform:translateY(${(1-stR(t,a))*28}px) rotate(${r}deg);`;
const stPath=(d,p=1,color='currentColor',w=9)=>`<path d="${d}" pathLength="1" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1" stroke-dashoffset="${1-p}"/>`;
const stSVG=(body,v='0 0 900 300')=>`<svg viewBox="${v}" fill="none" xmlns="http://www.w3.org/2000/svg">${body}</svg>`;
const stLabel=(text,x,y,size=48,color='currentColor')=>`<text x="${x}" y="${y}" text-anchor="middle" fill="${color}" font-family="Plex,sans-serif" font-size="${size}">${stEsc(text)}</text>`;
function stAction(t,s){
 const a=s.at??s.start,p=stR(t,a,.5),e=stEsc,d=s.data||{},items=d.items||[],accent=s.layout==='paper'?'#446f51':'#ffe344';
 switch(s.action){
 case 'swap':return `<div class="st-swap"><b style="${stPop(t,a,-5)}transform:translateY(${-18*p}px) rotate(${-4-3*p}deg)">${e(d.left)}</b><strong style="${stRise(t,a+.18,3)}">${e(d.right)}</strong><i style="${stPop(t,d.verbAt??a+.35,-8)}">${e(d.verb||'')}</i>${stSVG(stPath('M210 170 H400 Q450 170 450 85 H650 M610 60 L655 85 L610 110',p,'#ff6b55',12))}</div>`;
 case 'stop':return `<div class="st-stop" style="${stPop(t,a,-3)}">${e(d.word)}<span>${stSVG(stPath('M10 35 L850 12',p,'#ff6b55',17),'0 0 900 60')}</span></div><div class="st-aside" style="${stRise(t,d.subAt??a+.45)}">${e(d.sub||'')}</div>`;
 case 'questions':{
  const active=items.filter(x=>t>=(x.at??a)).at(-1),icon=active?.icon||'question';let v='';
  if(icon==='ruler')v=stSVG(`<rect x="60" y="90" width="770" height="100" rx="8" fill="#ffe344" stroke="#14241f" stroke-width="5"/>${Array.from({length:24},(_,i)=>`<path d="M${80+i*32} 95 V${i%4===0?163:128}" stroke="#14241f" stroke-width="4"/>`).join('')}<path d="M400 10 H450 V45 L425 72 L400 45Z" fill="#ff6b55"/>`);
  else if(icon==='exam')v=stSVG(`<path d="M150 15 H650 L735 90 V260 H150Z" fill="#f9f8ef" stroke="#14241f" stroke-width="7"/><path d="M650 15 V90 H735 M200 90 H520 M200 145 H460 M200 200 H420" stroke="#14241f" stroke-width="7"/><circle cx="620" cy="175" r="62" stroke="#ff6b55" stroke-width="9"/>${stLabel('?',620,205,90,'#ff6b55')}`);
  else if(icon==='map')v=stSVG(`<path d="M80 150 Q260 15 430 150 T820 150" stroke="currentColor" stroke-width="7" stroke-dasharray="12 12"/><circle cx="80" cy="150" r="15" fill="#ffe344"/><circle cx="820" cy="150" r="15" fill="#ff6b55"/><g transform="translate(${80+stR(t,active.at??a,.8)*740} 140)"><path d="M-30 -3 L15 -35 L37 -30 L18 -8 L50 -5 L35 5 L7 8 L-10 35 L-23 35 L-13 9Z" fill="#ff6b55"/></g>`);
  else v=stSVG(stLabel('?',450,230,230,'#ff6b55'));
  return `<div class="st-focus-question" style="${stPop(t,active?.at??a,-2)}">${e(active?.text||d.prompt||'')}</div><div class="st-question-icon">${v}</div><div class="st-chips">${items.map((x,i)=>`<span style="${stPop(t,x.at??a,i%2?3:-3)}"><b>${String(i+1).padStart(2,'0')}</b>${e(x.short||x.text)}</span>`).join('')}</div>`;
 }
 case 'strike':return `<div class="st-strike" style="${stRise(t,a)}"><b>${e(d.text)}</b><span>${stSVG(stPath('M10 140 Q400 15 860 45',stR(t,d.strikeAt??a+.25,.25),'#ff6b55',18))}</span></div><div class="st-correction" style="${stPop(t,d.correctionAt??a+.6,-3)}">${e(d.correction||'')}</div>`;
 case 'fit':{const q=stR(t,d.fitAt??a,.5);return stSVG(`<g transform="translate(${-100*(1-q)} 0)"><path d="M30 35 H420 V100 C500 40 500 220 420 160 V245 H30Z" fill="#ffe344" stroke="#14241f" stroke-width="6"/>${stLabel(d.left,215,155,Math.min(54,330/Math.max(1,String(d.left).length)),'#14241f')}</g><g transform="translate(${100*(1-q)} 0)"><path d="M420 35 H870 V245 H420 V160 C500 220 500 40 420 100Z" fill="#f9f8ef" stroke="#14241f" stroke-width="6"/>${stLabel(d.right,650,155,Math.min(54,330/Math.max(1,String(d.right).length)),'#14241f')}</g>`);}
 case 'branches':{
  const n=Math.max(1,items.length),xs=items.map((_,i)=>n===1?450:100+i*700/(n-1));
  return stSVG(`${stLabel(d.center||'',450,55,52)}${xs.map((x,i)=>stPath(`M450 85 V125 H${x} V205`,stR(t,items[i].at??a+i*.18,.4),'currentColor',7)).join('')}${items.map((x,i)=>`<g style="opacity:${stR(t,x.at??a+i*.18)}"><rect x="${xs[i]-95}" y="205" width="190" height="75" rx="8" fill="#ffe344"/>${stLabel(x.text,xs[i],257,Math.min(48,160/Math.max(1,String(x.text).length)),'#14241f')}</g>`).join('')}`);
 }
 case 'link':{const q=stR(t,d.linkAt??a,.55);return stSVG(`<g transform="translate(${-75*(1-q)} 0)"><rect x="10" y="30" width="315" height="150" rx="15" fill="#f9f8ef"/>${stLabel(d.left,168,125,Math.min(52,280/Math.max(1,String(d.left).length)),'#14241f')}</g><g transform="translate(${75*(1-q)} 0)"><rect x="575" y="30" width="315" height="150" rx="15" fill="#ffe344"/>${stLabel(d.right,733,125,Math.min(52,280/Math.max(1,String(d.right).length)),'#14241f')}</g>${stPath('M325 90 H388 M510 125 H575',q,'#ff6b55',14)}<g opacity="${q}" transform="translate(450 97) rotate(-28)"><rect x="-75" y="-35" width="100" height="65" rx="32" stroke="#ff6b55" stroke-width="13"/><rect x="-15" y="-8" width="100" height="65" rx="32" stroke="#ff6b55" stroke-width="13"/></g>${stLabel(d.verb||'',450,270,62)}`);}
 case 'clock':return `<div class="st-clock">${stSVG(`<circle cx="150" cy="150" r="120" fill="#f9f8ef" stroke="#14241f" stroke-width="8"/><path d="M150 60 V150 H220" stroke="#ff6b55" stroke-width="12" stroke-linecap="round" transform="rotate(${p*100} 150 150)"/>`,'0 0 300 300')}<strong>${e(d.text)}</strong></div>`;
 case 'timeline':{
  const ticks=d.ticks||[],late=stR(t,d.lateAt??a+1),merge=stR(t,d.mergeAt??a+2),progress=stR(t,a,.95);
  return `<div class="st-time-label">${e(d.early)}</div>${stSVG(`<path d="M30 90 H870" stroke="currentColor" opacity=".2" stroke-width="10"/>${stPath('M30 90 H870',progress,accent,10)}${ticks.map((x,i)=>{const tx=30+i*840/Math.max(1,ticks.length-1);return `<circle cx="${tx}" cy="90" r="12" stroke="${accent}" stroke-width="5" fill="#14241f"/>${stLabel(x,tx,155,33)}`}).join('')}<circle cx="${30+840*progress}" cy="57" r="18" fill="${accent}"/>`,'0 0 900 190')}<div class="st-late-label" style="opacity:${late}">${e(d.late)}</div><div class="st-time-late" style="opacity:${late}">${stSVG(stPath('M40 75 H260 Q310 75 330 35 H470 M430 15 L475 35 L430 55',stR(t,(d.lateAt??a+1)+.2,.7),'#ff6b55',10),'0 0 900 110')}</div><div class="st-time-merge" style="opacity:${merge}">${stSVG(stPath('M20 25 H180 Q230 25 260 65 H460 M20 105 H180 Q230 105 260 65',merge,accent,8),'0 0 500 130')}<b>${e(d.mergeText||'')}</b></div>`;
 }
 case 'conclusion':return `<div class="st-conclusion"><span>${e(d.left)}</span><strong><i>${e(d.operator||'≠')}</i>${e(d.right)}</strong></div><div class="st-chips">${(d.recap||[]).map((x,i)=>`<span style="${stPop(t,(d.recapAt??a+.45)+i*.2,i%2?3:-3)}">${e(x)}</span>`).join('')}</div>`;
 case 'text':return `<div class="st-display ${s.font==='serif'?'serif':''}" style="${stPop(t,a,s.rotate||0)}">${e(d.text||'')}</div>`;
 default:return '';
 }
}
function stScene(t,s){const box=s.box||{},envelope=Math.min(stR(t,s.start,.13),stE((s.end-t)/.1));return `<section class="st-scene ${s.layout||'presenter'}" style="left:${box.x??65}px;top:${box.y??90}px;width:${box.w??950}px;height:${box.h??1100}px;opacity:${envelope}">${s.eyebrow?`<div class="st-eyebrow">${stEsc(s.eyebrow)}</div>`:''}${s.headline?`<h1 style="font-size:${s.fontSize||104}px">${stEsc(s.headline)}</h1>`:''}<div class="st-action" style="top:${s.bodyY??(s.headline?190:70)}px">${stAction(t,s)}</div>${s.note?`<div class="st-condition" style="top:${s.noteY??680}px">${stEsc(s.note).replace(/\n/g,'<br>')}</div>`:''}${s.source?`<div class="st-source" style="top:${s.sourceY??1000}px">${stEsc(s.source)}</div>`:''}</section>`;}
function stMediaHTML(t){return (FILM.broll||[]).filter(b=>t>=b.start&&t<b.end).map(b=>{
 let src=b.file;if(b.kind==='video'){const index=Math.max(1,Math.min(b.frameCount,Math.floor((t-b.start)*b.fps*(b.playbackRate||1)+1e-5)+1));src=b.frames+'/'+String(index).padStart(5,'0')+'.jpg';}
 const q=stR(t,b.start,.22),rot=b.rotate||0,zoom=(b.zoom?.[0]??1)+((b.zoom?.[1]??1)-(b.zoom?.[0]??1))*stC((t-b.start)/(b.end-b.start));
 return `<div class="st-real" data-asset="${stEsc(b.selectionId)}" style="left:${b.x}px;top:${b.y}px;width:${b.w}px;height:${b.h}px;opacity:${q};transform:translateY(${(1-q)*25}px) rotate(${rot}deg)"><div class="st-real-crop"><img src="${stEsc(src)}" style="object-fit:${b.fit};transform:scale(${zoom})">${(b.marks||[]).filter(m=>t>=m.start&&t<m.end).map(m=>`<i class="st-mark ${m.type||'underline'}" style="left:${m.x*100}%;top:${m.y*100}%;width:${m.w*100}%;height:${m.h*100}%;transform:scaleX(${stR(t,m.start,.3)})"></i>`).join('')}</div>${b.label?`<div class="st-real-label">${stEsc(b.label)}</div>`:''}${b.credit?`<div class="st-real-credit">${stEsc(b.credit)}</div>`:''}</div>`;
 }).join('');}
window.renderAt=async function(t){
 await studioBase(t);const s=(FILM.semanticScenes||[]).find(s=>t>=s.start&&t<s.end),layout=s?.layout||'presenter',presenter=s?.presenter||{mode:layout==='presenter'?'full':'window'};
 stBG.className=layout;stArt.innerHTML=s?stScene(t,s):'';stMedia.innerHTML=stMediaHTML(t);
 const windowed=presenter.mode==='window',r=presenter.rect||FILM.presenterDefaultRect||{x:595,y:850,w:420,h:570};
 Object.assign(stWrap.style,{display:presenter.mode==='hidden'?'none':'block',left:windowed?r.x+'px':'0px',top:windowed?r.y+'px':'0px',width:windowed?r.w+'px':'1080px',height:windowed?r.h+'px':'1920px',borderWidth:windowed?'6px':'0px',borderRadius:windowed?'18px':'0px',transform:windowed?`rotate(${presenter.rotate??-2}deg)`:'none',zIndex:windowed?'7':'0'});
 if(windowed){const crop=presenter.crop||{},w=crop.width||r.w*1.32;Object.assign(stPerson.style,{width:w+'px',height:w*1920/1080+'px',left:(crop.x??-r.w*.16)+'px',top:(crop.y??-r.w*.4)+'px',transform:'none'});}
 else Object.assign(stPerson.style,{width:'1080px',height:'1920px',left:'0px',top:'0px'});
 document.getElementById('shade').style.opacity=layout==='presenter'?'1':'0';document.getElementById('vignette').style.display=layout==='presenter'?'block':'none';
 document.getElementById('sub').style.top=(s?.subtitleY??1480)+'px';
 for(const el of stArt.querySelectorAll('h1,.st-display,.st-focus-question,.st-stop')){let size=parseFloat(getComputedStyle(el).fontSize);while(el.scrollWidth>el.clientWidth+2&&size>45){size-=1;el.style.fontSize=size+'px'}if(el.scrollWidth>el.clientWidth+3)throw Error('Semantic text needs new layout: '+el.textContent)}
 for(const im of stMedia.querySelectorAll('img')){try{await im.decode()}catch(e){throw Error('B-roll decode failed at '+t+'s: '+im.src)}}
};
window.READY=Promise.all([window.READY,document.fonts.load('800 120px StudioSerif')]);
