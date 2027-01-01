/* Draws the transfer illustration at a given frame. The caller controls timing. */
  const clamp = x => Math.max(0, Math.min(1, x));
  const mix = (a,b,t) => a+(b-a)*t;
  const step = (x,a,b) => clamp((x-a)/(b-a));
  const ease = t => t*t*(3-2*t);
  const ramp = (x,a,b) => ease(step(x,a,b));
  function sample(f, points) {
    let i=1;
    while(i<points.length-1 && points[i][0]<f) i++;
    const [a,...from]=points[i-1], [b,...to]=points[i];
    return from.map((v,j)=>mix(v,to[j],step(f,a,b)));
  }
  // Paper centre, tilt, scale, pointer. Includes the hesitation on the first pass.
  const drag = [
    [0,360,389,-1,1.14,385,386],[3,354,379,-3,1.14,367,377],
    [6,325,369,-8,1.14,337,388],[9,308,376,-8,1.14,327,418],
    [12,301,392,-6,1.14,326,435],[15,295,422,-5,1.12,332,451],
    [18,295,440,-2,1.01,334,456],[21,295,452,0,1,334,464],
    [26,295,457,0,1,333,468],[30,295,450,0,1,357,425],
    [33,313,418,-3,1.08,369,398],[36,326,403,-6,1.14,371,391],
    [39,332,398,-5,1.14,366,399],[42,325,409,-4,1.11,353,430],
    [45,310,432,-4,1.05,342,455],[48,299,444,-1,1,341,463],
    [54,299,448,0,1,341,466],[56,299,449,0,1,340,466],
    [57,306,486,0,1,340,466],[58,320,528,0,1,340,466],
    [59,336,558,0,1,340,466],[60,344,579,0,1,340,465],
    [62,353,602,0,1,338,461],[65,354,598,0,1,333,457],
    [69,352,594,0,1,324,455],[76,352,594,0,1,311,454],
    [83,352,594,0,1,154,361],[87,352,594,0,1,100,352],[90,352,594,0,1,80,350]
  ];
  const values = [[0,0],[78,0],[79,1],[80,3],[82,7],[85,11],[87,13],[90,13],
    [91,15],[92,21],[94,27],[95,32],[96,37],[97,41],[98,48],[99,52],
    [100,54],[101,55],[102,59],[103,65],[104,68],[105,70],[106,76],[107,87],[108,94],[109,98],[110,99],[111,100]];
  const progress = f=>sample(f,values)[0];
  const rgb = (a,b,t) => 'rgb('+a.map((v,i)=>Math.round(mix(v,b[i],t))).join(',')+')';
  const nr = n=>Math.round(n*10)/10;
  let uid = 0;
  export function createTransferArt(root,viewBox='0 248 1080 596') {
    const id='tx'+(++uid);
    root.innerHTML = '<svg viewBox="'+viewBox+'" width="100%" height="100%" style="display:block;overflow:visible;pointer-events:none" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'+
    '<defs><clipPath id="'+id+'-body"><path data-n="clip"/></clipPath>'+
    '<linearGradient id="'+id+'-sweep"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".46" stop-color="#fff" stop-opacity=".75"/><stop offset=".68" stop-color="#128546"/><stop offset="1" stop-color="#128546"/></linearGradient>'+
    '<linearGradient id="'+id+'-page" x2=".85" y2="1"><stop stop-color="white"/><stop offset="1" stop-color="#faf8fa"/></linearGradient>'+
    '<linearGradient id="'+id+'-label"><stop stop-color="white"/><stop data-n="edge" offset="0" stop-color="white"/><stop data-n="fade" offset=".3" stop-color="white" stop-opacity="0"/></linearGradient>'+
    '<g id="'+id+'-paper"><path fill="url(#'+id+'-page)" stroke="#e2dcdf" d="M-42-65H23L50-38V56Q50 65 41 65H-42Q-50 65-50 56V-56Q-50-65-42-65"/>'+
    '<path fill="#eee9eb" d="M23-65V-45Q23-38 30-38H50Z"/><path d="M-31-38h45M-31-24h58M-31-10H2" stroke="#dad7d8" stroke-width="5.6" stroke-linecap="round"/>'+
    '<rect data-n="badge" x="-31" y="28" rx="5" width="46" height="23" fill="#b21b20"/><text data-n="ext" x="-8" y="44" fill="white" font-size="13" font-weight="700" text-anchor="middle">PDF</text></g></defs>'+
    '<g font-family="Arial, Microsoft YaHei, sans-serif" text-anchor="middle" fill="#171716">'+
    '<path data-n="shell" fill="#fffcfc" stroke="#fffcfc" stroke-width="20" stroke-linejoin="round" style="filter:drop-shadow(0 11px 19px #6e56561c)"/>'+
    '<g clip-path="url(#'+id+'-body)"><rect data-n="surface" x="200" y="350" width="650" height="410"/>'+
    '<path data-n="seam" fill="#fffcfc" d="M376 536Q398 536 398 558V631Q398 653 376 653H431Q409 653 409 631V558Q409 536 431 536V478H376Z"/>'+
    '<use data-n="inside" href="#'+id+'-paper" style="filter:drop-shadow(0 1px 6px #59433b25)"/>'+
    '<text data-n="title" stroke="#e9e7e2" stroke-width=".2" font-size="35" font-weight="600" letter-spacing="-1.45" y="606" x="579"/>'+
    '<g data-n="wipe"><rect x="0" y="430" width="50" height="300" fill="url(#'+id+'-sweep)"/><rect x="49" y="430" width="660" height="300" fill="#128546"/></g></g>'+
    '<path data-n="dashes" fill="none" stroke="#55796d" stroke-width="1.9" stroke-dasharray="10 6" stroke-linecap="round"/>'+
    '<g data-n="cloud" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path pathLength="1" data-n="outline" d="M5.5 16.7A7 7 0 1 1 15.3 8.3A4.4 4.4 0 0 1 19 16.7"/><path data-n="arrow" d="M12 21V11m-4 4 4-4 4 4"/></g>'+
    '<path data-n="check" d="M-29-1 -10 17 29-21" fill="none" stroke="white" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/>'+
    '<text data-n="done" x="549" stroke="#128546" stroke-width=".35" y="606" font-size="35" font-weight="600" letter-spacing="-1.2" fill="url(#'+id+'-label)"/>'+
    '<g data-n="spark" fill="#acd8cf" fill-opacity=".5" stroke="#45877d" stroke-width="1.6"><circle r="7"/><circle r="5" cx="-12" cy="13"/><circle r="3.5" cx="6" cy="17"/></g>'+
    '<text data-n="percent" font-size="26" font-weight="500" letter-spacing="1" y="484"/>'+
    '<use data-n="paper" href="#'+id+'-paper" style="filter:drop-shadow(0 12px 17px #3b282941)"/>'+
    '<g data-n="pointer" style="filter:drop-shadow(0 2px 2px #49363835)"><path data-n="hand" fill="white" stroke="black" stroke-width="1.7" d="M-8 0v-5q0-5 4-2q2-5 5-1q3-3 5 1q6-1 4 7q0 9-8 10q-8 1-12-7q-3-8 2-6M-4-7v3m5-4v3m5-2v3"/><path data-n="mouse" fill="#111" stroke="#fff" stroke-width="1.2" d="M-4-8V12L1 8L5 16L10 14L6 6H13Z"/></g></g></svg>';
    const els=Object.fromEntries([...root.querySelectorAll('[data-n]')].map(e=>[e.dataset.n,e]));
    const set=(k,a,v)=>els[k].setAttribute(a,v);
    const op=(k,t)=>set(k,'opacity',clamp(t));
    const tr=(k,t)=>set(k,'transform',t);
    function write(k,s){if(els[k].textContent!==s) els[k].textContent=s}
    // Smooth envelope carries the file. The two caps stay tangent when it reaches either end.
    function body(cx,amp,pull,half,offset,peak=319){
      const left=ramp(453-cx,0,100)*amp,right=ramp(cx-600,0,110)*amp;
      const l=527-half-18*left-offset, r=527+half+18*right+offset;
      const a=l+58+offset,b=r-58-offset;
      function point(x,top){
        const bulge=amp*24*(1-ramp(Math.abs(x-cx),42,124));
        const lift=top ? pull*67*(1-ramp(Math.abs(x-peak),9,68)):0;
        return nr(594+(top?-1:1)*(58+offset+bulge+lift));
      }
      const topL=point(a,true),botL=point(a,false),topR=point(b,true),botR=point(b,false);
      let d='M'+nr(a)+' '+topL;
      if(amp>0||pull>0) {
        for(let x=a+5;x<b;x+=5)d+='L'+nr(x)+' '+point(x,true);
      }
      const k=nr(32+offset*.55+right*15);
      d+='L'+nr(b)+' '+topR+'C'+nr(b+k)+' '+topR+' '+nr(r)+' '+nr(562-right*26)+' '+nr(r)+' 594S'+nr(b+k)+' '+botR+' '+nr(b)+' '+botR;
      if(amp>0){
        for(let x=b-5;x>a;x-=5)d+='L'+nr(x)+' '+point(x,false);
      }
      const t=nr(32+offset*.55+left*15);
      d+='L'+nr(a)+' '+botL+'C'+nr(a-t)+' '+botL+' '+nr(l)+' '+nr(626+left*26)+' '+nr(l)+' 594C'+nr(l)+' '+nr(562-26*left-20*pull)+' '+nr(a-t+pull*13)+' '+topL+' '+nr(a)+' '+topL+'Z';
      return d;
    }
    function seek(f,opt={}){
      const down=opt.mode==='download',original=!opt.mode;
      let [px,py,tilt,size,mx,my]=sample(f,drag);
      if(opt.paper){[px,py,tilt,size]=opt.paper}
      const hover=opt.hover??(ramp(f,15,20)-ramp(f,30,35)+ramp(f,43,49)-ramp(f,56,60));
      const tint=Math.max(hover,ramp(f,56,59)*(1-ramp(f,60,73)));
      const p=opt.progress??progress(f);
      const x=352+p*3.60;
      const pocket=ramp(f,56,62)*(1-ramp(f,111,118));
      const w=sample(f,[[156,241],[157,235],[158,213],[159,183],[160,157],[161,137],[162,124],[163,118],[165,117],[168,123],[171,127],[174,126]])[0];
      const peak=opt.paper?Math.max(319,Math.min(720,px)):319;
      const pull=opt.mode==='upload'?0:hover;
      const d=body(x,pocket,pull,w,0,peak);
      set('shell','d',d); set('clip','d',d);
      if(hover>0)set('dashes','d',body(x,pocket,pull,w,5,peak));
      op('dashes',hover);
      set('surface','fill',rgb([233,231,226],[223,235,227],tint));
      op('seam',1-ramp(f,57,65));
      const c=down?'ZIP':opt.ext||'PDF';
      write('ext',c);set('badge','fill',c==='PDF'?'#b41c20':'#2458b4');
      const paper='translate('+px+' '+py+') rotate('+tilt+') scale('+size+')';
      tr('paper',paper);op('paper',(original||opt.dragging)?1-ramp(f,56,60):0);
      tr('inside',f<62?paper:'translate('+x+' '+py+')');
      op('inside',.46*ramp(f,56,60)*(1-ramp(f,109,114)));
      const init=original?'Drop file to upload':down?(opt.label||'下载完整材料'):'拖入文件';
      const release=original?'Release to upload':down?'正在发起':'松开加入';
      const label=f>65?(opt.name||'Q3-report.pdf'):(hover>.53||f>=56)?release:init;
      write('title',label);
      set('title','x',f>65?551:(label===init?583:580));
      set('title','letter-spacing',original?'-1.5':(f>65?'-0.8':'0'));
      set('title','font-size',original?'37':opt.compact?(f>65?'43':'47'):f>65?'32':'35');
      set('title','y',opt.compact?610:606);
      if(original)set('title','textLength',label===init?286:label===release?278:224);
      else els.title.removeAttribute('textLength');
      set('title','lengthAdjust','spacingAndGlyphs');
      op('title',f<65?(1-ramp(f,57,62))*(1-.36*Math.sin(hover*Math.PI)):ramp(f,68,77)*(1-ramp(f,105,113)));
      write('percent',original?Math.round(p)+'%':down?'ZIP':opt.count?opt.count+' 份':'');set('percent','x',x);
      op('percent',ramp(f,75.5,79)*(1-ramp(f,126,130)));
      set('percent','fill',p>=100?'#128546':p>=59?'#916d12':'#4b4543');
      set('percent','font-size',opt.compact?38:p>=100?32:26);
      set('percent','font-weight',p>=100?650:500);
      const edge=sample(f,[[109,827],[111,774],[112,774],[114,759],[115,741],[116,712],[117,672],[118,615],[119,543],[120,450],[121,408],[122,312],[123,275],[124,239]])[0];
      tr('wipe','translate('+(edge-34)+' 0)');
      const travel=ramp(f,128,133);
      tr('cloud','translate('+mix(341,527,travel)+' 594) scale('+mix(1.38,2.68,travel)+') translate(-12 -12)');
      set('cloud','color',edge<341?'white':'#242526');
      op('cloud',(1-ramp(f,56,59)+ramp(f,81,86))*(1-ramp(f,142,145)));
      tr('arrow',down?'translate(0 32) scale(1 -1)':'');
      op('arrow',1-ramp(f,135,139)); set('outline','stroke-dasharray',(1-.35*ramp(f,138,144))+' 1');
      const shift=ramp(f,157,166);
      tr('check','translate('+mix(527,456,shift)+' 596) scale('+(sample(f,[[144,.35],[147,.66],[150,.98],[154,.90],[157,.90],[158,.80],[161,.35],[164,.39],[166,.42]])[0])+')');
      op('check',ramp(f,143,146));set('check','stroke-dasharray',(.2+.8*ramp(f,144,148))+' 1');
      const reveal=ramp(f,161,170);
      set('edge','offset',clamp(reveal*1.35-.35));set('fade','offset',clamp(reveal*1.35));
      op('done',ramp(f,161,164));write('done',opt.done||(original?'Uploaded':down?'已交给浏览器':'已加入'));
      set('done','font-size',opt.compact?42:down?26:35);set('done','letter-spacing',original?'-1.2':'0');
      tr('spark','translate('+(634+22*ramp(f,178,199))+' '+(527-72*step(f,178,199))+') scale('+(.5+.5*Math.sin(step(f,178,199)*Math.PI))+')');
      op('spark',ramp(f,178,181)*(1-ramp(f,195,199)));
      tr('pointer','translate('+mx+' '+my+')');
      op('pointer',original?1:0);op('hand',f<57?1:0);op('mouse',f<57?0:1);
    }
    seek(0);
    return seek;
  }

