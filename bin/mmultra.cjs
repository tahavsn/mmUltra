#!/usr/bin/env node
const { spawnSync } = require('node:child_process')
const { existsSync } = require('node:fs')
const { homedir } = require('node:os')
const { join, resolve } = require('node:path')
const root = resolve(__dirname, '..')
const version = require('../package.json').version
const args = process.argv.slice(2)
if (args.length === 1 && ['-v', '--version'].includes(args[0])) {
  console.log(version)
  process.exit(0)
}
// npm's execution cache is disposable. Keep private user files outside the package.
const home = resolve(process.env.MMULTRA_HOME ||
  (existsSync(join(root, 'studio/index.html')) ? join(root, 'local') : join(homedir(), '.mmultra')))
const env = { ...process.env, MMULTRA_HOME: home, MMULTRA_VERSION: version }
const venv = join(home, 'venv', 'bin', 'python')
const candidates = [process.env.MMULTRA_PYTHON, venv, 'python3.14', 'python3'].filter(Boolean)
for (const python of candidates) {
  const check = spawnSync(python, ['-I', '-c', 'import sys; sys.exit(sys.version_info < (3,10))'], { stdio: 'ignore' })
  if (check.status !== 0) continue
  const p = spawnSync(python, ['-B', '-E', '-s', join(root, 'scripts', 'cli.py'), ...args], { stdio: 'inherit', env })
  if (p.error) console.error(p.error.message)
  process.exit(p.status ?? (p.signal === 'SIGINT' ? 130 : 1))
}
console.error('mmUltra needs Python 3.10+ on macOS or Linux. Install Python 3.14 or set MMULTRA_PYTHON.')
process.exit(1)
