const { test, after } = require('node:test')
const assert = require('node:assert/strict')
const { spawnSync } = require('node:child_process')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'mmultra-test-'))
const root = path.resolve(__dirname, '..')
const local = path.join(root,'local/venv/bin/python')
const env = { ...process.env, MMULTRA_HOME: home }
if (fs.existsSync(local)) env.MMULTRA_PYTHON = local
after(() => fs.rmSync(home, {recursive:true,force:true}))

function run(args, ok = true) {
  const result = spawnSync(process.execPath, [path.join(root,'bin/mmultra.cjs'),...args], {
    cwd:home, env, encoding:'utf8'
  })
  assert.equal(result.status===0, ok, result.stderr + result.stdout)
  return ok ? result.stdout : result.stderr
}

test('discovery from an unrelated directory', () => {
  assert.match(run([]), /usage: mmultra/)
  assert.equal(run(['--version']).trim(), require('../package.json').version)
  assert.match(run(['settings']), /mmultra-test-/)
  for(const name of ['slice','octopus','train','orbit','arena','race']) {
    assert.ok(run(['templates']).includes(name))
  }
})

test('localized profiles persist and stay separate', () => {
  run(['profile','--name','learn','--use','--cta-de','Mehr Physik','--seconds','2.5'])
  assert.match(run(['profile']), /Mehr Physik/)
  assert.match(run(['profile','--name','mine']), /Folge für mehr/)
  assert.match(run(['profile','--name','../outside','--edit'],false), /profile name/)
  assert.match(run(['profile','--seconds','20'],false), /number/)
  assert.match(run(['profile']), /2.5s/)
})

test('invalid inputs do not start an export', () => {
  assert.match(run(['export','-t','orbit','--lives','2'],false), /not a setting/)
  assert.match(run(['create','-t','slice','--image','a.jpg'],false), /answer/)
  assert.match(run(['exports']), /No exports/)
})

test('render and protect a real preview', () => {
  const args=['preview','--template','slicing','--output','proof.jpg','--hold','1']
  assert.equal(run(args).trim(), fs.realpathSync(path.join(home,'proof.jpg')))
  assert.ok(fs.statSync(path.join(home,'proof.jpg')).size > 10000)
  assert.match(run(args,false), /new .jpg/)
})
