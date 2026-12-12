// The labels are a second way to play, independent of sight, colour and
// pointer precision. Each choice maps to the original Blender object names.
const choice = (en, it, ...parts) => ({ en, it, parts });
const owl = choice('Owl', 'Gufo', 'Pip');
const fire = choice('Bonfire', 'Falò', 'Bonfire');
const drummer = choice('Drummer', 'Tamburino', 'Festival guest.002', 'Festival guest.003');
const centre = choice('Green shirt', 'Maglia verde', 'Festival guest.001');
// Start the hint on the right, clear of the winner’s hands throughout the jump.
const flag = choice('Flag', 'Bandiera', 'Standard.002', 'Standard', 'Standard.001');
const pages = choice('Open book', 'Libro aperto', 'Open book');

export const clues = {
  camerino: {
    question: { en: 'Who has wings and big eyes?', it: 'Chi ha le ali e gli occhi grandi?' },
    answer: owl,
    choices: [choice('Guide', 'Guida', 'Festival guest'), owl,
      choice('Books', 'Libri', 'Bound volume', 'Bound volume.001')],
    story: { en: 'It’s Pip! Our little owl knows the streets of Camerino.',
      it: 'È Pip! Il nostro gufetto conosce le vie di Camerino.' },
  },
  vigilia: {
    question: { en: 'What sends sparks into the sky?', it: 'Cosa manda scintille in cielo?' },
    answer: fire,
    choices: [fire, choice('Church', 'Chiesa', 'San Venanzio'),
      choice('Drummers', 'Tamburini', 'Festival guest', 'Festival guest.001')],
    story: { en: 'In Camerino the big bonfire is called the focaraccio.',
      it: 'A Camerino il grande falò si chiama focaraccio.' },
  },
  corteo: {
    question: { en: 'Who beats the rhythm?', it: 'Chi batte il ritmo?' },
    answer: drummer,
    choices: [choice('Nobles', 'Nobili', 'Festival guest', 'Festival guest.001'),
      choice('Houses', 'Case', 'Casa', 'Casa.001', 'Casa.002', 'Casa.003'), drummer],
    story: { en: 'The drummers march with more than 500 people in costume.',
      it: 'I tamburini sfilano con oltre 500 persone in costume.' },
  },
  corsa: {
    question: { en: 'Who runs between red and blue?', it: 'Chi corre tra il rosso e il blu?' },
    answer: centre,
    choices: [choice('Blue shirt', 'Maglia blu', 'Festival guest'), centre,
      choice('Red shirt', 'Maglia rossa', 'Festival guest.002')],
    story: { en: 'Ten runners for each of three districts. That makes 30!',
      it: 'Dieci atleti per ognuno dei tre terzieri. In tutto sono 30!' },
  },
  spada: {
    question: { en: 'What waves in the wind?', it: 'Cosa sventola al vento?' },
    answer: flag,
    choices: [flag, choice('Runner', 'Atleta', 'Festival guest'),
      choice('Steps', 'Gradini', 'The Palio')],
    story: { en: 'Three flags for three districts. In Camerino they’re called terzieri.',
      it: 'Tre bandiere per tre quartieri. A Camerino si chiamano terzieri.' },
  },
  archivio: {
    question: { en: 'Which book can you read now?', it: 'Quale libro puoi già leggere?' },
    answer: pages,
    choices: [choice('Closed book', 'Libro chiuso', ...Array.from({ length: 6 },
      (_, i) => i ? 'Bound volume.00' + i : 'Bound volume')), owl, pages],
    story: { en: 'An open book! Pip can help you find more stories in the archive.',
      it: 'Un libro aperto! Con Pip puoi trovare altre storie nell’archivio.' },
  },
};
