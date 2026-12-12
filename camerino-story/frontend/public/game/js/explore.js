import { readPreference, savePreference } from './preferences.js';
// Explore mode: steer a walking person down the festival street, walk up to a building, go inside
// and ask the archive. The street, the buildings and the rooms are illustrations. Everything shown
// in the side panel comes from the RAG (passages with their sources, and checked answers).
import { search, ASK_UI } from './rag.js';
import { mapPreview } from './town-map.js';
import { createStreet, SEG } from './street.js';

// The twelve streets and squares of the 2026 race, in the order given by the official rules
// (Regolamento 2026, art. 6.1). Only the ORDER is real: the straight street is schematic.
export const ROUTE = ['Piazza San Venanzio', 'Via Antinori', 'Piazza dei Costanti', 'Via Ridolfini', 'Via Roma', 'Piazza Cavour',
  'Corso Vittorio Emanuele II', 'Piazza Garibaldi', 'Via XX Settembre', 'Via Lili', 'Via Pieragostini', 'Piazza Umberto I'];
const LENGTH = ROUTE.length * SEG;
// half-width of each stretch: narrow in a "via", wider in the "corso", open in a "piazza"
const WIDTH = ROUTE.map((n) => (/^Piazza/.test(n) ? 8.6 : /^Corso/.test(n) ? 5.6 : 4.4));
const segOf = (z) => Math.max(0, Math.min(ROUTE.length - 1, Math.floor(-z / SEG)));
const halfAt = (z) => WIDTH[segOf(z)];

export const AVATARS = [
  { id: 1, color: '#D2382E', name: { en: 'Sossanta red', it: 'Rosso Sossanta' } },
  { id: 2, color: '#3F8FD0', name: { en: 'Muralto blue', it: 'Azzurro Muralto' } },
  { id: 3, color: '#2F9A62', name: { en: 'Di Mezzo green', it: 'Verde Di Mezzo' } },
  { id: 4, color: '#C9A04A', name: { en: 'Golden', it: 'Dorato' } },
];

const room = (id) => ({ small: `assets/scenes/${id}-m.webp`, large: `assets/scenes/${id}.webp`, depth: `assets/scenes/${id}-depth.png` });
const front = (name) => `assets/street/${name}.webp`;

// Places along the street, in walking order. kind: enter (a building with a room) | look (something on the street).
export const PLACES = [
  { id: 'bonfire', kind: 'look', prop: { img: front('bonfire'), x: 2.2, z: -7.2, height: 3.4, flicker: true, r: 1.7 }, stand: [0.2, -4.6],
    label: { en: 'The bonfire', it: 'Il focaraccio' }, query: 'focaraccio falò vigilia 17 maggio Offerta dei Ceri',
    ask: [{ en: 'What is the focaraccio?', it: 'Che cos’è il focaraccio?' }, { en: 'What is the Offering of the Candles?', it: 'Che cos’è l’Offerta dei Ceri?' }] },
  { id: 'basilica', kind: 'enter', building: { img: front('basilica'), side: -1, seg: 0, width: 10.5, depth: 8, bodyHeight: 0.6, wall: 0xc98a5e }, room: room('room_basilica'),
    label: { en: 'Basilica of San Venanzio', it: 'Basilica di San Venanzio' }, query: 'Basilica di San Venanzio Martire',
    ask: [{ en: 'What do the sources say about the Basilica of San Venanzio?', it: 'Cosa dicono le fonti sulla Basilica di San Venanzio?' },
          { en: 'What happens at the Basilica of San Venanzio on the evening of 17 May?', it: 'Cosa succede alla Basilica di San Venanzio la sera del 17 maggio?' }] },
  { id: 'banners', kind: 'look', stand: [2.6, -33.5], face: Math.PI, pin: [0, 6.6, -37],
    label: { en: 'The three banners', it: 'I tre stendardi' }, query: 'tre Terzieri Sossanta Muralto Di Mezzo colori',
    ask: [{ en: 'What are the three Terzieri and their colours?', it: 'Quali sono i tre Terzieri e i loro colori?' }, { en: 'How does a Terziere win the Palio?', it: 'Come fa un Terziere a vincere il Palio?' }] },
  { id: 'forge', kind: 'enter', building: { img: front('forge'), side: 1, seg: 3, width: 6.6, depth: 5, wall: 0xe2c79a }, room: room('room_forge'),
    label: { en: 'The blacksmith’s forge', it: 'La fucina del fabbro' }, query: 'spada 2026 Stefano Bellesi maestro fabbro forgiata',
    ask: [{ en: 'Who forged the 2026 sword?', it: 'Chi ha forgiato la spada del 2026?' }, { en: 'How heavy and how long is the 2026 sword?', it: 'Quanto pesa e quanto è lunga la spada del 2026?' }] },
  { id: 'race', kind: 'look', stand: [0, -55], face: Math.PI, pin: [0, 3.2, -58],
    label: { en: 'The race', it: 'La corsa' }, query: 'Corsa alla Spada percorso atleti Terzieri piazza San Venanzio',
    ask: [{ en: 'How long is the race and where does it start?', it: 'Quanto è lunga la corsa e da dove parte?' }, { en: 'Which streets does the 2026 race follow?', it: 'Quali strade segue la corsa del 2026?' }] },
  { id: 'palazzo', kind: 'enter', building: { img: front('palazzo'), side: 1, seg: 5, width: 11.4, depth: 8, wall: 0xe6d2a8 }, room: room('room_palazzo'),
    label: { en: 'Palazzo Ducale', it: 'Palazzo Ducale' }, query: 'Palazzo Ducale Palazzo Da Varano',
    ask: [{ en: 'Who lived in the Palazzo Ducale of Camerino?', it: 'Chi viveva nel Palazzo Ducale di Camerino?' },
          { en: 'What do the sources say about the courtyard of the Palazzo Ducale?', it: 'Cosa dicono le fonti sul cortile del Palazzo Ducale?' }] },
  { id: 'procession', kind: 'look', stand: [0, -82], face: Math.PI, pin: [0, 3.2, -85],
    label: { en: 'The Sunday procession', it: 'Il corteo della domenica' }, query: 'corteo Giulio Cesare da Varano Giovanna Malatesta figuranti',
    ask: [{ en: 'Who are the Lord and Lady in the Sunday procession?', it: 'Chi sono il Signore e la Signora nel corteo della domenica?' },
          { en: 'How many people take part in the Sunday procession?', it: 'Quante persone partecipano al corteo della domenica?' }] },
  { id: 'santamaria', kind: 'enter', building: { img: front('santamaria'), side: -1, seg: 10, width: 7.6, depth: 7, wall: 0xe9d8b4 }, room: room('room_santamaria'),
    label: { en: 'Santa Maria in Via', it: 'Santa Maria in Via' }, query: 'Santuario di Santa Maria in Via',
    ask: [{ en: 'What is the Sanctuary of Santa Maria in Via?', it: 'Che cos’è il Santuario di Santa Maria in Via?' },
          { en: 'What do the sources say about the icon of Santa Maria in Via?', it: 'Cosa dicono le fonti sull’icona di Santa Maria in Via?' }] },
  { id: 'sword', kind: 'look', prop: { img: front('sword'), x: 0, z: -(LENGTH - 5), height: 5.2, r: 2.1 }, stand: [0.4, -(LENGTH - 9.5)], face: Math.PI,
    label: { en: 'The sword', it: 'La spada' }, query: 'spada premio 2026 corona ducale',
    ask: [{ en: 'What does the 2026 sword look like?', it: 'Com’è fatta la spada del 2026?' }, { en: 'Who won the Sword and the Palio in 2026?', it: 'Chi ha vinto la Spada e il Palio nel 2026?' }] },
  { id: 'rocca', kind: 'enter', building: { img: front('rocca'), cap: true, z: -(LENGTH + 3.5), width: 13.5, depth: 8, wall: 0xc9764a }, room: room('room_rocca'),
    label: { en: 'Rocca Borgesca', it: 'Rocca Borgesca' }, query: 'Rocca Borgesca',
    ask: [{ en: 'What is the Rocca Borgesca?', it: 'Che cos’è la Rocca Borgesca?' }, { en: 'Do the drawings of the Rocca Borgesca show how it looks today?', it: 'I disegni della Rocca Borgesca mostrano com’è oggi?' }] },
];
// where each building sits, where the person stands, which way they face, and where the marker floats
for (const p of PLACES) {
  const b = p.building;
  if (b && !b.cap) {
    b.z = -(b.seg * SEG) - 0.4 - b.width / 2;                 // at the start of its stretch; a house may fill the rest
    b.half = WIDTH[b.seg];
    p.stand = [b.side * (b.half - 1.5), b.z];
    p.face = b.side < 0 ? -Math.PI / 2 : Math.PI / 2;
    p.pin = [b.side * (b.half - 0.2), 3.8, b.z];
  } else if (b) {
    p.stand = [0, b.z + 2.6]; p.face = Math.PI; p.pin = [0, 4.2, b.z + 0.4];
  } else if (p.prop) {
    p.face = p.face ?? Math.atan2(p.prop.x - p.stand[0], p.prop.z - p.stand[1]);
    p.pin = [p.prop.x, p.prop.height + 0.6, p.prop.z];
  }
}
const GENERAL = { kind: 'ask', label: { en: 'Ask the archive', it: 'Chiedi all’archivio' },
  ask: [{ en: 'Who won the Sword and the Palio in 2026?', it: 'Chi ha vinto la Spada e il Palio nel 2026?' },
        { en: 'When was the Corsa alla Spada e Palio founded?', it: 'Quando è nata la Corsa alla Spada e Palio?' },
        { en: 'Is the statue of Sixtus V standing or seated?', it: 'La statua di Sisto V è in piedi o seduta?' }] };

// ---- everything else on the street ---------------------------------------------------------------
// twelve different fronts; natural width of each (a tower is narrow, a loggia or a garden wall is wide)
const DESIGNS = [['house1', 6.2], ['house4', 6.6], ['house6', 4.3], ['house2', 6.0], ['house9', 5.8], ['house7', 8.6], ['house5', 5.6], ['house12', 6.8],
  ['house3', 4.8], ['house10', 5.8], ['house8', 8.0], ['house11', 4.4]];
const SAFE = ['house1', 'house4', 'house2', 'house5', 'house3', 'house7', 'house6'];      // designs known to exist, borrowed if a picture is missing
const TINTS = [0xffffff, 0xfff0dc, 0xeaf0f7, 0xfde6de, 0xedf3e3, 0xf4ead8];
const WALLS = [0xdccaa6, 0xe3b98a, 0xd9a48a, 0xc8c0b2, 0xe8d9b5, 0xd4b68c];

// ordinary buildings fill both sides of every stretch around the named ones, never the same two in a row
function houses() {
  let seed = 23; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const out = [];
  let pick = 0;
  for (const side of [-1, 1]) {
    pick += 5;
    for (let seg = 0; seg < ROUTE.length; seg++) {
      const mark = PLACES.map((p) => p.building).find((b) => b && !b.cap && b.side === side && b.seg === seg);
      let cursor = -(seg * SEG) - (mark ? 0.4 + mark.width + 0.3 : 0.15);
      const stop = -((seg + 1) * SEG) + 0.15;
      while (cursor - stop >= 4.2) {
        const [name, natural] = DESIGNS[pick++ % DESIGNS.length];
        let w = Math.min(natural * (0.92 + rnd() * 0.16), cursor - stop);
        if (cursor - stop - w < 4.2) w = Math.min(cursor - stop, natural * 1.25);          // widen a little rather than leave a sliver
        out.push({ img: front(name), fallback: front(SAFE[pick % SAFE.length]), side, z: cursor - w / 2, half: WIDTH[seg], width: w, depth: 5 + rnd() * 2, flip: rnd() < 0.4,
          stretch: 0.92 + rnd() * 0.2, tint: TINTS[Math.floor(rnd() * TINTS.length)], wall: WALLS[Math.floor(rnd() * WALLS.length)],
          setback: rnd() * 0.25, open: name === 'house8' });
        cursor -= w + 0.05;
      }
    }
  }
  // where a square narrows into a street, the end walls that face you get a front of their own
  const CORNERS = ['house6', 'house11', 'house3', 'house9'];
  let c = 0;
  for (let i = 0; i < ROUTE.length - 1; i++) {
    const a = WIDTH[i], b = WIDTH[i + 1];
    if (a === b) continue;
    const narrow = Math.min(a, b), wide = Math.max(a, b), along = a > b ? 1 : -1;
    for (const side of [-1, 1]) {
      out.push({ img: front(CORNERS[c++ % CORNERS.length]), fallback: front(SAFE[c % SAFE.length]), along, side, x: side * (narrow + 0.35 + (wide - narrow) / 2), z: -((i + 1) * SEG) + along * 0.08,
        width: wide - narrow, open: true, tint: TINTS[c % TINTS.length], stretch: 1 });
    }
  }
  return out;
}

// things standing in the street and the squares (they always face the camera, and you walk around them)
const EXTRAS = [
  { img: front('fountain'), x: 0, z: -30, height: 3.4, r: 2.0 },          // Piazza dei Costanti
  { img: front('fountain'), x: 0, z: -90, height: 3.4, r: 2.0 },          // Piazza Garibaldi
  { img: front('stall'), x: -5.6, z: -63.5, height: 3.0, r: 1.5 },        // market in Piazza Cavour
  { img: front('stall'), x: -5.2, z: -69, height: 3.0, r: 1.5 },
  { img: front('barrels'), x: -6.2, z: -3.5, height: 2.1, r: 1.2 },
  { img: front('barrels'), x: 6.0, z: -136.5, height: 2.1, r: 1.2 },
  { img: front('stall'), x: -6.2, z: -137, height: 3.0, r: 1.5 },
  { img: front('cypress'), x: -3.5, z: -19, height: 4.4, r: 0.6 },
  { img: front('cypress'), x: 3.5, z: -52.5, height: 4.4, r: 0.6 },
  { img: front('cypress'), x: 6.6, z: -26, height: 4.4, r: 0.6 },
  { img: front('cypress'), x: -6.6, z: -94, height: 4.4, r: 0.6 },
  { img: front('cypress'), x: -3.5, z: -103, height: 4.4, r: 0.6 },
  { img: front('cypress'), x: 3.5, z: -115, height: 4.4, r: 0.6 },
  { img: front('barrels'), x: 3.4, z: -21.5, height: 2.1, r: 1.1 },
  { img: front('barrels'), x: -4.6, z: -78, height: 2.1, r: 1.1 },
];
const SQUARES = ROUTE.map((n, i) => (/^Piazza/.test(n) ? { z0: -(i * SEG), z1: -((i + 1) * SEG), half: WIDTH[i] } : null)).filter(Boolean);

// Each third of the route flies one Terziere's colours: Sossanta by the basilica, Di Mezzo in the centre,
// Muralto on the far side (as the organizers describe the three districts). One rope shows all three.
const RED = [0xc8372d, 0xffffff], GREEN = [0x2f8f5b, 0x2a2422], BLUE = [0x4f9bd4, 0xffffff];
const bannerAt = (z) => (Math.abs(z + 37) < 1 ? [RED, BLUE, GREEN] : z > -LENGTH / 3 ? [RED] : z > -(LENGTH * 2) / 3 ? [GREEN] : [BLUE]);

const TXT = {
  explore: { en: 'Walk the street', it: 'Cammina per la via' },
  exploreTown: { en: 'Walk the town', it: 'Esplora la città' },
  hintKeysRoute: { en: '↑ or W to walk the route, ↓ to go back, Shift to run, ← → to look around. Enter at a marker.', it: '↑ o W per camminare, ↓ per tornare indietro, Maiusc per correre, ← → per guardarti intorno. Invio a un segnaposto.' },
  hintTouchRoute: { en: 'Push the round pad up to walk the route, down to go back. Tap a marker to walk there.', it: 'Spingi il cerchio in su per camminare, in giù per tornare indietro. Tocca un segnaposto per andarci.' },
  realTown: { en: 'Map data © OpenStreetMap contributors', it: 'Dati della mappa © OpenStreetMap contributors' },
  townNote: { en: 'This stop follows a map of Camerino. The buildings and festival scenes are illustrated.', it: 'Questa tappa segue la mappa di Camerino. Gli edifici e le scene della festa sono illustrati.' },
  photoBasis: { en: 'Reference photo from the festival organizers', it: 'Foto di riferimento degli organizzatori' },
  photoReal: { en: 'Real photo (organizers)', it: 'Foto reale (organizzatori)' },
  model: { en: 'See model', it: 'Vedi modello' },
  modelShort: { en: 'Model', it: 'Modello' },
  returnRoute: { en: 'Back to the route', it: 'Torna al percorso' },
  modelTitle: { en: 'Camerino in miniature', it: 'Camerino in miniatura' },
  readCity: { en: 'City guide in Italian', it: 'Guida del Comune' },
  landmark: { en: 'A storybook model inspired by the landmark. The archive passages below describe the real place.', it: 'Un modellino ispirato al monumento. I brani dell’archivio qui sotto descrivono il luogo reale.' },
  modelControl: { en: '3D model. Drag or use the arrow keys to rotate.', it: 'Modello 3D. Trascina o usa le frecce per ruotare.' },
  illustratedRoom: { en: 'An artist’s view of the interior. Compare it with the festival photograph below.', it: 'Una versione artistica dell’interno. Confrontala con la fotografia della festa qui sotto.' },
  drawnRoom: { en: 'An artist’s view of the interior. The passages below come from the archive.', it: 'Una versione artistica dell’interno. I brani qui sotto provengono dall’archivio.' },
  pickTitle: { en: 'Choose your colours', it: 'Scegli i tuoi colori' },
  pickNote: { en: 'You can change them at any time.', it: 'Puoi cambiarli in ogni momento.' },
  back: { en: 'Story', it: 'Racconto' },
  controls: { en: 'How to walk', it: 'Come muoversi' },
  tip: { en: '↑ ↓  Walk   ·   Shift  Run', it: '↑ ↓  Cammina   ·   Maiusc  Corri' },
  change: { en: 'Colours', it: 'Colori' },
  askAny: { en: 'Ask the archive', it: 'Chiedi all’archivio' },
  prev: { en: 'Walk to the previous place', it: 'Vai al luogo precedente' },
  next: { en: 'Walk to the next place', it: 'Vai al luogo successivo' },
  enter: { en: 'Go inside', it: 'Entra' },
  enterShort: { en: 'Go in', it: 'Entra' },
  lookShort: { en: 'Look', it: 'Apri' },
  look: { en: 'Look closer', it: 'Guarda da vicino' },
  leave: { en: 'Go back outside', it: 'Torna fuori' },
  close: { en: 'Close', it: 'Chiudi' },
  hintKeys: { en: 'Arrow keys or W A S D to walk, Shift to run. Walk up to a marker and press Enter.', it: 'Frecce o W A S D per camminare, Maiusc per correre. Avvicinati a un segnaposto e premi Invio.' },
  hintTouch: { en: 'Drag the round pad to walk. Tap a marker to walk there.', it: 'Trascina il cerchio per camminare. Tocca un segnaposto per andarci.' },
  stick: { en: 'Walking pad', it: 'Comando per camminare' },
  schematic: { en: 'Illustrated street. Only the order of the streets is real (2026 race rules).', it: 'Via illustrata. Solo l’ordine delle strade è reale (regolamento 2026).' },
  illustrated: { en: 'Illustrated scene. The information below comes from the archive.', it: 'Scena illustrata. Le informazioni qui sotto vengono dall’archivio.' },
  fromArchive: { en: 'What the archive holds', it: 'Cosa conserva l’archivio' },
  relevance: { en: 'These passages were chosen for relevance; that is not a reliability check. Ask a question to get a checked answer.', it: 'Questi passaggi sono scelti per pertinenza: non è un controllo di affidabilità. Fai una domanda per avere una risposta controllata.' },
  searching: { en: 'Searching the archive…', it: 'Cerco nell’archivio…' },
  nothing: { en: 'The archive returned no passage for this place.', it: 'L’archivio non ha restituito passaggi per questo luogo.' },
  offline: { en: 'The archive cannot be reached right now, so there is nothing to show for this place.', it: 'In questo momento l’archivio non è raggiungibile: non c’è nulla da mostrare per questo luogo.' },
  questions: { en: 'Ask about this place', it: 'Chiedi di questo luogo' },
  questionsAny: { en: 'Ask anything about Camerino and the festival', it: 'Chiedi quello che vuoi su Camerino e la festa' },
  fly: { en: 'Fly over Camerino', it: 'Sorvola Camerino' },
  chooseStop: { en: 'Choose a stop', it: 'Scegli una tappa' },
  youAreHere: { en: 'You are here', it: 'Sei qui' },
  places: { en: 'Places on the street', it: 'Luoghi lungo la via' },
  loading: { en: 'Setting the scene…', it: 'Preparo la scena…' },
};
const ICON = {
  model: '<path d="M12 2 3 7v10l9 5 9-5V7L12 2zM3 7l9 5 9-5M12 12v10"/>',
  enter: '<path d="M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16M4 21h16M14 12h.01"/>',
  look: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
};
// ---- the real town: the same places at their real positions, each with the real photo it rests on ----
const INFO = Object.fromEntries(PLACES.map((p) => [p.id, p]));
const photo = (name) => `assets/photos/${name}.jpg`;
const TOWN_PLACES = [
  { id: 'basilica', kind: 'enter', mark: 'basilica', photo: photo('basilica-san-venanzio'), room: { ...room('room_basilica_real'), interior: true }, roomPhoto: photo('basilica-interno'), drawn: true },
  { id: 'bonfire', kind: 'look', at: 24, photo: photo('falo-2026'), drawn: true },
  { id: 'banners', kind: 'look', street: 'Piazza dei Costanti', photo: photo('palio') },
  { id: 'race', kind: 'look', street: 'Via Roma', photo: photo('corsa-mathias-zagaglia') },
  { id: 'palazzo', kind: 'model', room: { model: 'palazzo', reference: 'palazzo-ducale' }, street: 'Piazza Cavour', offset: 37.65, sight: true },
  { id: 'duomo', kind: 'model', room: { model: 'duomo', reference: 'piazza-cavour' }, street: 'Piazza Cavour', offset: 43.9, sight: true,
    label: { en: 'Camerino Cathedral', it: 'Duomo di Camerino' }, query: 'Cattedrale Santa Maria Annunziata Piazza Cavour Duomo Camerino',
    ask: [{ en: 'When was Camerino Cathedral rebuilt?', it: 'Quando è stato ricostruito il Duomo di Camerino?' },
          { en: 'Which buildings face Piazza Cavour?', it: 'Quali edifici si affacciano su Piazza Cavour?' }] },
  { id: 'procession', kind: 'look', street: 'Corso Vittorio Emanuele II', photo: photo('signori-di-camerino') },
  { id: 'santamaria', kind: 'model', room: { model: 'santamaria', reference: 'santuario-di-santa-maria-in-via' }, mark: 'santamaria', back: 35, sight: true },
  { id: 'sword', kind: 'look', back: 14, photo: photo('vincitore-2026'), drawn: true },
  { id: 'rocca', kind: 'model', room: { model: 'rocca', reference: 'rocca-borgesca' }, mark: 'rocca', back: 0, photo: photo('rocca-borgesca-podium') },
];
const WALK_MODE = new URLSearchParams(location.search).get('walk') === 'street' ? 'street' : 'town';   // ?walk=street opens the earlier invented street

export function initExplore({ world, t, esc, runAsk, goTo, paintScene, isPaused, openFlight }) {
  const touch = matchMedia('(pointer: coarse)').matches;
  const narrow = () => matchMedia('(max-aspect-ratio: 1/1), (max-width: 700px) and (min-height: 500px)').matches;
  let panelOpener = null, visit = 0, loading = null;
  let drv = null, on = false, busy = false, panelFor = null, inRoom = false, near = null, sky = -1;
  let avatarId = AVATARS.find((a) => a.id === Number(readPreference('avatar')))?.id || 0;

  const root = document.createElement('div');
  root.className = 'xp'; root.hidden = true;
  root.innerHTML = `
    <nav class="xp-pins"></nav>
    <div class="xp-top">
      <button type="button" class="btn xp-exit"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg><span></span></button>
      <button type="button" class="btn xp-who"><i class="swatch"></i><span></span></button>
      <button type="button" class="btn xp-any"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5h14v10H9l-4 4z"/></svg><span></span></button>
      <button type="button" class="btn xp-motion"></button>
      <button type="button" class="btn xp-sound"></button>
      <button type="button" class="btn xp-help" aria-controls="walk-hint" aria-expanded="false">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.3 9a2.8 2.8 0 1 1 4.2 2.5c-1 .6-1.5 1-1.5 2M12 16.8h.01"/></svg>
        <span></span>
      </button>
    </div>
    <p class="xp-hint" id="walk-hint" hidden></p>
    <span class="xp-tip" aria-hidden="true"></span>
    <p class="xp-about" role="note"></p>
    <div class="xp-stick" role="img"><i></i></div>
    <div class="xp-hud" role="group">
      <button type="button" class="pager-btn prev xp-prev"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>
      <button type="button" class="xp-place" aria-haspopup="dialog">
        <span aria-live="polite"><span class="xp-where"></span><strong class="xp-label"></strong></span>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5 9 3l6 2.5L21 3v15.5L15 21l-6-2.5L3 21zM9 3v15.5M15 5.5V21"/></svg>
        <span class="vh"></span>
      </button>
      <button type="button" class="btn primary xp-act" hidden></button>
      <button type="button" class="pager-btn prev xp-next"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>
    </div>
    <aside class="xp-panel card" hidden aria-labelledby="xp-title"></aside>
    <div class="veil" aria-hidden="true"><span></span></div>`;
  document.body.appendChild(root);
  const pick = document.createElement('dialog');
  pick.className = 'sheet xp-pick';
  pick.setAttribute('aria-labelledby', 'xp-pick-title');
  const stops = document.createElement('dialog');
  stops.className = 'sheet xp-stops';
  stops.setAttribute('aria-labelledby', 'xp-stops-title');
  document.body.append(pick, stops);

  const $ = (s) => root.querySelector(s);
  const pinsEl = $('.xp-pins'), panel = $('.xp-panel'), veil = $('.veil'), stick = $('.xp-stick');
  const wait = (ms) => new Promise((r) => setTimeout(r, isPaused() ? 0 : ms));
  const avatar = () => AVATARS.find((a) => a.id === avatarId) || AVATARS[0];
  const places = () => (drv ? drv.places : []);

  // ------------------------------------------------------------------ the two stages you can walk on
  function streetDriver() {
    const marks = PLACES.filter((p) => p.building).map((p) => p.building);
    const props = [...PLACES.filter((p) => p.prop).map((p) => p.prop), ...EXTRAS];
    const street = createStreet({ renderer: world.renderer, canvas: world.renderer.domElement, isPaused, route: ROUTE,
      buildings: [...marks, ...houses()], props, halfAt, squares: SQUARES, bannerAt });
    return {
      places: PLACES, ready: street.ready,
      reset() { street.place(0, -1.5, Math.PI); street.setOffset(0, 0); },
      show(yes) { world.override = yes ? street.update : null; },
      nearest() { let best = null, bd = 3.3; for (const p of PLACES) { const d = Math.hypot(p.stand[0] - street.x, p.stand[1] - street.z); if (d < bd) { bd = d; best = p; } } return best; },
      where() { return { name: ROUTE[street.segment], index: street.segment, count: ROUTE.length }; },
      pin(p) { return Math.abs(p.pin[2] - street.z) > 30 ? null : street.project(p.pin[0], p.pin[1], p.pin[2]); },
      pos(p) { return -p.stand[1]; }, here() { return -street.z; }, step: 1.2,
      goTo(p) { return street.walkTo(p.stand[0], p.stand[1], p.face); },
      jump(p) { street.place(...p.stand, p.face); },
      stop: street.stop,
      setInput(x, y, run) { street.setInput(x, y, run); }, setOffset(ox, oy) { street.setOffset(ox, oy); }, setTint(c) { street.setTint(c); },
      skyIndex() { return street.segment < 4 ? 0 : street.segment < 10 ? 3 : 4; }, setSky(hex) { street.setSky(hex); },
    };
  }

  async function townDriver() {
    const { createTown } = await import('./town.js');
    const town = await createTown({ renderer: world.renderer, canvas: world.renderer.domElement, isPaused,
      bannerAt: (f) => (f < 1 / 3 ? [RED] : f < 2 / 3 ? [GREEN] : [BLUE]),
      fronts: [{ place: 'basilica', img: front('basilica_real'), width: 26, min: 22 }],       // the real portico is about this wide
      props: [{ id: 'bonfire', img: front('bonfire_real'), at: 24, side: 4.5, height: 3 }, { id: 'sword', img: front('sword_real'), at: -12, side: 3.6, height: 4.8 }] });
    const list = TOWN_PLACES.map((m) => {
      const span = m.street && town.streets.find((x) => x.name === m.street);
      const alongStreet = span && span.from + (m.offset ?? (span.to - span.from)/2);
      const at = m.at ?? alongStreet ?? (m.back != null ? town.length - m.back : town.along(m.mark));
      // Place miniature and performance buttons just ahead of the stop,
      // including when the referenced monument is beyond the walk itself.
      const here = town.pointAt(at);
      const spot = m.kind === 'model' && !m.sight ? null : town.spots[m.mark || m.id];
      const pin = spot ? [spot.x, spot.y, spot.z] : [
        here.x + 3.4*Math.sin(here.yaw), m.kind === 'model' ? 4.18 : 3.32, here.z + 3.4*Math.cos(here.yaw),
      ];
      return { ...INFO[m.id], ...m, building: null, prop: null, at, pin };
    }).sort((a, b) => a.at - b.at);
    return {
      town: true, places: list, ready: town.ready, setDock: town.setDock,
      reset() { town.place(0); town.setOffset(0, 0); },
      show(yes) { world.override = yes ? town.update : null; },
      nearest() { let best = null, bd = 9; for (const p of list) { const d = Math.abs(p.at - town.s); if (d < bd) { bd = d; best = p; } } return best; },
      where() { return town.where(); },
      pin(p) { return Math.abs(p.at - town.s) > 62 ? null : town.project(p.pin[0], p.pin[1], p.pin[2]); },
      pos(p) { return p.at; }, here() { return town.s; }, step: 3,  // less than half the distance between the square's two stops
      async goTo(p) { if (await town.walkTo(p.at) && p.sight) this.focus(p); },
      map() { return town.map(list.map((p) => p.at)); },
      jump(p) {
        town.place(p.at);
        if (p.sight || p.at === 0 || p.id === 'bonfire' || p.id === 'banners') this.focus(p);
        else this.focus(null);
      },
      stop: town.stop,
      setInput(x, y, run) { town.setInput(x, y, run); }, setOffset(ox, oy) { town.setOffset(ox, oy); }, setTint(c) { town.setTint(c); },
      skyIndex() { const f = town.s / town.length; return f < 0.34 ? 0 : f < 0.85 ? 3 : 4; },
      focus(p) { if (p && p.pin) town.lookAt(p.pin[0], p.pin[2]); else town.lookAt(null); },
    };
  }

  function relabel() {
    if (on) {
      sky = -1;
      world.renderer.domElement.setAttribute('aria-label', t(WALK_MODE === 'town' ? TXT.exploreTown : TXT.explore));
    }
    for (const [name, text] of [['exit', TXT.back], ['who', TXT.change], ['any', TXT.askAny], ['help', TXT.controls]]) {
      const button = $('.xp-' + name);
      button.querySelector('span').textContent = t(text);
      button.setAttribute('aria-label', t(text));
      button.title = t(text);
    }
    $('.xp-tip').textContent = t(TXT.tip);
    const real = WALK_MODE === 'town';
    $('.xp-hint').textContent = t(touch ? (real ? TXT.hintTouchRoute : TXT.hintTouch) : (real ? TXT.hintKeysRoute : TXT.hintKeys));
    $('.xp-about').innerHTML = real
      ? `<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">${esc(t(TXT.realTown))}</a>`
      : esc(t(TXT.schematic));
    $('.xp-place .vh').textContent = t(TXT.chooseStop);
    $('.xp-place').title = t(TXT.chooseStop);
    $('.xp-prev').setAttribute('aria-label', t(TXT.prev));
    $('.xp-next').setAttribute('aria-label', t(TXT.next));
    stick.setAttribute('aria-label', t(TXT.stick));
    veil.firstElementChild.textContent = t(TXT.loading);
    pinsEl.setAttribute('aria-label', t(TXT.places));
    pinsEl.innerHTML = places().map((p, i) => `<button type="button" class="pin pin-${p.kind}" data-place="${i}" aria-label="${esc(t(p.label))}"><i><svg viewBox="0 0 24 24" aria-hidden="true">${ICON[p.kind]}</svg></i><span>${esc(t(p.label))}</span></button>`).join('');
    pick.innerHTML = `<div class="sheet-head"><h2 id="xp-pick-title">${esc(t(TXT.pickTitle))}</h2>
      <button class="sheet-close" type="button" aria-label="${esc(t({en:'Close', it:'Chiudi'}))}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>
      <div class="sheet-body"><div class="avatars">${AVATARS.map((a) => `<button type="button" class="avatar-choice" data-avatar="${a.id}" style="--accent:${a.color}" aria-pressed="${a.id === avatarId}"><img src="assets/stage/guide-${a.id}.webp" width="270" height="400" loading="lazy" alt=""><span>${esc(t(a.name))}</span></button>`).join('')}</div>
      <p class="fine">${esc(t(TXT.pickNote))}</p></div>`;
    hud(true);
    if (panelFor) openPanel(panelFor);
  }

  // ------------------------------------------------------------------ HUD, markers, sky
  let lastHud = '', pins = [];
  function hud(force) {
    if (!drv) return;
    const w = drv.where();
    const key = `${w.index}|${near?.id}|${!!panelFor}|${document.documentElement.lang}`;
    if (key === lastHud && !force) return;
    lastHud = key;
    $('.xp-where').textContent = near ? w.name : `${w.index + 1} / ${w.count}`;
    $('.xp-label').textContent = near ? t(near.label) : w.name;
    const act = $('.xp-act');
    act.hidden = !near || !!panelFor;
    if (near) {
      const title = t(TXT[near.kind]);
      act.setAttribute('aria-label', title);
      act.innerHTML = `<span>${esc(title)}</span><span>${esc(t(TXT[near.kind + 'Short'] || TXT[near.kind]))}</span>`;
    }
    $('.xp-prev').disabled = !prevPlace();
    $('.xp-next').disabled = !nextPlace();
    $('.xp-hud').setAttribute('aria-label', t(TXT.places));
    root.style.setProperty('--accent', avatar().color);
    [...pinsEl.children].forEach((b, i) => b.classList.toggle('is-here', places()[i] === near));
    measurePins();
  }

  function measurePins() {
    // Read sizes together only when the label, font or viewport changes.
    const dock = $('.xp-hud').getBoundingClientRect();
    drv?.setDock?.(dock.height ? window.innerHeight - dock.top : 0);
    pins = [...pinsEl.children].map((button, i) => ({
      button, place: places()[i], half: button.offsetWidth / 2,
    }));
  }
  document.fonts.ready.then(measurePins);

  function positionPins() {
    const visible = [];
    const here = drv.here(), gap = 9;
    const top = window.innerHeight < 560 ? 87 : 110;
    const bottom = window.innerHeight - (touch ? 184 : 119);
    // Favour nearer stops when a bend or a long street aligns two labels.
    pins.sort((a, b) => Math.abs(drv.pos(a.place) - here) - Math.abs(drv.pos(b.place) - here));
    for (const { button, place, half } of pins) {
      const spot = !panelFor && drv.pin(place);
      let show = spot?.visible && spot.y >= top && spot.y <= bottom;
      if (show) {
        const x = Math.min(window.innerWidth - half - gap, Math.max(half + gap, spot.x));
        const y = spot.y;
        show = Math.abs(x - spot.x) < half &&
          !visible.some((p) => Math.abs(y - p.y) < 62 && Math.abs(x - p.x) < half + p.half + gap);
        if (show) {
          visible.push({ x, y, half });
          button.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
        }
      }
      button.style.visibility = show ? 'visible' : 'hidden';
    }
  }

  function eachFrame() {
    if (!on || inRoom || !drv) return;
    const best = drv.nearest();
    if (best !== near) { near = best; hud(true); } else hud(false);
    const k = drv.skyIndex();
    if (k !== sky) {
      sky = k;
      const shade = paintScene(k);
      drv.setSky?.(shade);
    }
    positionPins();
  }

  function chooseStop() {
    if (busy || !drv) return;
    stopMoving();
    stops.innerHTML = `
      <div class="sheet-head"><h2 id="xp-stops-title">${esc(t(TXT.chooseStop))}</h2>
        <button class="sheet-close" type="button" aria-label="${esc(t(TXT.close))}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
      </div>
      <div class="sheet-body">
        ${drv.map ? `<div class="xp-plan">${drv.map()}
          <span>${esc(t(TXT.youAreHere))}</span>
          <button type="button" class="xp-film" aria-haspopup="dialog">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5 19 12 7 19.5Z"/></svg>
            ${esc(t(TXT.fly))} · 0:30
          </button>
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">${esc(t(TXT.realTown))}</a>
          <details class="xp-terrain">
            <summary>${esc(t({ en: 'Illustrated slopes · Credits', it: 'Rilievo illustrato · Crediti' }))}</summary>
            ${esc(t({ en: 'We softened the hills and levelled the squares for the walk.',
              it: 'Per la passeggiata abbiamo addolcito le pendenze e spianato le piazze.' }))}
            <p lang="en">Model produced using <a href="https://registry.opendata.aws/copernicus-dem/" target="_blank"
              rel="noopener">Copernicus WorldDEM-30</a> © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH
              2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.</p>
          </details>
        </div>` : ''}
        <ol>${places().map((p, i) => `<li><button type="button" data-jump="${i}" aria-current="${p === near ? 'location' : 'false'}">
          <span>${i + 1}</span> ${esc(t(p.label))}
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>
        </button></li>`).join('')}</ol>
      </div>`;
    if (drv.map) mapPreview(stops);
    stops.showModal();
    stops.querySelector('[aria-current="location"]')?.focus({ preventScroll: true });
  }
  stops.addEventListener('click', (e) => {
    if (e.target === stops || e.target.closest('.sheet-close')) return stops.close();
    if (e.target.closest('.xp-film')) {
      stops.close();
      return openFlight($('.xp-place'));
    }
    const jump = e.target.closest('[data-jump]');
    if (!jump) return;
    stops.close();
    jumpTo(places()[Number(jump.dataset.jump)]);
  });

  async function jumpTo(place) {
    if (!place || busy) return;
    stopMoving();
    const id = visit;
    busy = true;
    veil.classList.add('on');
    await wait(230);
    if (id !== visit) return;
    drv.jump(place);
    await wait(120);
    if (id !== visit) return;
    veil.classList.remove('on');
    busy = false;
    world.renderer.domElement.focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ walking by itself
  async function walkTo(p) {
    if (busy || !p) return;
    if (panelFor) await closePanel();
    await drv.goTo(p);
  }
  const order = () => places().slice().sort((a, b) => drv.pos(a) - drv.pos(b));
  const nextPlace = () => order().find((p) => drv.pos(p) > drv.here() + drv.step && p !== near);
  const prevPlace = () => order().reverse().find((p) => drv.pos(p) < drv.here() - drv.step && p !== near);

  // ------------------------------------------------------------------ going inside / looking closer
  async function act() {
    const id = visit;
    const p = near;
    if (busy || panelFor || !p) return;
    busy = true;
    stopMoving();
    if (p.kind === 'enter' || p.kind === 'model') {
      veil.classList.add('on', 'loading'); await wait(260);
      if (id !== visit) return;
      try {
        await world.showRoom(p.room);
        if (id !== visit) return;
        drv.show(false); inRoom = true;
        root.classList.add('in-room');
      } catch (err) {
        if (id !== visit) return;
        console.warn('Room picture failed to load.', err);
        world.closeRoom();
      }
    }
    panelFor = p; frame(); openPanel(p);
    if (!inRoom) drv.focus?.(p);                              // turn to face the place you are looking at
    veil.classList.remove('on', 'loading');
    busy = false;
  }

  // slide the picture away from the panel: it sits on the right on wide screens, at the bottom on phones
  function frame() {
    const ox = panelFor && !narrow() ? 0.19 : 0, oy = panelFor && narrow() ? 0.316 : 0;
    if (!inRoom) drv.setOffset(ox, oy);
  }

  function openPanel(p) {
    const exhibit = inRoom && p.kind === 'model';
    const here = p.kind === 'ask' ? '' : exhibit ? t(TXT.modelTitle) : drv.where().name;
    const note = p.kind === 'ask' ? '' : exhibit ? TXT.landmark
      : inRoom ? (p.roomPhoto ? TXT.illustratedRoom : TXT.drawnRoom) : drv.town ? TXT.townNote : TXT.illustrated;
    const pic = inRoom && !exhibit ? p.roomPhoto : p.photo;
    const basis = !drv.town || !pic ? ''
      : `<figure class="xp-src"><img src="${esc(pic)}" alt="" loading="lazy"><figcaption>${esc(t(p.drawn || (inRoom && !exhibit) ? TXT.photoBasis : TXT.photoReal))}</figcaption></figure>`;
    if (exhibit) {
      world.renderer.domElement.setAttribute('aria-label', t(p.label) + '. ' + t(TXT.modelControl));
    }
    const opening = panel.hidden;
    if (opening) panelOpener = document.activeElement;
    panel.hidden = false;
    panel.innerHTML = `
      <button type="button" class="btn xp-close">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M11 5l-7 7 7 7"/></svg>
        ${esc(t(exhibit ? TXT.returnRoute : inRoom ? TXT.leave : TXT.close))}
      </button>
      <div class="xp-details" tabindex="0">
      ${here ? `<p class="eyebrow">${esc(here)}</p>` : ''}
      <h2 class="title" id="xp-title">${esc(t(p.label))}</h2>
      ${note ? `<p class="fine xp-note">${esc(t(note))}</p>` : ''}
      ${exhibit ? `<a class="xp-guide" target="_blank" rel="noopener" href="https://turismo.comune.camerino.mc.it/luogo/${esc(p.room.reference)}/">${esc(t(TXT.readCity))} <span aria-hidden="true">↗</span></a>` : ''}
      ${basis}
      ${p.query ? `<h3>${esc(t(TXT.fromArchive))}</h3><div class="xp-hits" aria-live="polite"><p class="notice busy">${esc(t(TXT.searching))}</p></div>` : ''}
      <h3>${esc(t(p.kind === 'ask' ? TXT.questionsAny : TXT.questions))}</h3>
      <div class="qs">${(p.ask || []).map((q, k) => `<button type="button" class="q" data-xq="${k}">${esc(t(q))}</button>`).join('')}</div>
      <form class="ask xp-ask" autocomplete="off">
        <label class="vh" for="xp-q">${esc(t(ASK_UI.inputLabel))}</label>
        <input id="xp-q" name="q" type="text" maxlength="300" required placeholder="${esc(t(ASK_UI.placeholder))}">
        <button type="submit" class="btn primary">${esc(t(ASK_UI.ask))}</button>
      </form>
      </div>`;
    hud(true);
    if (opening) $('.xp-close').focus({ preventScroll: true });
    if (!p.query) return;
    const box = panel.querySelector('.xp-hits');
    search(p.query, document.documentElement.lang).then((res) => {
      if (panelFor !== p || !box.isConnected) return;
      if (!res.ok) { box.innerHTML = `<p class="notice">${esc(t(TXT.offline))}</p>`; return; }
      if (!res.hits.length) { box.innerHTML = `<p class="notice">${esc(t(TXT.nothing))}</p>`; return; }
      box.innerHTML = `<ol class="hits">${res.hits.map((h) => `
        <li><p lang="${esc(h.lang)}">${esc(h.text)}</p>
          ${h.flags.length ? `<p class="flags">${h.flags.map((f) => `<span>${esc(f)}</span>`).join('')}</p>` : ''}
          <p class="src"><b>${esc(h.title)}</b>${h.publisher && h.publisher !== h.title ? ` · ${esc(h.publisher)}` : ''}${h.url ? ` <a href="${esc(h.url)}" target="_blank" rel="noopener">${esc(t(ASK_UI.viewSourceShort))}</a>` : ''}</p></li>`).join('')}</ol>
        <p class="fine">${esc(t(TXT.relevance))}</p>`;
    });
  }

  async function closePanel() {
    if (!panelFor) return;
    panelFor = null; panel.hidden = true;
    if (inRoom) {
      const id = visit;
      busy = true;
      veil.classList.add('on'); await wait(240);
      if (id !== visit) return;
      busy = false;
      world.closeRoom(); drv.show(true); inRoom = false;
      world.renderer.domElement.setAttribute('aria-label', t(drv.town ? TXT.exploreTown : TXT.explore));
      root.classList.remove('in-room');
      veil.classList.remove('on');
    }
    frame(); hud(true);
    if (!panelOpener?.isConnected || !panelOpener.getClientRects().length || panelOpener.closest('.xp-pins')) {
      panelOpener = near ? $('.xp-act') : $('.xp-any');
    }
    panelOpener.focus({ preventScroll: true });
    panelOpener = null;
  }

  // ------------------------------------------------------------------ start / stop
  function choose(id) {
    avatarId = id; savePreference('avatar', String(id));
    root.style.setProperty('--accent', avatar().color);
    drv?.setTint(avatar().color);
    [...pick.querySelectorAll('[data-avatar]')].forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.avatar) === id)));
  }

  async function start() {
    const id = ++visit;
    on = true; root.hidden = false; near = null; panelFor = null; inRoom = false; busy = true; sky = -1;
    panel.hidden = true;
    document.body.classList.add('explore');
    document.documentElement.style.overflow = 'hidden';
    veil.classList.add('on', 'loading');
    try {
      loading ??= WALK_MODE === 'town' ? townDriver() : Promise.resolve(streetDriver());
      const driver = await loading;
      await driver.ready;
      if (id !== visit) return;
      drv = driver;
      relabel();
    } catch (err) {
      if (id !== visit) return;
      console.warn('The walk could not be started.', err);
      loading = drv = null;
      return close();
    }
    if (!on) return;
    drv.setTint(avatar().color);
    drv.reset();
    drv.show(true);
    const stop = places().find(place => place.id === destination);
    if (stop) drv.jump(stop);
    else drv.focus?.(drv.nearest());
    world.onFrame = eachFrame;
    await wait(350);
    if (id !== visit) return;
    veil.classList.remove('on', 'loading');
    busy = false; hud(true);
    world.renderer.domElement.focus({ preventScroll: true });
  }

  let returnTo = 0, destination = null;
  function open(index, placeId = null) {
    if (on) return jumpTo(places().find(place => place.id === placeId));
    returnTo = index;
    // Keep the intended stop through the first visit's costume picker.
    destination = placeId;
    if (!avatarId) { pick.showModal(); return; }
    start();
  }

  function close() {
    if (!on) return;
    visit++;
    toggleHelp(false);
    on = false; root.hidden = true; panelFor = null; panel.hidden = true; inRoom = false;
    root.classList.remove('in-room');
    world.closeRoom(); world.onFrame = null;
    stopMoving();
    drv?.show(false);
    world.override = null;
    document.body.classList.remove('explore');
    document.documentElement.style.overflow = '';
    goTo(returnTo, true);
    document.querySelector('.explore-top').focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ input
  function toggleHelp(show) {
    $('.xp-help').setAttribute('aria-expanded', String(show));
    $('.xp-hint').hidden = !show;
  }
  const keys = new Set();
  const KEY = { ArrowUp: 'u', KeyW: 'u', ArrowDown: 'd', KeyS: 'd', ArrowLeft: 'l', KeyA: 'l', ArrowRight: 'r', KeyD: 'r' };
  const pushKeys = () => drv && !busy && !panelFor && !inRoom && drv.setInput((keys.has('r') ? 1 : 0) - (keys.has('l') ? 1 : 0), (keys.has('u') ? 1 : 0) - (keys.has('d') ? 1 : 0), keys.has('run'));
  document.addEventListener('keydown', (e) => {
    if (!on || document.querySelector('dialog[open]')) return;
    const typing = /^(INPUT|TEXTAREA)$/.test(e.target.tagName);
    if (e.key === 'Escape') {
      e.preventDefault();
      if (!$('.xp-hint').hidden) return toggleHelp(false);
      return panelFor ? closePanel() : close();
    }
    if (typing || panelFor) return;
    if (e.key === 'Shift') { keys.add('run'); return pushKeys(); }
    if (KEY[e.code]) { e.preventDefault(); if (!panelFor && !busy) { keys.add(KEY[e.code]); pushKeys(); } return; }
    if (e.key === 'Enter' && e.target.tagName !== 'BUTTON' && e.target.tagName !== 'A') { e.preventDefault(); act(); }
  });
  document.addEventListener('keyup', (e) => {
    if (e.key === 'Shift') keys.delete('run'); else if (KEY[e.code]) keys.delete(KEY[e.code]);
    if (on) pushKeys();
  });
  function stopMoving() {
    keys.clear();
    stickId = null;
    stick.firstElementChild.style.transform = '';
    drv?.stop();
  }
  window.addEventListener('blur', stopMoving);

  // on-screen walking pad for touch screens
  let stickId = null;
  const stickMove = (e) => {
    const r = stick.getBoundingClientRect(), R = r.width / 2;
    let dx = (e.clientX - (r.left + R)) / R, dy = (e.clientY - (r.top + R)) / R;
    const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
    stick.firstElementChild.style.transform = `translate(${dx * R * 0.55}px, ${dy * R * 0.55}px)`;
    if (!panelFor && !busy && !inRoom) drv.setInput(dx, -dy, Math.hypot(dx, dy) > 0.92);
  };
  stick.addEventListener('pointerdown', (e) => { stickId = e.pointerId; stick.setPointerCapture(e.pointerId); stickMove(e); e.preventDefault(); });
  stick.addEventListener('pointermove', (e) => { if (e.pointerId === stickId) stickMove(e); });
  const stickEnd = (e) => { if (e.pointerId !== stickId) return; stickId = null; stick.firstElementChild.style.transform = ''; drv?.setInput(0, 0); };
  stick.addEventListener('pointerup', stickEnd); stick.addEventListener('pointercancel', stickEnd);

  document.addEventListener('pointerdown', (e) => {
    if (on && !e.target.closest('.xp-help, .xp-hint')) toggleHelp(false);
  });
  root.addEventListener('click', async (e) => {
    const el = e.target.closest('button'); if (!el) return;
    if (el.classList.contains('xp-place')) return chooseStop();
    if (el.classList.contains('xp-help')) return toggleHelp($('.xp-hint').hidden);
    if (el.dataset.place != null) { const p = places()[Number(el.dataset.place)]; return p === near ? act() : walkTo(p); }
    if (el.dataset.xq != null) return runAsk(t(panelFor.ask[Number(el.dataset.xq)]));
    if (el.classList.contains('xp-prev')) return walkTo(prevPlace());
    if (el.classList.contains('xp-next')) return walkTo(nextPlace());
    if (el.classList.contains('xp-act')) return act();
    if (el.classList.contains('xp-close')) return closePanel();
    if (el.classList.contains('xp-exit')) return close();
    if (el.classList.contains('xp-who')) { stopMoving(); return pick.showModal(); }
    if (el.classList.contains('xp-any')) {
      if (busy) return;
      if (panelFor === GENERAL) return closePanel();
      if (panelFor) await closePanel();
      if (!on) return;
      stopMoving();
      panelFor = GENERAL;
      frame();
      openPanel(GENERAL);
    }
  });
  root.addEventListener('submit', (e) => {
    const f = e.target.closest('form.xp-ask'); if (!f) return;
    e.preventDefault(); e.stopPropagation();
    const q = f.q.value.trim(); if (!q) return;
    const place = t(panelFor.label);
    runAsk(panelFor.kind === 'ask' || q.toLowerCase().includes(place.toLowerCase()) ? q : `${place}: ${q}`);   // name the place so the archive knows the subject
  });
  pick.addEventListener('click', (e) => {
    const b = e.target.closest('[data-avatar]');
    if (b) { const first = !on; choose(Number(b.dataset.avatar)); pick.close(); if (first) start(); }
    else if (e.target === pick || e.target.closest('.sheet-close')) pick.close();
  });
  window.addEventListener('resize', () => { if (on && drv) { frame(); measurePins(); } });

  relabel();
  return { open, close, relabel, town: WALK_MODE === 'town', active: () => on, label: () => t(WALK_MODE === 'town' ? TXT.exploreTown : TXT.explore) };
}
