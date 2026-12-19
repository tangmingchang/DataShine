/* shared segment boot — every segs/*.html includes this last */
'use strict';
/* segs hide the T-countdown: it collided with the brand stamp bottom-right */
window.drawCountdown = function(){};
window.renderFrame = (u)=>{
  // renderer passes real seconds (0..seg.duration); map to t = t0 + u*speed
  // (NOTE: previous sample(u/duration) compressed t into [t0, t0+speed] and
  //  broke every late popAt() in the seg pages)
  const { t, fx } = seg.sample(u);
  ctx.setTransform(1,0,0,1,0,0);
  ctx.clearRect(0,0,W,H);
  ctx.save();
  applyImpact2D(ctx, fx);
  drawScene(ctx, t, u);
  ctx.restore();
  drawFlash(ctx, fx.flash);
};
window.__ready = true;
