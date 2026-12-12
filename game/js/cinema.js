import { flight } from './flight.js'

// The two dialogue-free films share controls and have different destinations.
const descriptions = [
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
    en: 'Pages rustle past pictures of the race. Pip lands on the book and winks as the last notes fade.',
    it: 'Frusciano le pagine illustrate con la corsa. Pip si posa sul libro e fa l’occhiolino mentre sfumano le ultime note.',
  },
]
const SECONDS = 6

export function initCinema({ t, chapters, goTo, canWalk, walkTo }) {
  const palio = {
    title: { en: 'Pip and the Palio', it: 'Pip e il Palio' },
    file: 'camerino-kids',
    poster: 'film',
    captions: '',
    scenes: chapters.map(({ label, id }, i) => ({ label, story: id, description: descriptions[i] })),
  }
  let film = palio
  const destination = () => film === flight && canWalk()

  const button = document.querySelector('.film-open')
  const dialog = document.querySelector('.cinema')
  const get = selector => dialog.querySelector(selector)
  const video = get('video')
  const cover = get('.reel-cover')
  const guide = get('details')
  const sceneName = get('.film-scene')
  const error = get('.film-error')
  const other = get('.film-switch')
  const alternate = () => film === palio ? flight : palio
  const duration = reel => '0:' + reel.scenes.length * SECONDS
  const navigation = get('.visit')
  const close = get('.return')
  let stop = -1

  function place() {
    if (!dialog.open) return
    const index = Math.min(film.scenes.length - 1, Math.floor(video.currentTime / SECONDS))
    if (stop === index) return
    stop = index
    sceneName.textContent = (index + 1) + ' / ' + film.scenes.length + '  ·  ' + t(film.scenes[index].label)
    dialog.querySelectorAll('li button').forEach((link, i) => {
      link.setAttribute('aria-current', i === index ? 'step' : 'false')
    })
  }

  function relabel() {
    const label = t({ en: 'Watch film', it: 'Guarda il film' })
    button.querySelector('span').textContent = label
    button.setAttribute('aria-label', label)
    button.title = label
    get('#film-title').textContent = t(film.title)
    get('.length').textContent = duration(film)
    const next = alternate()
    other.querySelector('small').textContent = t({ en: 'Also playing', it: 'Altro film' }) + ' · ' + duration(next)
    other.querySelector('strong').textContent = t(next.title)
    other.setAttribute('aria-label', t({ en: 'Play ', it: 'Guarda ' }) + t(next.title) + ' (' + duration(next) + ')')
    close.setAttribute('aria-label', t({ en: 'Close film', it: 'Chiudi il film' }))
    navigation.querySelector('span').textContent = destination()
      ? t({ en: 'Walk here', it: 'Vai qui' })
      : t({ en: 'Explore scene', it: 'Esplora la scena' })
    get('summary').textContent = t({ en: 'Scene guide', it: 'Guida alle scene' })
    error.textContent = t({
      en: 'The film could not load. Read the scene guide or explore this stop.',
      it: 'Il film non si è caricato. Leggi la guida alle scene o visita la tappa.',
    })
    get('ol').replaceChildren(...film.scenes.map((chapter, i) => {
      const row = document.createElement('li')
      const play = document.createElement('button')
      play.type = 'button'
      play.textContent = '0:' + String(i * SECONDS).padStart(2, '0') + '  ·  ' + t(chapter.label)
      play.addEventListener('click', () => {
        if (video.error) return visit(i)
        guide.open = false
        dialog.scrollTop = 0
        start(i)
        video.focus({ preventScroll: true })
      })
      const words = document.createElement('p')
      words.textContent = t(chapter.description)
      row.append(play, words)
      return row
    }))
  }

  function showCover() {
    const replay = video.ended
    const focused = !replay || document.activeElement === video
    cover.querySelector('img').src = video.poster
    cover.querySelector('strong').textContent = replay
      ? t({ en: 'Watch again', it: 'Riguarda il film' })
      : t({ en: 'Play film', it: 'Guarda il film' })
    video.hidden = true
    cover.hidden = false
    if (focused) cover.focus({ preventScroll: true })
  }

  // Native controls stay available if the browser blocks script playback.
  function start(index = 0) {
    cover.hidden = true
    video.hidden = false
    if (!video.hasAttribute('src')) loadFilm()
    if (index || video.currentTime) video.currentTime = index * SECONDS
    video.play().catch(() => {
      if (dialog.open && video.error) error.hidden = false
    })
  }
  function visit(index) {
    const scene = film.scenes[index]
    dialog.close()
    if (destination()) return walkTo(scene.place)
    goTo(chapters.findIndex(chapter => chapter.id === scene.story))
    document.querySelector('.rail [aria-current="step"]').focus({ preventScroll: true })
  }
  // A copied address opens quietly on the cover. Keep the chapter and walk mode.
  function filmLink(value) {
    const url = new URL(location.href)
    if (value) url.searchParams.set('film', value)
    else url.searchParams.delete('film')
    history.replaceState(history.state, '', url)
  }

  function select(next, preview = false) {
    video.pause()
    error.hidden = true
    guide.open = false
    stop = -1
    film = next
    relabel()
    dialog.scrollTop = 0
    other.querySelector('img').src = 'assets/stage/' + alternate().poster + '.webp'
    video.poster = 'assets/stage/' + film.poster + '.webp'
    if (preview) {
      place()
      return showCover()
    }
    filmLink(film === flight ? 'flight' : 'palio')
    loadFilm()
    start()
  }

  function loadFilm() {
    const compact = matchMedia('(max-width: 700px)').matches || navigator.connection?.saveData
    video.src = 'assets/stage/' + film.file + (compact ? '-small' : '') + '.mp4'
    for (const track of video.querySelectorAll('track')) {
      track.src = 'assets/stage/' + film.captions + track.srclang + '.vtt'
    }
    video.load()
    place()
  }

  function open(next, opener, preview = false) {
    // WebKit does not normally focus buttons clicked with a pointer.
    // Give the native dialog a reliable return target on Escape.
    opener.focus({ preventScroll: true })
    dialog.showModal()
    select(next, preview)
  }

  guide.addEventListener('toggle', () => {
    if (guide.open) get('li button[aria-current="step"]')?.scrollIntoView({ block: 'nearest' })
  })
  button.addEventListener('click', () => open(palio, button))
  other.addEventListener('click', () => {
    select(alternate())
    video.focus({ preventScroll: true })
  })
  cover.addEventListener('click', () => {
    start()
    video.focus({ preventScroll: true })
  })
  // Leave native fullscreen and picture-in-picture controls alone.
  function replay() {
    if (!dialog.open || !video.ended || document.fullscreenElement === video ||
        document.pictureInPictureElement === video || video.webkitDisplayingFullscreen) return
    showCover()
  }
  for (const event of ['ended', 'webkitendfullscreen', 'leavepictureinpicture', 'fullscreenchange']) {
    video.addEventListener(event, replay)
  }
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
    filmLink(null)
    video.pause()
    video.removeAttribute('src')
    video.load()
  })
  function openLink() {
    const key = new URLSearchParams(location.search).get('film')
    if (key !== 'flight' && key !== 'palio') return
    open(key === 'flight' ? flight : palio, button, true)
    // Initial fragment navigation can clear focus after the dialog opens.
    if (location.hash) window.addEventListener('load', () => {
      if (dialog.open && !cover.hidden && document.activeElement === document.body) {
        cover.focus({ preventScroll: true })
      }
    }, { once: true })
  }
  return { relabel, openLink, openFlight: opener => open(flight, opener) }
}
