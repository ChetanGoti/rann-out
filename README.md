# Rann Out: The Rakhdu Gang

![The DJ lorry and the gang on the salt at sunset](docs/preview.jpg)

A driving game in a white salt desert. Find your five friends before sunset while the hungry Namkeen Gang looks for your music, or forget the mission and just drive: 25 trucks, ramps, nitro, and a DJ lorry with 65 speakers.

It runs in the browser. Nothing to install, no account, and it works offline.

**Play:** https://rannout.chetangoti.com/

**Twitter:** https://x.com/chetangoti

## Run it yourself

Download this folder and open `play/index.html`. That is the game: there is no build step and no server.

The front page (`index.html`) needs a small web server to show its moving pictures, for example `python3 -m http.server`, then open http://localhost:8000. Opened as a file, it shows still pictures.

## Three ways to play

| Mode | What it is | Link ending |
|---|---|---|
| Story | Find five lost friends before the sun goes down | `?story` |
| Free run | The whole gang, no mission, any hour of the day | `?free` |
| Party | The free run by night, very loud | `?party` |

For the free run and the party you can also choose:

- the vehicle: `&ride=` `oont`, `lelo`, `didi`, `thepla`, `dj`, `tank`, `lorry` or `djlorry`
- the hour: `&time=` `morning`, `noon`, `golden`, `sunset` or `moon`

Example: `?party&ride=djlorry&time=moon`

## Controls

| Key | Does |
|---|---|
| W A S D | Drive |
| Space | Slide |
| Shift | Nitro |
| 1 2 3 4 | Powers |
| V, C | Camera angle, view |
| Drag, mouse wheel | Turn the camera, closer or further (free run) |
| B | Look behind |
| R | Reset the truck |
| G, T, N | Party, time of day, next song (free run) |
| F, P, Q | Film, post, next friend (story) |
| Esc, M | Pause, mute |

On a phone, turn it sideways. The buttons are on the screen and the gas is automatic.

![The salt at golden hour](docs/salt.jpg)

## How it is made

- Plain JavaScript and [three.js](https://threejs.org). No game engine and no bundler.
- `play/config.js` holds the values that shape the driving, the light and the sound. Change a number and reload.
- `play/js/` is the game. Start at `main.js` and `run.js`.
- `front/` is the front page. Its pictures are rendered in Blender (Cycles) from detailed versions of the game's vehicles and people. `front/blender/` holds the scripts that build those models and light the scenes. The people also need the free MPFB add-on.
- The salt, sky, water, dust and all the music are made in code while the game runs.
- `play/blender/` holds the Python scripts that build the models and textures. You only need them to change a model: `bash play/blender/build.sh truck`. This needs Blender, Node and the `gltf-transform` command.

## Safety, and what is made up

The people, gangs and events in this game are invented. Any likeness to real ones is by chance.

Please do not copy the driving. On a real road, wear your seat belt and keep to the limit. The real Rann of Kutch has rules and protected animals: get the permit, stay on the allowed way, and keep far from wildlife. No animal was used or hurt to make this game.

Party mode has moving coloured lights and loud music. If lights like that can make you ill, leave it off.

## Licence

The code is under the [MIT licence](LICENSE). three.js is MIT too, see `play/vendor/three.LICENSE.txt`. The people start from the MakeHuman / MPFB base person and system assets, which are CC0. Every file in `play/assets/` and `play/vendor/` is listed in `play/assets/provenance.yaml`.
