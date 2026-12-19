/* DataShine showcase — common runtime (deterministic, t-pure) */
'use strict';
const W = 1920, H = 1080;
const PAL = { paper:'#F7F5F0', ink:'#0A0A0A', accent:'#D4F542', inkSoft:'#3A3A38', line:'#D8D4CA' };

/* ---------- easing ---------- */
const ease = {
  outQuad:  t => 1-(1-t)*(1-t),
  outCubic: t => 1-Math.pow(1-t,3),
  outQuint: t => 1-Math.pow(1-t,5),
  outExpo:  t => t>=1?1:1-Math.pow(2,-10*t),
  outBack:  t => 1+2.70158*Math.pow(t-1,3)+1.70158*Math.pow(t-1,2),
  inOutCubic: t => t<0.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2,
  linear: t => t
};
const clamp = (v,a,b)=>Math.min(b,Math.max(a,v));
const lerp = (a,b,t)=>a+(b-a)*t;

/* ---------- seeded random ---------- */
function mulberry32(seed){
  let s = seed>>>0;                       // state lives in the closure (not reset per call)
  return function(){ s|=0; s=(s+0x6D2B79F5)|0; let t=Math.imul(s^(s>>>15),1|s); t=(t+Math.imul(t^(t>>>7),61|t))^t; return ((t^(t>>>14))>>>0)/4294967296; };
}

/* ---------- segment mode ----------
   ?seg=1&t0=0.35&speed=1.4&dur=3  → t = t0 + u*speed  */
function createSegment(){
  const q = new URLSearchParams(location.search);
  const seg = {
    t0: parseFloat(q.get('t0')||'0'),
    speed: parseFloat(q.get('speed')||'1'),
    duration: parseFloat(q.get('dur')||'3')
  };
  seg.sample = (u)=>{
    const t = seg.t0 + u*seg.speed;
    // beat impact at u∈[0,0.4]
    let scale=1, shakeX=0, shakeY=0, flash=0, push=1;
    if(u<0.12) flash = 0.85*(1-u/0.12);
    if(u<0.32){ const p=ease.outCubic(u/0.32); scale = 1.13-(0.13*p); }
    if(u<0.16){ const d=(1-u/0.16)*14; shakeX=d; shakeY=d*0.6; }
    push = 1 + 0.05*ease.outQuad(u);
    return { t, fx:{ scale:scale*push, shakeX, shakeY, flash } };
  };
  return seg;
}

function applyImpact2D(ctx, fx){
  const s = fx.scale;
  ctx.translate(W/2, H/2); ctx.scale(s, s); ctx.translate(-W/2 + (fx.shakeX||0), -H/2 + (fx.shakeY||0));
}
function drawFlash(ctx, flash){
  if(flash>0.01){ ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=Math.min(1,flash); ctx.fillStyle='#FFFFFF'; ctx.fillRect(0,0,W,H); ctx.globalAlpha=1; }
}

/* ---------- ATLAS UI kit (canvas primitives) ---------- */
function rr(ctx,x,y,w,h,r){ ctx.beginPath(); ctx.moveTo(x+r,y); ctx.arcTo(x+w,y,x+w,y+h,r); ctx.arcTo(x+w,y+h,x,y+h,r); ctx.arcTo(x,y+h,x,y,r); ctx.arcTo(x,y,x+w,y,r); ctx.closePath(); }

function drawCapsule(ctx,x,y,text,{bg=PAL.ink,fg=PAL.paper,padX=16,padY=8,size=22,weight=700,font='"Microsoft YaHei"',align='left'}={}){
  ctx.font = `${weight} ${size}px ${font}, "Segoe UI", sans-serif`;
  const tw = ctx.measureText(text).width;
  const w = tw+padX*2, h = size+padY*2;
  let ox = align==='center'?x-w/2:(align==='right'?x-w:x);
  rr(ctx,ox,y,w,h,h/2); ctx.fillStyle=bg; ctx.fill();
  ctx.fillStyle=fg; ctx.textBaseline='middle'; ctx.textAlign='left';
  ctx.fillText(text,ox+padX,y+h/2+1);
  return {x:ox,y,w,h};
}

function drawWindow(ctx,x,y,w,h,title,{bg='#FFFFFF',border=PAL.ink,titleBar=true,dark=false}={}){
  ctx.save();
  ctx.shadowColor='rgba(10,10,10,0.18)'; ctx.shadowBlur=30; ctx.shadowOffsetY=10;
  rr(ctx,x,y,w,h,14); ctx.fillStyle=bg; ctx.fill();
  ctx.restore();
  ctx.lineWidth=2; ctx.strokeStyle=dark?'#2A2A28':PAL.ink; rr(ctx,x,y,w,h,14); ctx.stroke();
  if(titleBar){
    rr(ctx,x,y,w,52,14); ctx.fillStyle=dark?'#161614':PAL.ink; ctx.fill();
    ctx.fillStyle=dark?'#EDEBE4':PAL.paper; ctx.font='700 20px "Microsoft YaHei", sans-serif'; ctx.textAlign='left'; ctx.textBaseline='middle';
    ctx.fillText(title,x+66,y+27);
    for(let i=0;i<3;i++){ ctx.beginPath(); ctx.arc(x+24+i*18,y+26,5,0,Math.PI*2); ctx.fillStyle=['#EB5757','#F2C94C','#7FD8BE'][i]; ctx.fill(); }
  }
}

function drawGrid(ctx,{step=80,color=PAL.line,alpha=0.55}={}){
  ctx.save(); ctx.globalAlpha=alpha; ctx.strokeStyle=color; ctx.lineWidth=1;
  for(let gx=0;gx<=W;gx+=step){ ctx.beginPath(); ctx.moveTo(gx,0); ctx.lineTo(gx,H); ctx.stroke(); }
  for(let gy=0;gy<=H;gy+=step){ ctx.beginPath(); ctx.moveTo(0,gy); ctx.lineTo(W,gy); ctx.stroke(); }
  ctx.restore();
}

function drawStamp(ctx,text,{x=W-40,y=H-40,size=20,color=PAL.ink,alpha=0.75}={}){
  ctx.save(); ctx.globalAlpha=alpha; ctx.fillStyle=color;
  ctx.font=`700 ${size}px Consolas, monospace`; ctx.textAlign='right'; ctx.textBaseline='alphabetic';
  ctx.fillText(text,x,y); ctx.restore();
}

function drawCountdown(ctx,u,dur,{color=PAL.ink}={}){
  const remain = Math.max(0, Math.ceil((dur-u)*10)/10);
  drawStamp(ctx, `T-${remain.toFixed(1)}s`, {x:W-40,y:H-36,size:24,color,alpha:0.5});
}

/* big display type */
function atlasFont(weight,size,family='"Microsoft YaHei"'){ return `${weight} ${size}px ${family}, "Segoe UI", sans-serif`; }
function monoFont(size,weight=400){ return `${weight} ${size}px Consolas, "Cascadia Mono", monospace`; }

/* deterministic text "typewriter": chars visible at time t */
function typed(text,t,charsPerSec){
  const n = clamp(Math.floor(t*charsPerSec),0,text.length);
  return text.slice(0,n);
}

/* stamp-in helper: element pops at tHit */
function popAt(t,tHit,dur=0.28){
  if(t<tHit) return 0;
  const p = clamp((t-tHit)/dur,0,1);
  return ease.outBack(p);
}

/* ---------- demo helpers (deep-dive operation segments) ---------- */

/* keyframe cursor path: pts = [[t,x,y,(click)],...] — smooth segment-wise ease, click ripples at keyframes flagged */
function cursorAt(t, pts){
  if(t < pts[0][0]) return {x:pts[0][1], y:pts[0][2], press:0, clickAge:99};
  for(let i=0;i<pts.length-1;i++){
    const a = pts[i], b = pts[i+1];
    if(t >= a[0] && t < b[0]){
      const p = ease.inOutCubic((t-a[0])/(b[0]-a[0]));
      return {x:lerp(a[1],b[1],p), y:lerp(a[2],b[2],p), press:0, clickAge:99};
    }
  }
  const last = pts[pts.length-1];
  // click pressure: 0.18s dip when arriving at a click keyframe
  let age = t-last[0];
  const press = (last[3] && age < 0.22) ? 1-ease.outQuad(age/0.22) : 0;
  return {x:last[1], y:last[2], press, clickAge: last[3]? age : 99};
}

function drawCursor(ctx, cur){
  // click ripple
  if(cur.clickAge < 0.45){
    const p = cur.clickAge/0.45;
    ctx.beginPath(); ctx.arc(cur.x, cur.y, 10+ease.outCubic(p)*38, 0, Math.PI*2);
    ctx.strokeStyle = `rgba(10,10,10,${0.55*(1-p)})`; ctx.lineWidth = 3.5;
    ctx.stroke();
  }
  const s = 1 - cur.press*0.22;
  ctx.save(); ctx.translate(cur.x, cur.y); ctx.scale(s,s);
  ctx.beginPath();
  ctx.moveTo(0,0); ctx.lineTo(0,26); ctx.lineTo(6,20); ctx.lineTo(10,28);
  ctx.lineTo(14,26); ctx.lineTo(10,18); ctx.lineTo(17,17); ctx.closePath();
  ctx.fillStyle='#0A0A0A'; ctx.strokeStyle='#F7F5F0'; ctx.lineWidth=1.5;
  ctx.fill(); ctx.stroke();
  ctx.restore();
}

/* horizontal step bar: steps = [{label}], active by time; pass right=N to right-align */
function drawStepBar(ctx, x, y, labels, active, {accent=PAL.accent, size=20, right=null}={}){
  const gap = 18, chipW = 150, chipH = 44;
  const widths = labels.map(lb => chipW + lb.length*11);
  if(right !== null){
    const total = widths.reduce((a,b)=>a+b,0) + gap*(labels.length-1);
    x = right - total;
  }
  let px = x;
  labels.forEach((lb,i)=>{
    const done = i < active, now = i === active;
    const w = widths[i];
    rr(ctx, px, y, w, chipH, 22);
    ctx.fillStyle = done||now ? PAL.ink : '#EFEDE6'; ctx.fill();
    if(now){ ctx.strokeStyle = accent; ctx.lineWidth = 4; rr(ctx,px,y,w,chipH,22); ctx.stroke(); }
    ctx.font = atlasFont(now?800:600, size); ctx.textAlign='left'; ctx.textBaseline='middle';
    ctx.fillStyle = done ? accent : (now ? PAL.paper : '#9B978B');
    ctx.fillText((done?'✓ ':'')+lb, px+18, y+chipH/2+1);
    px += w + gap;
  });
}

/* fake line chart / bar chart mini renderers for demos */
function miniBars(ctx, x, y, w, h, vals, {color=PAL.ink, prog=1, alpha=1, baseline=true}={}){
  const n = vals.length, bw = w/n;
  ctx.save(); ctx.globalAlpha = alpha;
  if(baseline){ ctx.strokeStyle = PAL.line; ctx.lineWidth=2;
    ctx.beginPath(); ctx.moveTo(x,y+h); ctx.lineTo(x+w,y+h); ctx.stroke(); }
  const m = Math.max(1, ...vals);
  const shown = Math.ceil(n*prog);
  for(let i=0;i<shown;i++){
    const bh = (vals[i]/m)*h*ease.outCubic(clamp(prog*n-i,0,1));
    ctx.fillStyle = color;
    rr(ctx, x+i*bw+bw*0.18, y+h-bh, bw*0.64, bh, 4); ctx.fill();
  }
  ctx.restore();
}

function miniLine(ctx, x, y, w, h, vals, {color=PAL.ink, prog=1, width=3, dot=true}={}){
  const n = vals.length;
  const px = i => x + (i/(n-1))*w;
  const m = Math.max(...vals), mn = Math.min(...vals);
  const py = v => y + h - ((v-mn)/Math.max(1e-9,m-mn))*h;
  const shown = Math.max(2, Math.floor(n*prog));
  ctx.save();
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin='round'; ctx.lineCap='round';
  ctx.beginPath();
  for(let i=0;i<shown;i++){ i? ctx.lineTo(px(i),py(vals[i])) : ctx.moveTo(px(i),py(vals[i])); }
  ctx.stroke();
  if(dot && prog>=1){ ctx.fillStyle=color; ctx.beginPath(); ctx.arc(px(n-1),py(vals[n-1]),5,0,Math.PI*2); ctx.fill(); }
  ctx.restore();
}
