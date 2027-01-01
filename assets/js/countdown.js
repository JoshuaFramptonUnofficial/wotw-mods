(() => {
  const root = document.querySelector('#countdown');
  if (!root) return;
  const get = selector => root.querySelector(selector);
  const bar = get('.cd-strip'), mini = get('.cd-mini'), scene = get('dialog');
  const loop = get('.cd-loop'), film = get('.cd-film'), sound = get('.cd-audio');
  const time = get('.cd-time'), download = get('.cd-download');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const requested = new URLSearchParams(location.search).get('countdown');
  const preview = ['localhost', '127.0.0.1'].includes(location.hostname) && /^-?[0-9]{1,5}$/.test(requested);
  const end = preview ? Date.now() + Number(requested) * 1000 : Date.UTC(2027, 0, 1, 1);
  const assets = '/assets/video/';
  const tracks = ['/assets/audio/katabasis-i.mp3', '/assets/audio/unseen-horrors.mp3'];
  const music = new Audio();
  music.preload = 'none';
  let track = 0;
  let context, thunder, loading;
  const playing = new Set();
  function stopAmbience() {
    if (!music.paused) music.pause();
  }
  function syncAmbience(left) {
    if (!audio || !scene.open || document.hidden || left <= 0) {
      stopAmbience();
      return;
    }
    if (!music.getAttribute('src')) music.src = tracks[track];
    const base = .36;
    const target = left < 3 ? base * Math.max(0, left / 3) : base;
    if (music.paused) {
      music.volume = left < 3 ? target : Math.min(target, .08);
      music.play().catch(error => {
        if (error.name === 'AbortError' || document.hidden) return;
        if (error.name === 'NotAllowedError') {
          audio = false; sound.setAttribute('aria-pressed', 'false');
        }
      });
    } else if (left < 3) {
      music.volume = target;
    } else if (music.volume < target) {
      music.volume = Math.min(target, music.volume + .04);
    }
  }
  music.addEventListener('ended', () => {
    track = (track + 1) % tracks.length;
    music.src = tracks[track];
    if (audio && scene.open && scene.dataset.phase === 'clock' && !document.hidden) {
      music.play().catch(() => {});
    }
  });
  function stopThunder() {
    for (const source of playing) source.stop();
    playing.clear();
  }
  function enableStorm() {
    context ??= new AudioContext();
    context.resume();
    loading ??= fetch(assets+'strike.wav').then(r => r.arrayBuffer())
      .then(bytes => context.decodeAudioData(bytes))
      .then(buffer => { thunder = buffer; nextBolt = 0; })
      .catch(() => { loading = null; });
  }
  let audio = false, released = false, nextCheck = 0, nextBolt = 0, last = '', timer, broken = false;
  let gesture, slide, revealAt = Infinity;
  const digits = Array.from('00:00:00', c => {
    const span = document.createElement('span');
    if (c === ':') span.className = 'cd-sep';
    span.setAttribute('aria-hidden', 'true');
    time.append(span);
    return span;
  });
  let tickNoise, tickBus;
  function playTick(seconds) {
    if (!audio || !scene.open || document.hidden || !context || context.state !== 'running') return;
    if (seconds <= 0 || seconds > 60) return;
    const now = context.currentTime;
    const intensity = 1 - seconds / 60;
    const vol = .18 + intensity * .22;
    if (!tickNoise) {
      const len = Math.floor(context.sampleRate * .03);
      tickNoise = context.createBuffer(1, len, context.sampleRate);
      const data = tickNoise.getChannelData(0);
      for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (len * .22));
    }
    if (!tickBus) {
      tickBus = context.createGain();
      tickBus.connect(context.destination);
      const delay = context.createDelay(1), fb = context.createGain(), lp = context.createBiquadFilter(), wet = context.createGain();
      delay.delayTime.value = .26;
      lp.type = 'lowpass';
      lp.frequency.value = 1200;
      fb.gain.value = .36;
      wet.gain.value = .45;
      tickBus.connect(delay).connect(lp);
      lp.connect(wet).connect(context.destination);
      lp.connect(fb).connect(delay);
    }
    const noise = context.createBufferSource(), bp = context.createBiquadFilter(), ng = context.createGain();
    noise.buffer = tickNoise;
    bp.type = 'bandpass';
    bp.frequency.value = seconds % 2 === 0 ? 1850 : 1450;
    bp.Q.value = 3.5;
    ng.gain.setValueAtTime(vol, now);
    ng.gain.exponentialRampToValueAtTime(.001, now + .03);
    noise.connect(bp).connect(ng).connect(tickBus);
    noise.start(now);
    const osc = context.createOscillator(), og = context.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(seconds <= 10 ? 190 : 150, now);
    osc.frequency.exponentialRampToValueAtTime(65, now + .04);
    og.gain.setValueAtTime(vol * (seconds <= 10 ? .65 : .4), now);
    og.gain.exponentialRampToValueAtTime(.001, now + .045);
    osc.connect(og).connect(tickBus);
    osc.start(now);
    osc.stop(now + .05);
  }
  function clock(seconds) {
    const value = [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60]
      .map(n => String(n).padStart(2, '0')).join(':');
    if (value === last) return;
    if (last) playTick(seconds);
    mini.textContent = value;
    time.setAttribute('aria-label', value);
    digits.forEach((slot, i) => {
      if (value[i] === last[i]) return;
      const old = slot.lastElementChild, fresh = document.createElement('b');
      fresh.textContent = value[i];
      slot.replaceChildren(fresh);
      if (old && scene.open && !reduced.matches && seconds) {
        slot.prepend(old);
        old.animate([{opacity:1},{transform:'translateY(-12%)',opacity:0}],250).onfinish = () => old.remove();
        fresh.animate([{transform:'translateY(12%)',opacity:0},{opacity:1}],250);
      }
    });
    last = value;
  }
  async function check() {
    nextCheck = Date.now() + 20000;
    try {
      const response = await fetch('/data/launch.json', {cache:'no-store'});
      if (response.ok && (await response.json()).released === true) {
        released = true;
        tick();
      }
    } catch { /* No confirmation means no link. */ }
  }
  function strike(left) {
    if (left < .85 || left > 2700 || Date.now() < nextBolt || reduced.matches) return;
    const force = Math.max(0, 1 - left / 60);
    nextBolt = Date.now() + (left > 600 ? 120000 + Math.random()*90000 : left > 60 ? 9000 + Math.random()*11000 : 850 + (1-force)**2 * (5000+Math.random()*2500));
    const bolt = get('.cd-bolt');
    bolt.style.backgroundImage = `url(${assets}strike-${Math.floor(Math.random()*3)}.webp)`;
    bolt.animate([{opacity:0},{opacity:.65+force*.35,offset:.12},{opacity:0}],350);
    get('.cd-flash').animate([{opacity:0},{opacity:.12+force*.25,offset:.12},{opacity:0}],450);
    // Flash peaks at 42 ms, the recorded crack at 50 ms. Start both together.
    if (audio && thunder && context.state === 'running') {
      const source = context.createBufferSource(), filter = context.createBiquadFilter(), gain = context.createGain();
      const rate = .82 + Math.random()*.34;
      source.buffer = thunder;
      source.playbackRate.value = rate;
      filter.type = 'lowpass';
      filter.frequency.value = 1400 + Math.random()*5600;
      let chain = source.connect(filter).connect(gain);
      if (context.createStereoPanner) {
        const pan = context.createStereoPanner();
        pan.pan.value = (Math.random() - .5) * .9;
        chain = chain.connect(pan);
      }
      chain.connect(context.destination);
      const now = context.currentTime, length = Math.min(thunder.duration / rate, left - .05);
      const vol = (.28 + force*.28) * (.85 + Math.random()*.3);
      gain.gain.setValueAtTime(vol, now);
      gain.gain.setValueAtTime(vol, now + Math.max(0, length - .28));
      gain.gain.linearRampToValueAtTime(0, now + length);
      source.onended = () => playing.delete(source);
      playing.add(source);
      source.start(now, 0, length);
    }
  }
  function sync(media, elapsed) {
    if (media.readyState && Math.abs(media.currentTime - elapsed) > .25) media.currentTime = elapsed;
    if (media.paused && !media.ended) media.play().catch(error => {
      if (error.name === 'AbortError' || document.hidden) return;
      if (error.name === 'NotAllowedError' && !media.muted) {
        audio = false; media.muted = true; sound.setAttribute('aria-pressed','false');
        return;
      }
      if (media === film && scene.open && scene.dataset.phase === 'film' && media.paused) broken = true;
    });
  }
  function tick() {
    clearTimeout(timer);
    const now = Date.now(), left = (end-now)/1000;
    root.hidden = !preview && left > 28800;
    if (left <= 60 && !released && now >= nextCheck) check();
    clock(Math.max(0,Math.ceil(left)));
    if (document.hidden) return;
    if (left <= 0) mini.textContent = '';
    download.hidden = !released || now < end || now < revealAt;
    if (scene.open && !document.hidden) {
      const phase = left > 0 ? 'clock' : left <= -23 || reduced.matches || broken ? 'end' : 'film';
      if (left <= 120 && phase !== 'end' && !film.src && !reduced.matches) {
        film.preload = 'auto'; film.src = assets+'countdown-finale.mp4';

      }
      if (scene.dataset.phase !== phase) {
        scene.dataset.phase = phase;
        if (phase !== 'clock') { loop.pause(); stopThunder(); stopAmbience(); }
        if (phase === 'film') get('.cd-flash').animate([{opacity:1},{opacity:0}],330);
        if (phase === 'end') {
          film.pause();
          const showVersion = !reduced.matches && left > -25;
          scene.classList.toggle('cd-intro', showVersion);
          revealAt = now + (showVersion ? 2650 : 0);
          download.hidden = !released || showVersion;
        }
      }
      if (phase === 'clock') {
        if (!reduced.matches && !loop.src) loop.src = assets+'countdown-loop.mp4';
        if (!reduced.matches && loop.paused) loop.play().catch(() => {});
        strike(left);
        syncAmbience(left);
      } else if (phase === 'film') {
        sync(film,-left);
      }
    }
    timer = setTimeout(tick, scene.open && left < 601 && left > -23 ? Math.min(125,Math.max(16,(end-now)%1000+1)) : 500);
  }
  function move(from,to,done) {
    slide?.cancel();
    slide = scene.animate([{transform:`translateY(${from}px)`},{transform:`translateY(${to}px)`}],
      {duration:reduced.matches ? 0 : 360,easing:'cubic-bezier(.22,.72,.2,1)',fill:'forwards'});
    slide.onfinish = () => { if (done) done(); };
  }
  function open(drag = false) {
    if (scene.open) return;
    scene.showModal();bar.setAttribute('aria-expanded','true');tick();
    if (!drag) move(-innerHeight,0);
  }
  function close() {
    if (!scene.open) return;
    move(scene.getBoundingClientRect().top,-innerHeight,() => scene.close());
  }
  function start(e,opening) {
    if (!e.isPrimary || e.button || (!opening && e.target.closest('a,button'))) return;
    gesture = {y:e.clientY,id:e.pointerId,opening};
    e.currentTarget.setPointerCapture(e.pointerId);
  }
  document.addEventListener('pointermove',e => {
    if (!gesture || e.pointerId !== gesture.id) return;
    const dy = e.clientY-gesture.y;
    if (!gesture.active && (gesture.opening ? dy : -dy) < 7) return;
    gesture.active = true;
    if (gesture.opening) open(true);
    slide?.cancel();
    scene.style.transform = `translateY(${Math.max(-innerHeight,Math.min(0,dy-(gesture.opening ? innerHeight : 0)))}px)`;
  });
  function drop(e) {
    if (!gesture || gesture.id !== e.pointerId) return;
    const g = gesture;gesture = null;
    if (!g.active) return;
    const keep = e.type === 'pointercancel' ? !g.opening : g.opening ? e.clientY-g.y > 55 : g.y-e.clientY < 75;
    const top = scene.getBoundingClientRect().top;scene.style.transform = '';
    move(top,keep ? 0 : -innerHeight,keep ? null : () => scene.close());
  }
  document.addEventListener('pointerup',drop);
  document.addEventListener('pointercancel',drop);
  bar.onpointerdown = e => start(e,true);
  scene.onpointerdown = e => start(e,false);
  bar.onclick = () => open();get('.cd-close').onclick = close;
  scene.oncancel = e => {e.preventDefault();close();};
  scene.onclose = () => {
    slide?.cancel();scene.style.transform = '';bar.setAttribute('aria-expanded','false');
    loop.pause();film.pause();stopThunder();stopAmbience();bar.focus({preventScroll:true});tick();
  };
  sound.onclick = () => {
    audio = !audio;sound.setAttribute('aria-pressed',String(audio));
    if (audio) sound.dataset.heard = '1';
    film.muted = !audio;
    if (audio && Date.now() < end) { enableStorm(); syncAmbience((end - Date.now()) / 1000); }
    if (!audio) { stopThunder(); stopAmbience(); }
    tick();
  };
  film.onerror = () => {broken = true;};
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { stopThunder(); stopAmbience(); film.pause(); loop.pause(); }
    tick();
  });
  tick();if (preview) open();
})();
