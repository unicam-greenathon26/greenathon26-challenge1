// Six original miniatures. The spread at each pause tells one part of the story.
const { ink, lapis, sky, air, fir, leaf, laurel, coral, carmine, umber, blush,
  gold, honey, flax, paper, white, at, group, around, pair, repeat,
  shape, line, oval, disk, box, star, rosette } = require('./illumination.cjs')

function sun(x, y, radius) {
  return at(x, y, repeat(24, i => around(0, 0, i * 15,
    shape(`M-5-49L0-${i % 2 ? 68 : 79}L5-49Z`, i % 2 ? gold : honey)))
    + disk(0, 0, 53, gold, honey, 5) + disk(0, 0, 43, honey)
    + disk(0, 0, 39, gold), radius / 53)
}

function valley() {
  return shape('M67 360L107 331L121 335L193 276L237 301L306 252L403 309L442 272L528 306V499H62Z', sky)
    + shape('M140 317L193 276L237 301L196 290L180 303L182 294ZM250 295L306 252L358 284L322 274L294 290L301 269Z', paper)
    + shape('M68 328Q160 284 300 337L437 301Q475 299 544 308V505H68Z', fir)
    + shape('M75 310Q180 356 247 326Q441 257 573 381V493H75Z', leaf)
    + shape('M55 410Q152 337 255 350T525 332V500H55Z', laurel)
}

function cypress(x, y, s = 1) {
  return at(x, y, shape('M0 0C-22-9-13-72 0-98C12-78 20-9 0 0Z', fir, ink, 2)
    + line('M0-15L0-76M0-31L-8-45M0-48L6-57', laurel, 2) + box(-2, -15, 4, 22, ink), s)
}

function houses(x, y, n, scale = 1) {
  return at(x, y, repeat(n, i => at(i * 42, -7 * ((i * 13 + 1) % 4),
    box(0, 0, 42, 62, [paper, blush, flax][i % 3], ink, 2)
    + shape('M0 0L21-14L42 0Z', coral, umber, 3) + line('M-3 0H44', carmine, 6)
    + repeat(3, j => box(6 + 12 * j, 9, 6, 12, ink)) + box(16, 33, 11, 28, umber))), scale)
}

function town() {
  const belfry = shape('M-6-21H6L20 0H-20Z', leaf, ink, 3)
    + box(-19, 0, 38, 130, blush, ink, 3)
    + line('M-21 1H21M-22 41H22M-20 76H20', paper, 7)
    + shape('M-11 34V19A11 11 0 0 1 11 19V34Z', ink)
    + shape('M-7 30Q-3 28-4 23Q0 15 4 23Q3 28 7 30Z', gold)
    + disk(0, 57, 13, paper, umber, 2) + line('M-6 57H0V50', ink, 3)
    + box(-5, 85, 10, 25, umber) + star(0, -25, 13)
  return box(0, 0, 600, 600, air) + sun(300, 240, 66)
    + pair(s => at(300 + 138 * s, 245 + s * 22, line('M-43 0H35M-20-10H16', white, 5)))
    + valley() + pair(s => cypress(300 + s * 132, 374, 1.07) + cypress(300 + s * 153, 380, .74))
    + pair(s => at(300 + s * 86, 223, belfry))
    + box(231, 291, 138, 64, flax, ink, 4)
    + box(283, 303, 34, 52, umber) + line('M300 313V353', gold, 3)
    + pair(s => [29, 48, 65].map(d => box(294 + s * d, 283, 12, 72, paper, blush, 2)).join(''))
    + shape('M220 288L300 244L380 288Z', paper, umber, 4)
    + shape('M244 281L300 253L356 281Z', coral) + star(300, 271, 12, honey)
    + line('M219 292H381M218 355H382M207 367H393', paper, 8)
    + houses(70, 395, 11) + houses(49, 451, 9, 1.32)
    + shape('M79 428Q316 495 550 421V515H88Z', fir)
    + pair(s => cypress(300 + s * 154, 505, 1.16) + cypress(300 + s * 180, 501, .9))
    + repeat(13, i => disk(186 + i * 19, 467 + i % 2 * 11, 4, i % 2 ? coral : gold))
}

function districts(write) {
  // The three emblems repeat the stitches on the podium standards.
  const dove = repeat(3, i => at((i - 1) * 22, i === 1 ? 18 : 28,
    shape('M-16 7A16 19 0 0 1 16 7L13 16H-13Z', gold, umber, 1.8)))
    + line('M-11-3V8M-5-3V7', gold, 3)
    + shape('M-36-17L-46-22L-35-24Z', gold)
    + shape('M-37-22C-32-37-18-29-15-23C0-16 13-6 31-15L41-3L17-4Q-23 13-31-16Z', paper)
    + shape('M-10-13Q-7-32 19-43L15-34L26-37L22-30L31-31Q23-15-2-9Z', white)
    + disk(-30, -23, 2.7, ink)
  const grain = repeat(3, i => around(0, 26, (i - 1) * 24,
    line('M0 46V-36', gold, 4) + oval(0, -37, 4, 11, gold)
    + repeat(4, j => pair(s => around(s * 5, j * 9 - 26, 39 * s,
      oval(s * 5, j * 9 - 26, 3.2, 8, j % 2 ? honey : gold))))))
    + line('M-13 22L14 17M-12 17L11 24', white, 5)
  const log = line('M0-19V8', umber, 4) + box(-44, -46, 88, 23, fir)
    + write('MEDIUM', 0, -29, 11, 76, paper)
    + box(-30, 5, 63, 24, umber) + line('M-28 11H28M-30 20H26', blush, 3)
    + oval(-30, 17, 7, 12, gold, umber, 3) + oval(-30, 17, 3, 7, umber)
    + line('M-3 39L3 26V5Q22-16 14 2Q9 7 1 2Q-8-10-15-6Q-21 4-2 4V27L7 38', gold, 4)
  const emblems = [dove, grain, log]
  return box(0, 0, 600, 600, air) + sun(300, 207, 48) + valley()
    + houses(78, 450, 11)
    + repeat(3, i => at(300 + (i - 1) * 119, i === 1 ? 210 : 248,
      line('M0-19V10', umber, 6) + disk(0, -20, 7, gold, ink, 2)
      + shape('M-52 0H52V96Q48 125 0 148Q-48 125-52 96Z', [carmine, lapis, white][i], ink, 9)
      + line('M-52 0H52V96Q48 125 0 148Q-48 125-52 96Z', gold, 5)
      + at(0, 68, emblems[i]) + star(0, 126, 8)
      + line('M-57 0H57', umber, 8) + line('M-57-2H57', gold, 4)))
    + pair(s => cypress(300 + s * 182, 496, 1.42))
}

module.exports = { town, districts }
