// Run with Node and sharp after Blender has rendered the requested previews.
const { readFile, mkdir, writeFile } = require('node:fs/promises')
const { resolve } = require('node:path')
const sharp = require('sharp')

const renders = resolve(__dirname, 'renders')
const stage = resolve(__dirname, '../../frontend/public/game/assets/stage')
const reels = { film: 'film/0073.png', flight: 'flight-cover.png' }
const sets = [
  'camerino', 'vigilia', 'corteo', 'corsa', 'spada', 'archivio',
  'spread-1', 'spread-2', 'spread-3',
  'palazzo', 'duomo', 'santamaria', 'rocca', 'guide-1', 'guide-2', 'guide-3', 'guide-4', ...Object.keys(reels),
]

async function poster(name, verify) {
  if (!sets.includes(name)) throw new Error('Unknown set ' + name)
  const file = resolve(stage, name + '.webp')
  const film = reels[name]
  const source = sharp(resolve(renders, film || name + '.png'))
  if (film) source.resize(960)
  const bytes = await source.webp({ quality: film ? 86 : 90 }).toBuffer()
  if (verify) {
    if (!bytes.equals(await readFile(file))) throw new Error('Rebuild ' + name + '.webp')
  } else {
    await writeFile(file, bytes)
  }
  console.log(name, bytes.length)
}

async function main(args) {
  const verify = args.includes('--verify')
  const names = args.filter(arg => arg !== '--verify')
  if (!verify) await mkdir(stage, { recursive: true })
  for (const name of names.length ? names : sets) await poster(name, verify)
}

main(process.argv.slice(2)).catch(error => {
  console.error(error.message)
  process.exitCode = 1
})
