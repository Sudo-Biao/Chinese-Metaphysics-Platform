/** Offline lockfile preflight. Never reads configuration, installs, or makes requests. */
const fs = require('node:fs')
const path = require('node:path')

function compatible(list, value) {
  if (!Array.isArray(list)) return true
  if (list.includes(`!${value}`)) return false
  const positive = list.filter(item => !item.startsWith('!'))
  return positive.length === 0 || positive.includes(value) || positive.includes('any')
}

function check(root, platform = process.platform, arch = process.arch) {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'))
  const lock = JSON.parse(fs.readFileSync(path.join(root, 'package-lock.json'), 'utf8'))
  const mismatches = []
  if (lock.lockfileVersion < 2 || !lock.packages?.['']) throw Error('Unsupported lockfile')
  for (const group of ['dependencies', 'devDependencies', 'optionalDependencies']) {
    const expected = manifest[group] || {}, locked = lock.packages[''][group] || {}
    for (const name of new Set([...Object.keys(expected), ...Object.keys(locked)])) {
      if (expected[name] !== locked[name]) mismatches.push({ name, reason: 'manifest_lock_mismatch' })
    }
  }
  let checked = 0
  for (const [location, entry] of Object.entries(lock.packages)) {
    if (!location) continue
    if (!location.startsWith('node_modules/') || location.split('/').includes('..') || entry.link) {
      mismatches.push({ location, reason: 'unsupported_lock_entry' })
      continue
    }
    // Foreign native binaries are legitimately absent, not stale dependencies.
    if (!compatible(entry.os, platform) || !compatible(entry.cpu, arch)) continue
    checked++
    try {
      const installed = JSON.parse(fs.readFileSync(path.join(root, location, 'package.json'), 'utf8'))
      if (installed.version !== entry.version) mismatches.push({ location, expected: entry.version, installed: installed.version })
    } catch {
      mismatches.push({ location, reason: 'missing_or_invalid_package' })
    }
  }
  if (!checked) mismatches.push({ reason: 'empty_lockfile' })
  return { checked, ready: mismatches.length === 0, mismatches }
}

if (require.main === module) {
  try {
    const report = check(path.resolve(__dirname, '..', 'frontend'))
    console.log(JSON.stringify(report))
    process.exitCode = report.ready ? 0 : 1
  } catch (error) {
    console.error(JSON.stringify({ ready: false, error: error.name }))
    process.exitCode = 1
  }
}
module.exports = { check, compatible }
