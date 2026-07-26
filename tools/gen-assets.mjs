import { launch, fileUrl } from './render-lib.mjs';
import sharp from 'sharp';
import fs from 'node:fs';

const OUT='site/assets/img'; fs.mkdirSync(OUT,{recursive:true});
const rgb=(a)=>a.join(',');

// PROVENANCE palette
const P={
  obsidian:[0.018,0.018,0.024], charcoal:[0.11,0.105,0.115],
  gold:[0.80,0.60,0.28], goldHi:[0.95,0.78,0.44],
  bone:[0.88,0.82,0.72], boneDim:[0.55,0.50,0.42],
  travLo:[0.24,0.18,0.14], travHi:[0.74,0.65,0.52],
  oxblood:[0.30,0.075,0.09], wine:[0.14,0.03,0.05],
};

// each: {file,m,w,h,scale,warp,seed,time,a,b,c}
const JOBS=[
 {file:'estate-obsidian', m:'marble', w:1400,h:1750, scale:2.4,warp:1.15,seed:3.2, a:P.obsidian,b:P.charcoal,c:P.goldHi},
 {file:'estate-travertine',m:'travertine',w:1400,h:1750,scale:2.7,warp:1.0,seed:7.1, a:P.travLo,b:P.travHi,c:P.gold},
 {file:'estate-gold',    m:'gold',   w:1400,h:1750, scale:2.2,warp:1.1,seed:2.0,time:3.0, a:[0.12,0.06,0.02],b:P.gold,c:P.goldHi},
 {file:'estate-silk',    m:'silk',   w:1400,h:1750, scale:2.6,warp:0.0,seed:5.5, a:P.wine,b:P.oxblood,c:[0.55,0.2,0.22]},
 {file:'estate-caustic', m:'caustic',w:1400,h:1750, scale:3.0,warp:0.0,seed:1.3,time:6.0, a:P.obsidian,b:[0.5,0.38,0.2],c:P.goldHi},
 {file:'estate-topo',    m:'topo',   w:1400,h:1750, scale:3.4,warp:0.0,seed:9.0, a:P.obsidian,b:[0.18,0.16,0.12],c:P.gold},
 // wide section pieces
 {file:'band-marble',    m:'marble', w:2560,h:1200, scale:3.0,warp:1.2,seed:4.7, a:P.obsidian,b:[0.09,0.085,0.09],c:P.goldHi},
 {file:'band-gold',      m:'gold',   w:2560,h:1000, scale:2.6,warp:1.0,seed:8.3,time:2.0, a:[0.10,0.05,0.02],b:P.gold,c:P.goldHi},
 {file:'band-caustic',   m:'caustic',w:2560,h:1400, scale:3.2,warp:0.0,seed:2.7,time:9.0, a:P.obsidian,b:[0.45,0.34,0.18],c:P.goldHi},
 {file:'hero-topo',      m:'topo',   w:2560,h:1600, scale:6.2,warp:0.0,seed:6.1, a:[0.02,0.02,0.028],b:[0.16,0.15,0.11],c:[0.62,0.46,0.22]},
];

const b=await launch(); const pg=await b.newPage();
for(const j of JOBS){
  const q=new URLSearchParams({m:j.m,w:j.w,h:j.h,scale:j.scale,warp:j.warp??0,seed:j.seed,time:j.time??0,
    a:rgb(j.a),b:rgb(j.b),c:rgb(j.c)});
  await pg.setViewportSize({width:Math.min(j.w,1600),height:Math.min(j.h,1600)});
  await pg.goto(fileUrl('tools/material.html')+'?'+q.toString());
  await pg.waitForFunction('window.__ready===true||window.__err',{timeout:20000}).catch(()=>{});
  const buf=await pg.evaluate(async()=>{
    const c=document.getElementById('c');
    return c.toDataURL('image/png').split(',')[1];
  });
  const png=Buffer.from(buf,'base64');
  // master webp (quality) + jpg fallback
  await sharp(png).webp({quality:86}).toFile(`${OUT}/${j.file}.webp`);
  await sharp(png).jpeg({quality:88,mozjpeg:true}).toFile(`${OUT}/${j.file}.jpg`);
  console.log('✓',j.file, (png.length/1024|0)+'KB png');
}
await b.close();

// contact sheet for review
const files=JOBS.map(j=>`${OUT}/${j.file}.jpg`);
const thumbs=await Promise.all(files.map(f=>sharp(f).resize(300,375,{fit:'cover'}).jpeg().toBuffer()));
const cols=5, rows=Math.ceil(thumbs.length/cols);
const composites=thumbs.map((t,i)=>({input:t,left:(i%cols)*300,top:Math.floor(i/cols)*375}));
await sharp({create:{width:cols*300,height:rows*375,channels:3,background:'#000'}})
  .composite(composites).jpeg({quality:82}).toFile('build/contact.jpg');
console.log('contact sheet -> build/contact.jpg');
