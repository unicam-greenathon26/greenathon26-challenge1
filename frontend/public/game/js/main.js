import { createWorld } from './world.js';
import { SECTIONS, TOOL, UI } from './content.js';
import { ask, isLive, ragBase, ASK_UI } from './rag.js';
import { initExplore } from './explore.js';

// Where the camera dives on each illustration (0..1 across, 0..1 down) and the sky behind it.
const SCENE = {
  camerino: { focus: [0.45, 0.45], zoom: 0.8, sky: ['#A9D3F0', '#FBE7C6'] },
  vigilia:  { focus: [0.5, 0.56],  sky: ['#34306A', '#F0976A'] },
  corteo:   { focus: [0.5, 0.58],  sky: ['#F6CF93', '#FDF0D8'] },
  corsa:    { focus: [0.5, 0.56],  sky: ['#7FC3EF', '#E9F5FB'] },
  spada:    { focus: [0.5, 0.42],  sky: ['#F2A65A', '#FCE3BC'] },
  archivio: { focus: [0.5, 0.55],  sky: ['#D9C7A3', '#FBF2DF'] },
};

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp01 = (t) => Math.min(1, Math.max(0, t));

const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const small = matchMedia('(max-width: 860px), (pointer: coarse)').matches;
const N = SECTIONS.length;

let lang = localStorage.getItem('lang') || ((navigator.language || 'en').toLowerCase().startsWith('it') ? 'it' : 'en');
const t = (o) => (o && (o[lang] ?? o.en)) || '';

// ---------------------------------------------------------------- world
const scenes = SECTIONS.map((s) => ({
  small: `assets/scenes/${s.id}-m.webp`, large: `assets/scenes/${s.id}.webp`, depth: `assets/scenes/${s.id}-depth.png`,
  ...SCENE[s.id],
}));
let world = null;
try {
  world = createWorld($('#world'), scenes, { reducedMotion: reduced, small });
} catch (err) {
  console.warn('3D view unavailable, showing still pictures instead.', err);
  document.body.classList.add('no-gl');
  $('.stills').innerHTML = SECTIONS.map((s) => `<img src="assets/scenes/${s.id}-m.webp" alt="" data-i="${SECTIONS.indexOf(s)}">`).join('');
}

// timeline in viewport-heights of scroll (mirrors world.js so the page still works without WebGL)
const PH = world ? world.phases : { DIVE: 1, HOLD: 0.9, HOP: 1.15 };
const marks = world ? world.marks : SECTIONS.map((_, i) => { const d = i * (PH.DIVE + PH.HOLD + PH.HOP); return { dive: d, hold: d + PH.DIVE, hop: d + PH.DIVE + PH.HOLD, end: d + PH.DIVE + PH.HOLD + (i < N - 1 ? PH.HOP : 0) }; });
const length = marks[N - 1].hop;
const stops = marks.map((m) => m.hold + PH.HOLD * 0.3);
stops[0] = 0;                                   // the hero greets you before any scrolling
document.documentElement.style.setProperty('--len', length);

// ---------------------------------------------------------------- render
let explore = null;                    // set once the 3D world exists (see "explore mode" below)
const main = $('#story');
const statusClass = { source: 'ok', reenactment: 'now', open: 'open' };

function render() {
  document.documentElement.lang = lang;
  $$('.lang button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
  $('.lang').setAttribute('aria-label', t(UI.languageSwitch));
  $('.skip').textContent = t(UI.skipToContent);
  $('.brand-name').textContent = t(UI.brand);
  $('.rail').setAttribute('aria-label', t(UI.navAriaLabel));
  $('.note').textContent = t(UI.illustrationNote);
  $('.hint span').textContent = t(UI.scrollHint);
  $('.loader span').textContent = t(UI.loading);
  $('.next-label').textContent = lang === 'it' ? 'Avanti' : 'Next';
  $('.pager .prev').setAttribute('aria-label', lang === 'it' ? 'Tappa precedente' : 'Previous stop');
  $('.sheet-close').setAttribute('aria-label', t(UI.close));

  $('.rail ol').innerHTML = SECTIONS.map((s, i) =>
    `<li><button type="button" data-go="${i}" style="--accent:${s.accent}"><span class="dot"></span><span class="lbl">${esc(t(s.label))}</span></button></li>`).join('');

  main.innerHTML = SECTIONS.map((s, i) => {
    const H = i === 0 ? 'h1' : 'h2';
    const last = i === N - 1;
    const tool = !last ? '' : `
      <div class="tool">
        <div class="tool-head">
          <p class="tool-name">${esc(t(TOOL.name))}</p>
          <a class="btn tool-open" href="${esc(toolUrl)}" target="_blank" rel="noopener"${!toolUrl || toolUrl === '#' ? ' hidden' : ''}>${esc(t(ASK_UI.openFull))}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a>
        </div>
        <p class="tool-pitch">${esc(t(TOOL.pitch))}</p>
        <form class="ask" autocomplete="off">
          <label class="vh" for="ask-q">${esc(t(ASK_UI.inputLabel))}</label>
          <input id="ask-q" name="q" type="text" maxlength="300" required placeholder="${esc(t(ASK_UI.placeholder))}">
          <button type="submit" class="btn primary">${esc(t(ASK_UI.ask))}</button>
        </form>
        <p class="live" data-live="${live}"><i aria-hidden="true"></i><span>${esc(t(live === 'on' ? ASK_UI.live : live === 'off' ? ASK_UI.offline : ASK_UI.checking))}</span></p>
        <p class="tool-sub">${esc(t(ASK_UI.tryThese))}</p>
        <div class="qs">${TOOL.examples.map((e, k) => `<button type="button" class="q" data-q="${k}">${esc(t(e.q))}</button>`).join('')}</div>
      </div>`;
    return `
    <section class="panel ${i % 2 === 0 ? 'at-left' : 'at-right'}${last ? ' is-last' : ''}" id="${s.id}" data-i="${i}" style="--accent:${s.accent}" aria-labelledby="t-${s.id}">
      <div class="card">
        <p class="eyebrow">${esc(t(s.eyebrow))}</p>
        <${H} class="title" id="t-${s.id}">${esc(t(s.title))}</${H}>
        <p class="body">${esc(t(s.body))}</p>
        ${s.tags?.length ? `<ul class="tags">${s.tags.map((g) => `<li>${esc(t(g))}</li>`).join('')}</ul>` : ''}
        ${tool}
        ${i === 0 && explore ? `<button type="button" class="btn primary explore-go" data-explore><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="7" r="3"/><path d="M6 21v-2a6 6 0 0 1 12 0v2"/></svg>${esc(explore.label())}</button>` : ''}
        <div class="actions">
          <button type="button" class="btn ghost" data-open="facts" data-i="${i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h11l3 3v13H5zM9 10h6M9 14h6"/></svg>${esc(t(UI.sources))} <b>${s.facts.length}</b></button>
          ${s.photos?.length ? `<button type="button" class="btn ghost" data-open="photos" data-i="${i}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h3l2-2h6l2 2h3v12H4z"/><circle cx="12" cy="13" r="3.5"/></svg>${esc(t(UI.realPhotos))} <b>${s.photos.length}</b></button>` : ''}
        </div>
        ${i === 0 ? `<p class="fine">${esc(t(UI.illustrationNote))}</p>` : ''}
        ${last ? `<p class="fine foot">${esc(t(UI.footer))}</p>` : ''}
        ${reduced && i === 0 ? `<p class="fine">${esc(t(UI.reducedMotionNote))}</p>` : ''}
      </div>
    </section>`;
  }).join('') + '<div class="spacer" aria-hidden="true"></div>';
  lastActive = -2;
  paint(disp, true);
  const xb = $('.explore-top'); if (xb) { xb.hidden = !explore; $('span', xb).textContent = explore ? explore.label() : ''; }
  explore?.relabel();
}

function badge(kind, label) { return `<span class="badge ${kind}"><i aria-hidden="true"></i>${esc(label)}</span>`; }

// ---------------------------------------------------------------- Ask the Archive (live RAG, see rag.js)
let live = 'checking';                 // 'checking' | 'on' | 'off'
let toolUrl = TOOL.url;
let askRun = 0;

const statusLabel = (st) => (st === 'grey' ? t(ASK_UI.grey) : t(TOOL.legend.find((l) => l.status === st)?.label) || st);
const srcLine = (x) => `<li><b>${esc(x.title)}</b>${x.publisher && x.publisher !== x.title ? ` · ${esc(x.publisher)}` : ''}${x.locator ? ` · ${esc(x.locator)}` : ''}${x.url ? ` <a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(t(UI.viewSource))}</a>` : ''}</li>`;

function answerHtml(q, res) {
  const head = `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p>`;
  if (!res.claims.length && !res.answer) return head + `<p class="notice">${esc(t(ASK_UI.empty))}</p>`;
  const mode = `<p class="fine">${esc(t(res.quoted ? ASK_UI.quoted : ASK_UI.generated))}${!res.quoted && res.model ? ` (${esc(res.model)})` : ''}</p>`;
  const body = res.claims.length
    ? `<ol class="claims">${res.claims.map((c) => `
        <li>${badge(c.status, statusLabel(c.status))}
          <p class="claim">${esc(c.text)}</p>
          ${c.why.length ? `<p class="why"><b>${esc(t(ASK_UI.why))}:</b> ${esc(c.why[0])}</p>` : ''}
          ${c.sources.length ? `<ul class="srcs">${c.sources.map(srcLine).join('')}</ul>` : (c.status === 'grey' ? '' : `<p class="why">${esc(t(ASK_UI.noSource))}</p>`)}
        </li>`).join('')}</ol>`
    : `<p class="claim">${esc(res.answer)}</p>${res.fallbackSources.length ? `<ul class="srcs">${res.fallbackSources.map(srcLine).join('')}</ul>` : ''}`;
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
  const run = ++askRun;
  sheet.style.setProperty('--accent', SECTIONS[N - 1].accent);
  $('#sheet-title').textContent = t(TOOL.name);
  const body = $('.sheet-body');
  body.innerHTML = `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p><p class="notice busy" role="status">${esc(t(ASK_UI.searching))}</p>`;
  body.scrollTop = 0;
  if (!sheet.open) sheet.showModal();
  let html;
  try {
    html = answerHtml(q, await ask(q));
    setLive('on');
  } catch (err) {
    console.warn('Ask the Archive: live request failed.', err);
    html = k != null ? savedHtml(q, k) : `<p class="asked"><span>${esc(t(ASK_UI.yourQuestion))}</span>${esc(q)}</p><p class="notice">${esc(t(ASK_UI[err.kind] || ASK_UI.failed))}</p>`;
    isLive().then((ok) => setLive(ok ? 'on' : 'off'));
  }
  if (run === askRun) { body.innerHTML = html; body.scrollTop = 0; }
}

function setLive(state) {
  live = state;
  const el = $('.live'); if (!el) return;
  el.dataset.live = state;
  $('span', el).textContent = t(state === 'on' ? ASK_UI.live : state === 'off' ? ASK_UI.offline : ASK_UI.checking);
}

// ---------------------------------------------------------------- sheet (facts / photos)
const sheet = $('.sheet');
function openSheet(kind, i) {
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
    html += `<p class="fine">${esc(t(UI.illustrationNote))}</p>`;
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

// ---------------------------------------------------------------- scroll → camera + copy
const unit = () => Math.max(1, (document.documentElement.scrollHeight - window.innerHeight) / length);
let target = 0, disp = 0, lastActive = -2, lastT = performance.now();

const mixHex = (a, b, k) => {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = (s) => Math.round(((pa >> s) & 255) + (((pb >> s) & 255) - ((pa >> s) & 255)) * k);
  return '#' + ((1 << 24) | (ch(16) << 16) | (ch(8) << 8) | ch(0)).toString(16).slice(1);
};
const smooth = (k) => k * k * (3 - 2 * k);

function paint(u, force) {
  // which section, and how far through the hop to the next one
  let i = 0; while (i < N - 1 && u >= marks[i].end) i++;
  const hop = i < N - 1 ? smooth(clamp01((u - marks[i].hop) / PH.HOP)) : 0;
  const a = SCENE[SECTIONS[i].id].sky, b = SCENE[SECTIONS[Math.min(N - 1, i + 1)].id].sky;
  const top = mixHex(a[0], b[0], hop), bot = mixHex(a[1], b[1], hop);
  const sky = $('.sky');
  sky.style.setProperty('--sky-top', top); sky.style.setProperty('--sky-bot', bot);
  world?.setSky(mixHex(top, bot, 0.55));
  world?.setProgress(u);

  let active = -1;
  $$('.panel').forEach((p, k) => {
    const from = k === 0 ? -9 : marks[k].dive + PH.DIVE * 0.5;
    const to = k === N - 1 ? 1e9 : marks[k].hop + PH.HOP * 0.1;
    const o = reduced ? (u >= from && u <= to ? 1 : 0) : smooth(clamp01((u - from) / 0.24)) * smooth(clamp01((to - u) / 0.2));
    p.style.opacity = o.toFixed(3);
    p.style.setProperty('--shift', `${((1 - o) * 18).toFixed(1)}px`);
    const on = o > 0.5;
    p.classList.toggle('is-on', on);
    if (on) active = k;
  });
  $$('.stills img').forEach((im, k) => { im.style.opacity = k === i ? 1 : 0; });

  const near = active >= 0 ? active : (hop > 0.5 ? i + 1 : i);
  if (near !== lastActive || force) {
    lastActive = near;
    $$('.rail button').forEach((b, k) => { b.classList.toggle('is-on', k === near); b.setAttribute('aria-current', k === near ? 'step' : 'false'); });
    document.documentElement.style.setProperty('--accent', SECTIONS[near].accent);
    document.body.dataset.section = SECTIONS[near].id;
    $('.note').textContent = t(near === N - 1 ? UI.footer : UI.illustrationNote);
    $('.pager .prev').disabled = near === 0;
    $('.pager .next').hidden = near === N - 1;
  }
  document.body.classList.toggle('scrolled', u > 0.12);
}

function tick(now) {
  requestAnimationFrame(tick);
  if (explore?.active()) { lastT = now; return; }        // the avatar drives the camera, not the scroll position
  const dt = Math.min(0.05, (now - lastT) / 1000); lastT = now;
  target = Math.min(length, Math.max(0, window.scrollY / unit()));
  let next;
  if (reduced) {
    let i = 0; while (i < N - 1 && target >= marks[i].hop + PH.HOP * 0.5) i++;
    next = Math.max(stops[i], marks[i].hold + PH.HOLD * 0.3);
  } else {
    next = disp + (target - disp) * (1 - Math.exp(-dt * 6.5));
    if (Math.abs(next - target) < 0.0004) next = target;
  }
  if (next !== disp) { disp = next; paint(disp); }
}

function goTo(i, instant) {
  i = Math.min(N - 1, Math.max(0, i));
  window.scrollTo({ top: Math.round(stops[i] * unit()), behavior: instant || reduced ? 'auto' : 'smooth' });
}

// ---------------------------------------------------------------- events
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-explore],[data-go],[data-open],[data-q],[data-lang],.pager .pager-btn,a[href^="#"]');
  if (!el) return;
  if (el.dataset.explore != null) return explore?.open(Math.max(0, lastActive));
  if (el.dataset.go != null) return goTo(Number(el.dataset.go));
  if (el.dataset.open) return openSheet(el.dataset.open, Number(el.dataset.i));
  if (el.dataset.q != null) { const k = Number(el.dataset.q); return runAsk(t(TOOL.examples[k].q), k); }
  if (el.dataset.lang) { lang = el.dataset.lang; localStorage.setItem('lang', lang); return render(); }
  if (el.closest('.pager')) return goTo(lastActive + (el.classList.contains('next') ? 1 : -1));
  const id = el.getAttribute('href').slice(1);
  const idx = SECTIONS.findIndex((s) => s.id === id);
  if (idx >= 0) { e.preventDefault(); goTo(idx); }
  else if (el.getAttribute('href') === '#') e.preventDefault();
});
document.addEventListener('submit', (e) => {
  const f = e.target.closest('form.ask'); if (!f) return;
  e.preventDefault();
  runAsk(f.q.value);
});
// keyboard users tabbing into a card that is off-stage bring its scene on stage
main.addEventListener('focusin', (e) => {
  const p = e.target.closest('.panel');
  if (p && !p.classList.contains('is-on')) goTo(Number(p.dataset.i), true);
});
if (!small && !reduced) {
  window.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') world?.setPointer((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1); }, { passive: true });
}
let lastW = innerWidth;
window.addEventListener('resize', () => {
  if (small && innerWidth === lastW) return;       // phone URL bar showing/hiding: ignore
  lastW = innerWidth; world?.resize(); paint(disp, true);
});
window.addEventListener('orientationchange', () => setTimeout(() => { lastW = innerWidth; world?.resize(); paint(disp, true); }, 250));

// ---------------------------------------------------------------- explore mode (avatar)
function paintScene(k) {
  const [top, bot] = SCENE[SECTIONS[k].id].sky;
  const sky = $('.sky');
  sky.style.setProperty('--sky-top', top); sky.style.setProperty('--sky-bot', bot);
  const haze = mixHex(top, bot, 0.55);
  world?.setSky(haze);
  document.documentElement.style.setProperty('--accent', SECTIONS[k].accent);
  return haze;
}
explore = world ? initExplore({ world, t, esc, runAsk, goTo, paintScene, sceneLabel: (k) => t(SECTIONS[k].label) }) : null;

// ---------------------------------------------------------------- go
render();
isLive().then((ok) => setLive(ok ? 'on' : 'off'));
ragBase().then((base) => { if (base && (!TOOL.url || TOOL.url === '#')) { toolUrl = base + '/'; const a = $('.tool-open'); if (a) { a.href = toolUrl; a.hidden = false; } } });
const start = SECTIONS.findIndex((s) => s.id === location.hash.slice(1));
if (start > 0) goTo(start, true);
const dbg = new URLSearchParams(location.search).get('u');     // ?u=3.2 jumps straight to a point on the flight (for checking seams)
if (dbg != null) { window.scrollTo(0, Number(dbg) * unit()); disp = Number(dbg); paint(disp, true); }
requestAnimationFrame(tick);
const done = () => document.body.classList.add('ready');
(world ? world.ready : Promise.resolve()).then(done, done);
setTimeout(done, 7000);
