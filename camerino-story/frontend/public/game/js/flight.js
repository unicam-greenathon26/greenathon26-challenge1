// The same place IDs link the aerial views to the walking map. The route
// ordering can change independently of the five six-second shots.
export const flight = {
  title: { en: 'Pip over Camerino', it: 'Pip in volo su Camerino' },
  file: 'flight',
  poster: 'flight',
  captions: 'flight-',
  scenes: [
    {
      place: 'basilica', story: 'vigilia',
      label: { en: 'San Venanzio', it: 'San Venanzio' },
      description: {
        en: 'Pip takes off from a rolled map and flies up to the round window above the church doors. The drums begin.',
        it: 'Pip decolla da una mappa arrotolata e sale verso il rosone sopra il portale della chiesa. Iniziano a suonare i tamburi.',
      },
    }, {
      place: 'palazzo', story: 'corteo',
      label: { en: 'Palazzo Ducale', it: 'Palazzo Ducale' },
      description: {
        en: 'With a rush of wings, Pip slips through an arch, swoops between orange trees and banks left across the courtyard.',
        it: 'Con un frullo d’ali, Pip passa sotto un arco, scende tra gli aranci e vira a sinistra nel cortile.',
      },
    }, {
      place: 'duomo', story: 'camerino',
      label: { en: 'The cathedral', it: 'Il Duomo' },
      description: {
        en: 'Bells ring as Pip glides over the red roofs and climbs between two clock towers. Can you spot the dark blue clock?',
        it: 'Suonano le campane. Pip sorvola i tetti rossi e sale tra i due campanili. Riesci a vedere l’orologio blu scuro?',
      },
    }, {
      place: 'santamaria', story: 'corsa',
      label: { en: 'Santa Maria in Via', it: 'Santa Maria in Via' },
      description: {
        en: 'Footsteps join the drumbeat. Pip races alongside three runners as confetti tumbles over the finish line.',
        it: 'I passi si mescolano al ritmo del tamburo. Pip affianca tre atleti mentre i coriandoli cadono sul traguardo.',
      },
    }, {
      place: 'rocca', story: 'spada',
      label: { en: 'Rocca Borgesca', it: 'Rocca Borgesca' },
      description: {
        en: 'Water splashes at sunset. Pip circles a fountain and lands on a blue book as the last notes fade.',
        it: 'Al tramonto si sente lo scroscio dell’acqua. Pip gira intorno alla fontana e si posa su un libro blu mentre sfumano le ultime note.',
      },
    },
  ],
}
