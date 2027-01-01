(()=>{
  'use strict';
  const $=id=>document.getElementById(id);
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const canvas=$('knot'), c=canvas.getContext('2d');
  const {sin,cos,PI,sqrt,exp,round}=Math, tau=2*PI;
  const unit=v=>{const n=Math.hypot(...v);return v.map(x=>x/n)};
  const cross=([x,y,z],[a,b,d])=>[y*d-z*b,z*a-x*d,x*b-y*a];
  // Sweep a circular cross section along the trefoil, using its tangent and binormal.
  const rings=128,sides=20,v=[],faces=[];
  for(let i=0;i<rings;i++){
    const t=i*tau/rings;
    const center=[sin(t)+2*sin(2*t),cos(t)-2*cos(2*t),-sin(3*t)];
    const tangent=unit([cos(t)+4*cos(2*t),-sin(t)+4*sin(2*t),-3*cos(3*t)]);
    const normal=unit(cross(tangent,[0,0,1]));
    const binormal=cross(tangent,normal);
    for(let j=0;j<sides;j++){
      const a=j*tau/sides;
      const n=normal.map((u,k)=>u*cos(a)+binormal[k]*sin(a));
      v.push([...center.map((x,k)=>x+.54*n[k]), ...n]);
      const k=i*sides+j, r=(i+1)%rings*sides;
      faces.push([k,r+j,r+(j+1)%sides,i*sides+(j+1)%sides,i,j,0]);
    }
  }
  const projection=v.map(()=>new Float32Array(6));
  const paint=Array.from({length:151},(_,i)=>{
    const a=i/150;
    return 'rgb('+round(11+155*a**2)+','+round(22+192*a**1.8)+','+round(125+130*Math.min(1,a*1.8))+')';
  });
  let w,h,dpr,yaw=-.24,pitch=.32,roll=-.29,visible=false,running=!reduced.matches,drag=null,raf=0,prev=0;
  let dialCanvas=null,dialW=0,dialH=0,dialDpr=0;
  function buildDial(){
    if(!w||!h)return;
    if(!dialCanvas)dialCanvas=document.createElement('canvas');
    dialCanvas.width=round(w*dpr);dialCanvas.height=round(h*dpr);
    dialW=w;dialH=h;dialDpr=dpr;
    const dc=dialCanvas.getContext('2d');
    if(!dc)return;
    dc.setTransform(dpr,0,0,dpr,0,0);
    dc.clearRect(0,0,w,h);
    const s=Math.min(w/7.68,h/7.45),cx=w*.505,cy=h*.514,radius=3.18*s;
    dc.save();dc.translate(cx,cy);
    dc.strokeStyle='#d7d9cc';dc.lineWidth=.9;
    dc.beginPath();dc.arc(0,0,radius,0,tau);dc.stroke();
    for(let i=0;i<120;i++){
      dc.rotate(tau/120);
      dc.beginPath();dc.moveTo(radius+4,0);dc.lineTo(radius+(i%10===0?13:7),0);dc.stroke();
    }
    dc.beginPath();dc.setLineDash([3,6]);dc.moveTo(0,-radius-25);dc.lineTo(0,radius+25);dc.moveTo(-radius-25,0);dc.lineTo(radius+25,0);dc.stroke();
    dc.restore();
  }
  function render(){
    if(!w||!h||!c)return;
    if(!dialCanvas||dialW!==w||dialH!==h||dialDpr!==dpr)buildDial();
    c.setTransform(1,0,0,1,0,0);
    c.clearRect(0,0,canvas.width,canvas.height);
    if(dialCanvas)c.drawImage(dialCanvas,0,0);
    c.setTransform(dpr,0,0,dpr,0,0);
    const s=Math.min(w/7.68,h/7.45),cx=w*.505,cy=h*.514,radius=3.18*s;
    const x0=cos(yaw),x1=sin(yaw),y0=cos(pitch),y1=sin(pitch),z0=cos(roll),z1=sin(roll);
    for(let i=0;i<v.length;i++){
      const p=v[i],q=projection[i];
      for(let j=0;j<=3;j+=3){
        const a=p[j]*x0+p[j+2]*x1,b=p[j+2]*x0-p[j]*x1,d=p[j+1]*y0-b*y1;
        q[j]=a*z0-d*z1;q[j+1]=d*z0+a*z1;q[j+2]=p[j+1]*y1+b*y0;
      }
      const scale=s*16/(16-q[2]);
      q[0]=cx+q[0]*scale;q[1]=cy+q[1]*scale;
    }
    for(const f of faces)f[6]=projection[f[0]][2]+projection[f[2]][2];
    faces.sort((a,b)=>a[6]-b[6]);
    c.lineJoin='round';
    for(const f of faces){
      const a=projection[f[0]],b=projection[f[1]],d=projection[f[2]],e=projection[f[3]];
      const nz=(a[5]+d[5])/2;
      if(nz<-.23)continue;
      const light=(-(a[3]+d[3])*.31-(a[4]+d[4])*.61+nz*1.38)/2;
      const tone=Math.min(150,Math.max(0,round(41+light*82+f[6]*4)));
      c.beginPath();c.moveTo(a[0],a[1]);c.lineTo(b[0],b[1]);c.lineTo(d[0],d[1]);c.lineTo(e[0],e[1]);c.closePath();
      c.fillStyle=paint[tone];c.fill();
      c.lineWidth=Math.min(.85,s/90);c.strokeStyle=tone>82?'rgba(15,45,201,.68)':'rgba(4,14,103,.64)';c.stroke();
      if(f[5]%5===0){c.beginPath();c.moveTo(a[0],a[1]);c.lineTo(b[0],b[1]);c.strokeStyle='#cde3ffaf';c.lineWidth=1;c.stroke()}
    }
    const angle=-.81;
    c.save();c.translate(cx+radius*cos(angle),cy+radius*sin(angle));
    c.fillStyle='#d9f968';c.strokeStyle='#172026';c.lineWidth=1.3;
    c.beginPath();c.arc(0,0,Math.max(6,s*.135),0,tau);c.fill();c.stroke();
    c.restore();
  }
  const canSpin=()=>visible&&running&&!drag&&!document.hidden;
  function loop(now){
    raf=0;
    if(!canSpin())return;
    if(now-prev>1000/24){
      yaw+=Math.min(70,now-prev)*.00016;prev=now;render();
    }
    raf=requestAnimationFrame(loop);
  }
  function sync(){
    $('spin').textContent=running?'暂停旋转':'开始旋转';
    cancelAnimationFrame(raf);raf=0;
    if(canSpin()){prev=performance.now();raf=requestAnimationFrame(loop)}
  }
  new ResizeObserver(()=>{
    w=canvas.clientWidth;h=canvas.clientHeight;dpr=Math.min(devicePixelRatio,1.7);
    canvas.width=round(w*dpr);canvas.height=round(h*dpr);render();
  }).observe(canvas);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync()}).observe(canvas);
  document.addEventListener('visibilitychange',sync);
  reduced.addEventListener('change',()=>{if(reduced.matches){running=false;sync()}});
  $('spin').onclick=()=>{running=!running;sync()};
  $('home').onclick=()=>{running=false;yaw=-.24;pitch=.32;sync();render()};
  canvas.onpointerdown=e=>{
    if(e.button!==0||drag)return;
    canvas.setPointerCapture(e.pointerId);
    drag={pointerId:e.pointerId,x:e.clientX,y:e.clientY,yaw,pitch};
    sync();
  };
  canvas.onpointermove=e=>{
    if(drag?.pointerId!==e.pointerId)return;
    yaw=drag.yaw+(e.clientX-drag.x)*.009;pitch=drag.pitch-(e.clientY-drag.y)*.009;render();
  };
  const finishDrag=e=>{
    if(drag?.pointerId!==e.pointerId)return;
    drag=null;
    sync();
  };
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=finishDrag;
  canvas.onkeydown=e=>{
    if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();running=false;sync();
    if(e.key==='ArrowLeft')yaw-=.14;if(e.key==='ArrowRight')yaw+=.14;
    if(e.key==='ArrowUp')pitch+=.14;if(e.key==='ArrowDown')pitch-=.14;
    render();
  };
  sync();
  const story=[
    ['离开减速带后，测什么？','选取车轮离开减速带的时刻作为起点。记录车身相对平衡位置的竖直位移，确认时间单位、采样间隔和初始条件。示意点由同一个简化模型生成。','TASK_CONTRACT.json','离散采样'],
    ['为什么振幅越来越小？','把车身简化成质量块，用弹簧提供回复力，用阻尼器耗散能量。离开减速带后令外力为零，就能写出自由振动的微分方程。','MODEL_DESIGN.md','运动方程'],
    ['阻尼改变了什么？','固定初始位移为 1、初速度为 0，固有角频率取 4 rad/s。拖动滑块，把计算曲线与虚线表示的无阻尼情形比较。阻尼为零时，两条曲线应重合。','results/registry.json','极限检验'],
    ['图中哪条线能说明衰减？','给位移曲线加上正负振幅包络，保留时间、单位和零线。固定纵轴范围，让各次对比有共同的尺度。正式论文绘图还要核对图件登记与冻结数据。','figures/registry.json','振幅包络'],
    ['能从图里得出什么结论？','示例中阻尼比增大，振幅包络衰减更快。它只描述单自由度、线性、欠阻尼的情形。写进论文时，把适用范围和图号放在结论旁，再核对最终 PDF。','paper/main.pdf','图 1　自由振动响应']
  ];
  let stage=0;
  const btns=[...document.querySelectorAll('.stages button')];
  function graph(animate=false){
    const z=+$('zeta').value;
    $('amount').value=z.toFixed(2);
    const points=Array.from({length:181},(_,i)=>{
      const t=i/30,b=sqrt(1-z*z),u=4*b*t;
      return [40+72*t,107-68*exp(-4*z*t)*(cos(u)+z*sin(u)/b),107-68*cos(4*t),68*exp(-4*z*t)/b];
    });
    const path=fn=>points.map((p,i)=>(i?'L':'M')+p[0].toFixed(1)+' '+fn(p).toFixed(1)).join('');
    const dash=(fn,color)=>'<path d="'+path(fn)+'" stroke="'+color+'" stroke-width="1.5" stroke-dasharray="4 5"/>';
    let svg='<g fill="none" stroke="#405052"><path d="M40 39V175H472M40 39H472M40 107H472"/>';
    if(stage===2)svg+=dash(p=>p[2],'#879eff');
    if(stage>=3)svg+=dash(p=>107+p[3],'#96b5ff')+dash(p=>107-p[3],'#96b5ff');
    if(stage!==0)svg+='<path id="signal" d="'+path(p=>p[1])+'" stroke="#d9f968" stroke-width="3" pathLength="1"/>';
    if(stage===0)svg+=points.filter((_,i)=>i%6===0).map(p=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="3.3" fill="#d9f968" stroke="none"/>').join('');
    svg+='</g><g font-family="Consolas,monospace" font-size="14" fill="#e7edee"><text x="15" y="43">1</text><text x="15" y="112">0</text><text x="6" y="179">−1</text><text x="40" y="18">x / x₀</text><text x="40" y="207">0</text><text x="445" y="207">6 s</text>';
    if(stage===1)svg+='<text x="470" y="20" text-anchor="end" font-family="Georgia,serif" font-size="21">mẍ + cẋ + kx = 0</text>';
    if(stage===4)svg+='<text x="470" y="20" text-anchor="end">ζ = '+z.toFixed(2)+'</text>';
    $('graph').innerHTML=svg+'</g>';
    if(animate&&!reduced.matches)$('signal')?.animate([{strokeDasharray:'0 1'},{strokeDasharray:'1 1'}],{duration:640,easing:'ease-out'});
  }
  function storyAt(i){
    stage=i;
    const [q,a,f,label]=story[i];
    btns.forEach((el,j)=>el.setAttribute('aria-pressed',i===j?'true':'false'));
    $('chapter').textContent='U'+(i+1)+'　/　'+btns[i].lastChild.textContent;
    $('question').textContent=q;$('answer').textContent=a;
    $('evidence').textContent='↳　'+f;$('figureNo').textContent=label;
    graph(true);
    if(!reduced.matches)document.querySelector('.word').animate([{opacity:.4,transform:'translateY(8px)'},{opacity:1,transform:'translateY(0)'}],{duration:240});
  }
  btns.forEach((b,i)=>b.onclick=()=>storyAt(i));
  $('zeta').oninput=()=>graph();storyAt(0);
})();
