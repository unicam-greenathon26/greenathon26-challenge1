// Regenerate the two embedded textures from the vector originals.
const { readFile, writeFile } = require('node:fs/promises')
const { resolve } = require('node:path')
const sharp = require('sharp')
const { gold, at, letters, mount } = require('./illumination.cjs')
const { town, districts, eve, drum, race, owl } = require('./prints.cjs')

const titles = ['CAMERINO', 'I TERZIERI', 'LA VIGILIA', 'IL CORTEO', 'LA CORSA', 'PIP']

async function run() {
  const write = await letters()
  const art = [town, districts, eve, drum, race, owl].map((draw, n) =>
    at(n % 3 * 600, Math.floor(n / 3) * 600, mount(n, titles[n], draw(write), write))).join('')
  if (/undefined|NaN/.test(art)) throw new Error('Bad drawing coordinate or colour')
  const print = `<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1200"
    stroke-linejoin="round" stroke-linecap="round">${art}</svg>`

  // One common base colour and one glTF metallic/roughness map. Paint
  // every occluding shape in order, preserving the edges on the gold.
  const metal = print.replace(/#[a-f0-9]{6}/gi, v => v === gold ? '#ff50b8' : '#ffd100')
  for (const [file, source, width, colours] of [
    ['almanac.png', print, 1800, 224],
    ['almanac-gold.png', metal, 900, 48],
  ]) {
    const bytes = await sharp(Buffer.from(source), { density: 180 })
      .removeAlpha().resize(width).png({ palette: true, colours, dither: 0, effort: 8 }).toBuffer()
    const out = resolve(__dirname, file)
    if (process.argv.includes('--verify')) {
      if (!bytes.equals(await readFile(out))) throw new Error('Regenerate ' + file)
    } else await writeFile(out, bytes)
    console.log(file, bytes.length)
  }
}

run().catch(error => {
  console.error(error)
  process.exitCode = 1
})
