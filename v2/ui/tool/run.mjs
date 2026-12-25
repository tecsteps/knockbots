import fs from 'fs'; import { execFileSync } from 'child_process'; const play = fs.readFileSync('tool/play.js', 'utf8').replace(/^\/\/.*\n/, '')
const jobs = JSON.parse(process.argv[2]).map(j => j.play ? { ...j, eval: `(${play})(${j.play[0]}, ${JSON.stringify(j.play[1] || '')})` } : j)
console.log(execFileSync('node', ['tool/shot.mjs', JSON.stringify(jobs)], { env: process.env }).toString())
