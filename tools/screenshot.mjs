import { launch, fileUrl } from './render-lib.mjs';
import fs from 'node:fs';
const OUT='build/shots'; fs.mkdirSync(OUT,{recursive:true});
const URL=fileUrl('site/index.html');
const sections=['hero','manifesto','results','method','film','collection','testimonial','enquire'];

const b=await launch();

// ---- desktop, reduced motion (deterministic, fully revealed) ----
let ctx=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:2,reducedMotion:'reduce'});
let pg=await ctx.newPage();
await pg.goto(URL,{waitUntil:'load'});
await pg.waitForTimeout(1800);
await pg.evaluate(()=>document.fonts.ready);
await pg.addStyleTag({content:'.cursor{display:none!important}'});
// full page overview at dpr1-ish (downscale by capturing fullPage)
await pg.screenshot({path:`${OUT}/full.png`,fullPage:true});
for(const id of sections){
  const el=await pg.$('#'+id);
  if(!el){continue;}
  await pg.evaluate((i)=>{const e=document.getElementById(i);e.scrollIntoView({block:'start'});},id);
  await pg.waitForTimeout(650);
  await pg.screenshot({path:`${OUT}/${id}.png`});
}
await ctx.close();

// ---- hero, full motion (animated look) ----
ctx=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:2});
pg=await ctx.newPage();
await pg.goto(URL,{waitUntil:'load'});
await pg.waitForTimeout(4200); // preloader + hero anim + shader warmup (settled)
await pg.addStyleTag({content:'.cursor{display:none!important}'});
await pg.screenshot({path:`${OUT}/hero-live.png`});
await ctx.close();

// ---- mobile ----
ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,reducedMotion:'reduce'});
pg=await ctx.newPage();
await pg.goto(URL,{waitUntil:'load'});
await pg.waitForTimeout(1600);
await pg.screenshot({path:`${OUT}/mobile-hero.png`});
await pg.evaluate(()=>document.getElementById('method').scrollIntoView());
await pg.waitForTimeout(500);
await pg.screenshot({path:`${OUT}/mobile-method.png`});
await ctx.close();

await b.close();
console.log('shots written to',OUT);
