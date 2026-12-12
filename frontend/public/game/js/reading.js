import { turns } from './turns.js';
import { playSound } from './foley.js';

const title = { en: 'Pip’s book', it: 'Il libro di Pip' };
const spreads = [
  {
    name: { en: 'Three banners', it: 'Tre stendardi' },
    alt: { en: 'Two bell towers over Camerino. A dove, wheat and a log appear on the three district banners.',
      it: 'Due campanili sopra Camerino. Sui tre stendardi dei terzieri ci sono una colomba, il grano e un ceppo.' },
    story: { en: 'Pip peers down from the bell tower. A dove, three ears of wheat and a log tied with a bow! Which banner would you carry?',
      it: 'Pip guarda giù dal campanile. Una colomba, tre spighe e un ceppo con un fiocco! Tu quale stendardo porteresti?' },
  }, {
    name: { en: 'Boom, ba-boom!', it: 'Bum, ba-bum!' },
    alt: { en: 'The bonfire under a crescent moon. A red drum catches the morning sun.',
      it: 'Il falò sotto uno spicchio di luna. Il sole del mattino illumina un tamburo rosso.' },
    story: { en: 'Sparks float up from the fire. By morning the drummers are out in the streets. Pip taps along with his wings. Can you keep the beat?',
      it: 'Dal fuoco salgono le scintille. Al mattino i tamburini sfilano per le vie. Pip batte le ali a tempo. Provi anche tu?' },
  }, {
    name: { en: 'A flying finish', it: 'Un arrivo al volo' },
    alt: { en: 'Three runners pass the houses. Pip waves from his branch on the last page.',
      it: 'Tre corridori passano davanti alle case. Pip saluta da un ramo sull’ultima pagina.' },
    story: { en: 'Three runners dash past the houses. Pip swoops down to join them and lands right here, on the very last page.',
      it: 'Tre corridori sfrecciano tra le case. Pip si tuffa per raggiungerli e atterra proprio qui, sull’ultima pagina.' },
  },
];

export function initReadingRoom(t, world) {
  const room = document.querySelector('.reading-room');
  const get = selector => room.querySelector(selector);
  const close = get('.return'), stage = get('.book-stage'), still = get('img');
  const canvas = document.querySelector('#world'), anchor = document.createComment('book');
  const back = get('.book-back'), next = get('.book-next');
  const dots = [...room.querySelectorAll('.book-pages button')];
  let book, session, opener, index, timer;

  function fallback() {
    if (!room.open || anchor.isConnected) return;
    still.src = 'assets/stage/spread-' + (index + 1) + '.webp';
    still.hidden = false;
  }

  function show(i) {
    index = i;
    const spread = spreads[i];
    stage.setAttribute('aria-label', t(spread.alt));
    get('.book-number').textContent = t({ en: 'Pages', it: 'Pagine' }) + ' ' + (2*i+1) + ' – ' + (2*i+2);
    get('h3').textContent = t(spread.name);
    get('.book-notes p').textContent = t(spread.story);
    back.disabled = i === 0;
    next.querySelector('span').textContent = i === 2 ? t({ en: 'Again', it: 'Da capo' }) : t({ en: 'Next', it: 'Avanti' });
    dots.forEach((dot,j) => {
      if (j === i) dot.setAttribute('aria-current', 'page');
      else dot.removeAttribute('aria-current');
    });
    if (!still.hidden) fallback();
  }

  function restore() {
    clearTimeout(timer);
    if (anchor.isConnected) {
      anchor.replaceWith(canvas);
      canvas.tabIndex = 0;
      canvas.removeAttribute('aria-hidden');
    }
    session?.abort();
    book = session = null;
    still.hidden = true;
    delete room.dataset.render;
    opener?.focus({ preventScroll: true });
  }
  room.addEventListener('close', restore);
  close.addEventListener('click', () => room.close());
  window.addEventListener('hashchange', () => { if (room.open) room.close(); });
  still.addEventListener('load', () => { get('.book-loading').hidden = true; });
  still.addEventListener('error', () => {
    if (still.hidden) return;
    get('.book-loading').hidden = false;
    get('.book-loading').textContent = t({ en: 'Picture unavailable', it: 'Immagine non disponibile' });
  });

  async function open(button) {
    if (session) return;
    opener = button;
    session = new AbortController();
    const { signal } = session;
    get('h2').textContent = t(title);
    get('.book-loading').textContent = t({ en: 'Opening the book…', it: 'Apro il libro…' });
    get('.book-loading').hidden = false;
    back.setAttribute('aria-label', t({ en: 'Previous pages', it: 'Pagine precedenti' }));
    close.setAttribute('aria-label', t({ en: 'Close book', it: 'Chiudi il libro' }));
    dots.forEach((dot,i) => dot.setAttribute('aria-label', t(spreads[i].name)));
    book = turns(show, () => playSound('pages', .75));
    show(0);
    room.showModal();
    room.dataset.render = 'waiting';
    timer = setTimeout(fallback, 900);
    let live;
    try {
      live = await world?.read(book.tick, signal);
    } catch (error) {
      console.warn('Using the painted pages', error);
    }
    if (signal.aborted || !room.open) return;
    clearTimeout(timer);
    if (!live) {
      room.dataset.render = 'still';
      fallback();
      return;
    }
    canvas.before(anchor);
    stage.append(canvas);
    canvas.tabIndex = -1;
    canvas.setAttribute('aria-hidden', 'true');
    still.hidden = get('.book-loading').hidden = true;
    room.dataset.render = 'live';
    world.resize();
  }

  back.addEventListener('click', () => book.move(-1));
  next.addEventListener('click', () => index === 2 ? book.select(0) : book.move(1));
  dots.forEach((dot,i) => dot.addEventListener('click', () => book.select(i)));
  room.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'ArrowLeft') book.move(-1);
    else if (e.key === 'ArrowRight') book.move(1);
    else if (e.key === 'Home') book.select(0);
    else if (e.key === 'End') book.select(2);
    else return;
    e.preventDefault();
  });
  stage.addEventListener('pointerdown', e => {
    if (e.button || !e.isPrimary) return;
    stage.setPointerCapture(e.pointerId);
    book.start(e.pointerId, e.clientX);
  });
  stage.addEventListener('pointermove', e => book?.drag(e.pointerId, e.clientX, stage.clientWidth));
  stage.addEventListener('pointerup', e => {
    const { left, width } = stage.getBoundingClientRect();
    book?.release(e.pointerId, e.clientX, left, width);
  });
  stage.addEventListener('lostpointercapture', e => book?.cancel(e.pointerId));
  if (world) world.onBook = () => open(canvas);
  return open;
}
