import { launch, fileUrl } from './render-lib.mjs';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import sharp from 'sharp';

const W=1440,H=810,N=150,FPS=30;
const FF='/opt/pw-browsers/ffmpeg-1011/ffmpeg-linux';
const tmp='build/frames'; fs.rmSync(tmp,{recursive:true,force:true}); fs.mkdirSync(tmp,{recursive:true});
const OUT='site/assets/video'; fs.mkdirSync(OUT,{recursive:true});

const b=await launch(); const pg=await b.newPage();
await pg.setViewportSize({width:W,height:H});
await pg.goto(fileUrl('tools/film.html')+`?w=${W}&h=${H}`);
await pg.waitForFunction('window.__ready===true||window.__err',{timeout:20000});
console.log('rendering',N,'frames...');
for(let i=0;i<N;i++){
  await pg.evaluate((p)=>window.draw(p), i/N);
  const png=await pg.screenshot();
  await sharp(png).jpeg({quality:95}).toFile(`${tmp}/f${String(i).padStart(4,'0')}.jpg`);
  if(i%30===0) process.stdout.write(` ${i}`);
}
console.log(' done');
await pg.evaluate((p)=>window.draw(p), 37/150);
const poster=await pg.screenshot();
await sharp(poster).jpeg({quality:88}).toFile('site/assets/img/film-poster.jpg');
await b.close();

console.log('encoding VP8 webm...');
execSync(`cat ${tmp}/*.jpg | ${FF} -y -hide_banner -loglevel error -f image2pipe -framerate ${FPS} -c:v mjpeg -i pipe:0 -c:v libvpx -b:v 4000k -crf 9 -qmin 4 -qmax 40 -auto-alt-ref 0 -an ${OUT}/hero-film.webm`,{stdio:'inherit',shell:'/bin/bash'});
const kb=(fs.statSync(`${OUT}/hero-film.webm`).size/1024)|0;
console.log('hero-film.webm',kb+'KB');
