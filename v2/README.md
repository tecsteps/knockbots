# Knockbots 2

A fighting game for the browser: ten robots, seven arenas, one keyboard or gamepad or finger. It runs on WebGPU with an engine written for it in C++ and WGSL. Without WebGPU the page offers the [first version](../README.md), which lives beside it in this repository. Play it at [knockbots.com](https://knockbots.com).

The code is under the [MIT licence](../LICENSE). Things made by others keep their own licences, see [below](#licences).

## What is here and what is not

This folder holds everything people wrote: rules, engine, shaders, computer opponents, pages, sound runtime and mix, and the scripts that build the robots, arenas, music and voices. **Models, textures, recordings and finished sounds are not in the repository**; they are several gigabytes. There are two ways to get them:

- fetch the files of the published game: `node tools/assets.mjs get` (about 300 MB)
- build them yourself with the scripts in `art/` and `audio/`. That needs Blender, Python and many hours, and for the sounds the original recordings, which the fetch scripts load from their public sources. Some sounds and voices were made with AI models and will not come out the same twice

## Folders

| Folder | What it is |
|---|---|
| `engine/rules/` | the fight itself, one C++ file, compiled to 23 KB of WebAssembly. [CONTRACT.md](engine/rules/CONTRACT.md) |
| `engine/` | the picture: renderer, animation, physics, effects, light shows, asset cooker. [README](engine/README.md), [DESIGN.md](engine/DESIGN.md) |
| `ai/` | the ten computer opponents, one character each; `ai/test/` measures them |
| `ui/app/` | the pages: home screen with the living robot, menus, practice, the fight. No build step. `ui/tool/` serves, packs and tests them |
| `audio/runtime/` | plays sounds from JSON definitions. [README](audio/runtime/README.md) |
| `audio/design/`, `audio/mix/` | scripts that make effects, machines, ambience and music, and the final mix. [README](audio/mix/README.md) |
| `audio/voice/`, `audio/home/` | the robots' voices, the sounds of the home screen |
| `art/robots/`, `art/arenas/`, `art/kit/` | models as Blender Python: every robot and arena is a program. [README](art/kit/README.md) |
| `art/anim/` | moves, solved by script on each robot's own body |
| `docs/` | [the characters](docs/CHARACTERS.md), [art bible](docs/ART_BIBLE.md), [contract between art, engine and page](docs/CONTRACT.md), [victory moves](docs/VICTORY.md) |
| `tools/` | Blender queue, asset download, check before a commit |

## Run it

You need Node 22 or newer and a browser with WebGPU (Chrome, Edge or a current Safari). From this folder:

```sh
node tools/assets.mjs get      # once: models, sounds and the built engine
node ui/tool/serve.mjs         # http://127.0.0.1:4173
```

## Build it

The scripts were written on macOS with an Apple chip; other systems are not tested.

| What | Command | Needs |
|---|---|---|
| Rules | `zsh engine/rules/build.sh` | Homebrew `llvm@22` and `lld@22` |
| Engine, texture transcoder, cooker | `engine/build.sh` | [Emscripten](https://emscripten.org) 6.0.10 in `~/emsdk`, clang, Python 3 |
| A robot or an arena | see the README in its folder | Blender 5.2, Python with numpy, scipy, Pillow |
| Final mix | `node audio/mix/tools/build.mjs` | the clips of `audio/design`, ffmpeg |
| A folder ready to publish | `node ui/tool/pack.mjs FOLDER` | everything above |

Change a rule in `engine/rules/fight2.cpp`, run its build, then the engine's: pages, opponents, picture and sound read the same numbers from files that the build writes.

## Test it

```sh
node ai/test/run.mjs                              # opponents, no browser
node --test audio/test/unit.test.mjs              # sound runtime
node ui/tool/gamecheck.mjs                        # the whole game in Chrome, needs the assets and Playwright
node engine/test/run.mjs                          # the picture, on the real graphics card
```

## Pages for people and search engines who do not play yet

`/about`, `/how-to-play`, `/robots` and `/robots/<name>` are plain HTML without scripts. `ui/tool/pages.mjs` writes them, the text of the home page (`/#about`), the head data, `sitemap.xml` and `llms.txt` from the game's own lists (`ui/app/data.js` and others), so a changed move or a new arena appears there by itself. A new robot also needs its lines in that file. `ui/tool/serve.mjs` shows the pages while you work, the release writes them as files.

```sh
node ui/tool/pictures.mjs            # after new stills or faces: the small and the sharing pictures, ui/app/pictures
node ui/tool/pagecheck.mjs ADDRESS   # titles, canonical links, structured data, links, sizes. Part of the release check
```

On a phone the game can be put on the home screen (`ui/app/manifest.webmanifest`, `ui/app/icons`). It then starts in full screen, without the bars of the browser; an iPhone keeps its own status line while it is upright. The icons come from `assets/icon.svg`: `node ui/tool/icons.mjs`.

## Licences

- Code: MIT. Libraries in `engine/third_party` and `ui/app/lib` (three.js, MIT) keep their licences, which lie beside them.
- Fonts: Archivo and Hubot Sans, SIL Open Font License 1.1, texts in `ui/app/fonts`.
- Recordings: CC0 or public domain. Everybody who recorded something is named in [audio/CREDITS.md](audio/CREDITS.md).
- Some effects, music and voices are AI-generated (OpenAI Sound, Qwen3-TTS). They are not recordings and not CC0; CREDITS.md and `audio/voice/README.md` say which.
- The MIT licence covers the scripts. Third-party material the game downloads is not relicensed by it.
