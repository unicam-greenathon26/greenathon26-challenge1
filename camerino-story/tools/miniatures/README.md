# Camerino in motion

## Watch, play and edit

Open **Kids mode** from the homepage. Pick **Watch film** for *Pip and the Palio* or choose **Walk the town** and a costume to follow the course. On phones, use the play triangle and gamepad. Arrow keys, a drag or **Spin** turn the tabletop. **Look closer** opens a zoomable view. Pausing also stops idle movement on the walk. The town map opens from the street name.

Use **I spy** (the magnifying glass with a star) to play six untimed rounds, beginning in any chapter. Touch the object, choose **Hint** to track it as it moves, or choose **Words** for keyboard and screen-reader play. After six finds, turn Pip’s medal over to see the town’s three towers. Closing the activity returns to the chapter you opened it from.

Use the speaker button for the interactive sounds. It starts off. The drum hits, page turns, running feet and wing beats follow the animation clock. Pausing motion leaves the background music and ambience available. The switch follows you into the town. Opening the film, an archive sheet or the map quiets the game mix. Closing the page releases the audio.

*Pip and the Palio* follows the festival from the first bonfire to the finish, then visits the archive. Each of its six scenes links back to a live, rotatable miniature.

*Pip over Camerino* leaves the tabletop for a 30-second flight. Choose it in the player or select **Fly over Camerino** on the walking map. Pip takes off from the rolled map at San Venanzio, swoops through Palazzo Ducale, climbs between the cathedral bells, races past Santa Maria in Via and lands at the Rocca. **Walk here** visits the matching stop. With WebGL unavailable, each flight scene leads back to a related chapter.

Each film has captions for the music and sounds. The English and Italian scene guides describe the action and also work if playback fails. The player fetches each movie only on a play request.

The web assets live in [the stage folder](../../frontend/public/game/assets/stage/). The 19 binary glTF files contain 23 animation clips. The guide has separate idle, walk, run and glide actions. Pip has two actions for perching and flying. The other sets each have one timeline with synchronized joints. The animated cast, lenses, movement, lights, music and sound effects are built here. The homepage artwork has [separate prompts and references](../panorama-prompts.md).

| File | Scene | Motion |
| --- | --- | --- |
| `camerino` | Meeting Pip | A wave, the owl and the bell towers |
| `vigilia` | The eve | Drummers, candles and a bonfire |
| `corteo` | The procession | Embroidered costumes and drums |
| `corsa` | The footrace | Three runners, foot contacts and moving paving |
| `spada` | The finish | The podium, cheering and falling confetti |
| `archivio` | The archive | Pip reads, flies up and winks over an illustrated book |
| `medal` | I spy reward | One full turn, six stars, moving ribbons and Pip’s bow |
| `guide` | The visitor | Four liveries, two strides, a resting pose and a folded map to ride |
| `pip` | The flying companion | Feather strokes, gliding, landing and blinking on the guide’s satchel |
| `swift` | Birds above the squares | Swept wings, folding wrists and a fanned tail in an eight-second bank |
| `piazza` | San Venanzio | Church square, greenery and flickering fire |
| `navata` | The basilica interior | The gathering, chandeliers and candles |
| `mercato` | Four festival shops | Moving signs and awnings above a sweet shop, florist, bookshop and pasta stand |
| `festa` | The street cast | Banners and spectators in staggered groups |
| `ducale` | The palace gate | Two embroidered banners with linked folds over the arch |
| `palazzo` | Palazzo Ducale | Pip in the courtyard |
| `duomo` | Camerino Cathedral | A pair of swinging bells and two pigeons |
| `santamaria` | Santa Maria in Via | Swifts above the church |
| `rocca` | Rocca Borgesca | The tower and fountain |

## Rebuild the models

The site runs from committed assets. Rebuilding the art is optional. Commands below start at the Git root and use Blender 5.3.1 on macOS. Set `BLENDER` to the executable on another platform. Keep a separate copy of hand-edited projects before regenerating. These commands overwrite their named outputs.

```sh
cd tools/miniatures
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
render_project() {
  "$BLENDER" --factory-startup --background --python-exit-code 1 --python "$1" -- "${@:2}"
}
render_project build.py --preview
render_project walker.py --preview
render_project companion.py
render_project swifts.py --preview
render_project piazza.py
render_project navata.py
render_project festa.py
render_project medal.py --preview
render_project mercato.py --preview
render_project ducale.py --preview
render_project landmarks.py --preview palazzo duomo santamaria rocca
```

The function above uses Bash or Zsh. Use `render_project build.py --preview vigilia` to rebuild a single chapter. Blender writes editable sets to `renders/` and exports the glTF files to the web folder. Preview renders provide still images for the guide picker, reduced-capability devices and loading states.

### Light and materials

The six chapters, four landmarks and medal use ten finishes. Select a mesh in **Sets** and open Material Properties to change the linen, clay, brass, leather, oak, paper, down, enamel, glass or iridescent plumage. These are native Cycles nodes. Solid view shows the underlying Glaze colour. Use Render Image for the surface texture, reflections and rounded silhouettes.

The live stage keeps the materials on one mesh per joint. [Blender’s custom glTF attributes](https://docs.blender.org/manual/en/5.3/addons/scene_gltf2.html) carry a `_FINISH` index to the [Three.js physical material](https://threejs.org/docs/pages/MeshPhysicalMaterial.html). The thread and grain follow the moving part in its own coordinate system. The painted and metallic areas reflect a small [prefiltered lighting environment](https://threejs.org/docs/pages/MeshStandardMaterial.html) with four broad panels. A device without a renderable floating-point target uses direct light and a stronger sky fill. The cloth response follows the distinction between [sheen and specular highlights](https://google.github.io/filament/Filament.html#materialsystem/clothmodel). The tabletop key light adapts [percentage-closer soft shadows](https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf) to an orthographic light. The edge of a shadow softens as it falls farther from a figure.

### Acting and movement

The guide and Pip share one flight curve. As the owl rises, the guide looks up. The procession has a separate exchange of glances. [Andrist and colleagues on eye and head coordination](https://graphics.cs.wisc.edu/Papers/2012/APMG12a/) and [Shawn Kelly on timing a blink](https://www.animationmentor.com/blog/blink-for-a-reason-acting-advice-from-ilm-lead-animator-shawn-kelly/) informed the order of the eye, brow and head movements. Each character has its own cues in `expressions.py`.

Each drumstick pivots within its player’s grip. The end reaches the head on the beat and springs up ahead of the elbow. For the mechanics see [Thom Hannum on the fulcrum](https://percussion.org/basic-snare-drum-technique-2/) and [Sofia Dahl on the rebound](https://vbn.aau.dk/ws/portalfiles/portal/65339564/Dahl_J_AST_review_submi.pdf#page=4).

For the footrace, `track.py` moves the paving backwards. The toe stays with the same stone during a push and the knee bends to reach it. This constraint draws on [Kovar, Schreiner and Gleicher on foot contact](https://graphics.cs.wisc.edu/Papers/2002/KSG02/). The race and podium use 96 motion samples per second on the web to preserve the contacts between film frames. The editable projects keep the 24 fps timeline with fractional keys. The sound effects use the same staggered rhythm as the runners.

The Santa Maria shot reverses that setup. A runner travels over a stationary carpet, with an opposite arm swing and a small upper-body turn inspired by [research on arm swing and torso rotation](https://pubmed.ncbi.nlm.nih.gov/39900823/). The 11 cycles in six seconds are an animation choice. `films.strikes` provides the timing for both feet. `check_sprint.py` compares the subdivided boot geometry with the finish stripe and checks the impact poses for all three runners against the 66 audio cues.

The crowd tracks the runner in the red cap, turning and waving at slightly different times. The six drummers by the basilica wait for four accents. At Santa Maria a second group plays twenty faster beats. `films.drum_slots` drives both performances and the original score. `check_flight.py` runs `check_festival.py` to compare each stick with the moving drumhead every quarter of a frame.

On the approach to Piazza Cavour, `clay_roof.py` lays small tapered covers over flat pans. The open ends show at the eaves. The course lengths, overlap and profile draw on [ANDIL’s drawings of traditional roof coverings](https://www.cottocusimano.com/Resources/schede-prodotto/andil-coppi.pdf#page=21) and [an Italian terracotta catalogue](https://www.fbm.it/public/images/documentazione/cataloghi/coperture_2024.pdf#page=32). The model varies the colours across the slope. Neighbouring houses share a roof edge and reuse meshes of the same size and glaze.

At the Rocca, each of nine spouts sends a parabolic stream into the pool. The cross-section narrows as the water accelerates, following [the continuity relation](https://openstax.org/books/university-physics-volume-1/pages/14-5-fluid-dynamics). Separate beads suggest [the breakup of a jet](https://ocw.mit.edu/courses/18-357-interfacial-phenomena-fall-2010/04759cfc15c79928ca9f72a18b3864dd_MIT18_357F10_lec_all.pdf#page=44). Two shape keys carry an outward wave from each impact. These are animated approximations. The tabletop scales the film set down by a factor of 3.27 and preserves the timing.

Each cathedral bell has a hollow sound bow and a separate clapper. The [Cambridge study of bell dynamics](https://www.repository.cam.ac.uk/items/ce0c5564-d5ca-4ee3-8d89-ca165cd3a078) informed the delay and rebound. These movements are choreographed for the miniatures. In the film, `films.BELLS` drives both the original soundtrack and the strikes. In the square, the clappers hit at frames 21, 64 and 137 of each eight-second loop, counting from zero. The upper bell answers a fourth above the lower one using [Web Audio playback rate](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode/playbackRate). `check_chimes.py` checks the moving assemblies and measures the clapper gap at each cue.

On close shots, a ring of amber darkens under the upper eyelid. Flecks follow the curve of the crown. [The spotted plumage of the little owl](https://www.oiseaux.net/en/oiseaux/little.owl.html) inspired the markings. Pip is a fictional mix of owl features.

The owl has a separate performance for the moving camera. Select **Grip** in the departure shot to see the shape key that bends the toes around the roll. On the way down, the feet reach ahead and the tail opens. After contact the body dips, then the wrists fold. The arrangement of the toes draws on [Cornell’s guide to raptor feet](https://academy.allaboutbirds.org/all-about-raptor-feet/). [Perching experiments with parrotlets](https://elifesciences.org/articles/46415) and [Oxford’s observations of hawks](https://www.ox.ac.uk/news/2022-06-30-hawk-has-landed-braking-mid-air-prioritise-safety-over-energy-or-speed) suggested the timing of the reach and braking. The wing poses and tilt are stylised for Pip’s proportions.

### The eve

Compare the portico and the wheel of the window with the [local photograph](../../frontend/public/game/assets/photos/basilica-san-venanzio.jpg) and [the city guide](https://turismo.comune.camerino.mc.it/luogo/basilica-di-san-venanzio/). The stage reuses the carved entrance and six columns from the street, with the back wall shortened to suit the oval plinth. The scene brings together a few moments of the celebration in one setting.

Select **Column of fire** in `vigilia.blend` and open the Shader Editor. A four-dimensional noise field rises through a tapering volume. Two coordinates trace a circle so that the last frame meets the first. The [volume coefficients](https://docs.blender.org/manual/en/5.3/render/shader_nodes/shader/volume_coefficients.html) set absorption and emitted light independently. The [procedural fire work by Fuller and colleagues](https://web.cs.ucdavis.edu/~hamann/FullerKrishnanMahrousHamannJoyFirePaperFor_I3D2007AsSubmitted11012006.pdf#page=1) informed the moving shape. No simulation cache is needed.

The interactive scene reads the height of the animated flame meshes in Blender’s export. It draws 28 or 44 sections of a [small 3D texture](https://threejs.org/docs/pages/Data3DTexture.html) in a single call, from back to front. The [volume slicing technique](https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-39-volume-rendering-techniques) lets the near logs and falling shadows remain visible through the fire while you turn the stage.

### Silk and confetti

Each standard in the podium scene has a connected chain of fourteen bones. A small permanent gather runs across the fabric. The traveling wave moves the fabric, metallic trim and stitches together. The game and the film use the same deformation. In Blender, select one of the **Standard folds** armatures and enter Pose Mode to adjust a ripple.

The embroidery is an original interpretation of the festival’s descriptions. [Sossanta](https://www.corsaallaspada.it/i-terzieri/terziero-di-sossanta/) has a white dove and three hills. [Muralto](https://www.corsaallaspada.it/i-terzieri/terziero-di-muralto/) has a sheaf of wheat. [Di Mezzo](https://www.corsaallaspada.it/i-terzieri/terziero-di-mezzo/) has a log tied around the middle and a green ribbon.

The confetti alternates the fluttering and tumbling patterns seen in [falling plates](https://ecommons.cornell.edu/entities/publication/06483654-e7b8-4900-8922-42bc3b6c7bfa). A vertical drag model and hand-timed lateral motion keep the paper clear of the performer. At the street finish, `confetti.burst` launches two fans of 78 bent strips. It checks the closest approach between each pair along their linear keyframe segments. The flight check tests the assembled meshes for collisions and casts rays from the camera to all eight pupils during the shower.

### The book in the archive

Open [the archive](http://127.0.0.1:5174/game/#archivio). Tap the book on its stand or choose **Pip’s book**. Drag a page, tap the left or right side, or use the arrow keys to turn the leaves. Escape returns to the stage at the same moment. If the scene is unavailable, the reader uses three Cycles stills from `spreads.blend`.

The six drawings tell a new story about the festival. A [Book of Hours from the 1460s](https://www.christies.com/en/lot/lot-5210101), attributed to the Marche and possibly Camerino, suggested the curling leaves and gold discs. For further reading see the Met’s [Italian manuscript painting exhibition](https://www.metmuseum.org/exhibitions/listings/2003/italian-manuscript-painting) and the study of [handmade papers from Camerino and Fabriano](https://doi.org/10.1016/j.culher.2019.07.014).

The drawing and the metallic plate are both packed into `archivio.blend`. Select **Page turn** in the Shader Editor to edit either texture. The green channel of the second plate controls roughness and blue controls the metal fraction. Gold responds to the moving light angle even when two pages share a material.

Each turning sheet has twenty linked bones. One corner leads the other because the curl axis sits at a slight angle to the spine. The motion uses an animated bend with straight rulings, informed by [ETH Zurich’s work on developable surfaces](https://igl.ethz.ch/projects/book-simulation/). Both sides are painted independently. The `LEAVES` markers in `films.py` also time the rustles in the stereo master.

The two PNG files are included for a normal Blender rebuild. To change the drawings, edit `prints.cjs` and `illumination.cjs`. With the frontend dependencies installed, run the following in this folder, then rebuild the archive model.

```sh
npm install --prefix renders --no-save --package-lock=false sharp@0.35.6 fontkit@2.0.4 wawoff2@2.0.1
NODE_PATH="$PWD/renders/node_modules" node folio_print.cjs
render_project build.py --preview archivio
```

### Pigeons in Piazza Cavour

Select **Pigeons** to see both birds, or tap one for a closer view. Each bird pauses twice on the way down to a grain. The choreography is slowed down for the miniature, following [observations of the two aiming pauses](https://pubmed.ncbi.nlm.nih.gov/27885041/). The [wing and tail bands](https://www.allaboutbirds.org/guide/Rock_Pigeon/id) are modelled in relief. The jade and violet neck feathers swap colours with the viewing angle, a simplified interpretation of [measurements of pigeon iridescence](https://pubmed.ncbi.nlm.nih.gov/17279948/).

### Following the swifts

The four interactive landmark exports share identical byte ranges between [glTF buffer views](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc#buffers-and-buffer-views). The geometry, material codes and joint samples keep their original precision. The editable Blender files remain independent.

Open **Santa Maria in Via** from the walking map and choose **Look closer**. **Swift** follows one of the two birds over the ridge tiles, around the belfry and back across the clock. Select the other bird to follow its flight. **Clock** brings the dial into view. The browser sets its two Blender hands from the device clock in the `Europe/Rome` time zone. They freeze with the miniature and show the local time again when motion resumes.

The tabletop is an imagined festival view before 2016. I used [the municipal description](https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/santuario-di-santa-maria-in-via/), [a study from Università Politecnica delle Marche, chapter 4](https://tesi.univpm.it/retrieve/565cbbea-78a3-4e19-88d6-46b21ef61498/tesi%20.pdf#page=50) and [photographs of the façade, Roman dial and domed belfry](https://www.romeartlover.it/Camerino.html). The octagonal shaft, brick courses, pilasters and finial draw on those references. The less visible sides are freely interpreted to fit the model. The level of detail varies with the camera distance in the film, map and interactive view.

### In the palace courtyard

Choose **Palazzo Ducale** on the walking map, open the model, then choose **Look closer** and **Butterfly**. A tap on a moving wing also takes you there. Drag to orbit the insect, zoom up to 16×, or choose **All** to pull back. The camera moves along a path inspired by [van Wijk and Nuij](https://vanwijk.win.tue.nl/zptvcg.pdf). It travels farther from the model while panning between distant details, then closes in. Pausing motion makes these moves instantaneous.

The potted trees are an imagined extension of [Camerino’s botanical garden](https://sma.unicam.it/it/orto-botanico) into the [Palazzo Ducale](https://turismo.comune.camerino.mc.it/luogo/palazzo-ducale/). [Sweet orange blossoms and foliage](https://www.rhs.org.uk/plants/55274/citrus-sinensis/details) informed the new planting. The ivory glaze, cobalt and yellow frieze draw on [Italian maiolica](https://www.metmuseum.org/fr/essays/maiolica-in-the-renaissance).

The visitor is a swallowtail. I traced its paired tail shapes, scalloped blue markings and orange spots with coloured polygons, referring to the [Marche university field guide, p. 38](https://www.ortobotanico.univpm.it/sites/www.ortobotanico.univpm.it/files/ortobotanico/Pubblicazioni/Quaderni%20della%20Selva/Farfalle_OrtoBotanico_SelvaGallignano_web.pdf#page=38) and [the regional species entry](https://www.lavalledelmetauro.it/contenuti/funghi-flora-fauna/scheda/2451.html). Its size and timing are exaggerated to read from across the courtyard.

Six bones in each wing let the tips lag behind the roots and change angle through each stroke. [Butterfly flight research](https://pmc.ncbi.nlm.nih.gov/articles/PMC10807088/) informed the flexible surface. The flight leads into a [flower approach and landing](https://www.sciencedirect.com/science/article/pii/S2214574520301188). All three pairs of feet lower before the [coiled proboscis](https://pmc.ncbi.nlm.nih.gov/articles/PMC4040413/) unfurls. Run `render_project check_blossom.py` to check the moving meshes, foot placement and reach to the flower at 96 samples per second.

### The skyline

The same swift flies in both parts of the site. On the walk the birds circle San Venanzio, the cathedral and Santa Maria in Via. They are enlarged for readability at a distance. The homepage uses a backlit Cycles pass viewed from below. It runs without a 3D engine. The pause button and night stop the flight, and reduced motion skips the sheet.

The [RSPB identification guide](https://www.rspb.org.uk/birds-and-wildlife/swift) informed the pale throat, hooked wing outline and short fork. Windborne glides dominate [recorded foraging flights](https://pubmed.ncbi.nlm.nih.gov/30455382/). The animation interleaves them with short bursts of activity. The strokes are slowed to about 3.5 Hz to read at 24 fps, below [observed rates](https://www.plume-de-naturalistes.fr/wp-content/uploads/2021/10/Plume-de-naturalistes-4_2020.pdf#page=157).

After building `swift.blend`, run the following in this folder. The packing step checks that each transparent frame has a complete silhouette, then arranges them in 16 columns by 12 rows for the CSS sequence.

```sh
render_project swift_sky.py
npm install --prefix renders --no-save --package-lock=false sharp@0.35.6
NODE_PATH="$PWD/renders/node_modules" node swift_web.cjs
```

In **Morning** a swallowtail lands on the last letter of Camerino. The same anatomy as the palace visitor has a separate eight-second performance. `papilio_sky.py` first saves a wide shot in `papilio.blend`, then follows the body with an orthographic lens. `papilio_web.cjs` packs the transparent frames and writes their projected positions to `src/papilio-path.css`. The narrowest viewports shorten the lateral travel to keep the regional caption clear. With Sharp installed as above, rebuild both parts together.

```sh
render_project papilio_sky.py
NODE_PATH="$PWD/renders/node_modules" node papilio_web.cjs
```

### Across the valley

The homepage has two wispy layers above the skyline and three slower banks of mist in front of the distant hills. The [Met Office guide to microclimates](https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/research/library-and-archive/library/publications/factsheets/factsheet_14-microclimates_2023.pdf#page=8) informed how the thicker fog settles between ridges. Each of the 83 containers in `valley.blend` has a turbulent [scattering density](https://docs.blender.org/manual/en/5.3/render/shader_nodes/shader/volume_coefficients.html). Use Render Image to see the two transparent strips. The browser uses only the alpha channel of frame 1. It colours and moves each layer independently, masking it behind the buildings and trees in the painting.

```sh
render_project valley.py --metal
ffmpeg -v error -y -i renders/valley.png -frames:v 1 -vf 'format=rgba,scale=1536:384:flags=lanczos,lutrgb=r=0:g=0:b=0' -pix_fmt rgba renders/veil.png
cwebp -q 70 -alpha_q 70 -m 6 renders/veil.png -o ../../frontend/public/panorama/air.webp
```

Omit `--metal` for CPU rendering. Use `--projects-only` for the editable scene alone.

### Sky over the street

`cumulus.py` builds 28 cloud formations from 156 overlapping volumes. A [panoramic camera](https://docs.blender.org/manual/en/latest/render/cycles/object_settings/cameras.html) sees all the way around the skyline, from the horizon up to 50°. Frames 1 and 193 are identical shapes lit from two sun elevations. The warm and cool sides draw on [NOAA’s explanation of cloud colour](https://www.noaa.gov/jetstream/clouds/color-of-clouds). The browser moves the cloud layer independently of the sun and blends the two renders near the finish. The lighting follows the course independently of local weather.

The flight reuses these two WebPs on a curved surface about 530 metres from the square. A small rotation simulates wind. Parallax comes from the motion of the camera relative to that surface. The lighting of the buildings comes from the physical sky. `cloudbank.py` packs the two passes into the relevant projects so they also work away from the checkout.

From this directory, render both passes and use the WebP command line encoder to publish them. Omit `--metal` for CPU rendering or use `--projects-only` for the editable scene alone.

```sh
render_project cumulus.py --metal
for light in day evening; do
  cwebp -q 87 -alpha_q 78 -m 6 -resize 3456 480 "renders/clouds-$light.png" -o "../../frontend/public/game/assets/stage/clouds-$light.webp"
done
```

## Meet Pip below the map

The eight-second pop-up invitation is a continuous Cycles shot. The near leaf holds one cathedral, three houses and two trees. Seven paper stays connect them to the turning cover. [The fold calculation](paper_fold.py) keeps each stay at a fixed length and allows for the thickness of the closed book. On frame 63 you can see both the moonlit endpaper and the rising town. On frame 134 Pip waves.

The book is fictional. Camerino’s [October 2026 announcement about the future Biblioteca Valentiniana](https://www.comune.camerino.mc.it/novita/una-nuova-casa-per-i-libri-della-biblioteca-valentiniana/) inspired the reading theme. For the mechanics, see [Warwick’s paper engineering exercises](https://warwick.ac.uk/fac/sci/wmg/about/outreach/resources/paperengineering/) and the [fold diagrams by Ruiz and colleagues](https://www.comp.nus.edu.sg/~lowkl/publications/multistyle_popup_eg2014.pdf#page=4). The [Blender glare node](https://docs.blender.org/manual/en/latest/compositing/types/filter/glare.html) gives the candle and windows their soft glow.

```sh
render_project check_storybook.py
render_project storybook.py --save --samples 96 --metal
python3 encode_book.py --master renders/book/master.mp4
```

Omit `--metal` on CPU. Use `--projects-only` for the editable scene or `--frames 1 63 192` to sample poses. The check tests the framing, planted feet and wing clearance at 24 fps and checks the star and fourteen trailing sparks at quarter-frame intervals. The encoder needs FFmpeg, FFprobe and cwebp. It produces the two WebP stills and two silent MP4 files. The browser selects one size when the book comes into view. The open book stays still with motion paused, reduced motion, data saving or a 2G connection. Play and replay remain available by request.

## Explore the hilltop

On the homepage choose **Map**, or scroll past the four photographs. Each of the six labels leads to a closer view and a question. The first selection plays a three-second Blender camera move when motion and data preferences allow. **Skip** and the two arrows go straight to stills. Opening a link such as [Piazza Cavour](../../frontend/public/atlas/wide/cavour.webp) with the site fragment `#map/cavour` also goes straight to the matching view.

The model has separate wide and portrait compositions. Each project has six camera tracks of 72 frames at 24 fps. The surface follows the town’s ridge. It combines [street and building outlines](../../frontend/public/game/assets/town/town.json) by [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) with an elevation grid from [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/), accessed 12 December 2026. A one-sample smoothing pass reduces the influence of trees and roofs in that surface model. The vertical scale is exaggerated by 16%. Building heights are largely estimates. The roofing, vegetation, people and architectural details are illustrative. This view gives a sense of the hill, with no claims about access or conditions on the ground.

The city’s [historic centre guide](https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/centro-storico/) and photographs of [San Domenico](https://turismo.comune.camerino.mc.it/segnaletica/phone/convento-di-san-domenico.html) and [San Francesco](https://turismo.comune.camerino.mc.it/segnaletica/phone/tempio-di-san-francesco.html) informed the model. The approach to [motion triggered by interaction](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html) allows the operating system or the site’s pause control to suppress camera travel.

Model produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. See the [product terms](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM).

### Rebuild the map

The committed [grid and its provenance](relief.json) are sufficient. To refresh that grid, run `python3 relief_data.py /path/to/tile.tif` outside Blender with rasterio installed. The source URL and SHA-256 digest are in the grid file. Run the following in this folder with the shell function defined above.

```sh
render_project atlas.py --stills --save --percent 150 --samples 48
render_project atlas.py --metal --samples 32
npm install --prefix renders --no-save --package-lock=false sharp@0.35.6
NODE_PATH="$PWD/renders/node_modules" node atlas_web.cjs stills
NODE_PATH="$PWD/renders/node_modules" node atlas_web.cjs motion
```

Omit `--metal` for CPU rendering. The first command checks all 864 camera positions, saves the two projects and renders 14 stills. The next renders the clips. Both resume complete frames automatically. Use `--replace` to redraw, or `--layout wide --sites cavour` to target the wide shot of the cathedral. Publishing the stills also exports the pin projections. Publishing motion checks the dimensions, frame count and full decode of every clip. Pass `motion wide/cavour` to encode one move and refresh the list of available clips. The site only requests clips on this list.

## Make the films and original sound

Use a separate Python environment for audio. The tested toolchain was Python 3.13, NumPy 2.5.5, SciPy 1.18.1, Node 24, sharp 0.35.6 and FFmpeg 9.0.2 with FFprobe, libx264, AAC and libmp3lame. Run these commands from this directory after building the sets.

```sh
python3 -m venv renders/audio
renders/audio/bin/python -m pip install numpy scipy
renders/audio/bin/python score.py renders/score.wav
renders/audio/bin/python flight_score.py renders/flight.wav
renders/audio/bin/python ambience.py
renders/audio/bin/python soundbank.py
render_project check_performance.py
render_project cinema.py --width 1920 --samples 80 --save --metal
python3 encode.py --master renders/Camerino-Kids.mp4
render_project check_flight.py
render_project flight.py departure courtyard rooftops --width 1920 --samples 80 --save --metal
render_project flight.py race landing --width 1920 --samples 56 --save --metal
render_project cover.py
render_project spreads.py --metal
python3 encode.py --film flight --master renders/Camerino-Flight.mp4
npm install --prefix renders --no-save --package-lock=false sharp@0.35.6
NODE_PATH="$PWD/renders/node_modules" node posters.cjs
NODE_PATH="$PWD/renders/node_modules" node posters.cjs --verify
```

Before rendering, `check_performance.py` tests the six Palio stages for mesh intersections with the performers. It checks the moving road at eighth frames, then samples the podium and book at quarter frames to catch clipped silk, stray ribbons, paper stretching and camera framing. You can pass one or more chapter names, for example `render_project check_performance.py corsa archivio`.

The flight cover uses the saved rooftop scene. It reframes Pip and the cathedral for a single still in `renders/flight-cover.png`. It leaves the film and the Blender shot untouched.

Remove `--metal` for CPU rendering. The first film has 864 frames in `renders/film`. The flight has 720 frames in `renders/flight`. Each has a separate sequence starting at 0001. The render skips finished PNGs on a restart. Use `--replace` after changing a shot, or choose another output directory for quick tests. For example, `render_project cinema.py corteo --out renders/check --width 640 --samples 4 --frames 1 36 96` tests three local frames. Keep previews away from the full-size frames. The encoder checks resolution and score duration before it writes 1600 × 900 and 960 × 540 web versions and an optional 1920 × 1080 master.

## Open the cut in Blender

```sh
render_project package_sets.py --with-flight --with-book
render_project edit.py
render_project edit.py --film flight
```

To build editable projects without the long final renders, use `render_project cinema.py --projects-only` and `render_project flight.py --projects-only` in place of the two full renders. Skip the encoders and film posters. Both audio files are still needed to build the edits. Omit `--with-book` to package the edits without `Sets/storybook.blend`.

Open `Pip and the Palio.blend` or `Pip over Camerino.blend` in `renders/portable/`. The top-level scene contains [scene strips](https://docs.blender.org/manual/en/5.3/video_editing/edit/montage/strips/scene.html), fades and the packed stereo score. The playhead opens on frame 73. Return to frame 1 for the start. Use the scene selector to edit a chapter. Select the scene beginning with **00** to return to the edit. The timeline uses a Solid preview. Render a frame to see the Cycles lighting and focus. The separate **Sets**, **Shots** and **Flight** files are independent copies. Their output paths point to a relative `renders` folder.

`check_flight.py` projects the owl into each camera at every frame. It checks the view to the head and the intersections of the authored meshes before optional render smoothing. Both feet must stay within a fraction of a millimetre of the support without passing through it. The probe evaluates the curled toe geometry on each of the 38 perched poses at San Venanzio and 28 at the Rocca. View a quick sample with `render_project flight.py landing --out renders/check --width 640 --samples 4 --frames 1 73 74 117 144`.

**Sets/guide.blend** has four scenes. Use the scene selector to switch between **01 Idle**, **02 Walk**, **03 Run** and **04 Glide**. Each has a different costume colour and a continuous four-second loop. The NLA editor shows the synchronized take for each joint. Each scene has its own Livery material.

**Sets/pip.blend** has a complete eight-second takeoff and landing on the guide. The web version blends the two flight tracks as the visitor starts and stops. A separate pivot tracks the stitched satchel while perched. In flight, the owl banks clear of the hat and the guide’s footsteps no longer rock its wings. When motion is paused Pip stays on the rolled map.

Every shot has a moving camera, focus distance and aperture. The camera markers switch lenses at the cut. Keys extend just beyond each cut so [Cycles motion blur](https://docs.blender.org/manual/en/latest/render/cycles/render_settings/motion_blur.html) samples the intended movement. The interactive version uses [Three.js AnimationMixer](https://threejs.org/docs/pages/AnimationMixer.html) on the same poses. The audio scripts synthesize the melody, bells, percussion, wind, birds, movement and page sounds from scratch.

The interactive sounds use a separate stereo mix. `soundbank.py` writes `foley.mp3` and `foley.json` together. The client decodes once per listening session and [plays individual cues by offset](https://developer.mozilla.org/en-US/docs/Web/API/AudioBufferSourceNode/start). Short pads allow the encoder to preserve the looping edges of the breeze, fire and water. The browser [suspends the audio context](https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/suspend) when the tab is hidden.

## Research and artistic choices

The goal is to help visitors recognize a place and choose a story. The homepage borrows the idea of a single immersive work from [Numiko’s 2026 museum and gallery review](https://numiko.com/insights/best-museum-and-gallery-websites-2026). The illustrated sky changes with the selected light. Its ambience only starts on request, following [Web Audio playback guidance](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Best_practices). Motion can be paused on the homepage, in the theatre and on the walk. The approach follows [W3C guidance on moving content](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide). The movie uses the browser’s native player with [WebVTT captions](https://developer.mozilla.org/en-US/docs/Web/API/WebVTT_API/Web_Video_Text_Tracks_Format).

The festival association’s [three districts](https://www.corsaallaspada.it/i-terzieri/) and [drummers](https://www.corsaallaspada.it/i-gruppi/tamburini-emma-magini/) informed the banner colours and performances. The guide, owl, choreography and podium result are fictional. The score is original. The miniatures are interpretations of the architecture, with simplified proportions, invented details and visual shortcuts for small screens. Visitor information and photographs remain separate from the illustrated views.

The municipal references cover [San Venanzio](https://turismo.comune.camerino.mc.it/luogo/basilica-di-san-venanzio/), [Palazzo Ducale](https://turismo.comune.camerino.mc.it/luogo/palazzo-ducale/), [Santa Maria in Via](https://turismo.comune.camerino.mc.it/luogo/santuario-di-santa-maria-in-via/) and [Rocca Borgesca](https://turismo.comune.camerino.mc.it/luogo/rocca-borgesca/).

An [archival view of the university](https://atlas.landscapefor.eu/images/atlas/camerino/immagini/universita_anni50.jpg) guided the proportions of the palace façade, the rows of windows and the balcony over the gate. The arch frames a glimpse of the [Palazzo Ducale courtyard](https://turismo.comune.camerino.mc.it/luogo/palazzo-ducale/). I set the front back from an open edge of the mapped square to leave room for the walk. The lower wing, stone parapet and rose banners are invented for this scene. The underlying map is unchanged.

For the cathedral, see the city’s [building record](https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/cattedrale/) and [guide to Piazza Cavour](https://turismo.comune.camerino.mc.it/luogo/piazza-cavour/). The street version reuses the five arches, both towers and bell tracks from the tabletop model. It fits the front to the edge of the square in the map. The street façades use thirteen modular designs for doors, shutters, stonework and other details, informed by [photographs of the corso](https://www.ansa.it/sisma_ricostruzione/photogallery/2021/02/27/dopo-oltre-4-anni-dal-sisma-riaperto-a-camerino-corso-principale_672cbf7f-e705-4838-8d2b-31c52ad5f61c.html).

Two entrances draw on descriptions in the Italian heritage catalogue. A [house with brickwork](https://catalogo.beniculturali.it/detail/ArchitecturalOrLandscapeHeritage/1100389977) inspired the small arch. A [palace in Via Favorino](https://catalogo.beniculturali.it/detail/ArchitecturalOrLandscapeHeritage/1100239556-bene-individuo) inspired the round arch with individual sandstone blocks. The door colours, brasswork and pots are decorative choices. The street places these designs on different buildings.

For the flight, I staged the streets around the five landmarks in separate Blender scenes. The camera routes and day-to-sunset timing are fictional. The final scene draws on the city's description of the [Rocca gardens](https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/giardini-pubblici-rocca-borgesca/). The [physical sky](https://docs.blender.org/manual/en/5.3/render/shader_nodes/textures/sky.html) lights the sets. Soft lights bounce colour into the covered passages and onto the owl's feathers. [Blender light linking](https://docs.blender.org/manual/en/latest/render/lights/light_linking.html) isolates the glints in the water from the amber light on Pip. The climbing roses are an imagined festival decoration, inspired by [the separate gardens of Rocca d’Ajello](https://giardinirocca.altervista.org/).

The [university’s botanical garden](https://sma.unicam.it/it/orto-botanico) and the [gardens of the Rocca](https://www.comune.camerino.mc.it/tipi_luogo/giardino/) inspired the greenery. Blender supplies four low-poly tree and hedge designs. A mask of the map keeps the new groves clear of roads, buildings, paving and the camera path. The planting and species are artistic choices.

The festival windows are original designs. The almond nougat, honey jars and ribbons of egg pasta draw on [Camerino’s guide to local food](https://turismo.comune.camerino.mc.it/sapori-e-tradizioni/). The signs and locations belong to the illustrated town. The shops don’t represent individual businesses.

The walk uses the project's [OpenStreetMap](https://www.openstreetmap.org/copyright) snapshot. A separate path keeps the animated guide clear of the walls. Scene positions, sight lines and the indoor views are staged for the story. Use current local information when planning a visit.

The [street camera](../../frontend/public/game/js/tracking.js) plans a continuous view in both directions. It considers 72 angles every half metre, balancing the view along the road with the distance to the walls. On tight turns, it approaches the guide and slows the automatic trip. Hold left or right to look across the street at a lower height.

When you choose the next stop, the guide travels on foot between neighbours. For a longer trip the map folds out beneath the guide’s boots. The knees absorb the rise and fall of the paper. Each outer crease flexes on its own hinge. The upturned tips and direction of lean draw on NASA Glenn’s [wing geometry](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/wing-geometry/) and [banking turns](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/banking-turns/). The map is enchanted. The small bank and close hover are staged to fit the narrow streets. With motion paused, choosing a stop takes you there immediately.

On the walk, [grade.js](../../frontend/public/game/js/grade.js) uses a gentler profile derived from the same GLO-30 samples as the map. It projects each point onto the ridge at `−0.8x + 0.6z` in scene metres. The climb is about two thirds of the sampled rise, reaching 41.56 m above the start in the model. The curves between slopes are rounded and the square and finish are level. The paving is cut at each change of slope. Stepped thresholds, planted trees and the guide’s feet follow the same surface. These elevations are for the animation only.

The [university’s botanical garden](https://sma.unicam.it/it/orto-botanico) inspired the contrast between tall trees and low beds. The clipped box and roses draw on the [gardens of Rocca d’Ajello](https://turismo.comune.camerino.mc.it/luogo/rocca-dajello/). These are invented festival plantings. The walk uses the open turf between buildings and checks the paving under benches, lamps and pots as it places them.

[Via Seneca’s outlook](https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/belvedere-di-via-seneca/) inspired the layers of hills. Their profile and the day-to-evening lighting are invented. The route ends at Piazza Umberto I. The white finish stripe takes its cue from the [2024 race rules, article 6](https://www.corsaallaspada.it/wp-content/uploads/2024/12/Regolamento-Corsa-alla-Spada-2024.pdf#page=5). The carpet, planters and confetti are decorations for this version of the walk.

## Run the checks

From the repository root, use a current Node installation and Playwright's browser dependencies.

```sh
cd frontend
npm ci
npx playwright install --no-shell chromium webkit
npm test
npm run test:ui
```

The browser tests build the production bundle and start a local preview. They check the normal and reduced-motion journeys, archive and story fixtures, all animation clips, keyboard and touch-sized layouts, WebGL fallback and video playback. For a different running server use `CAMERINO_TEST_URL`. The movie tests require H.264 and AAC support in the test browsers.
