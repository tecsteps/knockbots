#!/bin/bash
# One-time migration of the existing Knockbots repository and Pages site.
set -euo pipefail
cd "$(dirname "$0")/.."
remote=https://github.com/tecsteps/knockbots.git
old=f48beb7c2ae6e0d07325abffbcd080bb5e91866d
git rev-parse --git-dir >/dev/null 2>&1 || git init -b main
git rm --cached --ignore-unmatch -f -- .env
git check-ignore -q .env
if ! git remote get-url origin >/dev/null 2>&1; then git remote add origin "$remote"; fi
[[ "$(git remote get-url origin)" == "$remote" ]]
[[ "$(git remote get-url --push origin)" == "$remote" ]]
git fetch origin main
v1=$(git ls-remote origin refs/heads/v1 | cut -f1)
if [[ -z "$v1" ]]; then
  [[ "$(git rev-parse origin/main)" == "$old" ]] || { echo 'Remote main has changed. Check its history first.'; exit 1; }
  git push origin "$old:refs/heads/v1"
fi
[[ "$(git ls-remote origin refs/heads/v1 | cut -f1)" == "$old" ]]
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  [[ -z "$(git ls-files)" && "$(git rev-parse origin/main)" == "$old" ]]
  git symbolic-ref HEAD refs/heads/main
  git reset --mixed origin/main
fi
[[ "$(git branch --show-current)" == main ]]
node test.mjs
node balance.mjs
node checks/difficulty.mjs
node package.mjs
if [[ "$(git rev-parse HEAD)" == "$old" ]]; then
  # The first commit replaces the entire v1 tree. Leave the working files intact.
  git read-tree --empty
  git add -- .gitignore LICENSE README.md REVIEW.md VERIFICATION.md Knockbots.html \
    arena.js audio.js balance.mjs benchmark.js binary.js build.sh detail.js fight.cpp \
    fight.wasm fights.js game.js index.html package.mjs parallax.js render.js robots.js \
    style.css test.mjs art/{0,1,2,3,4,roster-concept}.png preview/{damage,kick,neon,phone,portrait-win,selection,throw,touch390,touch844,victory}.jpg \
    checks/{7cfc30af8ddc.wasm,difficulty.mjs,duel.mjs,luna-left.mjs,luna-right.mjs,replay.mjs} \
    tools/{release.sh,deploy.mjs}
  node --input-type=module <<'JS'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { parseEnv } from 'node:util'
const token = parseEnv(readFileSync('.env','utf8')).CLOUDFLARE_API_TOKEN
if (!token) throw Error('Missing local token')
for (const path of execFileSync('git',['ls-files','-z']).toString().split('\0').filter(Boolean)) {
  if (path.includes('.env') || execFileSync('git',['show',':'+path],{maxBuffer:32*1024*1024}).includes(token))
    throw Error('Unsafe staged content in '+path)
}
JS
  git commit -m 'Release Knockbots WebAssembly edition under MIT'
fi
[[ "$(git rev-parse HEAD^)" == "$old" ]]
git diff --quiet HEAD -- Knockbots.html
git push -u origin main
[[ "$(git ls-remote origin refs/heads/main | cut -f1)" == "$(git rev-parse HEAD)" ]]
node tools/deploy.mjs
