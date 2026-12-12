// Publish the stills or three-second camera moves produced by atlas.py.
const { readFile, mkdir, writeFile, mkdtemp, rm, rename } = require('node:fs/promises')
const { existsSync } = require('node:fs')
const { execFileSync } = require('node:child_process')
const { resolve } = require('node:path')
const sharp = require('sharp')

const renders = resolve(__dirname, 'renders/atlas')
const root = resolve(__dirname, '../../frontend')
const layouts = { wide: [1584,720], tall: [880,1080] }
const size = (name, buffer) => console.log(name, Math.round(buffer.length / 1024) + ' KiB')

async function still(folder, dest, place, width, height) {
  const img = sharp(resolve(folder, place + '.png'))
  const meta = await img.metadata()
  if (meta.width !== width*1.5 || meta.height !== height*1.5) throw Error('Expected 150% stills')
  if (place !== 'town') img.resize(width)
  const data = await img.webp({ quality: place === 'town' ? 86 : 87, effort: 5 }).toBuffer()
  await writeFile(resolve(dest, place + '.webp'), data)
  size(place, data)
}

async function motion(folder, dest, place, width, height) {
  const temp = await mkdtemp(resolve(dest, 'encoding-'))
  const output = resolve(temp, place + '.mp4')
  try {
    execFileSync('ffmpeg', [
      '-v','error','-xerror','-framerate','24','-start_number','1',
      '-i',resolve(folder, place, '%04d.png'),'-an','-frames:v','72',
      '-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p',
      '-c:v','libx264','-threads','6','-preset','slow','-crf','20',
      '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
      '-movflags','+faststart',output,
    ])
    const { streams } = JSON.parse(execFileSync('ffprobe', [
      '-v','error','-show_streams','-of','json',output,
    ]))
    const [v] = streams
    if (streams.length !== 1 || v.codec_name !== 'h264' || Number(v.nb_frames) !== 72 ||
        v.width !== width || v.height !== height || v.r_frame_rate !== '24/1') {
      throw Error('Expected a complete 3-second camera move for '+place)
    }
    execFileSync('ffmpeg', ['-v','error','-xerror','-i',output,'-f','null','-'])
    size(place, await readFile(output))
    await rename(output,resolve(dest, place + '.mp4'))
  } finally {
    await rm(temp, { recursive: true, force: true })
  }
}

async function publish(mode, selected) {
  if (!['stills','motion'].includes(mode)) throw Error('Choose stills or motion')
  const pins = {}
  const available = []
  for (const [layout,[w,h]] of Object.entries(layouts)) {
    const folder = resolve(renders, layout)
    const dest = resolve(root, 'public/atlas', layout)
    await mkdir(dest, { recursive: true })
    pins[layout] = JSON.parse(await readFile(resolve(folder, 'pins.json')))
    console.log(layout)
    if (mode === 'stills') await still(folder, dest, 'town', w, h)
    for (const site of Object.keys(pins[layout])) {
      if (mode === 'stills') await still(folder, dest, site, w, h)
      else {
        const key = layout + '/' + site
        if (!selected.length || selected.includes(key)) await motion(folder, dest, site, w, h)
        if (existsSync(resolve(dest, site + '.mp4'))) available.push(key)
      }
    }
  }
  if (mode === 'stills') {
    await writeFile(resolve(root, 'src/atlas-pins.json'), JSON.stringify(pins, null, 2)+'\n')
  } else {
    if (selected.some(key => !available.includes(key))) throw Error('Unknown camera selection')
    await writeFile(resolve(root, 'src/atlas-clips.json'), JSON.stringify(available, null, 2)+'\n')
  }
}

publish(process.argv[2], process.argv.slice(3)).catch(error => {
  console.error(error)
  process.exitCode = 1
})
