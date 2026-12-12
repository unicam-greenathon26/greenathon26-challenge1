// Pack the backlit Cycles pass in reading order for the two stepped CSS animations.
const { resolve } = require('node:path')
const sharp = require('sharp')

const columns = 16, rows = 12

async function plates(folder, tile) {
  const tiles = []
  for (let i = 0; i < columns * rows; i++) {
    const input = resolve(__dirname, 'renders', folder, String(i + 1).padStart(3, '0') + '.png')
    const { data, info } = await sharp(input).raw().toBuffer({ resolveWithObject: true })
    if (info.width !== tile || info.height !== tile || info.channels !== 4) {
      throw Error('Expected a transparent ' + tile + 'px square in ' + input)
    }
    let area = 0
    for (let j = 0; j < tile * tile; j++) {
      if (data[j * 4 + 3] < 8) continue
      const x = j % tile, y = Math.floor(j / tile)
      if (Math.min(x, y, tile - x - 1, tile - y - 1) < 3) throw Error('Clipped wingtips in ' + input)
      area++
    }
    if (area < 80) throw Error('Missing silhouette in ' + input)
    tiles.push({ input, left: i % columns * tile, top: Math.floor(i / columns) * tile })
  }
  const create = { width: tile * columns, height: tile * rows, channels: 4, background: '#00000000' }
  return sharp({ create }).composite(tiles)
}

async function publish() {
  const film = await plates('sky', 96)
  const result = await film.webp({ quality: 81, alphaQuality: 85, effort: 6 })
    .toFile(resolve(__dirname, '../../frontend/public/panorama/swift.webp'))
  console.log(columns * rows, 'frames', Math.round(result.size / 1024) + ' KiB')
}

module.exports = { plates }

if (require.main === module) publish().catch(error => { console.error(error); process.exitCode = 1 })
