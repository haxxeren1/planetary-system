/* Shared by the three sketches: sample chats, the time buttons, labels, clicking. Names are made up. */
window.K=(()=>{
const T=THREE,q=new URLSearchParams(location.search),still=matchMedia('(prefers-reduced-motion: reduce)').matches;
const SAY={idle:'',working:'working',waiting:'needs you',done:'done'},ORDER=['idle','working','waiting','done'];
const chats=[['Checkout','waiting',.85,0],['Onboarding','working',.7,1],['Settings','working',.45,2],['Icons','done',.3],['Pricing','idle',.6,3],['Research','idle',1],['Bug fixes','idle',.12]].map(([name,state,age,fam],i)=>({i,name,state,age,fam}));
let seed=7;const rnd=(a=1,b)=>{seed=(seed*16807)%2147483647;const r=seed/2147483647;return b===undefined?r*a:a+r*(b-a)};
const h3=(x,y,z)=>{const s=Math.sin(x*127.1+y*311.7+z*74.7)*43758.5453;return s-Math.floor(s)},mix=(a,b,t)=>a+(b-a)*t;
function noise(x,y,z){const X=Math.floor(x),Y=Math.floor(y),Z=Math.floor(z),f=v=>v*v*(3-2*v),u=f(x-X),v=f(y-Y),w=f(z-Z),g=(a,b,c)=>h3(X+a,Y+b,Z+c);
 return mix(mix(mix(g(0,0,0),g(1,0,0),u),mix(g(0,1,0),g(1,1,0),u),v),mix(mix(g(0,0,1),g(1,0,1),u),mix(g(0,1,1),g(1,1,1),u),v),w)}
function tex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.encoding=T.sRGBEncoding;t.anisotropy=8;return t}
/* a stand-in prototype picture */
const PAL=[['#fff','#1f4fd8','#e4eaf8'],['#fff3e0','#e2572b','#f7d9b5'],['#e9f5ee','#167a52','#c5e5d3'],['#f6ebff','#7a35c9','#dfc9f3']];
function screen(n){const [bg,ac,soft]=PAL[n];return tex(640,420,(x)=>{const r=(a,b,w,h,c)=>{x.fillStyle=c;x.fillRect(a,b,w,h)};r(0,0,640,420,bg);r(0,0,640,52,ac);r(28,20,90,12,'#fff');r(560,18,52,16,'#ffffffaa');
 if(n===0){r(28,90,340,26,'#222');for(let i=0;i<4;i++)r(28,140+i*62,340,44,soft);r(410,90,200,230,soft);r(430,270,160,34,ac)}
 if(n===1){r(150,96,340,30,'#222');r(200,142,240,14,soft);for(let i=0;i<3;i++)r(70+i*175,190,150,150,soft);r(240,364,160,34,ac)}
 if(n===2){r(28,80,150,310,soft);for(let i=0;i<5;i++){r(210,90+i*60,260,16,'#222');r(540,86+i*60,56,26,i%2?soft:ac)}}
 if(n===3){for(let i=0;i<3;i++){r(34+i*196,90,176,290,i===1?ac:soft);r(56+i*196,116,80,20,i===1?'#fff':'#222');for(let j=0;j<4;j++)r(56+i*196,170+j*34,120,10,'#00000030');r(56+i*196,330,130,28,i===1?'#fff':ac)}}})}
function start(o){
 const cv=document.createElement('canvas');document.body.prepend(cv);const R=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true});R.setPixelRatio(Math.min(devicePixelRatio,2));R.outputEncoding=T.sRGBEncoding;
 const hud=document.createElement('div');hud.className='hud'+(o.title==='Clockwork'?' top':'');hud.innerHTML=`<h1>${o.title}</h1><p>${o.line}</p>`;document.body.append(hud);
 const nav=document.createElement('nav');nav.setAttribute('aria-label','Sketches');nav.innerHTML=[['1-clockwork','Clockwork'],['2-small-worlds','Small worlds'],['3-drive-in','Drive-in']].map(([f,n])=>`<a href="${f}.html"${n===o.title?' aria-current="page"':''}>${n}</a>`).join('');document.body.append(nav);
 const tod=document.createElement('div');tod.className='tod';tod.setAttribute('role','group');tod.setAttribute('aria-label','Time of day');tod.innerHTML=[['dawn','Morning'],['day','Day'],['dusk','Evening'],['night','Night']].map(([k,n])=>`<button data-t="${k}">${n}</button>`).join('');document.body.append(tod);
 const setT=k=>{const p=o.tod[k];document.documentElement.style.setProperty('--bg',p.bg);document.documentElement.style.setProperty('--ink',p.ink);tod.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===k));o.time(p,k)};
 tod.onclick=e=>{const b=e.target.closest('button');if(b)setT(b.dataset.t)};
 const say=c=>{c.el.dataset.s=c.state;c.el.innerHTML=c.name+`<i>${SAY[c.state]}</i>`;c.el.setAttribute('aria-label',c.name+(SAY[c.state]?', '+SAY[c.state]:', quiet')+'. Click to change its state.')};
 const next=c=>{c.state=ORDER[(ORDER.indexOf(c.state)+1)%4];say(c)};
 chats.forEach(c=>{c.el=document.createElement('button');c.el.className='lb';c.el.onclick=()=>next(c);document.body.append(c.el);say(c)});
 setT(o.tod[q.get('t')]?q.get('t'):'day');
 const ray=new T.Raycaster(),m=new T.Vector2();cv.onclick=e=>{m.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2);ray.setFromCamera(m,o.cam);const h=ray.intersectObjects(o.scene.children,true).find(h=>{let n=h.object;while(n&&!n.userData.chat)n=n.parent;return n});if(h){let n=h.object;while(!n.userData.chat)n=n.parent;next(n.userData.chat)}};
 const fit=()=>{R.setSize(innerWidth,innerHeight,false);o.cam.aspect=innerWidth/innerHeight;const need=2*Math.atan(Math.tan(o.hfov*Math.PI/360)/o.cam.aspect)*180/Math.PI;o.cam.fov=Math.max(o.vfov,need);o.cam.updateProjectionMatrix()};addEventListener('resize',fit);fit();
 let t=0,last=performance.now();const v=new T.Vector3();
 (function loop(now){requestAnimationFrame(loop);now=now||performance.now();let dt=Math.min(.05,Math.max(0,(now-last)/1000));last=now;const ease=1-Math.exp(-dt*4);if(!still)t+=dt;o.frame(t,still?0:dt,ease);o.scene.updateMatrixWorld();
  chats.forEach(c=>{o.at(c,v);v.project(o.cam);const x=(v.x+1)/2*innerWidth,w=c.el.offsetWidth/2,X=Math.max(8+w,Math.min(innerWidth-8-w,x));c.el.style.transform=`translate(${X.toFixed(1)}px,${((1-v.y)/2*innerHeight).toFixed(1)}px) translate(-50%,0)`});R.render(o.scene,o.cam)})()}
return{chats,rnd,noise,tex,screen,start,mix}})();
