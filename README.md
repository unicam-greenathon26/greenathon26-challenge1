# Camerino Story

Explore Camerino, Italy, through a changing panorama, a map of six landmarks and questions answered from the archive.

[![Camerino at sunset](frontend/public/panorama/sunset.webp)](tools/panorama-prompts.md)

## Take a look

- On the homepage, switch the light, choose a photograph or open **Map**. Each pin brings the camera down to a building. The page also accepts direct links such as `/#map/cavour`.
- **Kids mode** opens the interactive theatre at `/game/`. Turn a miniature, play **I spy**, or use **Watch film** to see *Pip and the Palio* and *Pip over Camerino*. The scene guide jumps to each chapter. **Walk here** leads from the flight to the corresponding stop on the illustrated course.
- To share a film, copy the address while it is open. `/game/?film=palio` and `/game/?film=flight` both wait on a silent cover for the viewer to press play.
- The separate question mode at `/?mode=kids` keeps the shorter stories, missions and stamps.
- See [the Blender workshop](tools/miniatures/README.md) for the sets, original music, references, animation scripts and instructions to rebuild the media. The [panorama notes](tools/panorama-prompts.md) document the illustrated skies.

## Run locally

The interface, map, movies and walk use the bundled assets. To try them with Node 24, run the following from the repository root.

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints. The browser asks for location only when you choose **Use my location**. The map and course are illustrations for storytelling. Check current local information before visiting.

## Connect the services

For generated stories, configure the [story service](DEMO.md) with a populated database and access to the configured models. The separate Heritage RAG service supplies archive search and the question box inside the game. Both services can run on different ports. For example, with the story API on 8021 and Heritage RAG on 8030, run this from `frontend`.

```sh
VITE_API_TARGET=http://127.0.0.1:8021 RAG_URL=http://127.0.0.1:8030 npm run dev -- --host 127.0.0.1
```

When story generation is unavailable, adult questions can show directly sourced archive passages if the archive has a relevant match. The mission mode keeps its separate content rules. The theatre labels any saved examples it shows offline.

With Docker Compose, set `RAG_UPSTREAM` in the project environment to the archive's HTTP host and port as seen by the web container. For example, `host.docker.internal:8030` works when Docker Desktop can reach an archive listening there. The default `backend:8000` preserves the single-server arrangement. The Compose file does not start Heritage RAG.

## Check the build

From `frontend`, run the unit checks and the browser suite. The browser tests build a local preview on port 5187 and exercise Chromium and WebKit.

```sh
npm test
npx playwright install --no-shell chromium webkit
npm run test:ui
```
