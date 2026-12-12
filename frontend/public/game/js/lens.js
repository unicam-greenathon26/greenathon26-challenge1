// Marks measured in metres in the exported, Y-up tabletop models.
// Each view has a pivot, azimuth, elevation and optical magnification.
export const overview = {
  key: 'all', en: 'All', it: 'Tutto', at: [0, 1.69, 0], yaw: .16, pitch: .31, zoom: 1,
};

function pip(at, zoom) {
  return {
    key: 'pip', en: 'Pip', it: 'Pip', at, yaw: -.12, pitch: .19, zoom,
    parts: ['Pip', 'Bound volume', 'Bound volume.001'],
  };
}

export const views = {
  palazzo: [
    { key: 'arches', en: 'Arches', it: 'Archi', at: [-.64, 1.38, -1.32], yaw: .4, pitch: .18,
      zoom: 2.64, parts: ['Loggia', 'Loggia.001', 'Loggia.002'] },
    { key: 'oranges', en: 'Oranges', it: 'Arance', at: [-1.91, .68, 1.45], yaw: -.21, pitch: .23,
      zoom: 4.12, parts: ['Citrus', 'Citrus.001', 'Citrus.002', 'Citrus.003'] },
    pip([.08, 1.09, .88], 2.83),
  ],
  duomo: [
    { key: 'bell', en: 'Bell', it: 'Campana', at: [-1.36, 3.62, .05], yaw: -.058, pitch: .08,
      zoom: 4.33, parts: ['Campanile', 'Campanile.001'] },
    { key: 'pigeons', en: 'Pigeons', it: 'Piccioni', at: [.704, .37, 1.762], yaw: -.11, pitch: .22,
      zoom: 3.37, parts: ['Piccione', 'Piccione.001'] },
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
    { key: 'tower', en: 'Tower', it: 'Torre', at: [-2.41, 1.29, -.77], yaw: -.54, pitch: .33,
      zoom: 2.42, parts: ['Stonework'] },
    pip([1.56, .57, 1.26], 4.68),
  ],
};
