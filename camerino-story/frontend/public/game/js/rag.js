// Thin client for the Heritage RAG API (../heritage_rag, relayed by serve.py).
// The RAG is still being worked on, so this file is the ONLY place that knows its response shape,
// and it reads every field defensively: a renamed or missing field degrades the display, it never throws.

import { savedOnly, savedLabels, savedNotes } from '../../guide/edition.js';

const ASK_PATH = '/api/ask';
const STATS_PATH = '/api/stats';
const SEARCH_PATH = '/api/search';
const ASK_MODE = 'auto';              // the RAG's own default: it picks its generator (LLM or verbatim quotes)
const TIMEOUT_MS = 200000;

export const ASK_UI = {
  placeholder: { en: 'Your question…', it: 'La tua domanda…' },
  ask: { en: 'Ask', it: 'Chiedi' },
  inputLabel: { en: 'Your question for the archive', it: 'La tua domanda per l’archivio' },
  tryThese: { en: 'Try a question', it: 'Prova una domanda' },
  live: { en: 'Archive online', it: 'Archivio online' },
  offline: { en: 'Archive offline · Saved examples available', it: 'Archivio offline · Puoi leggere gli esempi salvati' },
  checking: { en: 'Checking the archive…', it: 'Controllo l’archivio…' },
  searching: { en: 'Pip is looking through the archive and checking the sources. This may take a little while.', it: 'Pip sta cercando nell’archivio e controllando le fonti. Potrebbe volerci un po’.' },
  answerOnly: { en: 'From the archive', it: 'Dall’archivio' },
  answerTitle: { en: 'Answer, checked sentence by sentence', it: 'Risposta, controllata frase per frase' },
  yourQuestion: { en: 'Your question', it: 'La tua domanda' },
  sourcesFor: { en: 'Sources', it: 'Fonti' },
  noSource: { en: 'No source passage supports this sentence.', it: 'Nessun passaggio delle fonti sostiene questa frase.' },
  quoted: { en: 'Sentences quoted word for word from the sources (no language model).', it: 'Frasi citate parola per parola dalle fonti (nessun modello linguistico).' },
  generated: { en: 'Written by an AI model from the retrieved passages, then checked against the sources.', it: 'Scritta da un modello di AI a partire dai passaggi trovati, poi controllata sulle fonti.' },
  savedExample: { en: 'The live search didn’t finish. Here’s a saved example of the answer.', it: 'L’archivio non ha risposto. Questo è un esempio salvato.' },
  failed: { en: 'Pip can’t reach the archive right now. Try again later, or explore the facts and photos.', it: 'Pip non riesce a contattare l’archivio. Riprova più tardi o esplora i fatti e le foto.' },
  pageServer: { en: 'This page has lost contact with its own server, most likely because the page moved to a new address. Open the current link again (or reload) and ask once more.', it: 'Questa pagina ha perso il contatto con il suo server, probabilmente perché è stata spostata a un nuovo indirizzo. Riapri il link attuale (o ricarica) e chiedi di nuovo.' },
  busy: { en: 'The archive is busy answering other people. Try again in a few seconds.', it: 'L’archivio sta rispondendo ad altre persone. Riprova tra qualche secondo.' },
  timeout: { en: 'The archive took too long to answer. Try again, or ask a shorter question.', it: 'L’archivio ha impiegato troppo tempo. Riprova o fai una domanda più breve.' },
  ragError: { en: 'The archive answered with an error. Try again in a moment.', it: 'L’archivio ha risposto con un errore. Riprova tra poco.' },
  empty: { en: 'The archive returned no answer for this question.', it: 'L’archivio non ha restituito una risposta a questa domanda.' },
  openFull: { en: 'Open the full tool', it: 'Apri lo strumento completo' },
  labelNote: { en: 'A label describes the evidence in this archive. Green means supported by the cited source, not proven true. Red means not established here, not false.', it: 'L’etichetta descrive le prove in questo archivio. Verde vuol dire sostenuto dalla fonte citata, non dimostrato vero. Rosso vuol dire non accertato qui, non falso.' },
  viewSourceShort: { en: 'View source', it: 'Vedi la fonte' },
  flags: {
    reenactment: { en: 'Modern re-enactment', it: 'Rievocazione moderna' },
    modern_event: { en: 'Modern event', it: 'Evento moderno' },
    tradition_or_legend: { en: 'Tradition or legend', it: 'Tradizione o leggenda' },
    hypothetical_or_proposal: { en: 'Hypothesis or proposal', it: 'Ipotesi o proposta' },
    hedged_attribution: { en: 'Attribution uncertain', it: 'Attribuzione incerta' },
    not_current_status: { en: 'Not about today', it: 'Non riguarda l’oggi' },
    curated_note: { en: 'Research note (paraphrase)', it: 'Nota di ricerca (parafrasi)' },
    mentions_premodern_past: { en: 'Refers to the pre-modern past', it: 'Riguarda il passato pre-moderno' },
  },
  grey: { en: 'Not a factual claim', it: 'Non è un’affermazione di fatto' },
  ...(savedOnly ? savedLabels : {}),
};

const STATUS = { GREEN: 'green', ORANGE: 'orange', RED: 'red', GREY: 'grey' };
const arr = (v) => (Array.isArray(v) ? v : []);
const str = (v) => (typeof v === 'string' ? v : v == null ? '' : String(v));
const safeUrl = (u) => (/^https?:\/\//i.test(str(u)) ? str(u) : null);

function source(p) {
  if (!p || typeof p !== 'object') return null;
  return {
    title: str(p.source_title || p.title || p.source_id),
    publisher: str(p.publisher),
    url: safeUrl(p.url),
    locator: str(p.locator_text),
    passage: str(p.passage || p.text).slice(0, 420),
    stance: str(p.stance),
  };
}

/** Reduce whatever /api/ask returned to the few things the page shows. */
export function normalize(raw) {
  const r = raw && typeof raw === 'object' ? raw : {};
  const claims = arr(r.verification?.claims).map((c) => {
    const seen = new Set();
    const sources = [...arr(c.supporting), ...arr(c.contradicting), ...arr(c.partially_supporting)]
      .map(source).filter((s) => s && s.title && !seen.has(s.title + s.locator) && seen.add(s.title + s.locator)).slice(0, 3);
    return {
      status: STATUS[str(c.status).toUpperCase()] || 'grey',
      rawLabel: str(c.label),
      text: str(c.text || c.claim || c.original),
      why: arr(c.reasoning).map(str).filter(Boolean).slice(0, 2),
      sources,
    };
  }).filter((c) => c.text);
  const fallbackSources = arr(r.retrieved).map(source).filter(Boolean).slice(0, 3);
  return {
    answer: str(r.answer),
    claims,
    fallbackSources,
    quoted: str(r.mode) === 'extractive',
    model: r.model && r.model !== 'None' ? str(r.model) : '',
    counts: r.verification?.summary && typeof r.verification.summary === 'object' ? r.verification.summary : null,
  };
}

export async function ask(question, signal) {
  if (savedOnly) return { notes: await savedNotes(question) };
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  try {
    const res = await fetch(ASK_PATH, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, mode: ASK_MODE }),
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    });
    if (!res.ok) throw Object.assign(new Error('HTTP ' + res.status), { kind: res.status === 429 ? 'busy' : res.status === 502 ? 'ragDown' : 'ragError' });
    return normalize(await res.json());
  } catch (err) {
    if (!err.kind) err.kind = timeout.aborted ? 'timeout' : 'pageServer';
    throw err;
  }
}

/** Passages the archive holds on a subject, most relevant first. Relevance only: not a reliability check. */
export async function search(query, lang) {
  if (savedOnly) {
    try { return { ok: true, hits: await savedNotes(query, lang) }; }
    catch { return { ok: false, hits: [] }; }
  }
  try {
    const res = await fetch(`${SEARCH_PATH}?q=${encodeURIComponent(query)}&k=10&collection=knowledge`, { signal: AbortSignal.timeout(20000) });
    if (!res.ok) return { ok: false, hits: [] };
    const raw = await res.json();
    const L = lang === 'it' ? 'it' : 'en';
    const seen = new Set();
    // Prefer a passage in the reader's language when relevance is close.
    // A passing mention in a programme should not outrank a catalogue entry.
    const rank = h => h.score + (h.lang === L ? .10 : 0);
    const hits = arr(raw?.hits)
      .filter(h => h && !arr(h.epistemic).some(f => f === 'scene_text' || f === 'asset_note'))
      .map(h => ({
        text: str(h.text).slice(0, 380) + (str(h.text).length > 380 ? '…' : ''),
        title: str(h.source_title || h.source_id), publisher: str(h.publisher), url: safeUrl(h.url),
        lang: str(h.lang), score: Number(h.scores?.rerank) || 0,
        flags: arr(h.epistemic).map(f => ASK_UI.flags[str(f)]?.[L]).filter(Boolean).slice(0, 3),
      }))
      .filter(h => h.text && h.title && h.score >= .30)
      .sort((a, b) => rank(b) - rank(a))
      .filter(h => !seen.has(h.text) && seen.add(h.text));
    return { ok: true, hits: hits.slice(0, 3) };
  } catch { return { ok: false, hits: [] }; }
}

/** true when the RAG answers and reports itself ready. */
export async function isLive() {
  if (savedOnly) return false;
  try {
    const res = await fetch(STATS_PATH, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) return false;
    const s = await res.json();
    return s?.ready !== false;
  } catch { return false; }
}

/** Address of the RAG's own interface, for the "open the full tool" link. */
export async function ragBase() {
  if (savedOnly) return null;
  try { const res = await fetch('/rag.json', { signal: AbortSignal.timeout(3000) }); return res.ok ? (await res.json()).base || null : null; } catch { return null; }
}
