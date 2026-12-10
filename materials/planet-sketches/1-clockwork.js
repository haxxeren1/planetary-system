/* Sketch 1: a clockwork model of the planets. Position tells you what needs you. */
(()=>{const T=THREE,{chats,rnd,tex,screen}=K,scene=new T.Scene(),cam=new T.PerspectiveCamera(34,1,.1,100);cam.position.set(0,9,15.5);cam.lookAt(0,.9,0);
const brassM=tex(256,256,(x)=>{const g=x.createLinearGradient(40,0,200,256);[[0,'#fff3c4'],[.25,'#e3b75c'],[.5,'#9a6a26'],[.62,'#d9a94f'],[.8,'#6b4416'],[1,'#3b240c']].forEach(a=>g.addColorStop(...a));x.fillStyle=g;x.fillRect(0,0,256,256)});
const brass=new T.MeshMatcapMaterial({matcap:brassM});const amb=new T.HemisphereLight(0xffffff,0x334433,.6),key=new T.DirectionalLight(0xffffff,.8),lamp=new T.PointLight(0xffd38a,.6,20);key.position.set(-5,9,6);lamp.position.set(0,2.6,0);scene.add(amb,key,lamp);
const cyl=(r,h,m,seg=24)=>new T.Mesh(new T.CylinderGeometry(r,r,h,seg),m),add=(p,m,x=0,y=0,z=0)=>{m.position.set(x,y,z);p.add(m);return m};
const dial=tex(1024,1024,(x)=>{x.fillStyle='#2c6a5c';x.fillRect(0,0,1024,1024);x.translate(512,512);x.strokeStyle='#d9b262';chats.forEach((c,i)=>{x.lineWidth=2.5;x.beginPath();x.arc(0,0,(1.75+i*.72)/7*512,0,7);x.stroke()});for(let i=0;i<120;i++){x.save();x.rotate(i*Math.PI/60);x.lineWidth=i%10?2:6;x.beginPath();x.moveTo(0,-505);x.lineTo(0,i%10?-492:-478);x.stroke();x.restore()}
 x.fillStyle='#ffd23f';x.beginPath();x.moveTo(0,478);x.lineTo(-20,506);x.lineTo(20,506);x.fill()});
const top=new T.Mesh(new T.CircleGeometry(7,96),new T.MeshLambertMaterial({map:dial}));top.rotation.x=-Math.PI/2;scene.add(top);add(scene,new T.Mesh(new T.CylinderGeometry(7.15,7.3,.5,96),brass),0,-.27,0);
add(scene,cyl(.16,2.2,brass),0,1.1,0);const sun=add(scene,new T.Mesh(new T.SphereGeometry(.72,40,24),new T.MeshBasicMaterial({color:'#ffd98a'})),0,2.3,0);
for(let i=0;i<16;i++){const s=new T.Mesh(new T.ConeGeometry(.09,.42,8),brass),a=i*Math.PI/8;s.position.set(Math.cos(a)*1.02,Math.sin(a)*1.02,0);s.rotation.z=a-Math.PI/2;sun.add(s)}
const COL=[['#d8432e','#f4e6cf'],['#2c4fa3','#9fc4e8'],['#e0a53a','#fbe9b8'],['#e59aa0','#fff1ee'],['#6a3a5b','#d7a3b5'],['#e8e0cc','#b04a35'],['#7fb4c9','#24566b']];
const bodies=chats.map((c,i)=>{const r=1.75+i*.72,y=.55+i*.09,rad=.3+c.age*.24,pivot=new T.Group();scene.add(pivot);const arm=cyl(.035,r,brass,10);arm.rotation.z=Math.PI/2;arm.position.set(r/2,y,0);pivot.add(arm);add(pivot,cyl(.2-.012*i,.08,brass),0,y,0);
 const g=new T.Group();g.position.set(r,0,0);g.userData.chat=c;pivot.add(g);const rod=add(g,cyl(.035,1,brass,10));
 const [a,b]=COL[i],map=tex(256,128,(x)=>{x.fillStyle=a;x.fillRect(0,0,256,128);x.fillStyle=b;if(i%3===0){x.fillRect(0,50,256,28);x.fillRect(0,90,256,7)}else if(i%3===1)for(let k=0;k<8;k++){x.beginPath();x.arc(16+k*32,k%2?44:84,11,0,7);x.fill()}else for(let k=0;k<8;k++)x.fillRect(k*32,0,16,128)});
 const ball=add(g,new T.Mesh(new T.SphereGeometry(rad,48,32),new T.MeshPhongMaterial({map,shininess:90,specular:0x777777})));
 const halo=new T.Mesh(new T.TorusGeometry(rad*1.55,.035,10,60),brass);halo.rotation.x=1.25;g.add(halo);
 const flag=new T.Group();add(flag,cyl(.02,1,brass,8),0,.5,0);const cloth=new T.Mesh(new T.PlaneGeometry(.6,.36),new T.MeshBasicMaterial({color:'#ffd23f',side:2}));add(flag,cloth,.3,.82,0);ball.parent.add(flag);
 let pic;if(c.fam!==undefined){pic=new T.Group();add(pic,new T.Mesh(new T.PlaneGeometry(1.42,.96),brass),0,0,-.02);add(pic,new T.Mesh(new T.PlaneGeometry(1.3,.85),new T.MeshBasicMaterial({map:screen(c.fam)})));add(pic,cyl(.02,.6,brass,8),0,-.7,-.04);g.add(pic)}
 const start=[-Math.PI/2,2.75,.35,4.2,5.5,3.5,5.95][i];return{c,r,r0:r,len:c.state==='waiting'?5.4:r,arm,pivot,g,rod,ball,halo,flag,pic,rad,y,lift:.55,a:start,home:start}});
const hemi=new T.Color();
K.start({title:'Clockwork',line:'A brass model of the planets. Busy chats travel around the sun. One that needs you swings to the front and raises a flag.',scene,cam,hfov:56,vfov:34,
 tod:{dawn:{bg:'linear-gradient(#f0b49b,#dd8f86)',ink:'#3a1512',a:.6,k:.75,l:.5,kc:'#ffd9b8'},day:{bg:'linear-gradient(#e3b3ac,#c98f8b)',ink:'#33120f',a:.65,k:.8,l:.3,kc:'#ffffff'},dusk:{bg:'linear-gradient(#7d2f3c,#4c1b2a)',ink:'#ffe9dc',a:.42,k:.45,l:.9,kc:'#ffb187'},night:{bg:'linear-gradient(#22304f,#141d36)',ink:'#e6ecff',a:.3,k:.25,l:1.25,kc:'#a9bcff'}},
 time(p){amb.intensity=p.a;key.intensity=p.k;lamp.intensity=p.l;key.color.set(p.kc)},
 at(c,v){const b=bodies[c.i];b.g.getWorldPosition(v);v.y+=b.y+b.lift-b.rad-.12},
 frame(t,dt,e){let w=0;const need=bodies.filter(b=>b.c.state==='waiting');
  bodies.forEach(b=>{const s=b.c.state;let lift=.45;if(s==='working')b.a+=dt*.3;if(s==='waiting'){const k=need.indexOf(b),goal=-Math.PI/2-(k-(need.length-1)/2)*.5;let d=(goal-b.a)%(2*Math.PI);if(d>Math.PI)d-=2*Math.PI;if(d<-Math.PI)d+=2*Math.PI;b.a+=d*e*.6;lift=.9}b.len+=((s==='waiting'?5.4:b.r0)-b.len)*e*.8;b.g.position.x=b.len;b.arm.position.x=b.len/2;b.arm.scale.y=b.len/b.r0;
   b.lift+=(lift-b.lift)*e;b.pivot.rotation.y=b.a;const y=b.y+b.lift;b.ball.position.y=y;b.halo.position.y=y;b.rod.position.y=b.y+b.lift/2;b.rod.scale.y=b.lift;if(s==='working')b.ball.rotation.y+=dt*1.5;
   b.halo.visible=s==='done';b.halo.rotation.z=t;b.flag.visible=s==='waiting';b.flag.position.set(Math.cos(b.a)*b.rad*1.3,y,Math.sin(b.a)*b.rad*1.3);b.flag.rotation.y=-b.a+Math.sin(t*3)*.15;if(b.pic){b.pic.position.y=y+b.rad+1.05;b.pic.rotation.y=-b.a}});sun.rotation.y=Math.sin(t*.3)*.15}})})();
