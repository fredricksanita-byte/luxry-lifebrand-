// PROVENANCE — live hero shader: gold light drifting over obsidian, mouse-reactive
const cv = document.getElementById('heroGl');
if (cv) {
  const gl = cv.getContext('webgl', { antialias:true, alpha:false, powerPreference:'high-performance' });
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const vert = `attribute vec2 p; void main(){ gl_Position=vec4(p,0.,1.); }`;
  const frag = `precision highp float;
  uniform vec2 uRes; uniform float uTime; uniform vec2 uMouse; uniform float uReduce;
  vec3 hash3(vec3 p){p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6)));return -1.+2.*fract(sin(p)*43758.5453);}
  float vnoise(vec3 x){vec3 i=floor(x),f=fract(x);vec3 u=f*f*(3.-2.*f);vec2 e=vec2(0.,1.);
    float a=dot(hash3(i+e.xxx),f-e.xxx),b=dot(hash3(i+e.yxx),f-e.yxx),c=dot(hash3(i+e.xyx),f-e.xyx),d=dot(hash3(i+e.yyx),f-e.yyx);
    float A=dot(hash3(i+e.xxy),f-e.xxy),B=dot(hash3(i+e.yxy),f-e.yxy),C=dot(hash3(i+e.xyy),f-e.xyy),D=dot(hash3(i+e.yyy),f-e.yyy);
    return mix(mix(mix(a,b,u.x),mix(c,d,u.x),u.y),mix(mix(A,B,u.x),mix(C,D,u.x),u.y),u.z);}
  float fbm(vec3 p){float s=0.,a=.5;mat2 m=mat2(.8,.6,-.6,.8);for(int i=0;i<6;i++){s+=a*vnoise(p);p.xy=m*p.xy*2.02;p.z=p.z*2.02+.1;a*=.5;}return s;}
  float ridged(vec3 p){float s=0.,a=.5;for(int i=0;i<5;i++){float n=1.-abs(vnoise(p));n*=n;s+=a*n;p*=2.03;a*=.5;}return s;}
  float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}

  void main(){
    vec2 uv=gl_FragCoord.xy/uRes.xy;
    vec2 p=(uv-0.5); p.x*=uRes.x/uRes.y;
    float t=uTime*0.06;
    vec3 gold=vec3(1.0,0.71,0.30);
    vec2 mo=uMouse*0.10;

    // obsidian body with visible marble drift + gold vein network
    vec3 q=vec3(p*1.7+mo*0.5, 3.0);
    vec3 w=vec3(fbm(q+1.7),fbm(q+9.2),0.); q.xy+=0.9*w.xy;
    float body=fbm(q*0.9);
    vec3 col=mix(vec3(0.016,0.016,0.021), vec3(0.075,0.070,0.078), smoothstep(-0.5,0.6,body));
    col=mix(col, vec3(0.010,0.010,0.013), smoothstep(0.25,0.85,fbm(q*1.9+3.0))*0.6);
    float rn=ridged(q*1.15+vec3(0.,0.,3.0));
    float vein=smoothstep(0.022,0.0, abs(rn-0.72));
    float rn2=ridged(q*2.3+vec3(4.,1.,2.));
    vein=clamp(vein+smoothstep(0.012,0.0,abs(rn2-0.80))*0.55, 0., 1.);

    // grand light pool, centre-right, drifting + mouse
    vec2 lc=vec2(0.30+0.05*sin(t*0.7), -0.02+0.05*cos(t*0.6)) + mo;
    lc.x*=uRes.x/uRes.y;
    float d=length(p-lc);
    float pool=exp(-d*d*1.05);
    float core=exp(-d*d*4.2);
    col+=vec3(0.235,0.165,0.085)*pool;
    col+=vec3(0.27,0.20,0.10)*core;

    // drifting caustic light within the pool
    vec2 z=(uv-0.5)*3.0+8.0+mo;
    float c=0.0; vec2 pp=z;
    for(int n=0;n<6;n++){float fn=float(n)+1.0;
      pp+=0.26*vec2(sin(z.y*fn+t*0.8+fn),cos(z.x*fn+t*0.7+fn));
      c+=0.08/(abs(sin(pp.x)*cos(pp.y))+0.09);}
    c=pow(clamp(c*0.13,0.,1.),2.15);
    col+=gold*c*(0.3+pool)*0.82;

    // veins: faintly visible everywhere, brilliant where the light passes
    float glint=pow(pool,1.2)*1.7+core*2.0;
    col=mix(col, gold, vein*clamp(0.12+glint,0.,1.)*0.85);
    col+=gold*vein*(0.06+glint)*0.5;

    // volumetric god-rays from top-right
    float ray=0.0;
    for(int i=0;i<5;i++){float fi=float(i);
      ray+=smoothstep(0.86,1.0,sin((p.x*2.4 - p.y*0.6 + fi*1.7)+fbm(vec3(p*1.2,t*0.3+fi))*3.0))*0.03;}
    ray*=smoothstep(0.85,-0.1,uv.y)*smoothstep(-0.2,0.7,uv.x);
    col+=gold*ray*0.5*(0.5+pool);

    // motes
    for(int i=0;i<6;i++){float fi=float(i);
      vec2 mc=vec2(h1(vec2(fi,1.))-0.5,h1(vec2(fi,2.))-0.5)*1.5;
      mc+=0.04*vec2(cos(t*1.2+fi*1.7),sin(t*1.0+fi));
      float md=length(p-mc);
      col+=gold*exp(-md*md*1100.0)*0.5*pool;}

    // grain, vignette, top scrim
    col+=(h1(uv*uRes.xy+uTime)-0.5)*0.012;
    col*=mix(0.62,1.0,smoothstep(1.5,0.1,length(p*1.02)));
    col*=mix(1.02,0.9,uv.y);
    col=mix(col,col*col*(3.-2.*col),0.24);
    col=max(col,0.0);
    // warm cinematic grade — desaturate green/blue, push highlights to orange-gold
    col*=vec3(1.06,0.94,0.80);
    float lum=dot(col,vec3(0.38,0.5,0.12));
    col.r+=smoothstep(0.35,0.95,lum)*0.12;
    // hold hue in warm amber-gold: g and b strictly below r (kills green/cyan in hot caustics)
    col.g=min(col.g, col.r*0.80); col.b=min(col.b, col.g*0.4);
    gl_FragColor=vec4(clamp(col,0.,1.),1.);
  }`;

  function sh(t,s){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);return o;}
  const prog=gl.createProgram();
  gl.attachShader(prog,sh(gl.VERTEX_SHADER,vert));
  gl.attachShader(prog,sh(gl.FRAGMENT_SHADER,frag));
  gl.linkProgram(prog); gl.useProgram(prog);
  const buf=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,buf);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  const loc=gl.getAttribLocation(prog,'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
  const uRes=gl.getUniformLocation(prog,'uRes'), uTime=gl.getUniformLocation(prog,'uTime'),
        uMouse=gl.getUniformLocation(prog,'uMouse'), uReduce=gl.getUniformLocation(prog,'uReduce');
  gl.uniform1f(uReduce, reduce?1:0);

  let W,H,dpr;
  function resize(){
    dpr=Math.min(window.devicePixelRatio||1, 1.5);
    W=cv.clientWidth; H=cv.clientHeight;
    let bw=Math.floor(W*dpr), bh=Math.floor(H*dpr);
    const cap=1700; // cap long side for fragment cost
    if(Math.max(bw,bh)>cap){ const s=cap/Math.max(bw,bh); bw=Math.floor(bw*s); bh=Math.floor(bh*s); }
    cv.width=bw; cv.height=bh;
    gl.viewport(0,0,cv.width,cv.height);
    gl.uniform2f(uRes,cv.width,cv.height);
  }
  window.addEventListener('resize',resize); resize();

  let mx=0,my=0,tx=0,ty=0;
  window.addEventListener('pointermove',e=>{ tx=(e.clientX/window.innerWidth-0.5); ty=-(e.clientY/window.innerHeight-0.5); },{passive:true});

  let visible=true;
  const io=new IntersectionObserver(es=>{visible=es[0].isIntersecting;},{threshold:0.01});
  io.observe(cv);

  const start=performance.now();
  function loop(now){
    requestAnimationFrame(loop);
    // don't render (and starve the CPU) while the preloader is still animating
    if(!visible || document.body.classList.contains('is-loading')){ return; }
    mx+=(tx-mx)*0.05; my+=(ty-my)*0.05;
    const t=reduce?8.0:(now-start)/1000;
    gl.uniform1f(uTime,t);
    gl.uniform2f(uMouse,mx,my);
    gl.drawArrays(gl.TRIANGLES,0,3);
    if(reduce){ /* draw once */ }
  }
  if(reduce){ gl.uniform1f(uTime,8.0); gl.uniform2f(uMouse,0,0); gl.drawArrays(gl.TRIANGLES,0,3); }
  else requestAnimationFrame(loop);
}
