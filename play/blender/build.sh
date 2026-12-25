#!/usr/bin/env bash
# Builds models (and, with "tex", textures) from the Blender scripts, several at a time, then packs them.
# Usage: bash build.sh [tex] [truck|camel|hut|hill|flamingo ...]   (no names: every model)
cd "$(dirname "$0")" || exit 1
BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; export OUT="$PWD/build"; mkdir -p build/tex
F='error|TRIS|Traceback|File "|EXPORT|saved'
# The people and their moves need the free MPFB add-on in its own Blender profile: MPFB_PROFILE=<folder> ./build.sh moves
mpfb() { BLENDER_USER_RESOURCES=${MPFB_PROFILE:?set MPFB_PROFILE} "$BL" -b --python "$@" 2>&1 | grep -iE "$F"; }
run() { "$BL" -b --factory-startup -P "$@" 2>&1 | grep -iE "$F"; }
if [ "$1" = tex ]; then shift; run textiles.py & run surfaces.py -- salt fine & run surfaces.py -- cloud puff wall & run lorry_art.py & wait; run hut_thatch.py -- go; run hut_tex.py -- hut; run hut_room.py -- bake; T=1; fi
[ $# -gt 0 ] || set -- truck camel hut hill flamingo people ass gang props lorry djlorry ramp
for m in "$@"; do case $m in camel) T=1; { run camel_body.py; run camel_coat.py; run camel.py -- export; } & ;; moves) mpfb moves.py -- export & ;; folk) T=1; { mpfb folk.py -- kaka thepla lelo dj didi tank mithi dance_a dance_b dance_c friend_a friend_b worker_a worker_b inspector; mpfb folk.py -- pack; } & ;; truck|people|props|ass|gang|lorry|djlorry|ramp) run $m.py -- export & ;; hut) run huts.py -- export & ;; *) run scenery.py -- $m export & ;; esac; done; wait
if [ -n "$T" ]; then node pack.mjs; else node pack.mjs models; fi
