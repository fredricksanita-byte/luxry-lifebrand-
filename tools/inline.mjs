// Build a fully self-contained single-file HTML (data-URI assets) for Artifact hosting.
import fs from 'node:fs';
const rd=(p)=>fs.readFileSync(p);
const b64=(p)=>rd(p).toString('base64');
const mime={'.woff2':'font/woff2','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.webm':'video/webm','.svg':'image/svg+xml'};
const dataUri=(p)=>{const ext=p.slice(p.lastIndexOf('.'));return `data:${mime[ext]};base64,${b64(p)}`;};

let html=fs.readFileSync('site/index.html','utf8');

// --- CSS: inline fonts.css + app.css, with font/img url() -> data URIs ---
let fontsCss=fs.readFileSync('site/css/fonts.css','utf8');
fontsCss=fontsCss.replace(/url\(\.\.\/assets\/fonts\/([^)]+)\)/g,(m,f)=>`url(${dataUri('site/assets/fonts/'+f)})`);
let appCss=fs.readFileSync('site/css/app.css','utf8');
appCss=appCss.replace(/url\(\.\.\/assets\/img\/([^)]+)\)/g,(m,f)=>`url(${dataUri('site/assets/img/'+f)})`);

// --- images referenced in HTML (img src + data-img + preview) ---
html=html.replace(/(src|data-img)="assets\/img\/([^"]+)"/g,(m,attr,f)=>`${attr}="${dataUri('site/assets/img/'+f)}"`);
html=html.replace(/href="assets\/favicon\.svg"/g,`href="${dataUri('site/assets/favicon.svg')}"`);
html=html.replace(/poster="assets\/img\/([^"]+)"/g,(m,f)=>`poster="${dataUri('site/assets/img/'+f)}"`);
html=html.replace(/<source src="assets\/video\/([^"]+)"[^>]*>/g,(m,f)=>`<source src="${dataUri('site/assets/video/'+f)}" type="video/webm">`);

// --- JS: inline vendor + app scripts ---
const js=(p)=>fs.readFileSync(p,'utf8');
const vendor=['lenis.min.js','gsap.min.js','ScrollTrigger.min.js','CustomEase.min.js'].map(f=>js('site/js/vendor/'+f)).join('\n;\n');
const heroGl=js('site/js/hero-gl.js');
const app=js('site/js/app.js');

// --- extract body inner content, drop external <script src> tags ---
const bodyInner=html.slice(html.indexOf('<body')+html.slice(html.indexOf('<body')).indexOf('>')+1, html.lastIndexOf('</body>'));
let body=bodyInner.replace(/<script[^>]*src=[^>]*><\/script>/g,'');

// charset-proof the standalone (the stripped <head> loses the charset meta):
// HTML -> numeric entities, CSS -> \HEX escapes, JS -> \uHHHH escapes.
const NA=new RegExp(String.fromCharCode(91,92,117,48,48,56,48,45,92,117,102,102,102,102,93),"g"); // [\u0080-\uffff]
const encHtml=s=>s.replace(NA,c=>'&#'+c.charCodeAt(0)+';');
const encCss =s=>s.replace(NA,c=>'\\'+c.charCodeAt(0).toString(16)+' ');
const encJs  =s=>s.replace(NA,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));

const out=`<style>\n${encCss(fontsCss)}\n${encCss(appCss)}\n</style>\n${encHtml(body)}\n`+
  `<script>${encJs(vendor)}</script>\n<script>${encJs(heroGl)}</script>\n<script>${encJs(app)}</script>\n`;
fs.mkdirSync('build',{recursive:true});
fs.writeFileSync('build/provenance.html',out);
console.log('standalone bytes:',(out.length/1024/1024).toFixed(2),'MB');
