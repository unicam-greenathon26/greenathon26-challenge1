// The archive pages are drawn at 600 units square. Gold has its own
// printing plate so the leaf can reflect a moving light source.
const { readFile } = require('node:fs/promises')
const { resolve } = require('node:path')
const fontkit = require('fontkit')
const { decompress } = require('wawoff2')

const pigments = {
  ink: '#15263c', lapis: '#245185', sky: '#7ab3cd', air: '#c7dfdc', leaf: '#227660',
  fir: '#144c50', laurel: '#81a862', coral: '#dd5330', carmine: '#a72729',
  umber: '#6f2a22', blush: '#f99a5d', gold: '#edb342', honey: '#ffda7c',
  flax: '#f9e3b2', paper: '#fffaf0', white: '#fffef8',
}
const { ink, lapis, coral, carmine, gold, honey, leaf, fir, laurel, paper, white } = pigments
const group = (transform, content) => `<g transform="${transform}">${content}</g>`
const around = (x, y, angle, content) => group(`rotate(${angle} ${x} ${y})`, content)
const at = (x, y, content, scale = 1) => group(`translate(${x} ${y}) scale(${scale})`, content)
const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join('')
const pair = fn => [-1, 1].map(fn).join('')
const paint = (fill, stroke = 'none', w = 1) => `fill="${fill}" stroke="${stroke}" stroke-width="${w}"`
const shape = (d, ...colour) => `<path d="${d}" ${paint(...colour)}/>`
const line = (d, colour, w = 1) => shape(d, 'none', colour, w)
const oval = (x, y, rx, ry, ...c) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" ${paint(...c)}/>`
const disk = (x, y, r, ...c) => oval(x, y, r, r, ...c)
const box = (x, y, w, h, ...c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${paint(...c)}/>`

function star(x, y, r, colour = gold) {
  return at(x, y, shape('M0-12 Q1-1 10 0 Q1 1 0 12 Q-1 1-10 0 Q-1-1 0-12Z', colour), r / 12)
}

async function letters() {
  const fonts = resolve(__dirname, '../../frontend/node_modules/@fontsource-variable/cormorant-garamond/files')
  const bytes = await readFile(resolve(fonts, 'cormorant-garamond-latin-wght-normal.woff2'))
  const face = fontkit.create(Buffer.from(await decompress(bytes))).getVariation({ wght: 700 })
  return (s, x, y, height, maxWidth, colour, spacing = 26) => {
    const { glyphs, positions, advanceWidth } = face.layout(s)
    const w = advanceWidth + spacing * (glyphs.length - 1)
    const scale = Math.min(height / face.capHeight, maxWidth / w)
    let offset = -w / 2
    return group(`translate(${x} ${y}) scale(${scale} -${scale})`, glyphs.map((g, i) => {
      const { xOffset, yOffset, xAdvance } = positions[i]
      const path = at(offset + xOffset, yOffset, shape(g.path.toSVG(), colour, colour, 12))
      offset += xAdvance + spacing
      return path
    }).join(''))
  }
}

// A gilt disc, eight petals, and a curling acanthus frond at each corner.
function rosette(x, y, size) {
  return at(x, y, disk(0, 0, 23, gold, ink, 2)
    + repeat(8, i => around(0, 0, i * 45, oval(0, -13, 5.3, 8, i % 2 ? carmine : lapis, white, 1.5)))
    + disk(0, 0, 8.5, honey, ink, 1.3) + disk(0, 0, 5, gold), size / 23)
}

function flourish() {
  return shape('M0 0 Q-9-23 13-38 Q12-29 17-28 Q39-57 71-45 Q45-41 39-30 Q64-37 73-25 Q52-28 39-16 L35-21 Q21-10 3-10Z', leaf, fir, 2)
    + line('M-3 4 Q17-40 51-41', honey, 2.8)
    + line('M23-29 Q45-31 45-9 Q45 2 34 3 Q23 0 33-9', fir, 2.5)
    + disk(33, -9, 6, gold, ink, 1.7)
    + shape('M49-7 Q59-18 80-13 Q67-1 49-7Z', laurel)
}

const windowPath = 'M97 489V296 C97 205 180 171 240 158 Q275 150 300 135 Q325 150 360 158 C420 171 503 205 503 296 V489Z'
function mount(number, title, scene, write) {
  const rubric = number % 2 ? lapis : carmine
  const corner = group('translate(57 57) scale(.89 .52)', flourish())
    + group('translate(57 57) rotate(90) scale(.91 -.52)', flourish()) + rosette(57, 57, 25)
  const edges = pair(side => group(`translate(300 300) scale(${side} 1) translate(-300 -300)`,
    corner + group('translate(0 600) scale(1 -1)', corner)
    + line('M45 138 Q88 177 59 217 T59 300 T59 383 T45 462', fir, 3)
    + repeat(4, i => at(59, 176 + 83 * i,
      disk(0, 0, 10, gold, ink, 2) + disk(-3, -3, 3, white)
      + group(`scale(${i % 2 ? -1 : 1} 1)`, shape('M0 11 Q-2 33-22 33 Q-18 15 0 11Z', leaf)
        + shape('M0-11 Q-5-28-20-35 Q-21-19 0-11Z', coral))))
    + line('M139 55H258 M139 546H224', gold, 3)
    + star(242, 546, 11) + disk(269, 55, 4, carmine)))
  return box(0, 0, 600, 600, paper)
    + box(25, 25, 550, 550, 'none', rubric, 4) + box(32, 32, 536, 536, 'none', gold, 3)
    + edges + star(300, 55, 16)
    + write(title, 300, 121, 51, 383, ink)
    + `<clipPath id="frame${number}"><path d="${windowPath}"/></clipPath>`
    + `<g clip-path="url(#frame${number})">${scene}</g>`
    + line(windowPath, ink, 10) + line(windowPath, gold, 6)
    + line('M98 503H502', rubric, 5)
    + write(['I', 'II', 'III', 'IV', 'V', 'VI'][number], 300, 558, 32, 80, rubric)
}

module.exports = { ...pigments, group, at, around, repeat, pair, shape, line, oval, disk, box, star, rosette, letters, mount }
