// The walk and the tabletop share one sound switch. Construct the audio
// context and download the score only on the visitor's first unmute gesture.
let live = null;

function voice(session, name, volume, loop = false, { semitones = 0, pan = 0 } = {}) {
  const { ctx, buffer, cues } = session;
  const [offset, duration] = cues[name];
  const source = ctx.createBufferSource();
  const level = ctx.createGain();
  level.gain.value = volume;
  source.buffer = buffer;
  if (semitones) source.playbackRate.value = 2 ** (semitones / 12);
  if (pan && ctx.createStereoPanner) {
    const position = ctx.createStereoPanner();
    position.pan.value = pan;
    source.connect(position).connect(level);
  } else source.connect(level);
  level.connect(session.output);
  if (loop) {
    source.loop = true;
    source.loopStart = offset;
    source.loopEnd = offset + duration;
    source.start(0, offset);
  } else {
    source.start(0, offset, duration);
  }
  return level.gain;
}

export function playSound(name, volume = 1, tuning) {
  if (live?.loops && !live.muted && live.ctx.state === 'running') voice(live, name, volume, false, tuning);
}

export function ambience(place, fire = 0) {
  if (!live?.loops) return;
  const blend = (name, value) => {
    if (Math.abs(live.levels[name] - value) < .005) return;
    live.levels[name] = value;
    live.loops[name].setTargetAtTime(value, live.ctx.currentTime, .14);
  };
  blend('air', place === 'hall' || place === 'archivio' ? .42 : .86);
  blend('water', place === 'rocca' ? .82 : 0);
  blend('fire', place === 'vigilia' ? .8 : fire);
}

export function initSound(t) {
  const buttons = [...document.querySelectorAll('.sound, .xp-sound, .book-sound')];
  let failed = false;
  function label() {
    const title = failed ? t({ en: 'Sound unavailable. Try again', it: 'Audio non disponibile. Riprova' })
      : live ? t({ en: 'Mute sounds', it: 'Disattiva suoni' }) : t({ en: 'Play sounds', it: 'Attiva suoni' });
    for (const button of buttons) {
      button.title = title;
      button.setAttribute('aria-label', title);
      button.setAttribute('aria-pressed', String(!!live));
      button.setAttribute('aria-busy', String(!!live && !live.loops));
      button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9h4l5-4v14l-5-4H3Z"/>' +
        (live ? '<path d="M16 9a5 5 0 0 1 0 6m2.8-9a9 9 0 0 1 0 12"/>' : '<path d="m16 10 5 5m0-5-5 5"/>') + '</svg>';
    }
  }
  function stop() {
    const previous = live;
    live = null;
    previous?.controller.abort();
    previous?.ctx.close().catch(() => {});
    label();
  }
  function availability() {
    if (!live) return;
    // Keep the audio device open across dialogs. WebKit can leave resume()
    // pending after a movie takes audio focus. Fade the shared bus instead.
    const { ctx, output } = live;
    const muted = document.hidden || !!document.querySelector('dialog[open]:not(.focus-view):not(.reading-room)');
    live.muted = muted;
    output.gain.setTargetAtTime(muted ? 0 : 1, ctx.currentTime, .009);
    if (live.hidden !== document.hidden) {
      live.hidden = document.hidden;
      (document.hidden ? ctx.suspend() : ctx.resume()).catch(() => {
        if (live?.ctx === ctx) stop();
      });
    }
  }
  async function toggle() {
    if (live) return stop();
    failed = false;
    let session;
    try {
      const ctx = new AudioContext();
      const output = ctx.createGain();
      output.connect(ctx.destination);
      live = session = { ctx, output, controller: new AbortController(), levels: {}, hidden: false };
      label();
      const get = async suffix => {
        const response = await fetch('assets/stage/foley.' + suffix, { signal: session.controller.signal });
        if (!response.ok) throw Error('Sound file unavailable');
        return suffix === 'json' ? response.json() : ctx.decodeAudioData(await response.arrayBuffer());
      };
      const [, buffer, cues] = await Promise.all([ctx.resume(), get('mp3'), get('json')]);
      if (live !== session) return;
      session.buffer = buffer;
      session.cues = cues;
      session.loops = {};
      for (const name of ['air', 'fire', 'water']) {
        session.levels[name] = 0;
        session.loops[name] = voice(session, name, 0, true);
      }
      availability();
      label();
    } catch {
      if (session && live !== session) return;
      failed = true;
      stop();
    }
  }
  for (const button of buttons) button.addEventListener('click', toggle);
  const dialogs = new MutationObserver(availability);
  document.querySelectorAll('dialog').forEach(element => dialogs.observe(element, { attributeFilter: ['open'] }));
  document.addEventListener('visibilitychange', availability);
  window.addEventListener('pagehide', stop);
  return label;
}

// Advance from the Blender mixer, so a held frame or a chapter left out of
// view cannot schedule an extra note. Every clip returns to the same phase.
export function stageSounds(id, time, dt, gain = 1) {
  if (!live?.loops || !dt || !gain) return;
  const crossed = (period, offset = 0) => {
    // A summed 24 fps step can land a few ulps before a keyed strike.
    // Use the same tolerance on both ends so the next step stays quiet.
    const since = time - offset + 1e-8;
    return Math.floor(since / period) !== Math.floor((since - dt) / period);
  };
  if (id === 'vigilia' || id === 'corteo') {
    // performance.py raises the right stick half a second after the left.
    if (crossed(.5)) playSound('drum', .81);
    if (id === 'corteo' && crossed(.5, .25)) playSound('rim', .64);
  } else if (id === 'corsa') {
    // Heel strikes eight film frames apart, staggered by five per lane.
    for (let lane = -1; lane <= 1; lane++) {
      if (crossed(8/24, -lane*5/24)) playSound('step' + (lane+1), lane ? .32 : .68);
    }
  } else if (id === 'spada' && crossed(2, 1.83)) {
    playSound('cheer', .59);
  } else if (id === 'archivio') {
    // The sample peaks .30 s in, at the middle of each turn in films.LEAVES.
    for (const apex of [16, 47.5, 96.5, 119.5]) {
      if (crossed(6, apex/24 - .30)) playSound('pages', .76);
    }
  } else if (id === 'duomo') {
    // At the three clapper contacts in chimes.PEAL. The upper bell
    // answers a fourth above D, as it does in the flight score.
    if (crossed(8, 21/24) || crossed(8, 137/24)) playSound('bell', .56*gain, { pan: -.56 });
    if (crossed(8, 64/24)) playSound('bell', .43*gain, { semitones: 5, pan: .3 });
  } else if (id === 'palazzo' && crossed(8, 2)) {
    playSound('wings', .71);
  } else if (id === 'santamaria' && crossed(8, 5.85)) {
    playSound('wings', .54);
  } else if (id === 'camerino' && crossed(18, .64)) {
    playSound('pip', .8);
  }
}
