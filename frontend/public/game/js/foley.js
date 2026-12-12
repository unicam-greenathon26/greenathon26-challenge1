// The walk and the tabletop share one sound switch. Construct the audio
// context and download the score only on the visitor's first unmute gesture.
let live = null;

function voice(session, name, volume, loop = false) {
  const { ctx, buffer, cues } = session;
  const [offset, duration] = cues[name];
  const source = ctx.createBufferSource();
  const level = ctx.createGain();
  level.gain.value = volume;
  source.buffer = buffer;
  source.connect(level).connect(ctx.destination);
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

export function playSound(name, volume = 1) {
  if (live?.loops && live.ctx.state === 'running') voice(live, name, volume);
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
  const buttons = [...document.querySelectorAll('.sound, .xp-sound')];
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
    // The movie has its own soundtrack. Only the full-size interactive
    // viewer should keep the miniature's sound when a dialog opens.
    const muted = document.hidden || document.querySelector('dialog[open]:not(.focus-view)');
    const { ctx } = live;
    (muted ? ctx.suspend() : ctx.resume()).catch(() => {
      if (live?.ctx === ctx) stop();
    });
  }
  async function toggle() {
    if (live) return stop();
    failed = false;
    let session;
    try {
      const ctx = new AudioContext();
      live = session = { ctx, controller: new AbortController(), levels: {} };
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
