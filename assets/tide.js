// A ruled surface between four cubic curves. The sail samples its position and
// its inclination from the first curve, including when the viewport changes.
(() => {
  const canvas=document.querySelector('.coast'),ctx=canvas.getContext('2d');
  const motion=document.querySelector('#motion');
  if(!ctx)return;
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  const boat=new Image();boat.src='assets/sail.svg';
  const stamp=document.createElement('canvas');stamp.width=240;stamp.height=224;
  const pen=stamp.getContext('2d');
  const light=['#f8f8f2','#194df2','#ff562d','#0a1c41'];
  const dark=['#091a39','#629bff','#ffac73','#f8f8f2'];
  const palette=dark.map((s,i)=>[light[i],s].map(h=>[1,3,5].map(n=>parseInt(h.slice(n,n+2),16))));
  const mix=(i,t)=>'rgb('+palette[i][0].map((x,k)=>Math.round(x+(palette[i][1][k]-x)*t)).join(',')+')';
  const theme=()=>Number(document.documentElement.dataset.theme==='dark');
  let night=theme(),target=night,time=0,frame=0,last=0,shown=true,w=0,h=0,ratio=1,small=false;
  let paused=false;
  try{paused=localStorage.getItem('tide-motion')==='off'}catch{}
  const blend=(a,b,c,d,t)=>a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t*t*t;
  const sample=(arr,j,t)=>[0,1].map(k=>blend(arr[j+k],arr[j+k+2],arr[j+k+4],arr[j+k+6],t));
  function draw(){
    if(!w||!h)return;
    const v=small?900:1600,u=small?640:804,sx=w/v,sy=h/u;
    ctx.setTransform(ratio*sx,0,0,ratio*sy,0,0);
    const phase=time*.52, A=Math.sin(phase),B=Math.sin(phase+1.7),C=Math.sin(phase*.72+3.1);
    const net=small?[
      [-45,366,127,332+11*A,212,451+9*B,430,342+16*B,620,247+17*C,644,135+13*A,810,168+17*A,884,183+18*A,912,200+11*B,968,209+11*B],
      [-45,445,130,342+11*A,247,477+11*B,440,397+13*B,630,318+17*C,676,242+9*A,820,256+14*A,876,262+14*A,926,270+12*B,968,300+8*B],
      [-45,538,146,463+11*A,277,526+9*B,450,475+7*B,640,419+11*C,704,369+12*A,820,372+9*A,886,375+9*A,919,389,968,391],
      [-45,667,153,631,335,611,490,604,658,596,724,597,813,596,870,596,934,599,968,603]
    ]:[
      [-54,653,180,591+18*A,405,749+24*B,733,590+15*B,1044,440+15*B,1107,260+18*C,1360,310+18*A,1475,333+18*A,1563,382+9*B,1660,363+9*B],
      [-54,704,202,617+10*A,383,791+25*B,743,656+9*B,1006,557+9*B,1135,363+13*C,1368,396+14*A,1485,412+14*A,1561,430+10*B,1660,431+8*B],
      [-54,783,250,673+9*A,457,805+12*B,780,708+8*B,1046,628+8*B,1167,502+10*C,1385,529+9*A,1482,541+9*A,1571,562+5*B,1660,558+6*B],
      [-54,827,235,706,485,845,812,781,1065,732,1234,729,1397,740,1485,746,1559,759,1660,770]
    ];
    const [sunX,sunY,r]=small?[690,176,122]:[1250,267,146];
    ctx.clearRect(0,0,v,u);
    ctx.fillStyle=mix(2,night);ctx.beginPath();ctx.ellipse(sunX,sunY-night*22,r,r*sx/sy,0,0,2*Math.PI);ctx.fill();
    const path=row=>{ctx.beginPath();ctx.moveTo(row[0],row[1]);for(let i=2;i<row.length;i+=6)ctx.bezierCurveTo(...row.slice(i,i+6))};
    ctx.fillStyle=mix(0,night);path(net[0]);ctx.lineTo(v+80,u+20);ctx.lineTo(-70,u+20);ctx.fill();
    ctx.strokeStyle=mix(1,night);const n=small?35:47;
    for(let i=0;i<n;i++){
      const t=i/(n-1),row=net[0].map((a,k)=>blend(a,net[1][k],net[2][k],net[3][k],t));
      path(row);ctx.lineWidth=small?2.85+5.25*t:1.85+4.6*t**1.3;ctx.stroke();
    }
    if(boat.naturalWidth){
      const t=(small?.18:.28)+.021*Math.sin(phase*.61-.4);
      const [x,y]=sample(net[0],6,t),[x1,y1]=sample(net[0],6,t+.015);
      const a=Math.atan2(y1-y,x1-x)*.38+.014*Math.sin(phase*1.2);
      const size=small?61:53;
      pen.globalCompositeOperation='source-over';pen.clearRect(0,0,240,224);pen.drawImage(boat,0,0,240,224);
      pen.globalCompositeOperation='source-in';pen.fillStyle=mix(3,night);pen.fillRect(0,0,240,224);
      ctx.save();ctx.translate(x,y);ctx.rotate(a);ctx.drawImage(stamp,-size/2,-size*.94*sx/sy-15,size,size*.935*sx/sy);ctx.restore();
    }
  }
  function tick(now){
    frame=0;
    if(!shown||document.hidden)return;
    if(reduce.matches){schedule();return}
    const elapsed=last?Math.min(65,now-last):32;
    if(elapsed>=(target===night?32:15)){
      if(!paused)time+=elapsed/1000;
      night+=Math.sign(target-night)*Math.min(Math.abs(target-night),elapsed/350);
      last=now;draw();
    }
    if(!paused||target!==night)frame=requestAnimationFrame(tick);
  }
  function schedule(){
    cancelAnimationFrame(frame);last=0;
    const fixed=reduce.matches;motion.hidden=fixed;
    if(fixed||!shown)night=target;
    const label=paused?'播放海浪动画':'暂停海浪动画';
    motion.setAttribute('aria-label',label);motion.title=label;motion.dataset.paused=paused;
    draw();if(shown&&!document.hidden&&!fixed&&(!paused||target!==night))frame=requestAnimationFrame(tick);
  }
  function resize(){
    w=canvas.clientWidth;h=canvas.clientHeight;small=innerWidth<=720;
    ratio=Math.min(2.5,Math.max(1,devicePixelRatio),3900/w);
    canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);draw();
  }
  motion.onclick=()=>{paused=!paused;try{localStorage.setItem('tide-motion',paused?'off':'on')}catch{}schedule()};
  boat.onload=draw;
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry])=>{shown=entry.isIntersecting;schedule()}).observe(canvas);
  new MutationObserver(()=>{target=theme();schedule()}).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  document.addEventListener('visibilitychange',schedule);reduce.addEventListener('change',schedule);
  resize();schedule();
})();
