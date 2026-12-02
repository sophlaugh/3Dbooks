/* Small original geometry engine. 3D vertices project through a rotating camera;
   every scene builds from the book plane. No remote libraries or generated code. */
window.World=class {
 constructor(canvas){this.c=canvas;this.ctx=canvas.getContext("2d");this.yaw=.61;this.kind="concept";this.paused=false;this.t=0;this.last=performance.now();this.reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;this.paused=this.reduced;this.active=false;requestAnimationFrame(t=>this.frame(t))}
 choose(text){const rules=[["sky",/telescope|observatory|moon|planet|stars|astronom/gi],["machine",/gear|motor|shaft|engine|machine|circuit|computer|algorithm/gi],["forest",/forest|tree|river|water|leaf|plant|ecosystem/gi],["library",/library|book|editor|congress|scholar|manuscript/gi]];let best=["concept",[]];for(const [name,re] of rules){const m=text.match(re)||[];if(m.length>best[1].length)best=[name,m]}this.kind=best[0];this.t=this.reduced?3:0;this.active=true;return this.kind}
 frame(now){let dt=Math.min((now-this.last)/1000,.04);this.last=now;if(this.active){if(!this.paused)this.t+=dt;this.draw()}requestAnimationFrame(t=>this.frame(t))}
 replay(){this.t=this.reduced?3:0}
 draw(){let ctx=this.ctx,w=this.c.width,h=this.c.height;ctx.clearRect(0,0,w,h);let yaw=this.yaw,co=Math.cos(yaw),si=Math.sin(yaw),e=.53,faces=[],t=this.t,rise=Math.min(1,t/1.4),grow=rise*rise*(3-2*rise);
 const transform=([x,y,z])=>{let a=x*co-z*si,b=x*si+z*co;return [a,y*Math.cos(e)+b*Math.sin(e),b*Math.cos(e)-y*Math.sin(e)]};
 const proj=p=>{let [x,y,z]=transform(p),s=620/(8+z*.55);return [w/2+x*s,h*.57-y*s,z]};
 const face=(vs,color)=>{let ps=vs.map(proj);faces.push({ps,color,depth:ps.reduce((v,p)=>v+p[2],0)/ps.length})};
 const box=(x,y,z,a,b,c,color,angle=0)=>{const vs=[];for(let k=0;k<8;k++){let xx=(k&1?1:-1)*a/2,zz=(k&4?1:-1)*c/2;vs.push([x+xx*Math.cos(angle)-zz*Math.sin(angle),y+(k&2?1:-1)*b/2,z+xx*Math.sin(angle)+zz*Math.cos(angle)])}const idx=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]];const shades=[.76,.9,.7,1,.8,.85];idx.forEach((ar,i)=>face(ar.map(k=>vs[k]),shade(color,shades[i])))};
 const cyl=(x,y,z,r,height,color,n=24,angle=0,gear=false)=>{let lo=[],hi=[];for(let i=0;i<n;i++){let a=i*2*Math.PI/n+angle,rr=r*(gear&&i%4<2?1.14:1);lo.push([x+Math.cos(a)*rr,y-height/2,z+Math.sin(a)*rr]);hi.push([x+Math.cos(a)*rr,y+height/2,z+Math.sin(a)*rr])}for(let i=0;i<n;i++)face([lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]],shade(color,.7+.24*Math.cos(i*2*Math.PI/n)));face(hi,color);face(lo,shade(color,.7))};
 function shade(c,f){let n=parseInt(c.slice(1),16);return "#"+[n>>16,(n>>8)&255,n&255].map(v=>Math.max(0,Math.min(255,Math.round(v*f))).toString(16).padStart(2,"0")).join("")}
 // Original physical miniature open volume and paper edges.
 box(0,-.09,0,6.4,.18,4.25,"#702c39");box(-1.54,.03,0,3.03,.17,4.02,"#e8d5a9",-0.01);box(1.54,.03,0,3.03,.17,4.02,"#e8d5a9",.01);box(0,.12,0,.06,.025,4.02,"#b6956a");
 // The left page is ruled; geometry is created only on the right spread.
 for(let i=0;i<13;i++)box(-1.56,.13,-1.65+i*.26,2.35,.008,.025,"#bda98a");
 const base=.15;
 if(this.kind==="machine"){
  for(const [x,z,r,n,velocity] of [[.85,-.58,.67,32,.7],[2.05,.25,.48,24,-.98],[.9,1.1,.39,20,1.15]]){let y=base+grow*.25;cyl(x,y,z,r,.22*grow,"#b88a4c",n,t*velocity,true);cyl(x,y+.06*grow,z,.1,.32*grow,"#6d5051")}
  box(1.5,base+.02,0,2.75,.04,3.2,"#b5a184");
 }else if(this.kind==="forest"){
  box(1.52,base+.03,0,2.75,.08,3.55,"#9aab81");for(let i=0;i<8;i++){let x=.38+(i%3)*1.04,z=-1.3+Math.floor(i/3)*1.05;let y=.58+(i%2)*.25;cyl(x,base+y*grow/2,z,.055,y*grow,"#805c38",8);for(let j=0;j<3;j++)cyl(x,base+(y*.7+j*.15)*grow,z,.34-j*.08,.26*grow,"#59775a",12)}
  for(let i=0;i<7;i++)box(1.58+Math.sin(i*.9)*.25,base+.09,-1.5+i*.48,.34,.02,.5,"#6594a2");
 }else if(this.kind==="sky"){
  cyl(1.5,base+.15*grow,0,1.12,.28*grow,"#9b8a79",32);cyl(1.5,base+.7*grow,0,.85,.9*grow,"#ddd0b8",32);cyl(1.5,base+1.18*grow,0,.63,.25*grow,"#735967",32);box(1.5,base+1.4*grow,0,.23,.2*grow,1.12,"#576879",t*.16);cyl(2.4,base+.14*grow,1.2,.22,.24*grow,"#c4b38e")
 }else if(this.kind==="library"){
  for(let i=0;i<3;i++){let x=.55+i*.92;box(x,base+.6*grow,-1.0,.75,1.2*grow,.25,"#72503c");for(let j=0;j<3;j++)for(let k=0;k<5;k++)box(x-.27+k*.13,base+(.18+j*.36)*grow,-.82,.095,.25*grow,.16,["#8c3c49","#657f82","#cfaa6d","#d2c5a2","#78616d"][(k+j)%5])}
  box(1.5,base+.35*grow,.65,1.3,.1*grow,.8,"#946c4e");for(let i=0;i<4;i++)box(1.2+i*.2,base+.46*grow,.65,.17,.12*grow,.3,"#c2a86d")
 }else{
  const pts=[[.5,-1],[2.5,-1],[.5,1],[2.5,1],[1.5,0]];for(let i=0;i<pts.length;i++){let [x,z]=pts[i],height=(.35+(i===4?.55:.1*Math.sin(t+i)))*grow;cyl(x,base+height/2,z,.18,height,"#8d5966",16);cyl(x,base+height+.12*grow,z,.26,.18*grow,"#c4a366",20);if(i<4){let dx=1.5-x,dz=-z;box((x+1.5)/2,base+.04,(z)/2,Math.hypot(dx,dz),.035,.045,"#ad9278",Math.atan2(dz,dx))}}
 }
 faces.sort((a,b)=>b.depth-a.depth);ctx.lineWidth=.7;for(const f of faces){ctx.beginPath();f.ps.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();ctx.fillStyle=f.color;ctx.fill();ctx.strokeStyle="#42342630";ctx.stroke()}
 }
};
