const {test} = require('node:test')
const assert = require('node:assert/strict')
const {spawnSync} = require('node:child_process')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')

test('local npm build contains the renderer, license and sample assets only', t => {
  const cache=fs.mkdtempSync(path.join(os.tmpdir(),'mmultra-npm-'))
  t.after(()=>fs.rmSync(cache,{recursive:true,force:true}))
  const result=spawnSync('npm',['pack','--dry-run','--json'],{
    cwd:path.resolve(__dirname,'..'), encoding:'utf8',
    env:{...process.env,npm_config_cache:cache,npm_config_offline:'true'}
  })
  assert.equal(result.status,0,result.stderr)
  const files=JSON.parse(result.stdout)[0].files.map(f=>f.path)
  for(const name of ['LICENSE','OUTPUT-PERMISSION.md','bin/mmultra.cjs','scripts/engine.py',
    'scripts/storage.py','puzzles/penguin.png','profiles/example.json','lessons/train-jump.json']) {
    assert.ok(files.includes(name),name)
  }
  for(const f of files) assert.doesNotMatch(f,/^(?:local|docs|creator|node_modules)\/|\.env|\.(?:mp4|wav|srt|tgz)$/)
  assert.equal(require('../package.json').license,'GPL-3.0-only')
})
