/* demo segment boot — t maps to real seconds (t = u), light intro pop, no beat shake */
'use strict';
/* demos hide the T-countdown: it collided with the brand stamp bottom-right */
window.drawCountdown = function(){};
window.renderFrame = (u)=>{
  const sp = parseFloat(new URLSearchParams(location.search).get('speed') || '1') || 1;
  const t = u * sp;   // scene time (can run faster than the clip to fit a shorter cut)
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,W,H);
  // gentle intro pop: 1.045 -> 1 over 0.45s
  const p = clamp(u/0.45, 0, 1);
  const s = 1 + 0.045*(1-ease.outCubic(p));
  ctx.save();
  ctx.translate(W/2, H/2); ctx.scale(s, s); ctx.translate(-W/2, -H/2);
  drawScene(ctx, t, u);
  ctx.restore();
  const fl = u < 0.10 ? 0.5*(1-u/0.10) : 0;
  drawFlash(ctx, fl);
};
window.__ready = true;
