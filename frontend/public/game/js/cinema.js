// The film has no dialogue. Its six chapters share labels and stops with
// the interactive story. Descriptions cover the picture as well as the score.
const scenes = [
  {
    en: 'Birds chirp over plucked strings. A young guide waves to Pip, a little owl perched on a stack of books.',
    it: 'Gli uccelli cinguettano al suono delle corde pizzicate. Una giovane guida saluta Pip, il gufetto sui libri.',
  }, {
    en: 'Two drummers play on either side of a crackling bonfire. Candles light the church steps.',
    it: 'Due tamburini suonano ai lati del focaraccio che scoppietta. Le candele illuminano i gradini della chiesa.',
  }, {
    en: 'The music picks up. Two people in embroidered court dress stand between the drummers.',
    it: 'La musica si anima. Due figure in abiti di corte ricamati sono affiancate dai tamburini.',
  }, {
    en: 'Boots patter over the paving. Three runners in blue, green and red race side by side.',
    it: 'Gli stivali battono sul selciato. Tre atleti in azzurro, verde e rosso corrono fianco a fianco.',
  }, {
    en: 'Chimes ring as a runner in green jumps on the podium. Confetti falls between the flags.',
    it: 'I campanelli suonano mentre il corridore in verde salta sul podio. I coriandoli cadono tra le bandiere.',
  }, {
    en: 'Pages rustle in an open book. Pip blinks in the lamplight as the last notes fade.',
    it: 'Frusciano le pagine di un libro aperto. Pip sbatte le palpebre alla luce della lampada e le ultime note svaniscono.',
  },
]
const SECONDS = 6

export function initCinema({ t, chapters, goTo }) {
  const button = document.querySelector('.film-open')
  const dialog = document.querySelector('.cinema')
  const get = selector => dialog.querySelector(selector)
  const video = get('video')
  const guide = get('details')
  const sceneName = get('.film-scene')
  const error = get('.film-error')
  const navigation = get('.visit')
  const close = get('.return')
  let stop = -1

  function place() {
    if (!dialog.open) return
    const index = Math.min(chapters.length - 1, Math.floor(video.currentTime / SECONDS))
    if (stop === index) return
    stop = index
    sceneName.textContent = (index + 1) + ' / ' + chapters.length + '  ·  ' + t(chapters[index].label)
    dialog.querySelectorAll('li button').forEach((link, i) => {
      link.setAttribute('aria-current', i === index ? 'step' : 'false')
    })
  }

  function relabel() {
    const label = t({ en: 'Watch film', it: 'Guarda il film' })
    button.querySelector('span').textContent = label
    button.setAttribute('aria-label', label)
    button.title = label
    get('#film-title').textContent = t({ en: 'Pip and the Palio', it: 'Pip e il Palio' })
    close.setAttribute('aria-label', t({ en: 'Close film', it: 'Chiudi il film' }))
    navigation.querySelector('span').textContent = t({ en: 'Explore scene', it: 'Esplora la scena' })
    get('summary').textContent = t({ en: 'Scene guide', it: 'Guida alle scene' })
    error.textContent = t({
      en: 'The film could not load. Read the scene guide or open the story below.',
      it: 'Il film non si è caricato. Leggi la guida alle scene o apri il racconto qui sotto.',
    })
    get('ol').replaceChildren(...chapters.map((chapter, i) => {
      const row = document.createElement('li')
      const play = document.createElement('button')
      play.type = 'button'
      play.textContent = '0:' + String(i * SECONDS).padStart(2, '0') + '  ·  ' + t(chapter.label)
      play.addEventListener('click', () => {
        if (video.error) return visit(i)
        guide.open = false
        video.currentTime = i * SECONDS
        video.focus({ preventScroll: true })
        dialog.scrollTop = 0
        start()
      })
      const words = document.createElement('p')
      words.textContent = t(scenes[i])
      row.append(play, words)
      return row
    }))
  }

  // Native controls stay available if the browser blocks script playback.
  function start() {
    video.play().catch(() => {
      if (dialog.open && video.error) error.hidden = false
    })
  }
  function visit(index) {
    dialog.close()
    goTo(index)
    document.querySelector('.rail [aria-current="step"]').focus({ preventScroll: true })
  }
  function open() {
    error.hidden = true
    guide.open = false
    stop = -1
    // WebKit does not normally focus buttons clicked with a pointer.
    // Give the native dialog a reliable return target on Escape.
    button.focus({ preventScroll: true })
    dialog.showModal()
    dialog.scrollTop = 0
    const compact = matchMedia('(max-width: 700px)').matches || navigator.connection?.saveData
    video.poster = 'assets/stage/film.webp'
    video.src = 'assets/stage/camerino-kids' + (compact ? '-small' : '') + '.mp4'
    for (const track of video.querySelectorAll('track')) {
      track.src = 'assets/stage/' + track.srclang + '.vtt'
    }
    place()
    start()
  }

  guide.addEventListener('toggle', () => {
    if (guide.open) get('li button[aria-current="step"]')?.scrollIntoView({ block: 'nearest' })
  })
  button.addEventListener('click', open)
  close.addEventListener('click', () => dialog.close())
  navigation.addEventListener('click', () => { place(); visit(stop) })
  video.addEventListener('timeupdate', place)
  video.addEventListener('seeking', place)
  video.addEventListener('error', () => {
    if (dialog.open) error.hidden = false
  })
  document.addEventListener('visibilitychange', () => { if (document.hidden) video.pause() })
  window.addEventListener('pagehide', () => video.pause())
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close() })
  dialog.addEventListener('close', () => {
    // A close event can arrive after the next click has reopened the film.
    if (dialog.open) return
    video.pause()
    video.removeAttribute('src')
    video.load()
  })
  return { relabel }
}
