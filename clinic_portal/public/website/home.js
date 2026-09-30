/* Home page only: hero 3D — a raymarched glass molar with a rotating "care" halo, in the brand palette.
   Lighter on phones (lower resolution, 30 fps); one static frame with reduced motion;
   the SVG tooth stays when WebGL is unavailable or the device has no GPU. */
(function () {
  "use strict";
  var root = document.documentElement;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (id) { return document.getElementById(id); };
  var small = window.matchMedia("(max-width: 760px)").matches;
  var canvas = $("tooth3d");
  if (!canvas) return;
  var gl = null;
  try { gl = canvas.getContext("webgl", { alpha: true, antialias: false, premultipliedAlpha: false, powerPreference: "low-power" }); } catch (e) { gl = null; }
  if (!gl) return;
  // Performance guard: software rasterisers (no GPU) can't raymarch smoothly → keep the SVG tooth.
  var force = /[?&]gl=force\b/.test(location.search);
  var dbg = gl.getExtension("WEBGL_debug_renderer_info");
  var renderer = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : "";
  if (!force && /swiftshader|llvmpipe|software|softpipe/i.test(renderer)) return;
  var hp = gl.getShaderPrecisionFormat && gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT);
  var precision = hp && hp.precision > 0 ? "highp" : "mediump";

  var VS = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
  var FS = [
    "precision " + precision + " float;",
    "uniform vec2 r;uniform float t;uniform vec2 m;",
    "mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}",
    "float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}",
    "float smax(float a,float b,float k){return -smin(-a,-b,k);}",
    "float sdRB(vec3 p,vec3 b,float rr){vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-rr;}",
    "float sdRC(vec3 p,vec3 a,vec3 b,float r1,float r2){",
    "  vec3 ba=b-a;float l2=dot(ba,ba);float rr=r1-r2;float a2=l2-rr*rr;float il2=1./l2;",
    "  vec3 pa=p-a;float y=dot(pa,ba);float z=y-l2;vec3 xv=pa*l2-ba*y;float x2=dot(xv,xv);float y2=y*y*l2;float z2=z*z*l2;",
    "  float k=sign(rr)*rr*rr*x2;",
    "  if(sign(z)*a2*z2>k)return sqrt(x2+z2)*il2-r2;",
    "  if(sign(y)*a2*y2<k)return sqrt(x2+y2)*il2-r1;",
    "  return (sqrt(x2*a2*il2)+y*rr)*il2-r1;}",
    "vec3 loc(vec3 p){p.y-=.08+.06*sin(t*.8);p.xz*=rot(t*.35+m.x*.9);p.yz*=rot(-.22+m.y*.5);p.xy*=rot(.1*sin(t*.4));return p;}",
    "float tooth(vec3 p){",
    "  float c=sdRB(p-vec3(0.,.34,0.),vec3(.38,.15,.3),.3);",
    "  vec3 q=vec3(abs(p.x),p.y,abs(p.z));",
    "  c=smin(c,length(q-vec3(.25,.66,.18))-.25,.1);",
    "  c=smax(c,-(length(vec3(p.x*1.1,p.y-.98,p.z*1.9))-.3),.1);",
    "  c=smin(c,sdRB(p-vec3(0.,.02,0.),vec3(.34,.08,.26),.2),.2);",
    "  float r1=sdRC(p,vec3(.24,.02,.02),vec3(.15,-1.02,.07),.22,.06);",
    "  float r2=sdRC(p,vec3(-.24,.02,-.02),vec3(-.19,-.98,-.05),.22,.06);",
    "  return smin(c,min(r1,r2),.2);}",
    "vec3 ringSpace(vec3 p){p.y-=.05;p.xy*=rot(.35);p.yz*=rot(1.25+.1*sin(t*.3));return p;}",
    "vec2 map(vec3 p){",
    "  vec2 res=vec2(tooth(loc(p)),1.);",
    "  vec3 rp=ringSpace(p);",
    "  float ring=length(vec2(length(rp.xz)-1.45,rp.y))-.016;",
    "  if(ring<res.x)res=vec2(ring,2.);",
    "  for(int i=0;i<3;i++){float a=t*.5+float(i)*2.094;float o=length(rp-vec3(cos(a)*1.45,0.,sin(a)*1.45))-.07;if(o<res.x)res=vec2(o,3.);}",
    "  return res;}",
    "vec3 nor(vec3 p){vec2 e=vec2(.0015,-.0015);return normalize(e.xyy*map(p+e.xyy).x+e.yyx*map(p+e.yyx).x+e.yxy*map(p+e.yxy).x+e.xxx*map(p+e.xxx).x);}",
    "void main(){",
    "  vec2 uv=(gl_FragCoord.xy-.5*r)/min(r.x,r.y);",
    "  vec3 ro=vec3(0.,0.,5.9),rd=normalize(vec3(uv,-1.9));",
    "  float b=dot(ro,rd),h=b*b-dot(ro,ro)+1.8*1.8;",
    "  if(h<0.){gl_FragColor=vec4(0.);return;}",
    "  h=sqrt(h);float d=max(-b-h,0.),dmax=-b+h;vec2 res=vec2(1.);bool hit=false;",
    "  for(int i=0;i<84;i++){res=map(ro+rd*d);if(res.x<.0015){hit=true;break;}d+=res.x*.92;if(d>dmax)break;}",
    "  if(!hit){gl_FragColor=vec4(0.);return;}",
    "  vec3 p=ro+rd*d,n=nor(p),v=-rd,l=normalize(vec3(-.55,.75,.6)),l2=normalize(vec3(.7,-.2,.5));",
    "  float dif=clamp(dot(n,l),0.,1.),dif2=clamp(dot(n,l2),0.,1.);",
    "  float fre=pow(1.-clamp(dot(n,v),0.,1.),3.);",
    "  float spe=pow(clamp(dot(reflect(-l,n),v),0.,1.),64.);",
    "  vec3 col;",
    "  if(res.y<1.5){",
    "    vec3 q=loc(p);",
    "    vec3 en=mix(vec3(.86,.92,.98),vec3(1.),.55+.45*n.y);",
    "    en=mix(en,vec3(.62,.80,.93),smoothstep(-.05,-.95,q.y)*.55);",
    "    col=en*(.52+.55*dif)+vec3(.89,.76,.86)*dif2*.25;",
    "    vec3 rim=mix(vec3(.54,.83,.93),vec3(.89,.76,.86),.5+.5*sin(q.y*3.+t*.6));",
    "    col=mix(col,rim,fre*.8);",
    "    col+=spe*.85;",
    "    col*=.8+.2*clamp(map(p+n*.12).x/.12,0.,1.);",
    "  }else if(res.y<2.5){",
    "    vec3 rp=ringSpace(p);",
    "    col=mix(vec3(.21,.48,.74),vec3(.89,.76,.86),.5+.5*sin(atan(rp.z,rp.x)*2.+t));col+=spe*.5;",
    "  }else{col=vec3(.54,.83,.93)+fre*.4+spe;}",
    "  gl_FragColor=vec4(min(col,vec3(1.)),1.);",
    "}",
  ].join("\n");

  function shader(type, src) {
    var s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
  }
  var vs = shader(gl.VERTEX_SHADER, VS), fs = shader(gl.FRAGMENT_SHADER, FS);
  if (!vs || !fs) return;
  var prog = gl.createProgram();
  gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, "a");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var uR = gl.getUniformLocation(prog, "r"), uT = gl.getUniformLocation(prog, "t"), uM = gl.getUniformLocation(prog, "m");

  var lowEnd = small && (navigator.hardwareConcurrency || 4) <= 4;
  var scale = Math.min(window.devicePixelRatio || 1, small ? 1.5 : 1.5) * (lowEnd ? 0.5 : small ? 0.65 : 0.8);
  var frameMs = small ? 33 : 16, MAX_PX = lowEnd ? 90000 : small ? 160000 : 330000;
  function resize() {
    var cw = canvas.clientWidth, ch = canvas.clientHeight;
    var s = Math.min(scale, Math.sqrt(MAX_PX / Math.max(1, cw * ch)));
    var w = Math.max(1, Math.floor(cw * s)), h = Math.max(1, Math.floor(ch * s));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
  }
  var mouse = [0, 0], target = [0, 0];
  window.addEventListener("pointermove", function (e) {
    target = [e.clientX / innerWidth - 0.5, e.clientY / innerHeight - 0.5];
  }, { passive: true });

  var visible = true, raf = 0, lastF = 0, t0 = performance.now(), slow = 0;
  function draw(now) {
    resize();
    mouse[0] += (target[0] - mouse[0]) * 0.05;
    mouse[1] += (target[1] - mouse[1]) * 0.05;
    gl.uniform2f(uR, canvas.width, canvas.height);
    gl.uniform1f(uT, reduce ? 2.2 : (now - t0) / 1000);
    gl.uniform2f(uM, mouse[0], mouse[1]);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  var checked = force, dead = false;
  function firstFrameOk(now) {
    // One synchronous frame: if the GPU needs > 250 ms for it, animation would be janky → fall back.
    var t = performance.now();
    draw(now);
    gl.finish();
    if (!checked && performance.now() - t > 250) { dead = true; root.classList.remove("gl-on"); gl.getExtension("WEBGL_lose_context") && gl.getExtension("WEBGL_lose_context").loseContext(); return false; }
    checked = true;
    return true;
  }
  function frame(now) {
    raf = 0;
    if (!visible || document.hidden || root.classList.contains("navigating")) return; // stop drawing once the visitor leaves
    raf = requestAnimationFrame(frame);
    var dt = now - lastF;
    if (dt < frameMs) return;
    // Adaptive quality: if frames keep taking far too long, drop resolution once.
      if (lastF && dt > 60 && ++slow > 8 && MAX_PX > 40000) { MAX_PX *= 0.6; slow = 0; }
    lastF = now;
    if (!checked) { if (!firstFrameOk(now)) { cancelAnimationFrame(raf); raf = 0; } return; }
    draw(now);
  }
  function kick() { if (!dead && !raf && visible && !document.hidden && !reduce) raf = requestAnimationFrame(frame); }
  canvas.addEventListener("webglcontextlost", function (e) { e.preventDefault(); dead = true; cancelAnimationFrame(raf); raf = 0; root.classList.remove("gl-on"); });
  if (reduce) {
    root.classList.add("gl-on");
    if (!firstFrameOk(0)) return;
    window.addEventListener("resize", function () { draw(0); });
    return;
  }
  // Start after the headline has animated in, so the 3D never competes with first paint.
  setTimeout(function () {
    root.classList.add("gl-on");
    if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { visible = e[0].isIntersecting; kick(); }).observe(canvas);
    document.addEventListener("visibilitychange", kick);
    kick();
  }, 900);
})();
