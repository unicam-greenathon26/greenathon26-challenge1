// Marks measured in metres in the exported, Y-up tabletop models.
// Each view has a pivot, azimuth, elevation and optical magnification.
export const overview = {
  key: 'all', en: 'All', it: 'Tutto', at: [0, 1.69, 0], yaw: .16, pitch: .31, zoom: 1,
};

// Interpolate the frame width and centre on one path (van Wijk & Nuij).
// A long traverse pulls back to reveal the space between the subjects.
// The normalized weights allow either end of the move to be in motion.
export function lensPath(from, to, metres, progress) {
  const close = 1 / from, far = 1 / to;
  const span = 2 * metres / 9; // full view covers nine metres
  const length = Math.acosh(1 + (span ** 2 + (close - far) ** 2) / (2 * close * far));
  const t = progress ** 2 * (3 - 2 * progress);
  if (length < 1e-6) return { zoom: from + t * (to - from), fraction: t };
  const a = from * Math.sinh((1 - t) * length);
  const b = to * Math.sinh(t * length);
  return { zoom: Math.max(1, (a + b) / Math.sinh(length)), fraction: b / (a + b) };
}

function pip(at, zoom) {
  return {
    key: 'pip', en: 'Pip', it: 'Pip', at, yaw: -.12, pitch: .19, zoom,
    parts: ['Pip', 'Bound volume', 'Bound volume.001'],
  };
}

export const views = {
  palazzo: [
    { key: 'arches', en: 'Arches', it: 'Archi', at: [-.8, 1.45, -1.32], yaw: .15, pitch: .067,
      zoom: 2.64, parts: ['Loggia', 'Loggia.001', 'Loggia.002'] },
    { key: 'butterfly', en: 'Butterfly', it: 'Farfalla', track: 'Macaone', yaw: .575, pitch: .295,
      zoom: 12.4, parts: ['Macaone'] },
    { key: 'oranges', en: 'Oranges', it: 'Arance', at: [-1.91, .854, 1.55], yaw: -.21, pitch: .23,
      zoom: 3.5, parts: ['Citrus', 'Citrus.001', 'Citrus.002', 'Citrus.003'] },
    pip([-.08, 1.12, .88], 2.83),
  ],
  duomo: [
    { key: 'bell', en: 'Bell', it: 'Campana', at: [-1.36, 3.62, .05], yaw: -.058, pitch: .08,
      zoom: 4.33, parts: ['Campanile', 'Campanile.001'] },
    { key: 'pigeons', en: 'Pigeons', it: 'Piccioni', at: [.76, .35, 1.874], yaw: -.042, pitch: .23,
      zoom: 4.05, parts: ['Piccione', 'Piccione.001'] },
    pip([-1.3, .56, 1.659], 4.78),
  ],
  santamaria: [
    { key: 'clock', en: 'Clock', it: 'Orologio', at: [0, 3.375, .263], yaw: .12, pitch: .14,
      zoom: 4.76, parts: ['Santuario'] },
    { key: 'swift', en: 'Swift', it: 'Rondone', track: 'Swift', yaw: -.16, pitch: .08,
      zoom: 5.2, parts: ['Swift', 'Swift.001'] },
    pip([1.36, .65, 1.602], 4.23),
  ],
  rocca: [
    { key: 'fountain', en: 'Fountain', it: 'Fontana', at: [-.071, .74, 1.23], yaw: -.36, pitch: .418,
      zoom: 3.35, parts: ['Fontana'] },
    { key: 'tower', en: 'Tower', it: 'Torre', at: [-2.41, 1.32, -.77], yaw: .29, pitch: .25,
      zoom: 2.42, parts: ['Stonework'] },
    pip([1.56, .57, 1.26], 4.68),
  ],
};

const signs = {
  all: 'M3 9V4h5M16 4h5v5M3 15v5h5m8 0h5v-5M8 16V9l4-3 4 3v7Z',
  arches: 'M2 5h20M2 19h20M3 19v-8a4.5 4.5 0 0 1 9 0v8m0-8a4.5 4.5 0 0 1 9 0v8M2 12h2m7 0h2m7 0h2',
  butterfly: 'M12 12C9 6 3 2 2 6c-1 3 2 7 5 7-5 3-2 10 2 7l3-5 3 5c4 3 7-4 2-7 3 0 6-4 5-7-1-4-7 0-10 6Zm0-3v7m-2-13 2 4 2-4',
  oranges: 'M11 8a6 6 0 1 1-3 11 6 6 0 0 1 3-11Zm1 1C13 4 16 3 21 3c-1 4-4 6-9 5ZM8 12l1-1m3-2-2-6',
  pip: 'M4 8 3 3l5 2a12 12 0 0 1 8 0l5-2-1 5a8.8 8.8 0 1 1-16 0ZM6 11a3 3 0 1 0 6 0 3 3 0 1 0-6 0m6 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0m0 4v1m-3-5h.1m5.9 0h.1',
  bell: 'M5 11a7 7 0 0 1 14 0c0 3 .5 4 2 6H3c1.5-2 2-3 2-6ZM12 2v2m-3 14a3 3 0 0 0 6 0M5 14h14',
  pigeons: 'M2 5l3 2a4 4 0 0 1 7 0c2 5 5 6 10 8l-3 2H9a6 6 0 0 1-5-9ZM8 8h.1M9 12c.5 2 2 2 4 2m-3 4-1 3m5-3v3',
  clock: 'M3 12a9 9 0 1 1 18 0 9 9 0 1 1-18 0Zm9-5v5l-4 3m7-3h.1',
  swift: 'M2 4Q10 6 12 12c1-3 5-6 10-7-3 4-6 6-6 9l2 6-5-3-4 3 1-6Q8 9 2 4Z',
  fountain: 'M2 16q10 10 20 0ZM7 9h10M12 9V4m-5 5q-3 0-3 4m13-4q3 0 3 4m-9-3-1 6m3-6 1 6M8 5 6 4m10 1 2-1',
  tower: 'M4 4h4v3h2V4h4v3h2V4h4v6H4Zm3 6L5 20h14l-2-10m-7 10v-4a2 2 0 0 1 4 0v4',
};

// A tap on the far side of the courtyard should take you to that very tree.
function tapped(view, part, point) {
  switch (part) {
    case 'Stonework': return point.x > 0 ? { ...view, at: [2.41, 1.32, -.77], yaw: -.29 } : view;
    case 'Piccione': return { ...view, at: [1.32, .35, 1.68], yaw: -.38, zoom: 6 };
    case 'Piccione.001': return { ...view, at: [.16, .33, 2.08], yaw: .45, zoom: 6 };
    case 'Campanile.001': return { ...view, at: [1.36, 3.62, .05], yaw: .058 };
    case 'Swift.001': return { ...view, track: 'Swift001' };
    case 'Citrus': return { ...view, at: [-1.91, .68, -.63], yaw: .65 };
    case 'Citrus.002': return { ...view, at: [1.91, .68, -.63], yaw: -.65 };
    case 'Citrus.003': return { ...view, at: [1.91, .68, 1.45], yaw: .21 };
    case 'Loggia.001': return { ...view, at: [-2.6, 1.46, .225], yaw: .91 };
    case 'Loggia.002': return { ...view, at: [2.6, 1.46, .225], yaw: -.91 };
    default: return view;
  }
}

export function detailBar(dialog, world, t, zoom, setZoom) {
  const normalLimit = zoom.max;
  let bar;

  function open() {
    const details = views[world.exhibit]?.filter(view => !view.track || world.hasPart(view.track));
    if (!details) return false;
    const targets = Object.fromEntries(details.flatMap(view =>
      view.parts.map(part => [part, view])));
    bar = document.createElement('div');
    bar.className = 'viewpoints';
    bar.setAttribute('role', 'group');
    bar.setAttribute('aria-label', t({ en: 'Look closer', it: 'Guarda da vicino' }));
    function choose(view) {
      zoom.max = view.key === 'butterfly' ? '16' : '6';
      for (const button of bar.children) {
        button.setAttribute('aria-pressed', String(button.dataset.view === view.key));
      }
      world.inspect(view, Object.keys(targets), (part, point) => choose(tapped(targets[part], part, point)));
      setZoom(view.zoom);
    }
    for (const view of [overview, ...details]) {
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.view = view.key;
      button.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${signs[view.key]}"/></svg>`;
      button.append(t(view));
      button.addEventListener('click', () => choose(view));
      bar.append(button);
    }
    dialog.querySelector('header').append(bar);
    choose(overview);
    return true;
  }

  dialog.addEventListener('keydown', event => {
    if (bar && event.key === 'Home' && event.target !== zoom) {
      event.preventDefault();
      event.stopPropagation();
      bar.firstElementChild.click();
    }
  }, true);
  return {
    open,
    close() {
      if (!bar) return;
      world.endInspection();
      bar.remove();
      bar = null;
      zoom.max = normalLimit;
    },
  };
}
