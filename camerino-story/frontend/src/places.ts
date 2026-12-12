// Photos are bundled from the municipality and festival collections.
export const featuredPlaces = (kids = false) => [
  {
    name: 'Rocca Borgesca',
    img: import.meta.env.BASE_URL + 'demo/678383f111457f272ae6caceb79fb6da4759c7a8.jpg',
    alt: 'Fountain under the trees in the gardens of the Rocca Borgesca',
    q: kids ? 'Who lived in the Rocca Borgesca?' : 'When was the Rocca Borgesca built?',
  },
  {
    name: 'Rocca Varano',
    img: import.meta.env.BASE_URL + 'demo/e43c75e2232290730e30c35b352af5a1d37fd4db.jpg',
    alt: 'The stone tower and walkway of the Rocca Varano',
    q: 'What can I see from the road below Rocca Varano?',
  },
  {
    name: 'Corsa alla Spada',
    img: import.meta.env.BASE_URL + 'game/assets/photos/corsa-mathias-zagaglia.jpg',
    alt: 'Runners racing through Camerino in the colours of their Terzieri',
    q: 'What is the Corsa alla Spada?',
  },
  {
    name: 'Basilica of San Venanzio',
    img: import.meta.env.BASE_URL + 'game/assets/photos/basilica-san-venanzio.jpg',
    alt: 'The columned portico and bell tower of the Basilica of San Venanzio, with a crowd in costume',
    pos: 'object-[56%_50%]',
    q: 'How old is the Basilica of San Venanzio?',
  },
]
