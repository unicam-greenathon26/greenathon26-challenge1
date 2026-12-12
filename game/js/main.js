import { readPreference, savePreference } from './preferences.js';
import { initSound } from './foley.js';
import { initCinema } from './cinema.js';
import { initSpy } from './spy.js';
import { detailBar } from './lens.js';
import { initReadingRoom } from './reading.js';
import { createTheatre } from './theatre.js';
import { SECTIONS, TOOL, UI } from './content.js';
import { ask, isLive, ragBase, ASK_UI } from './rag.js';
import { savedOnly, notesHtml } from '../../guide/edition.js';
import { initExplore } from './explore.js';

const skies = {
  camerino: ['#9CD4FA', '#FFF0D0'], vigilia: ['#263562', '#955470'],
  corteo: ['#FBD18F', '#FFEBD7'], corsa: ['#87D9E7', '#EAF8CF'],
  spada: ['#F8B477', '#FFF0BE'], archivio: ['#CED1F8', '#FCEDDA'],
};

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));


const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
const reduced = motionPreference.matches;
const small = matchMedia('(max-width: 860px), (pointer: coarse)').matches;
const N = SECTIONS.length;

const storedLanguage = readPreference('lang');
let lang = ['it', 'en'].includes(storedLanguage) ? storedLanguage : ((navigator.language || 'en').toLowerCase().startsWith('it') ? 'it' : 'en');
const t = (o) => (o && (o[lang] ?? o.en)) || '';

// ---------------------------------------------------------------- world
const linkedStop = () => SECTIONS.findIndex((section) => section.id === location.hash.slice(1));
let current = Math.max(0, linkedStop());
let paused = reduced;
let world = null;
try {
  world = createTheatre($('#world'), SECTIONS, { reducedMotion: reduced, small });
} catch (err) {
  console.warn('3D view unavailable, showing the Cycles renders.', err);
  document.body.classList.add('no-gl');
}

const openBook = initReadingRoom(t, world);
function controls() {
  document.body.classList.toggle('still', paused || !world);
  const label = paused ? t({ en: 'Play animation', it: 'Avvia animazione' })
    : t({ en: 'Pause animation', it: 'Pausa animazione' });
  for (const button of $$('.motion, .xp-motion')) {
    button.title = label;
    button.setAttribute('aria-label', label);
    button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' +
      (paused ? '<path d="M6 4l13 8L6 20Z" fill="currentColor"/>' : '<path d="M8 5v14m8-14v14" stroke-width="3"/>') + '</svg>';
  }
  const spin = t({ en: 'Spin', it: 'Ruota' });
  $('.spin span').textContent = spin;
  $('.spin').setAttribute('aria-label', spin);
  const search = t({ en: 'I spy', it: 'Cerca' });
  $('.spy span').textContent = search;
  $('.spy').title = search;
  $('.spy').setAttribute('aria-label', search);
  const larger = t({ en: 'Look closer', it: 'Guarda da vicino' });
  $('.expand').title = larger;
  $('.expand').setAttribute('aria-label', larger);
  $('.magnification input').setAttribute('aria-label', t({ en: 'Zoom', it: 'Ingrandimento' }));
  $('.focus-view .return').setAttribute('aria-label', t(UI.close));
}
function setPaused(value) {
  paused = value;
  world?.setPaused(paused);
  controls();
}
motionPreference.addEventListener('change', event => {
  // Honour an OS request immediately. Resuming remains the reader's choice.
  if (event.matches) setPaused(true);
});
$('.spin').addEventListener('click', () => world?.rotate(paused ? Math.PI/4 : Math.PI*2));
$('.turntable').hidden = !world;
if (world) {
  const closeup = $('.focus-view');
  const stage = $('.showcase');
  const zoom = $('.magnification input');
  const position = document.createComment('stage');
  const fingers = new Map();
  let startPinch = 0;
  const setZoom = (value) => {
    zoom.valueAsNumber = value;
    world.setZoom(zoom.valueAsNumber);
  };
  const details = detailBar(closeup, world, t, zoom, setZoom);
  const spy = initSpy({ t, chapters: SECTIONS, world, paintScene, setZoom });
  $('.spy').hidden = false;
  let opener;
  function inspect({ currentTarget }) {
    opener = currentTarget;
    $('#focus-title').textContent = stage.classList.contains('exhibit')
      ? $('#xp-title').textContent : t(SECTIONS[current].label);
    stage.before(position);
    closeup.append(stage);
    closeup.showModal();
    world.resize();
    if (opener === $('.spy')) spy.open(current);
    else if (!details.open()) setZoom(innerHeight > innerWidth ? 1.3 : 1.06);
  }
  $('.expand').addEventListener('click', inspect);
  $('.spy').addEventListener('click', inspect);
  $('.return', closeup).addEventListener('click', () => closeup.close());
  closeup.addEventListener('close', () => {
    details.close();
    spy.close(current);
    position.replaceWith(stage);
    setZoom(1);
    world.resize();
    fingers.clear();
    // The restored stage becomes visible when its first frame is painted.
    requestAnimationFrame(() => {
      if (!closeup.open) opener?.focus({ preventScroll: true });
    });
  });
  zoom.addEventListener('input', () => setZoom(zoom.valueAsNumber));
  closeup.addEventListener('keydown', (event) => {
    if (event.key === '+' || event.key === '=') setZoom(zoom.valueAsNumber + .15);
    else if (event.key === '-') setZoom(zoom.valueAsNumber - .15);
    else return;
    event.preventDefault();
  });
  closeup.addEventListener('wheel', (event) => {
    if (event.ctrlKey) return;
    event.preventDefault();
    setZoom(zoom.valueAsNumber - event.deltaY * .002);
  }, { passive: false });
  const pinchDistance = () => {
    const [a, b] = fingers.values();
    return Math.max(1, Math.hypot(a.x - b.x, a.y - b.y));
  };
  closeup.addEventListener('pointerdown', (event) => {
    if (event.target !== $('#world') || event.pointerType !== 'touch') return;
    event.target.setPointerCapture(event.pointerId);
    fingers.set(event.pointerId, event);
    if (fingers.size === 2) startPinch = zoom.valueAsNumber / pinchDistance();
  });
  closeup.addEventListener('pointermove', (event) => {
    if (!fingers.has(event.pointerId)) return;
    fingers.set(event.pointerId, event);
    if (fingers.size === 2) setZoom(pinchDistance() * startPinch);
  });
  closeup.addEventListener('lostpointercapture', (event) => fingers.delete(event.pointerId));
}

// ---------------------------------------------------------------- render
let explore = null;                    // set once the 3D world exists (see "explore mode" below)
const cinema = initCinema({
  t, chapters: SECTIONS,
  goTo(index) {
    if (explore?.active()) explore.close();
    goTo(index);
  },
  canWalk: () => explore?.town,
  walkTo: place => explore.open(current, place),
});
const main = $('#story');
const statusClass = { source: 'ok', reenactment: 'now', open: 'open' };

function render() {
  const draft = $('#ask-q')?.value;
  document.documentElement.lang = lang;
  cinema.relabel();
  labelSounds();
  $$('.lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  $('.lang').setAttribute('aria-label', t(UI.languageSwitch));
  $('.skip').textContent = t(UI.skipToContent);
  $('.brand').setAttribute('aria-label', t({ en: 'Back to Camerino', it: 'Torna a Camerino' }));
  $('.rail').setAttribute('aria-label', t(UI.navAriaLabel));
  controls();
  $('.pager .prev').setAttribute('aria-label', lang === 'it' ? 'Tappa precedente' : 'Previous stop');
  $('.sheet-close').setAttribute('aria-label', t(UI.close));

  $('.rail ol').innerHTML = SECTIONS.map((s, i) =>
    `<li><button type="button" data-go="${i}" aria-label="${i+1}. ${esc(t(s.label))}"><span class="dot">${i+1}</span><span class="lbl">${esc(t(s.label))}</span></button></li>`).join('');

  main.innerHTML = SECTIONS.map((s, i) => {
    const H = i === 0 ? 'h1' : 'h2';
    const last = i === N - 1;
    const read = !last ? '' : `
      <button class="read-book" aria-haspopup="dialog" type="button">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 7c-3-3-6-3-10-2v14c4-1 7-1 10 2 3-3 6-3 10-2V5c-4-1-7-1-10 2Zm0 0v14"/></svg>
        ${esc(t({ en: 'Pip’s book', it: 'Il libro di Pip' }))}
      </button>`;
    const tool = !last ? '' : `
      <div class="tool">
        <form class="ask" autocomplete="off">
          <label class="vh" for="ask-q">${esc(t(ASK_UI.inputLabel))}</label>
          <input id="ask-q" name="q" type="text" maxlength="300" required placeholder="${esc(t(ASK_UI.placeholder))}">
          <button type="submit" class="btn primary"><span>${esc(t(ASK_UI.ask))}</span><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 12h16m-7-7 7 7-7 7"/></svg></button>
        </form>
        <div class="archive-status">
          <p class="live" data-live="${live}"><i aria-hidden="true"></i><span>${esc(t(live === 'on' ? ASK_UI.live : live === 'off' ? ASK_UI.offline : ASK_UI.checking))}</span></p>
          <a class="tool-open" href="${esc(toolUrl)}" target="_blank" rel="noopener"${!toolUrl || toolUrl === '#' ? ' hidden' : ''}>${esc(t(ASK_UI.openFull))}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a>
        </div>
        <details class="examples" ${matchMedia('(min-width: 930px) and (min-height: 740px)').matches ? 'open' : ''}>
          <summary>${esc(t(ASK_UI.tryThese))}</summary>
          <div class="qs">${TOOL.examples.map((e, k) => `<button type="button" class="q" data-q="${k}">${esc(t(e.q))}</button>`).join('')}</div>
        </details>
      </div>`;
    return `
    <section class="panel${last ? ' is-last' : ''}" id="${s.id}" data-i="${i}" style="--accent:${s.accent}" aria-labelledby="t-${s.id}">
      <div class="card">
        <p class="eyebrow"><span class="chapter"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 21V4m0 1c6-6 8 4 15-1v10c-7 5-9-5-15 1" /></svg>${i+1} / ${N}</span><span class="stop-label">${esc(t(s.eyebrow))}</span>${read}</p>
        <${H} class="title" id="t-${s.id}">${esc(t(s.title))}</${H}>
        <p class="body">${esc(t(s.body))}</p>
        ${tool}
        <div class="actions">
          <button type="button" class="btn ghost" data-open="facts" data-i="${i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h11l3 3v13H5zM9 10h6M9 14h6"/></svg>${esc(t(UI.sources))} <b>${s.facts.length}</b></button>
          ${s.photos?.length ? `<button type="button" class="btn ghost" data-open="photos" data-i="${i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h3l2-2h6l2 2h3v12H4z"/><circle cx="12" cy="13" r="3.5"/></svg>${esc(t(UI.realPhotos))} <b>${s.photos.length}</b></button>` : ''}
        </div>
        ${reduced && i === 0 ? `<p class="fine">${esc(t(UI.reducedMotionNote))}</p>` : ''}
      </div>
    </section>`;
  }).join('') + '<div class="spacer" aria-hidden="true">' + '<div></div>'.repeat(N) + '</div>';
  $('.read-book').addEventListener('click', event => openBook(event.currentTarget));
  if (draft) $('#ask-q').value = draft;
  if (explore?.active()) present(current);
  else goTo(current, true);
  const xb = $('.explore-top');
  xb.hidden = !explore;
  if (explore) {
    $('span', xb).textContent = explore.label();
    xb.setAttribute('aria-label', explore.label());
  }
  explore?.relabel();
}

function badge(kind, label) { return `<span class="badge ${kind}"><i aria-hidden="true"></i>${esc(label)}</span>`; }

// ---------------------------------------------------------------- Ask the Archive (live RAG, see rag.js)
let live = 'checking';                 // 'checking' | 'on' | 'off'
let toolUrl = TOOL.url;
let pendingAsk;

const statusLabel = (st) => (st === 'grey' ? t(ASK_UI.grey) : t(TOOL.legend.find((l) => l.status === st)?.label) || st);
const srcLine = (x) => `<li><b>${esc(x.title)}</b>${x.publisher && x.publisher !== x.title ? ` · ${esc(x.publisher)}` : ''}${x.locator ? ` · ${esc(x.locator)}` : ''}${x.url ? ` <a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(t(UI.viewSource))}</a>` : ''}</li>`;

function answerHtml(q, res) {
  const head = `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p>`;
  if (res.notes) return head + notesHtml(res.notes, t, esc, srcLine);
  if (!res.claims.length && !res.answer) return head + `<p class="notice">${esc(t(ASK_UI.empty))}</p>`;
  const mode = `<p class="fine">${esc(t(res.quoted ? ASK_UI.quoted : ASK_UI.generated))}${!res.quoted && res.model ? ` (${esc(res.model)})` : ''}</p>`;
  const body = res.claims.length
    ? `<ol class="claims">${res.claims.map((c) => `
        <li>${badge(c.status, statusLabel(c.status))}
          <p class="claim">${esc(c.text)}</p>
          ${c.why.length ? `<p class="why">${esc(c.why[0])}</p>` : ''}
          ${c.sources.length ? `<details class="evidence">
            <summary>${esc(t(ASK_UI.sourcesFor))} · ${c.sources.length}</summary>
            <ul class="srcs">${c.sources.map(srcLine).join('')}</ul>
          </details>` : (c.status === 'grey' ? '' : `<p class="why">${esc(t(ASK_UI.noSource))}</p>`)}
        </li>`).join('')}</ol>`
    : `<p class="claim">${esc(res.answer)}</p>${res.fallbackSources.length ? `<ul class="srcs">${res.fallbackSources.map(srcLine).join('')}</ul>` : ''}`;
  if (!res.claims.length) return head + `<h3>${esc(t(ASK_UI.answerOnly))}</h3>` + body;
  return head + `<h3>${esc(t(ASK_UI.answerTitle))}</h3>` + body + mode + `<p class="fine">${esc(t(ASK_UI.labelNote))}</p>`;
}

function savedHtml(q, k) {
  const e = TOOL.examples[k];
  return `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p>
    <p class="notice">${esc(t(ASK_UI.savedExample))}</p>
    <ol class="claims"><li>${badge(e.status, statusLabel(e.status))}<p class="claim">${esc(t(e.a))}</p>
      <ul class="srcs">${srcLine({ title: e.source?.label || '', publisher: '', locator: '', url: e.source?.url })}</ul></li></ol>`;
}

async function runAsk(q, k = null) {
  q = String(q || '').trim();
  if (!q) return;
  pendingAsk?.abort();
  pendingAsk = new AbortController();
  const { signal } = pendingAsk;
  sheet.style.setProperty('--accent', SECTIONS[N - 1].accent);
  $('#sheet-title').textContent = t(TOOL.name);
  const body = $('.sheet-body');
  body.innerHTML = `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p><p class="notice busy" role="status">${esc(t(ASK_UI.searching))}</p>`;
  body.scrollTop = 0;
  if (!sheet.open) sheet.showModal();
  let html;
  try {
    html = savedOnly && k != null ? savedHtml(q, k) : answerHtml(q, await ask(q, signal));
    if (!savedOnly) setLive('on');
  } catch (err) {
    if (signal.aborted) return;
    console.warn('Ask the Archive: live request failed.', err);
    html = k != null ? savedHtml(q, k) : `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p><p class="notice">${esc(t(ASK_UI[err.kind] || ASK_UI.failed))}</p>`;
    isLive().then((ok) => setLive(ok ? 'on' : 'off'));
  }
  if (!signal.aborted && sheet.open) {
    pendingAsk = undefined;
    body.innerHTML = html;
    body.scrollTop = 0;
  }
}

function setLive(state) {
  live = state;
  const el = $('.live'); if (!el) return;
  el.dataset.live = state;
  $('span', el).textContent = t(state === 'on' ? ASK_UI.live : state === 'off' ? ASK_UI.offline : ASK_UI.checking);
}

// ---------------------------------------------------------------- sheet (facts / photos)
const sheet = $('.sheet');
sheet.addEventListener('close', () => {
  if (!sheet.open) pendingAsk?.abort();
});
function openSheet(kind, i) {
  pendingAsk?.abort();
  const s = SECTIONS[i];
  sheet.style.setProperty('--accent', s.accent);
  $('#sheet-title').textContent = `${t(kind === 'facts' ? UI.sources : UI.realPhotos)} · ${t(s.label)}`;
  let html = '';
  if (kind === 'facts') {
    if (i === N - 1) {
      html += `<h3>${esc(t(UI.legendTitle))}</h3><ul class="legend">${TOOL.legend.map((l) => `<li>${badge(l.status, t(l.label))}<span>${esc(t(l.text))}</span></li>`).join('')}</ul>`;
    }
    html += `<ol class="facts">${s.facts.map((f) => `
      <li>${badge(statusClass[f.status] || 'ok', t(UI.statusLabels[f.status]))}
        <p>${esc(t(f.text))}</p>
        <p class="src">${esc(f.source.label)}${f.source.locator ? ` · ${esc(f.source.locator)}` : ''}
          ${f.source.url ? `<a href="${esc(f.source.url)}" target="_blank" rel="noopener">${esc(t(UI.viewSource))}</a>` : `<em>${esc(t(UI.noLink))}</em>`}</p>
      </li>`).join('')}</ol>`;
    if (i === N-1) html += `<p class="fine">${esc(t(UI.footer))}</p>`;
  } else {
    html += `<div class="photos">${s.photos.map((p) => `<figure><img src="${esc(p.src)}" alt="${esc(t(p.alt))}" loading="lazy"><figcaption>${esc(t(p.caption))}</figcaption></figure>`).join('')}</div>`;
    html += `<p class="fine">${esc(t(UI.photoCredit))}</p>`;
  }
  $('.sheet-body').innerHTML = html;
  $('.sheet-body').scrollTop = 0;
  sheet.showModal();
}
$('.sheet-close').addEventListener('click', () => sheet.close());
sheet.addEventListener('click', (e) => { if (e.target === sheet) sheet.close(); });

// Every stop has a scroll snap point. No blank halfway states between chapters.
function present(i) {
  current = i;
  const s = SECTIONS[i];
  // Keep the address shareable without filling Back history on every swipe.
  if ((i || location.hash) && location.hash !== '#' + s.id) {
    history.replaceState(history.state, '', '#' + s.id);
  }
  paintScene(i);
  document.body.dataset.section = s.id;
  $('.poster').src = 'assets/stage/' + s.id + '.webp';
  $('.poster').alt = world ? '' : t(s.label);
  $('#world').setAttribute('aria-label', t(s.label) + t({ en: ' in 3D. Drag or use left and right arrows to rotate. Home resets the view.',
    it: ' in 3D. Trascina o usa le frecce per ruotare. Home ripristina la vista.' }) +
    (s.id === 'archivio' ? t({ en: ' Tap the book or press Enter to read it.',
      it: ' Tocca il libro o premi Invio per leggerlo.' }) : ''));
  world?.show(i);
  $$('.panel').forEach((panel, k) => {
    panel.classList.toggle('is-on', k === i);
    panel.inert = k !== i;
    if (k === i) $('.card', panel).scrollTop = 0;
  });
  $$('.rail button').forEach((b, k) => {
    b.classList.toggle('is-on', k === i);
    b.setAttribute('aria-current', k === i ? 'step' : 'false');
  });
  $('.pager .prev').disabled = i === 0;
  $('.next-label').textContent = i === N-1 ? t({ en: 'Replay', it: 'Ricomincia' }) : t({ en: 'Next', it: 'Avanti' });
  $('#chapter-title').textContent = t(s.title);
}

const stops = () => $$('.spacer > div');
let stopHeight;
function goTo(i, refresh = false) {
  const k = Math.max(0,Math.min(N-1,i));
  if (refresh || k !== current) present(k);
  const stop = stops()[k];
  stopHeight = stop.offsetHeight;
  window.scrollTo({ top: stop.offsetTop, behavior: 'instant' });
}
// Resizing while the document is locked can leave a stale scroll offset.
// On a fast rotate-and-close, the first scroll can precede the resize event.
function realign(height) {
  const jump = Math.abs(height - stopHeight) > stopHeight * .14;
  stopHeight = height;
  if (jump || $('dialog[open]')) goTo(current);
  return jump;
}
window.addEventListener('resize', () => {
  if (!explore?.active()) realign(stops()[0].offsetHeight);
});
window.addEventListener('scroll', () => {
  if (explore?.active() || $('dialog[open]')) return;
  const step = stops()[0].offsetHeight || innerHeight;
  if (step !== stopHeight && realign(step)) return;
  const i = Math.max(0,Math.min(N-1,Math.round(scrollY/step)));
  if (i !== current) present(i);
}, { passive:true });
document.addEventListener('keydown', (event) => {
  if (event.defaultPrevented || explore?.active() || $('dialog[open]') ||
      event.target.closest('input,textarea,select') || event.metaKey || event.altKey || event.ctrlKey) return;
  if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
    event.preventDefault();
    goTo(current + (event.key === 'ArrowRight' ? 1 : -1));
  }
});

// ---------------------------------------------------------------- events
$('.brand').addEventListener('click', () => {
  savePreference('camerino-mode', 'adult');
});
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-explore],[data-go],[data-open],[data-q],[data-lang],.pager .pager-btn,a[href^="#"]');
  if (!el) return;
  if (el.dataset.explore != null) return explore?.open(current);
  if (el.dataset.go != null) return goTo(Number(el.dataset.go));
  if (el.dataset.open) return openSheet(el.dataset.open, Number(el.dataset.i));
  if (el.dataset.q != null) { const k = Number(el.dataset.q); return runAsk(t(TOOL.examples[k].q), k); }
  if (el.dataset.lang) { lang = el.dataset.lang; savePreference('lang', lang); return render(); }
  if (el.closest('.pager')) return goTo(el.classList.contains('next') ? (current + 1) % N : current - 1);
  const id = el.getAttribute('href').slice(1);
  const idx = SECTIONS.findIndex((s) => s.id === id);
  if (id === 'story') { e.preventDefault(); main.focus({ preventScroll: true }); }
  else if (idx >= 0) { e.preventDefault(); goTo(idx); }
  else if (el.getAttribute('href') === '#') e.preventDefault();
});
document.addEventListener('submit', (e) => {
  const f = e.target.closest('form.ask'); if (!f) return;
  e.preventDefault();
  runAsk(f.q.value);
});
// ---------------------------------------------------------------- explore mode (avatar)
function paintScene(k) {
  const [top, bot] = skies[SECTIONS[k].id];
  const sky = $('.sky');
  sky.style.setProperty('--sky-top', top); sky.style.setProperty('--sky-bot', bot);

  document.documentElement.style.setProperty('--accent', SECTIONS[k].accent);
  return bot;
}
explore = world ? initExplore({
  world, t, esc, runAsk, goTo, paintScene, isPaused: () => paused, openFlight: cinema.openFlight,
}) : null;

// ---------------------------------------------------------------- go
const labelSounds = initSound(t);
for (const button of $$('.motion, .xp-motion')) {
  button.addEventListener('click', () => setPaused(!paused));
}
render();
cinema.openLink();
isLive().then((ok) => setLive(ok ? 'on' : 'off'));
ragBase().then((base) => { if (base && (!TOOL.url || TOOL.url === '#')) { toolUrl = base + '/'; const a = $('.tool-open'); if (a) { a.href = toolUrl; a.hidden = false; } } });
window.addEventListener('hashchange', () => {
  const i = linkedStop();
  if (i >= 0) goTo(i);
});
