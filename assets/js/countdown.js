/* Launch countdown of 05 Revive: Reborn 3.0.0. The time left is the state of the scene: the ground breaks, the hood comes up,
   the lamps go on, and in the last minute the tripod stands. Everything is drawn here, nothing is loaded.
   For testing, only on localhost: ?countdown=SECONDS (0 to 28800) sets the time left and opens the card. */
(function () {
  "use strict";
  var LAUNCH = Date.UTC(2027, 0, 1, 2, 0, 0), SPAN = 28800, MAX_SCALE = 1.5, MIN_SCALE = .55, SLOW = 22;
  var root = document.getElementById("countdown");
  if (!root) { return; }
  var $ = function (s) { return root.querySelector(s); };
  var button = $(".cd-toggle"), scene = $(".cd-scene"), canvas = $(".cd-canvas"), digits = $(".cd-digits"), mini = $(".cd-mini"),
    line = $(".cd-line"), when = $(".cd-when"), get = $(".cd-get"), sound = $(".cd-sound"), openText = $(".cd-open-text");
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  var asked = new URLSearchParams(location.search).get("countdown"), end = LAUNCH;
  if (asked !== null && /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && /^\d{1,5}$/.test(asked)) { end = Date.now() + Math.min(SPAN, Number(asked)) * 1000; } else { asked = null; }
  var left = function () { return (end - Date.now()) / 1000; };
  var isOut = function () { return root.getAttribute("data-released") === "true"; };

  /* ---------- the clock ---------- */
  var local = new Date(LAUNCH);
  var uk = "02:00 UK time";
  try {
    var there = new Intl.DateTimeFormat(undefined, { weekday: "long", hour: "2-digit", minute: "2-digit", timeZoneName: "short" }).format(local);
    when.textContent = there + (local.getTimezoneOffset() === 0 ? "" : " for you, " + uk);
  } catch (e) { when.textContent = "1 January, " + uk; }

  var two = function (n) { return (n < 10 ? "0" : "") + n; }, shown = "";
  function words(seconds) {
    if (seconds > 21600) { return "The ground is starting to move"; }
    if (seconds > 10800) { return "Something is coming up"; }
    if (seconds > 3600) { return "The ground is breaking"; }
    if (seconds > 600) { return "The lamps are coming on"; }
    if (seconds > 60) { return "Almost out"; }
    return "It is standing up";
  }
  function clock() {
    var s = Math.max(0, Math.ceil(left())), out = isOut(), key = out ? "out" : String(s);
    if (key === shown) { return; }
    shown = key;
    root.classList.toggle("is-final", !out && s > 0 && s <= 10);
    digits.classList.toggle("is-words", out || s === 0);
    get.hidden = !out;
    if (out || s === 0) {
      digits.textContent = out ? "Out now" : "It's time.";
      line.textContent = "05 Revive: Reborn 3.0.0";
      when.textContent = out ? "" : "The download appears here any minute.";
      mini.textContent = out ? "Out now" : "It's time.";
      return;
    }
    var h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, parts = s <= 10 ? [String(s)] : [h ? String(h) : null, h ? two(m) : String(m), two(s % 60)].filter(Boolean);
    digits.textContent = "";
    parts.forEach(function (p, i) {
      if (i) { var c = document.createElement("i"); c.textContent = ":"; digits.appendChild(c); }
      digits.appendChild(document.createTextNode(p));
    });
    mini.textContent = parts.join(":");
    line.textContent = words(s);
  }

  /* ---------- the scene ---------- */
  var VERT = "#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0.,1.);}";
  var FRAG = `#version 300 es
precision highp float;
uniform vec2 uSize, uLook;
uniform float uTime, uHigh, uCrack, uLamp, uEnd, uFlash, uStill;
out vec4 frag;
// by eye
const float STAND = 9.4;                       // height of the hood when it stands
const vec3 CREAM = vec3(1., .93, .80), BLUE = vec3(.42, .68, 1.), RED = vec3(1., .20, .09);
const vec3 HAZE = vec3(.042, .066, .086), NIGHT = vec3(.004, .007, .013);

float hash(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++){ s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= .5; } return s; }
float smin(float a, float b, float k){ float h = clamp(.5 + .5 * (b - a) / k, 0., 1.); return mix(b, a, h) - k * h * (1. - h); }
float limb(vec3 p, vec3 a, vec3 b, float r, float s){ vec3 d = b - a, q = p - a; float h = clamp(dot(q, d) / dot(d, d), 0., 1.); return length(q - d * h) - mix(r, s, h); }
float egg(vec3 p, vec3 r){ float k = length(p / r), l = length(p / (r * r)); return k * (k - 1.) / max(l, 1e-4); }

// the crack: a wandering line and its branches. x: how much light, 0 to 1
float crack(vec2 p){
  float reach = mix(13., 26., uCrack), wide = mix(.09, .34, uCrack);
  float bend = (fbm(p * .35) - .5) * 5. + (noise(p * 1.7) - .5) * .7;
  float a = abs(p.y + bend * .8), b = abs(p.x * .62 + p.y * .8 + bend * 1.1 - 1.), c = abs(p.x * .7 - p.y * .75 + bend + 1.4);
  float e = abs(p.x + bend * .4 - .2), near = smoothstep(-1., 3., p.y) * (1. - smoothstep(9., 17., p.y));      // the one that runs towards you
  float d = min(a, min(b + (1. - uCrack) * .5, c + (1. - uCrack) * .9));
  float fade = 1. - smoothstep(reach * .3, reach, length(p * vec2(1., 1.6)));
  return max(smoothstep(wide * fade + .02, 0., d) * fade, smoothstep(mix(.10, .30, uCrack) + .01, 0., e) * near);
}
float land(vec2 p){
  float r = length(p * vec2(.8, 1.)), up = smoothstep(-2., 3., uHigh);
  return (fbm(p * .5) - .5) * .7 + up * 1.1 * exp(-pow((r - 5.2) * .55, 2.)) * (.5 + fbm(p * 1.3)) - .25 * uCrack * exp(-r * .15);
}
// the machine, in its own space: hood at the origin
float machine(vec3 p){
  vec3 q = p; q.x = abs(q.x);
  float taper = 1. - .11 * q.z; vec3 h = vec3(q.x / max(taper, .55), q.y + .032 * q.x * q.x - .02 * q.z, q.z);
  float hood = egg(h, vec3(5.0, 1.55, 4.4));
  hood = max(hood, -(h.y + .18 + .05 * q.z));                                   // open below
  hood = smin(hood, egg(q - vec3(0., -.35, .2), vec3(2.7, .8, 2.7)), .35);
  float d = hood;
  d = min(d, length(q - vec3(0., -.72, 2.35)) - .52);                            // middle lamp
  d = min(d, limb(q, vec3(2.35, -.55, 1.7), vec3(2.35, -.62, 2.5), .34, .40));   // side lamps
  d = smin(d, limb(q, vec3(0., -.7, -.6), vec3(0., -2.5, -.7), .75, .55), .4);   // neck
  d = smin(d, egg(q - vec3(0., -3.1, -.5), vec3(1.7, .95, 1.5)), .5);            // body
  vec3 kn = vec3(3.7, -2.2, .9), an = vec3(4.6, -6., 1.7), ft = vec3(5.6, -STAND + .1, 2.5);      // two legs in front ...
  float leg = smin(limb(q, vec3(1.2, -3., .1), kn, .5, .34), limb(q, kn, an, .40, .24), .12);
  leg = min(leg, limb(q, an, ft, .24, .15)); leg = min(leg, length(q - kn) - .52); leg = min(leg, egg(q - ft, vec3(.75, .22, .9)));
  vec3 kb = vec3(0., -1.9, -4.4), fb = vec3(0., -STAND, -6.5);                   // ... and one behind
  leg = min(leg, min(limb(q, vec3(0., -3., -1.2), kb, .5, .36), limb(q, kb, fb, .38, .17)));
  return min(d, leg);
}
vec3 stand(vec3 p){ return p - vec3(sin(uTime * .23) * .10 * uStill, uHigh + sin(uTime * .5) * .05 * uStill, 0.); }
float map(vec3 p){ return min((p.y - land(p.xz)) * .75, machine(stand(p)) * .85); }
vec3 slope(vec3 p){ vec2 e = vec2(.012, 0.); return normalize(vec3(map(p + e.xyy) - map(p - e.xyy), map(p + e.yxy) - map(p - e.yxy), map(p + e.yyx) - map(p - e.yyx))); }
float beam(vec3 p, vec3 from, vec3 dir, float wide){ vec3 q = p - from; float z = dot(q, dir); if (z < 0.) return 0.; float r = length(q - dir * z), w = .3 + z * wide; return exp(-r * r / (w * w) * 2.2) / (1. + z * z * .012) * smoothstep(0., .5, z); }

vec3 sky(vec3 rd){
  float y = max(rd.y, 0.), c = fbm(rd.xz / (y + .22) * 1.1 + uTime * .012);
  vec3 col = mix(HAZE * 1.75, NIGHT, smoothstep(0., .62, y));
  col += HAZE * 2.6 * exp(-dot(rd.xy - vec2(0., .1), rd.xy - vec2(0., .1)) * 9.);
  col *= .55 + .9 * c; col += vec3(.5, .62, .8) * uFlash * (.25 + c * c * 1.6) * exp(-y * 1.5);
  return col + RED * .05 * uCrack * exp(-y * 9.);
}
void main(){
  vec2 uv = (gl_FragCoord.xy * 2. - uSize) / uSize.y, px = gl_FragCoord.xy;
  float shake = uEnd * uEnd * .05 * uStill; vec2 jolt = shake * (vec2(noise(vec2(uTime * 17., 1.)), noise(vec2(uTime * 19., 7.))) - .5);
  float narrow = clamp(uSize.x / uSize.y, .5, 1.6); float far = mix(27., 17.5, smoothstep(.6, 1.5, narrow)) + 6. * smoothstep(3., STAND, uHigh);
  vec3 ro = vec3(uLook.x * 1.6 + sin(uTime * .07) * .9 * uStill, 1.7 + uLook.y * .5, far), to = vec3(0., mix(3.7, 6.7, smoothstep(3., STAND, uHigh)), 0.);
  vec3 f = normalize(to - ro), r = normalize(cross(f, vec3(0., 1., 0.))), u = cross(r, f);
  vec3 rd = normalize(f * 1.55 + r * (uv.x + jolt.x) + u * (uv.y + jolt.y));

  float t = .1, hit = 0.; vec3 p = ro;
  for (int i = 0; i < 88; i++){ p = ro + rd * t; float d = map(p); if (d < .002 * t){ hit = 1.; break; } t += d; if (t > 70.) break; }
  t = min(t, 70.);
  vec3 back = sky(rd), col = back;
  vec3 mid = vec3(0., -.72, 2.85), side = vec3(2.35, -.62, 2.85), off = p - stand(p);
  float l0 = smoothstep(0., .3, uLamp), l1 = smoothstep(.3, .55, uLamp), l2 = smoothstep(.55, .8, uLamp), l3 = smoothstep(.8, 1., uLamp);
  float sweep = sin(uTime * .31) * .22 * uStill * (1. - uEnd);
  vec3 dm = normalize(vec3(sweep, -.20 + .13 * uEnd, 1.)), dl = normalize(vec3(-.30 + sweep, -.26 + .1 * uEnd, 1.)), dr = normalize(vec3(.30 + sweep, -.26 + .1 * uEnd, 1.));
  vec3 A = off + mid, B = off + side * vec3(-1., 1., 1.), C = off + side;
  if (hit > .5){
    vec3 n = slope(p), q = stand(p); bool isLand = p.y - land(p.xz) < machine(q);
    float rim = pow(1. - max(dot(n, -rd), 0.), 3.), top = max(n.y, 0.), k = isLand ? crack(p.xz) : 0.;
    vec3 base = isLand ? vec3(.075, .066, .058) * (.5 + fbm(p.xz * 3.)) : vec3(.030, .034, .040) * (.75 + .5 * noise(vec2(atan(q.x, q.z) * 14., q.y * 5.)));
    col = base * (HAZE * 5. * (.35 + .65 * top) + RED * uCrack * 2.6 * max(-n.y * .6 + .4, 0.) * exp(-max(p.y, 0.) * .22));
    col += (isLand ? .10 : .75) * rim * (HAZE * 2. + vec3(.5, .62, .8) * uFlash * 2.);
    col += base * (isLand ? 26. : 5.) * (CREAM * l2 * (isLand ? 1. : 0.) * beam(p, A, dm, .30) + BLUE * (l0 * beam(p, B, dl, .24) + l1 * beam(p, C, dr, .24)));
    if (isLand) col += (RED * 2.6 + vec3(1., .62, .25) * smoothstep(.5, 1., k) * 2.2) * k * (.75 + .5 * uCrack) * (.8 + .2 * noise(vec2(uTime * 1.3, p.x)));
    else {
      if (length(q - vec3(0., -.72, 2.35)) < .56 && q.z > 2.35) col += CREAM * 5. * l2;
      if (length(vec3(abs(q.x), q.yz) - vec3(2.35, -.62, 2.5)) < .45 && q.z > 2.5) col += BLUE * 4. * (q.x < 0. ? l0 : l1);
      float row = smoothstep(.09, .03, abs(q.y + .10 + .032 * q.x * q.x - .02 * q.z)), dots = smoothstep(.32, .12, abs(fract(q.x * 1.9) - .5));
      if (q.z > 1.) col += mix(CREAM, BLUE, step(2.4, abs(q.x))) * row * dots * 2.4 * step(abs(q.x) / 4.8, l3 * 1.02) * step(.01, l3);
    }
    col = mix(col, back, 1. - exp(-t * t * .00055));
  }
  // haze, dust and beams on the way
  float stepLen = min(t, 34.) / 22., at = stepLen * hash(px + fract(uTime) * 61.); vec3 air = vec3(0.); float see = 1.;
  for (int i = 0; i < 22; i++){
    vec3 s = ro + rd * at; float drift = uTime * .22;
    float puff = noise(s.xz * .45 + vec2(drift, s.y * .7)) * .6 + noise(s.xy * .9 + vec2(-drift, s.z * .5)) * .4;
    float low = exp(-max(s.y + .2, 0.) * .55) * smoothstep(.25, .85, puff), dust = exp(-max(s.y, 0.) * .28) * exp(-dot(s.xz, s.xz) * .018) * uCrack * puff;
    float thick = .010 + .085 * low + .10 * dust;
    vec3 glow = HAZE * 1.25 + RED * (.12 + uCrack) * 1.1 * exp(-max(s.y, 0.) * .55) * exp(-dot(s.xz, s.xz) * .011) + vec3(.5, .62, .8) * uFlash * .35;
    glow += (CREAM * 3.2 * l2 * beam(s, A, dm, .17) + BLUE * 2.6 * (l0 * beam(s, B, dl, .13) + l1 * beam(s, C, dr, .13))) * (.6 + puff);
    float a = 1. - exp(-thick * stepLen); air += see * a * glow; see *= 1. - a; at += stepLen;
  }
  col = col * see + air;
  // glare around the lamps, when nothing stands before them
  for (int i = 0; i < 3; i++){
    vec3 L = i == 0 ? A : i == 1 ? B : C; float on = i == 0 ? l2 : i == 1 ? l0 : l1; if (on < .01 || L.y < land(L.xz)) continue;
    vec3 v = L - ro; float z = dot(v, rd); if (z > t + 1.2) continue; float d2 = dot(v, v) - z * z;
    col += (i == 0 ? CREAM * 1.25 : BLUE * .8) * on * (1. + uEnd * 1.6) * (.055 / (d2 + .06) + .10 * exp(-d2 * .35));
  }
  col += CREAM * .16 * uEnd * uEnd;
  col = col * (2.51 * col + .03) / (col * (2.43 * col + .59) + .14);
  col = pow(clamp(col, 0., 1.), vec3(1. / 2.2)); col *= 1. - .22 * dot(uv * vec2(.5, .7), uv * vec2(.5, .7));
  frag = vec4(col + (hash(px + fract(uTime * 7.) * 131.) - .5) * .035, 1.);
}`;
  var gl = null, prog = null, at = {}, frame = 0, scale = 1, slow = 0, paced = 0, before = 0, settled = false, last = 0, born = 0, seen = true, look = [0, 0], aim = [0, 0], flash = 0, nextFlash = 6;
  var clamp = function (x) { return Math.min(1, Math.max(0, x)); }, ease = function (x) { x = clamp(x); return x * x * (3 - 2 * x); };

  function state(s) {
    var gone = clamp(1 - s / SPAN), up = -2.2 + 5.4 * Math.pow(clamp((gone - .06) / .94), 1.25);      /* before the last minute only the hood is out */
    return { high: s > 60 ? up : 3.2 + (9.4 - 3.2) * ease(1 - s / 60), crack: .10 + .90 * Math.pow(gone, .8), lamp: s <= 0 ? 1 : clamp((SPAN * .36 - s) / (SPAN * .36 - 90)), end: s <= 0 ? .35 : clamp(1 - s / 10) };
  }
  function build() {
    gl = canvas.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
    if (!gl) { return false; }
    var part = function (kind, text) { var s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); return s; };
    prog = gl.createProgram();
    var v = part(gl.VERTEX_SHADER, VERT), f = part(gl.FRAGMENT_SHADER, FRAG);
    gl.attachShader(prog, v); gl.attachShader(prog, f); gl.linkProgram(prog); gl.deleteShader(v); gl.deleteShader(f);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { if (asked !== null) { console.warn(gl.getShaderInfoLog(f) || gl.getProgramInfoLog(prog)); } gl.deleteProgram(prog); prog = null; return false; }
    gl.useProgram(prog);
    ["uSize", "uLook", "uTime", "uHigh", "uCrack", "uLamp", "uEnd", "uFlash", "uStill"].forEach(function (n) { at[n] = gl.getUniformLocation(prog, n); });
    return true;
  }
  function draw(now) {
    var ratio = Math.min(window.devicePixelRatio || 1, MAX_SCALE) * scale, w = Math.max(2, Math.round(scene.clientWidth * ratio)), h = Math.max(2, Math.round(scene.clientHeight * ratio));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    var s = state(isOut() ? 0 : left()), time = (now - born) / 1000;
    look[0] += (aim[0] - look[0]) * .04; look[1] += (aim[1] - look[1]) * .04;
    if (!calm.matches && time > nextFlash) { flash = 1; nextFlash = time + 9 + Math.random() * 14; }
    flash *= .93;
    gl.viewport(0, 0, w, h); gl.uniform2f(at.uSize, w, h); gl.uniform2f(at.uLook, look[0], look[1]); gl.uniform1f(at.uTime, calm.matches ? 4 : time);
    gl.uniform1f(at.uHigh, s.high); gl.uniform1f(at.uCrack, s.crack); gl.uniform1f(at.uLamp, s.lamp); gl.uniform1f(at.uEnd, s.end); gl.uniform1f(at.uFlash, flash); gl.uniform1f(at.uStill, calm.matches ? 0 : 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  /* less sharp when frames take long, and back again when that did not help (some browsers simply draw 30 a second) */
  function pace(now) {
    if (now - paced < 1500 || now - born < 2500 || settled) { return; }
    if (before && slow > before * .9) { scale = Math.min(1, scale / .8); settled = true; return; }
    if (slow > SLOW && scale > MIN_SCALE) { before = slow; scale = Math.max(MIN_SCALE, scale * .8); paced = now; } else { before = 0; }
  }
  function tick(now) {
    frame = 0;
    if (!gl || !seen || document.hidden) { last = 0; return; }
    if (last) { slow = slow * .92 + (now - last) * .08; pace(now); }
    last = now; draw(now); canvas.classList.add("is-on");
    if (!calm.matches) { frame = requestAnimationFrame(tick); }
  }
  function wake() { if (gl && !frame) { last = 0; frame = requestAnimationFrame(tick); } }
  function start() { if (gl) { return; } born = performance.now(); nextFlash = 6; if (build()) { wake(); } else { gl = null; } }
  function stop() {
    if (frame) { cancelAnimationFrame(frame); frame = 0; }
    if (gl) {
      if (prog) { gl.deleteProgram(prog); prog = null; }
      var x = gl.getExtension("WEBGL_lose_context"); if (x) { x.loseContext(); }
      gl = null; canvas.classList.remove("is-on");
      var fresh = canvas.cloneNode(false); canvas.replaceWith(fresh); canvas = fresh;      /* a lost canvas cannot be used again */
    }
  }

  /* ---------- sound, made here, off until asked for ---------- */
  var audio = null, hornTimer = 0;
  function horn() {
    if (!audio) { return; }
    var t = audio.box.currentTime + .05, g = audio.box.createGain(), low = audio.box.createBiquadFilter();
    low.type = "lowpass"; low.frequency.setValueAtTime(180, t); low.frequency.linearRampToValueAtTime(620, t + 1.4); low.frequency.linearRampToValueAtTime(160, t + 4.6);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.16, t + .7); g.gain.setValueAtTime(.16, t + 2.6); g.gain.linearRampToValueAtTime(0, t + 5);
    low.connect(g); g.connect(audio.out);
    [49, 49.6, 73.6, 98.4].forEach(function (hz, i) { var o = audio.box.createOscillator(); o.type = i === 3 ? "square" : "sawtooth"; o.frequency.setValueAtTime(hz * .94, t); o.frequency.linearRampToValueAtTime(hz, t + .9); o.frequency.linearRampToValueAtTime(hz * .9, t + 5); o.connect(low); o.start(t); o.stop(t + 5.1); });
  }
  function hush() { if (audio) { clearInterval(hornTimer); audio.box.close(); audio = null; } sound.setAttribute("aria-pressed", "false"); sound.textContent = "Sound off"; }
  function noisy() {
    var Box = window.AudioContext || window.webkitAudioContext; if (!Box) { return; }
    var box = new Box(), out = box.createGain(), data = box.createBuffer(1, box.sampleRate * 4, box.sampleRate), d = data.getChannelData(0), b = 0;
    for (var i = 0; i < d.length; i++) { b = (b + (Math.random() * 2 - 1) * .03) * .997; d[i] = b; }
    var src = box.createBufferSource(), low = box.createBiquadFilter(), g = box.createGain();
    src.buffer = data; src.loop = true; low.type = "lowpass"; low.frequency.value = 110; g.gain.value = .5; out.gain.value = .6;
    src.connect(low); low.connect(g); g.connect(out); out.connect(box.destination); src.start();
    audio = { box: box, out: out }; horn(); hornTimer = setInterval(function () { if (!document.hidden) { horn(); } }, 24000);
    sound.setAttribute("aria-pressed", "true"); sound.textContent = "Sound on";
  }
  sound.addEventListener("click", function () { if (audio) { hush(); } else { noisy(); } });

  /* ---------- open and close ---------- */
  var closing = 0;
  function toggle(open) {
    button.setAttribute("aria-expanded", String(open)); openText.textContent = open ? "Close" : "Watch it rise"; clearTimeout(closing);
    if (open) { scene.hidden = false; void scene.offsetHeight; root.classList.add("is-open"); start(); }
    else { root.classList.remove("is-open"); hush(); closing = setTimeout(function () { stop(); scene.hidden = true; }, calm.matches ? 0 : 1150); }
  }
  button.addEventListener("click", function () { toggle(button.getAttribute("aria-expanded") !== "true"); });
  scene.addEventListener("pointermove", function (e) { var b = scene.getBoundingClientRect(); aim = [(e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2]; });
  scene.addEventListener("pointerleave", function () { aim = [0, 0]; });
  document.addEventListener("visibilitychange", function () { if (audio) { if (document.hidden) { audio.box.suspend(); } else { audio.box.resume(); } } wake(); });
  if ("IntersectionObserver" in window) { new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; if (seen) { wake(); } }).observe(scene); }
  clock(); setInterval(clock, 200);
  setInterval(function () { if (calm.matches) { wake(); } }, 20000);
  if (asked !== null) { toggle(true); }
})();
