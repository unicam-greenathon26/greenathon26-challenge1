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

function night() {
  return box(0, 0, 600, 600, ink)
    + repeat(54, i => {
      const x = 98 + (599 * i) % 402
      const y = 152 + (443 * i) % 279
      return i % 4 ? disk(x, y, 1 + (i % 3), i % 5 ? paper : gold) : star(x, y, 5 + i % 13)
    })
}

function eve() {
  const town = shape('M41 495V358H94V293L114 273L135 293V323H147V251L165 219L182 251V308L212 285L243 308V334H345V279L364 265L384 279V309L407 298L438 312V240L456 209L474 240V336H534V495Z', lapis)
    + line('M151 263H180M441 252H471', sky, 5)
    + repeat(2, i => at(165 + i * 291, 276, line('M-5 0V15M5 0V15', honey, 5)))
    + repeat(15, i => box(114 + i * 26, 347 - 11 * (i % 3), 10, 15, i % 2 ? honey : gold))
    + shape('M63 350L123 374L178 358L253 412H419L480 360L538 386V507H61Z', ink)
  const flames = shape('M235 428C185 379 209 358 195 322Q237 337 242 365C217 286 287 291 263 215Q300 239 294 263Q333 216 301 184C375 210 323 304 367 333Q379 315 371 294C437 341 378 369 400 383Q392 422 351 434Z', coral, carmine, 6)
    + shape('M270 438Q208 400 221 358Q237 378 251 379Q236 342 271 289Q267 328 295 338Q318 304 315 249C352 282 325 325 356 360Q373 353 376 331Q397 408 323 438Z', gold)
    + shape('M280 436Q250 408 263 356Q269 369 286 372Q312 361 311 311C354 356 305 358 339 386Q350 383 358 369Q359 408 322 435Z', paper)
  const wood = pair(s => around(300, 444, 10 * s,
    box(186, 429, 228, 29, umber, ink, 4)
    + line('M205 438H394 M226 447H356', blush, 3)
    + oval(300 + 110 * s, 443, 12, 15, gold, ink, 3) + oval(300 + 110 * s, 443, 5, 9, umber)))
  return night() + shape('M233 182A38 38 0 1 0 278 230Q225 239 233 182Z', gold)
    + town + flames + wood
    + pair(s => repeat(4, i => at(294 + s * (92 - 12 * i), 300 - 24 * i,
      around(0, 0, -s * (8 + 4 * i), oval(0, 0, 4, 9 - i, i % 2 ? gold : coral)))))
    + repeat(7, i => star(153 + i * 48, 467 + i % 3 * 5, i % 2 ? 5 : 8))
}

function drum() {
  const drum = box(-107, -57, 214, 133, carmine, ink, 6)
    + oval(0, 75, 107, 30, gold, umber, 5)
    + shape('M-107-44Q0-2 107-44V72Q0 105-107 72Z', coral)
    + box(-12, -24, 24, 106, carmine)
    + line('M-105-35L-81 78L-54-21L-28 85L0-17L27 85L54-21L80 78L105-35', flax, 8)
    + line('M-107 66Q0 106 107 66M-107-40Q0 6 107-40', umber, 10)
    + line('M-107 71Q0 111 107 71M-107-44Q0 1 107-44', gold, 8)
    + oval(0, -60, 108, 27, gold, umber, 5) + oval(0, -63, 94, 19, paper, umber, 3)
    + repeat(4, i => disk(-81 + i * 54, 80 - (i % 3 ? 0 : 7), 7, gold, ink, 3))
    + rosette(0, 42, 27)
  const sticks = pair(s => at(s > 0 ? 391 : 197, s > 0 ? 260 : 268, group(`scale(${s} 1)`,
    line('M50-30L-52 35', umber, 16) + line('M49-32L-51 33', gold, 9)
    + disk(-57, 37, 14, honey, umber, 4))))
  return box(0, 0, 600, 600, lapis) + sun(300, 287, 86)
    + pair(s => group(`translate(300 0) scale(${s} 1)`,
      shape('M70 373Q126 358 153 300L153 356L202 332Q172 418 97 426L145 448L119 467Q31 455 70 373Z', carmine, ink, 4)
      + line('M97 400Q138 382 162 356M84 428L122 449', gold, 4)
      + star(101, 238, 15, honey) + star(160, 283, 11)
      + star(54, 185, 7) + disk(149, 215, 5, gold)
      + repeat(5, i => around(120 + i * 22, 474 - i * 12, i * 12,
        oval(120 + i * 22, 474 - i * 12, 8, 24, i % 2 ? laurel : leaf)))))
    + at(300, 368, around(0, 0, -9, drum)) + sticks
}

module.exports = { town, districts, eve, drum }
