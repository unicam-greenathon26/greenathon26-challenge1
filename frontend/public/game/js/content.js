// Page content for the Corsa alla Spada e Palio landing page.
// Every visible string is bilingual: { en, it }.
// Every fact carries its source. Nothing here is invented: statements come from
// the organizers' history text (_Storia.docx) or the official-source dataset
// in data/raw/official_dataset.

const ORG = {
  label: 'Associazione Corsa alla Spada e Palio — organizer text',
  url: 'https://www.corsaallaspada.it/',
  locator: '“Correre nel cuore della città”, history text shared by the organizers',
};
const REGS_2026 = {
  label: 'Regolamento Corsa alla Spada 2026',
  url: 'https://www.corsaallaspada.it/wp-content/uploads/2026/03/Regolamento-Corsa-alla-Spada-2026.pdf',
  locator: 'PDF p. 5, article 6.1',
};
const BOOKLET_2026 = {
  label: 'Official programme booklet 2026',
  url: 'https://www.corsaallaspada.it/wp-content/uploads/2026/04/libretto_2026.pdf',
  locator: 'PDF p. 75, back-cover map dated 24 May 2026',
};
const RESULTS = {
  label: 'Albo d’oro — official results table',
  url: 'https://www.corsaallaspada.it/albo-doro/',
  locator: 'Results table, 2020 row',
};
const REPORT_2026 = {
  label: 'Associazione Corsa alla Spada e Palio — 2026 event report',
  url: 'https://www.corsaallaspada.it/corsa-alla-spada-e-palio-2026-un-bilancio-entusiasmante/',
  locator: 'Organizer report, 26 May 2026',
};

export const SECTIONS = [
  {
    id: 'camerino',
    accent: '#C8372D',
    label: { en: 'Camerino', it: 'Camerino' },
    eyebrow: { en: 'Camerino · every May', it: 'Camerino · ogni maggio' },
    title: { en: 'Run through the heart of the city', it: 'Correre nel cuore della città' },
    body: {
      en: 'Each May, Camerino becomes a Renaissance stage. Scroll to follow the festival, from the first candle to the sword.',
      it: 'Ogni maggio Camerino diventa un palcoscenico rinascimentale. Scorri per seguire la festa, dal primo cero alla spada.',
    },
    tags: [
      { en: 'Since 1982', it: 'Dal 1982' },
      { en: 'Three Terzieri', it: 'Tre Terzieri' },
      { en: 'Open to everyone', it: 'Aperta a tutti' },
    ],
    facts: [
      {
        text: {
          en: 'The Corsa alla Spada e Palio began in 1982 as a historical re-enactment in honour of Saint Venantius the Martyr, the city’s patron (18 May).',
          it: 'La Corsa alla Spada e Palio nasce nel 1982 come rievocazione storica in onore di San Venanzio martire, patrono della città (18 maggio).',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'For the festival the city is divided into three Terzieri: Sossanta (white and red), Muralto (white and light blue) and Di Mezzo (green and black).',
          it: 'Per la festa la città è divisa in tre Terzieri: Sossanta (bianco e rosso), Muralto (bianco e azzurro) e Di Mezzo (verde e nero).',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The festival survived the earthquake of October 2016. In 2023 the race returned to the reopened historic centre.',
          it: 'La rievocazione ha resistito al terremoto dell’ottobre 2016. Nel 2023 la corsa è tornata nel centro storico riaperto.',
        },
        status: 'source',
        source: ORG,
      },
      {
        text: {
          en: 'There are five races, so everyone can find their own pace: Il Palietto, the Corsa di San Venanzio, Giovani in corsa, the Staffetta rosa and the Corsa alla Spada.',
          it: 'Le corse sono cinque, perché ognuno possa trovare il proprio passo: Il Palietto, la Corsa di San Venanzio, Giovani in corsa, la Staffetta rosa e la Corsa alla Spada.',
        },
        status: 'reenactment',
        source: ORG,
      },
    ],
    photos: [
      {
        src: 'assets/photos/basilica-san-venanzio.jpg',
        alt: {
          en: 'The Basilica of San Venanzio, with its columned portico and bell tower, and a crowd in costume in the square.',
          it: 'La Basilica di San Venanzio, con il pronao a colonne e il campanile, e la folla in costume nella piazza.',
        },
        caption: { en: 'Basilica of San Venanzio, where the race starts', it: 'Basilica di San Venanzio, da dove parte la corsa' },
      },
      {
        src: 'assets/photos/rocca-borgesca-podium.jpg',
        alt: {
          en: 'A red-carpeted stage under tall pines at the Rocca Borgesca, with banners and a crowd in Renaissance costume.',
          it: 'Un palco con tappeto rosso sotto alti pini alla Rocca Borgesca, con vessilli e folla in costume rinascimentale.',
        },
        caption: { en: 'The stage at the Rocca Borgesca', it: 'Il palco alla Rocca Borgesca' },
      },
    ],
  },

  {
    id: 'vigilia',
    accent: '#B9821F',
    label: { en: 'The Eve', it: 'La Vigilia' },
    eyebrow: { en: '17 May · the eve', it: '17 maggio · la vigilia' },
    title: { en: 'Candles, drums and one big bonfire', it: 'Ceri, tamburi e un grande focaraccio' },
    body: {
      en: 'On the night before the feast, processions in costume cross the city by torchlight to the Basilica of San Venanzio. Then the bonfire is lit.',
      it: 'La sera della vigilia i cortei in costume attraversano la città al lume delle torce fino alla Basilica di San Venanzio. Poi si accende il focaraccio.',
    },
    tags: [
      { en: 'Offering of the Candles', it: 'Offerta dei Ceri' },
      { en: 'The bonfire', it: 'Il focaraccio' },
    ],
    facts: [
      {
        text: {
          en: 'On the evening of 17 May, after the weigh-in, separate processions in Renaissance costume walk by torchlight, with banners, trumpets and drums, to the Basilica of San Venanzio for the Offering of the Candles.',
          it: 'La sera del 17 maggio, dopo la pesatura, separati cortei in costumi rinascimentali, al lume delle torce, con vessilli, chiarine e tamburi, giungono alla Basilica di San Venanzio per l’Offerta dei Ceri.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'In the square outside, the proclamation (bando) of the race is read and the focaraccio is lit. The bonfire stands for the vigil before the feast and welcomes the warm season.',
          it: 'Nella piazza antistante si legge il bando della Corsa e si accende il focaraccio, che simboleggia la veglia in attesa della festa e dà il benvenuto alla bella stagione.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The national heritage catalogue identifies the basilica at Piazza San Venanzio in Camerino.',
          it: 'Il catalogo nazionale dei beni culturali identifica la basilica in piazza San Venanzio a Camerino.',
        },
        status: 'source',
        source: {
          label: 'Catalogo generale dei beni culturali (ICCD)',
          url: 'https://catalogo.beniculturali.it/detail/ArchitecturalOrLandscapeHeritage/1100370216',
          locator: 'Record description',
        },
      },
    ],
    photos: [
      {
        src: 'assets/photos/pesatura-dei-ceri.jpg',
        alt: {
          en: 'A young man in a striped Renaissance costume holds a long wax candle during the weigh-in.',
          it: 'Un giovane in costume rinascimentale a righe regge un lungo cero durante la pesatura.',
        },
        caption: { en: 'Weighing the candles, 17 May', it: 'La pesatura dei ceri, 17 maggio' },
      },
      {
        src: 'assets/photos/lettura-del-bando.jpg',
        alt: {
          en: 'A man in costume reads the proclamation by torchlight in front of the basilica.',
          it: 'Un uomo in costume legge il bando al lume di una torcia davanti alla basilica.',
        },
        caption: { en: 'Reading the bando, 17 May', it: 'La lettura del bando, 17 maggio' },
      },
      {
        src: 'assets/photos/falo-2026.jpg',
        alt: {
          en: 'A tall bonfire burns at night in the square, ringed by people in costume.',
          it: 'Un alto falò brucia di notte nella piazza, circondato da figuranti in costume.',
        },
        caption: { en: 'The bonfire, 2026', it: 'Il falò, 2026' },
      },
    ],
  },

  {
    id: 'corteo',
    accent: '#2F7FC1',
    label: { en: 'The Procession', it: 'Il Corteo' },
    eyebrow: { en: 'Race Sunday · afternoon', it: 'Domenica della Corsa · pomeriggio' },
    title: { en: 'Five hundred people, one Renaissance court', it: 'Cinquecento figuranti, una corte rinascimentale' },
    body: {
      en: 'Nobles, knights on horseback, archers, drummers and townspeople fill the main streets. At the centre walk the Lord and Lady Da Varano.',
      it: 'Nobili, cavalieri a cavallo, arcieri, tamburini e popolani riempiono le vie principali. Al centro, il Signore e la Signora Da Varano.',
    },
    tags: [
      { en: '500+ in costume', it: 'Oltre 500 figuranti' },
      { en: 'Da Varano', it: 'Da Varano' },
    ],
    facts: [
      {
        text: {
          en: 'On the afternoon of the race, the Sunday after 18 May, a procession of more than five hundred costumed participants winds through the main streets.',
          it: 'Nel pomeriggio della Corsa, la domenica successiva al 18 maggio, un corteo di oltre cinquecento figuranti si snoda per le vie principali della città.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The Lord and Lady in the procession represent Giulio Cesare da Varano (1434–1502) and Giovanna Malatesta.',
          it: 'Il Signore e la Signora del corteo rappresentano Giulio Cesare da Varano (1434–1502) e Giovanna Malatesta.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The Da Varano ruled the territory from the mid-13th to the mid-16th century. In 1515 Giovanni Maria was crowned Duke of Camerino.',
          it: 'I Da Varano dominarono il territorio dalla metà del 1200 alla metà del 1500. Nel 1515 Giovanni Maria fu incoronato Duca di Camerino.',
        },
        status: 'source',
        source: ORG,
      },
      {
        text: {
          en: 'The costumes and roles belong to a modern re-enactment. On their own they are not direct evidence of how the feast looked in the past.',
          it: 'Costumi e ruoli appartengono a una rievocazione moderna. Da soli non sono una prova diretta di come fosse la festa nel passato.',
        },
        status: 'open',
        source: {
          label: 'Greenathon Twenty26 brief — KreativEU / University of Camerino',
          url: null,
          locator: 'Introduction slides, slide 7',
        },
      },
    ],
    photos: [
      {
        src: 'assets/photos/signori-di-camerino.jpg',
        alt: {
          en: 'The Lord in black velvet and the Lady in a golden gown sit on a red-carpeted stage with their court.',
          it: 'Il Signore in velluto nero e la Signora in abito dorato siedono su un palco con tappeto rosso, circondati dalla corte.',
        },
        caption: { en: 'The Lord and Lady of Camerino', it: 'I Signori di Camerino' },
      },
      {
        src: 'assets/photos/tamburini.jpg',
        alt: {
          en: 'A drum corps in red, black and white tunics marches across a square.',
          it: 'Un gruppo di tamburini in casacche rosse, nere e bianche sfila in una piazza.',
        },
        caption: { en: 'The Emma Magini drum corps', it: 'Il Gruppo Tamburini Emma Magini' },
      },
      {
        src: 'assets/photos/cavalieri.jpg',
        alt: {
          en: 'Three knights on horseback ride down a street lined with scaffolding.',
          it: 'Tre cavalieri a cavallo percorrono una via fiancheggiata da ponteggi.',
        },
        caption: { en: 'Knights in the procession', it: 'I cavalieri del corteo' },
      },
    ],
  },

  {
    id: 'corsa',
    accent: '#2F8F5B',
    label: { en: 'The Race', it: 'La Corsa' },
    eyebrow: { en: 'Thirty athletes · about 1,130 m', it: 'Trenta atleti · circa 1.130 m' },
    title: { en: 'Thirty runners. One sword.', it: 'Trenta atleti. Una sola spada.' },
    body: {
      en: 'Ten athletes from each Terziere race on foot across the whole historic centre. The finishing order decides which Terziere wins the Palio.',
      it: 'Dieci atleti per ogni terziero corrono a piedi lungo l’intero centro storico. L’ordine di arrivo decreta il terziero vincitore del Palio.',
    },
    tags: [
      { en: 'About 1,130 m', it: 'Circa 1.130 m' },
      { en: '10 per Terziere', it: '10 per terziero' },
      { en: '12 streets and squares', it: '12 vie e piazze' },
    ],
    facts: [
      {
        text: {
          en: 'Thirty athletes, ten per Terziere, race about 1,130 metres from Piazza San Venanzio across the whole city, towards the church of Santa Maria in Via.',
          it: 'Trenta atleti, dieci per ogni terziero, corrono per circa 1.130 metri da piazza San Venanzio attraverso l’intera città, verso la chiesa di Santa Maria in Via.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The 2026 regulations set the course through twelve named streets and squares, from Piazza San Venanzio to Piazza Umberto I.',
          it: 'Il regolamento 2026 fissa il percorso in dodici vie e piazze, da piazza San Venanzio a piazza Umberto I.',
        },
        status: 'source',
        source: REGS_2026,
      },
      {
        text: {
          en: 'Before the main race comes the Palio di Santa Camilla, a relay reserved for young women.',
          it: 'La gara è preceduta dalla staffetta rosa del Palio di Santa Camilla, riservata alle ragazze.',
        },
        status: 'reenactment',
        source: ORG,
      },
      {
        text: {
          en: 'The organizers’ history cites the 1345 “Libro Rosso” of the Comune, a 1515 chronicle of a palio won by a man from Visso, and the suspension of the race in 1527 because of the Sack of Rome.',
          it: 'La storia degli organizzatori cita il “Libro Rosso del Comune di Camerino” del 1345, una cronaca del 1515 su un palio vinto da “un Barbaro de Visse” e la sospensione della gara nel 1527 per il Sacco di Roma.',
        },
        status: 'source',
        source: ORG,
      },
    ],
    photos: [
      {
        src: 'assets/photos/corsa-mathias-zagaglia.jpg',
        alt: {
          en: 'A runner in the green and black of Di Mezzo sprints up a street lined with spectators.',
          it: 'Un atleta con i colori verde e nero di Di Mezzo corre lungo una via tra due ali di pubblico.',
        },
        caption: { en: 'Mathias Zagaglia on the course', it: 'Mathias Zagaglia lungo il percorso' },
      },
      {
        src: 'assets/photos/palio-di-santa-camilla.jpg',
        alt: {
          en: 'A team in light blue and white sits on red-carpeted steps under the pines, holding a painted banner.',
          it: 'Una squadra in bianco e azzurro siede su gradini con tappeto rosso sotto i pini, con un drappo dipinto.',
        },
        caption: { en: 'Palio di Santa Camilla, the women’s relay', it: 'Palio di Santa Camilla, la staffetta rosa' },
      },
      {
        src: 'assets/photos/palio.jpg',
        alt: {
          en: 'A team in light blue and white celebrates on the podium with the Palio banner.',
          it: 'Una squadra in bianco e azzurro festeggia sul palco con il drappo del Palio.',
        },
        caption: { en: 'Celebrating the Palio', it: 'La festa per il Palio' },
      },
    ],
  },

  {
    id: 'spada',
    accent: '#C8372D',
    label: { en: 'The Sword', it: 'La Spada' },
    eyebrow: { en: 'The prize · 45th edition', it: 'Il premio · XLV edizione' },
    title: { en: 'First to the finish pulls the sword', it: 'Chi arriva primo sfila la spada' },
    body: {
      en: 'The winner draws the sword from its wooden block and keeps it. In 2026 it went to Mathias Zagaglia of Di Mezzo, and the Palio went to Muralto.',
      it: 'Il vincitore sfila la spada dal ceppo e la tiene per sé. Nel 2026 è andata a Mathias Zagaglia di Di Mezzo, e il Palio a Muralto.',
    },
    tags: [
      { en: '7.3 kg', it: '7,3 kg' },
      { en: '165 cm', it: '165 cm' },
      { en: 'Forged in Camerino', it: 'Forgiata a Camerino' },
    ],
    facts: [
      {
        text: {
          en: 'The 2026 sword weighs 7.3 kg and is 165 cm long. It has a hand-forged steel blade and a ducal crown in place of the pommel.',
          it: 'La spada 2026 pesa 7,3 kg ed è lunga 165 cm. Ha la lama in acciaio forgiato a mano e la corona ducale al posto del pomolo.',
        },
        status: 'source',
        source: ORG,
      },
      {
        text: {
          en: 'It was made by master blacksmith Stefano Bellesi of Camerino.',
          it: 'È stata realizzata dal maestro fabbro Stefano Bellesi di Camerino.',
        },
        status: 'source',
        source: ORG,
      },
      {
        text: {
          en: 'Mathias Zagaglia of Di Mezzo won the 2026 Sword. The Palio went to Muralto.',
          it: 'Mathias Zagaglia di Di Mezzo ha vinto la Spada 2026. Il Palio è andato a Muralto.',
        },
        status: 'source',
        source: REPORT_2026,
      },
      {
        text: {
          en: 'In the re-enactment the sword goes straight to the first athlete across the line, who pulls it from the block it is set in.',
          it: 'Nella rievocazione la spada viene assegnata all’atleta che taglia per primo il traguardo, sfilandola dal ceppo in cui è infissa.',
        },
        status: 'reenactment',
        source: ORG,
      },
    ],
    photos: [
      {
        src: 'assets/photos/vincitore-2026.jpg',
        alt: {
          en: 'The 2026 winner, in green and black, lifts the sword above his head in front of the crowd.',
          it: 'Il vincitore 2026, in verde e nero, solleva la spada sopra la testa davanti alla folla.',
        },
        caption: { en: 'Mathias Zagaglia, winner of the 2026 Sword', it: 'Mathias Zagaglia, vincitore della Spada 2026' },
      },
      {
        src: 'assets/photos/spada.jpg',
        alt: {
          en: 'A young man in costume holds the sword upright among the banners.',
          it: 'Un giovane in costume regge la spada in verticale tra i vessilli.',
        },
        caption: { en: 'The sword, carried in the procession', it: 'La spada, portata in corteo' },
      },
    ],
  },

  {
    id: 'archivio',
    accent: '#2A2422',
    label: { en: 'The Archive', it: 'L’Archivio' },
    eyebrow: { en: 'Our Greenathon project', it: 'Il nostro progetto Greenathon' },
    title: { en: 'Curious? Ask the archive.', it: 'Curiosi? Chiedete all’archivio.' },
    body: {
      en: 'Every fact on this page shows its source. Our AI guide works the same way: it answers from official documents and tells you how solid the evidence is.',
      it: 'Ogni fatto di questa pagina mostra la sua fonte. La nostra guida AI fa lo stesso: risponde dai documenti ufficiali e dice quanto è solida la prova.',
    },
    tags: [
      { en: 'Official sources only', it: 'Solo fonti ufficiali' },
      { en: 'Evidence you can check', it: 'Prove verificabili' },
    ],
    facts: [
      {
        text: {
          en: 'Our dataset holds 41 source-linked statements, 45 yearly race results and 110 retrieval documents, all from approved institutional sources.',
          it: 'Il nostro dataset contiene 41 affermazioni collegate alle fonti, 45 risultati annuali della corsa e 110 documenti di ricerca, tutti da fonti istituzionali approvate.',
        },
        status: 'source',
        source: {
          label: 'Camerino official-source dataset — README',
          url: null,
          locator: 'Opening summary, checked 2 December 2026',
        },
      },
      {
        text: {
          en: 'The official results table starts in 1982. The 2020 row shows only dashes, and the table gives no reason.',
          it: 'L’albo d’oro ufficiale parte dal 1982. La riga del 2020 riporta solo trattini e la tabella non ne indica il motivo.',
        },
        status: 'open',
        source: RESULTS,
      },
      {
        text: {
          en: 'The 2026 route map shows the modern event. It is not evidence that a medieval race followed the same course.',
          it: 'La mappa del percorso 2026 mostra l’evento di oggi. Non prova che una corsa medievale seguisse lo stesso tracciato.',
        },
        status: 'open',
        source: BOOKLET_2026,
      },
    ],
    photos: [
      {
        src: 'assets/photos/route-map-2026.jpg',
        alt: {
          en: 'The official 2026 festival map of Camerino, with the race route in white and the main landmarks marked.',
          it: 'La mappa ufficiale della festa 2026 a Camerino, con il percorso della corsa in bianco e i luoghi principali.',
        },
        caption: {
          en: 'Official 2026 route map, from the programme booklet (p. 75)',
          it: 'Mappa ufficiale del percorso 2026, dal libretto (p. 75)',
        },
      },
    ],
  },
];

export const TOOL = {
  name: { en: 'Ask the Archive', it: 'Chiedi all’Archivio' },
  pitch: {
    en: 'Ask anything about Camerino and the Corsa alla Spada. The guide answers only from official sources, links each one, and shows a colour for how solid the evidence is.',
    it: 'Chiedi quello che vuoi su Camerino e sulla Corsa alla Spada. La guida risponde solo da fonti ufficiali, le collega una per una e mostra con un colore quanto è solida la prova.',
  },
  url: '#', // placeholder: replace with the prototype link
  cta: { en: 'Open the prototype', it: 'Apri il prototipo' },
  legend: [
    {
      status: 'green',
      label: { en: 'Supported', it: 'Supportato' },
      text: {
        en: 'An official source says this clearly. Supported by that source, not proven for all time.',
        it: 'Una fonte ufficiale lo afferma con chiarezza. Supportato da quella fonte, non provato per sempre.',
      },
    },
    {
      status: 'orange',
      label: { en: 'Uncertain', it: 'Incerto' },
      text: {
        en: 'Sources disagree, dates are unclear, or the answer goes beyond the evidence.',
        it: 'Le fonti non concordano, le date sono incerte oppure la risposta va oltre le prove.',
      },
    },
    {
      status: 'red',
      label: { en: 'Not established', it: 'Non accertato' },
      text: {
        en: 'The evidence is not in our sources. That does not mean it is false.',
        it: 'La prova non è nelle nostre fonti. Questo non significa che sia falso.',
      },
    },
  ],
  examples: [
    {
      q: { en: 'Who won the Sword and the Palio in 2026?', it: 'Chi ha vinto la Spada e il Palio nel 2026?' },
      a: {
        en: 'Mathias Zagaglia of Di Mezzo won the Sword. The Palio went to Muralto.',
        it: 'Mathias Zagaglia di Di Mezzo ha vinto la Spada. Il Palio è andato a Muralto.',
      },
      status: 'green',
      source: { label: REPORT_2026.label, url: REPORT_2026.url },
    },
    {
      q: { en: 'Is the statue of Sixtus V standing or seated?', it: 'La statua di Sisto V è in piedi o seduta?' },
      a: {
        en: 'The sources disagree. One municipal page says standing, another says seated on a throne. We show both and do not pick one.',
        it: 'Le fonti non concordano. Una pagina del Comune dice in piedi, un’altra seduta in trono. Mostriamo entrambe senza sceglierne una.',
      },
      status: 'orange',
      source: {
        label: 'Comune di Camerino — statue page and Piazza Cavour page',
        url: 'https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/statua-sisto-v/',
      },
    },
    {
      q: { en: 'Why is there no winner for 2020?', it: 'Perché nel 2020 non c’è un vincitore?' },
      a: {
        en: 'Not established from our sources. The official table shows only dashes for 2020 and gives no reason, so we do not guess one.',
        it: 'Non accertato dalle nostre fonti. La tabella ufficiale riporta solo trattini per il 2020 e non indica il motivo, quindi non lo ipotizziamo.',
      },
      status: 'red',
      source: { label: RESULTS.label, url: RESULTS.url },
    },
  ],
};

export const UI = {
  brand: { en: 'Corsa alla Spada e Palio', it: 'Corsa alla Spada e Palio' },
  skipToContent: { en: 'Skip to the story', it: 'Vai al racconto' },
  scrollHint: { en: 'Scroll to fly through Camerino', it: 'Scorri per volare su Camerino' },
  languageNames: { en: 'English', it: 'Italiano' },
  languageSwitch: { en: 'Language', it: 'Lingua' },
  navAriaLabel: { en: 'Stops on the journey', it: 'Tappe del percorso' },
  loading: { en: 'Building Camerino…', it: 'Costruiamo Camerino…' },
  illustrationNote: {
    en: 'Scenes are real photographs and film frames from the organizers. Their 3D depth is computed by AI from each single image, so the view can only shift slightly; nothing is added to the picture.',
    it: 'Le scene sono fotografie e fotogrammi reali degli organizzatori. La profondità 3D è calcolata dall’AI da ogni singola immagine, quindi la vista può spostarsi solo di poco; nulla viene aggiunto all’immagine.',
  },
  depthNote: {
    en: '3D depth computed by AI from this single image.',
    it: 'Profondità 3D calcolata dall’AI da questa singola immagine.',
  },
  photoCredit: {
    en: 'Photos: Associazione Corsa alla Spada e Palio',
    it: 'Foto: Associazione Corsa alla Spada e Palio',
  },
  sources: { en: 'Facts and sources', it: 'Fatti e fonti' },
  realPhotos: { en: 'Real photos', it: 'Foto reali' },
  viewSource: { en: 'View source', it: 'Vedi la fonte' },
  noLink: { en: 'Document shared with the team', it: 'Documento condiviso con il team' },
  close: { en: 'Close', it: 'Chiudi' },
  statusLabels: {
    source: { en: 'From an official source', it: 'Da fonte ufficiale' },
    reenactment: { en: 'Modern re-enactment, since 1982', it: 'Rievocazione moderna, dal 1982' },
    open: { en: 'Open question', it: 'Questione aperta' },
  },
  legendTitle: { en: 'How the guide labels evidence', it: 'Come la guida etichetta le prove' },
  examplesTitle: { en: 'Three questions, three kinds of answer', it: 'Tre domande, tre tipi di risposta' },
  footer: {
    en: 'A student prototype for Greenathon Twenty26, AI × Cultural Heritage, University of Camerino. Not an official page of the Associazione Corsa alla Spada e Palio.',
    it: 'Un prototipo studentesco per Greenathon Twenty26, AI × Patrimonio culturale, Università di Camerino. Non è una pagina ufficiale dell’Associazione Corsa alla Spada e Palio.',
  },
  reducedMotionNote: {
    en: 'Motion is reduced on your device, so the scenes are shown as still pictures.',
    it: 'Sul tuo dispositivo le animazioni sono ridotte, quindi le scene sono mostrate come immagini fisse.',
  },
};
