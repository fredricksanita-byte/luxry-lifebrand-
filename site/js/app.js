/* PROVENANCE — interactions */
(function(){
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const gsap = window.gsap, ST = window.ScrollTrigger;
  if (gsap && ST) gsap.registerPlugin(ST);
  document.getElementById('yr') && (document.getElementById('yr').textContent = new Date().getFullYear());

  // Hard safety net (independent of preloader/boot/rAF): never leave the intro
  // stuck. On a fast GPU the real animations finish first and this is a no-op.
  setTimeout(function(){
    try{
      document.body.classList.remove('is-loading');
      document.querySelectorAll('.hero__title .w').forEach(e=>{ e.style.transform='translateY(0)'; });
      document.querySelectorAll('.hero .reveal-up').forEach(e=>{ e.style.opacity='1'; e.style.transform='none'; });
    }catch(e){}
  }, 3500);

  /* ---------------- Preloader ---------------- */
  function runPreloader(done){
    const pl = document.getElementById('preloader');
    const letters = pl ? pl.querySelectorAll('.preloader__word span') : [];
    const bar = document.getElementById('bar'), count = document.getElementById('count');
    if (reduce || !gsap){ document.body.classList.remove('is-loading'); done(); return; }
    const tl = gsap.timeline({ onComplete: ()=>{ document.body.classList.remove('is-loading'); done(); } });
    tl.to(letters,{y:'0%',stagger:0.045,duration:0.8,ease:'power3.out',delay:0.25},0);
    const obj={v:0};
    tl.to(obj,{v:100,duration:1.7,ease:'power1.inOut',onUpdate:()=>{
      const v=Math.round(obj.v); if(bar)bar.style.width=v+'%'; if(count)count.textContent=String(v).padStart(2,'0');
    }},0.1);
    tl.to('.preloader__inner',{y:-24,opacity:0,duration:0.7,ease:'power2.in'},'+=0.15');
  }

  /* ---------------- Smooth scroll (Lenis) ---------------- */
  let lenis=null;
  function initLenis(){
    if (reduce || !window.Lenis) return;
    lenis = new Lenis({ lerp:0.09, wheelMultiplier:1, smoothWheel:true });
    lenis.on('scroll', ()=>{ ST && ST.update(); });
    function raf(t){ lenis.raf(t); requestAnimationFrame(raf); }
    requestAnimationFrame(raf);
    // anchor links
    document.querySelectorAll('a[href^="#"]').forEach(a=>{
      a.addEventListener('click',e=>{
        const id=a.getAttribute('href'); if(id.length<2) return;
        const el=document.querySelector(id); if(!el) return;
        e.preventDefault(); lenis.scrollTo(el,{offset:0,duration:1.3});
      });
    });
  }

  /* ---------------- Custom cursor ---------------- */
  function initCursor(){
    if (window.matchMedia('(hover:none)').matches) return;
    const cur=document.querySelector('.cursor');
    const label=cur.querySelector('.cursor__label');
    let x=innerWidth/2,y=innerHeight/2,rx=x,ry=y;
    window.addEventListener('pointermove',e=>{x=e.clientX;y=e.clientY;},{passive:true});
    (function move(){ rx+=(x-rx)*0.2; ry+=(y-ry)*0.2;
      cur.style.transform=`translate(${rx}px,${ry}px)`; requestAnimationFrame(move); })();
    window.addEventListener('pointerdown',()=>cur.classList.add('is-down'));
    window.addEventListener('pointerup',()=>cur.classList.remove('is-down'));
    const labels={home:'Top',enquire:'Enquire',view:'View',scroll:'Scroll',mail:'Write',send:'Send'};
    document.querySelectorAll('a,button,[data-cursor],input,select,textarea,.listing').forEach(el=>{
      el.addEventListener('pointerenter',()=>{
        cur.classList.add('is-hover');
        const key=el.getAttribute('data-cursor');
        if(key&&labels[key]){ label.textContent=labels[key]; cur.classList.add('is-label'); }
      });
      el.addEventListener('pointerleave',()=>{ cur.classList.remove('is-hover','is-label'); label.textContent=''; });
    });
  }

  /* ---------------- Magnetic buttons ---------------- */
  function initMagnetic(){
    if (reduce || window.matchMedia('(hover:none)').matches) return;
    document.querySelectorAll('.magnetic').forEach(el=>{
      const strength=22;
      el.addEventListener('pointermove',e=>{
        const r=el.getBoundingClientRect();
        const mx=(e.clientX-(r.left+r.width/2))/r.width;
        const my=(e.clientY-(r.top+r.height/2))/r.height;
        gsap ? gsap.to(el,{x:mx*strength,y:my*strength,duration:0.5,ease:'power3.out'})
             : el.style.transform=`translate(${mx*strength}px,${my*strength}px)`;
      });
      el.addEventListener('pointerleave',()=>{
        gsap ? gsap.to(el,{x:0,y:0,duration:0.6,ease:'elastic.out(1,0.4)'}) : (el.style.transform='');
      });
    });
  }

  /* ---------------- Nav behaviour ---------------- */
  function initNav(){
    const nav=document.getElementById('nav'); let last=0;
    ST && ST.create({ start:0, end:99999, onUpdate:(self)=>{
      const y=self.scroll();
      nav.classList.toggle('is-solid', y>80);
      nav.classList.toggle('is-hidden', y>last && y>400);
      last=y;
    }});
  }

  /* ---------------- Scroll progress rail ---------------- */
  function initRail(){
    const fill=document.getElementById('railFill'), pct=document.getElementById('railPct'), sec=document.getElementById('railSec');
    if(!fill) return;
    const labels={hero:'For Sellers',manifesto:'The Atelier',results:'The Record',method:'The Method',film:'The Film',collection:'Collection',testimonial:'In Their Words',enquire:'Enquire'};
    function upd(){
      const h=document.documentElement.scrollHeight-window.innerHeight;
      const p=h>0?Math.min(1,Math.max(0,window.scrollY/h)):0;
      fill.style.height=(p*100).toFixed(1)+'%';
      pct.textContent=String(Math.round(p*100)).padStart(2,'0');
    }
    if(ST){ ST.create({start:0,end:99999,onUpdate:upd}); } else { window.addEventListener('scroll',upd,{passive:true}); }
    upd();
    const io=new IntersectionObserver(es=>{
      es.forEach(e=>{ if(e.isIntersecting && labels[e.target.id]) sec.textContent=labels[e.target.id]; });
    },{rootMargin:'-45% 0px -45% 0px'});
    Object.keys(labels).forEach(id=>{const el=document.getElementById(id); if(el) io.observe(el);});
  }

  /* ---------------- Hero title reveal ---------------- */
  function initHero(){
    if(reduce||!gsap){ document.querySelectorAll('.hero__title .w,.reveal-up').forEach(e=>{e.style.opacity=1;e.style.transform='none';}); return; }
    const tl=gsap.timeline({delay:0.15});
    tl.to('.hero__title .w',{y:'0%',stagger:0.08,duration:1.1,ease:'power4.out'})
      .to('.hero .reveal-up',{opacity:1,y:0,stagger:0.12,duration:0.9,ease:'power3.out'},'-=0.7');
    // safety net: if a heavy first frame starves rAF, never leave the hero hidden
    setTimeout(()=>{ try{ gsap.set('.hero__title .w',{y:'0%'}); gsap.set('.hero .reveal-up',{opacity:1,y:0}); }catch(e){} }, 2600);
  }

  /* ---------------- Scroll reveals ---------------- */
  function initReveals(){
    if(reduce||!gsap){ document.querySelectorAll('.reveal-up').forEach(e=>{e.style.opacity=1;e.style.transform='none';}); return; }
    // generic reveal-up (outside hero)
    gsap.utils.toArray('.reveal-up').forEach(el=>{
      if(el.closest('.hero')) return;
      gsap.to(el,{opacity:1,y:0,duration:1,ease:'power3.out',
        scrollTrigger:{trigger:el,start:'top 88%'}});
    });
    // manifesto lines mask reveal
    gsap.utils.toArray('.manifesto__statement .i').forEach((el,i)=>{
      gsap.fromTo(el,{yPercent:115},{yPercent:0,duration:1.1,ease:'power4.out',
        scrollTrigger:{trigger:document.querySelector('.manifesto__statement'),start:'top 78%'},delay:i*0.08});
    });
    // chapters
    gsap.utils.toArray('.chapter').forEach(el=>{
      gsap.fromTo(el,{opacity:0,y:40},{opacity:1,y:0,duration:1,ease:'power3.out',
        scrollTrigger:{trigger:el,start:'top 85%'}});
      const img=el.querySelector('.chapter__media img');
      if(img) gsap.fromTo(img,{yPercent:-6},{yPercent:6,ease:'none',
        scrollTrigger:{trigger:el,start:'top bottom',end:'bottom top',scrub:true}});
    });
    // listings
    gsap.utils.toArray('.listing').forEach((el,i)=>{
      gsap.fromTo(el,{opacity:0,y:24},{opacity:1,y:0,duration:0.8,ease:'power3.out',
        scrollTrigger:{trigger:el,start:'top 92%'}});
    });
    // section titles subtle
    gsap.utils.toArray('.results__title,.method__title,.collection__title,.enquire__title,.testimonial__quote,.film__quote')
      .forEach(el=>{ gsap.fromTo(el,{opacity:0,y:30},{opacity:1,y:0,duration:1.1,ease:'power3.out',
        scrollTrigger:{trigger:el,start:'top 90%'}}); });
  }

  /* ---------------- Counters ---------------- */
  function initCounters(){
    document.querySelectorAll('.stat__num').forEach(el=>{
      const target=parseFloat(el.dataset.count||'0');
      const dp=parseInt(el.dataset.dp||'0',10);
      const pre=el.dataset.prefix||'', suf=el.dataset.suffix||'';
      function render(v){
        el.innerHTML = (pre?`<span class="cur">${pre}</span>`:'') +
          v.toLocaleString('en-US',{minimumFractionDigits:dp,maximumFractionDigits:dp}) +
          (suf?`<span class="suf">${suf}</span>`:'');
      }
      render(0);
      if(reduce||!gsap){ render(target); return; }
      const o={v:0};
      ST.create({trigger:el,start:'top 88%',once:true,onEnter:()=>{
        gsap.to(o,{v:target,duration:1.8,ease:'power2.out',onUpdate:()=>render(o.v)});
      }});
    });
  }

  /* ---------------- Collection hover preview ---------------- */
  function initCollection(){
    if(window.matchMedia('(hover:none)').matches) return;
    const prev=document.getElementById('cPreview'), img=document.getElementById('cPreviewImg');
    let tx=0,ty=0,cx=0,cy=0,active=false;
    document.querySelectorAll('.listing').forEach(li=>{
      li.addEventListener('pointerenter',()=>{ img.src=li.dataset.img; prev.classList.add('is-active'); active=true; });
      li.addEventListener('pointerleave',()=>{ prev.classList.remove('is-active'); active=false; });
    });
    window.addEventListener('pointermove',e=>{ tx=e.clientX; ty=e.clientY; },{passive:true});
    (function m(){ cx+=(tx-cx)*0.12; cy+=(ty-cy)*0.12;
      if(active) prev.style.transform=`translate(${cx}px,${cy}px) translate(-50%,-50%) scale(1)`;
      requestAnimationFrame(m); })();
  }

  /* ---------------- Form ---------------- */
  function initForm(){
    const f=document.getElementById('enquireForm'); if(!f) return;
    f.addEventListener('submit',e=>{
      e.preventDefault();
      const msg=document.getElementById('formMsg');
      const name=(f.querySelector('[name=name]').value||'').trim();
      msg.textContent = name ? `Thank you, ${name.split(' ')[0]}. The atelier will reply within two business days.`
                             : 'Received in confidence — the atelier will reply within two business days.';
      msg.classList.add('is-ok');
      f.querySelectorAll('input,textarea,select').forEach(i=>i.disabled=true);
    });
  }

  /* ---------------- Boot ---------------- */
  function boot(){
    document.body.classList.add('is-ready');
    initLenis(); initCursor(); initMagnetic(); initNav(); initRail();
    initHero(); initReveals(); initCounters(); initCollection(); initForm();
    ST && ST.refresh();
  }
  let booted=false;
  function go(){ if(booted) return; booted=true; runPreloader(boot); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',go);
  else go();

  // lazy-play the film video only when near viewport (don't block initial load)
  const fv=document.getElementById('filmVideo');
  if(fv){ const io=new IntersectionObserver(es=>{es.forEach(e=>{
      if(e.isIntersecting){ if(fv.preload==='none'){fv.preload='auto';fv.load();} fv.play&&fv.play().catch(()=>{}); }
      else fv.pause&&fv.pause();
    });},{rootMargin:'200px'}); io.observe(fv);
  }
})();
