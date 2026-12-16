# Contributing to mmUltra

Start with the [CLI quick start](README.md). For a change to the CLI or a renderer, describe the use case, include a small reproducible command and explain how you checked the result.

Run these from the source directory after setup.

```sh
npm test
local/venv/bin/python scripts/check_studio.py
npm pack --dry-run
```

For visual changes, inspect at phone size and check an exported clip with audio. Include the relevant template and settings in the pull request. Call out changes to file paths, cache keys, model downloads or dependencies.

Only contribute material you have permission to share. Add the source and applicable terms of any new asset to ASSETS.md. Keep credentials, creator profiles, model caches, third-party reference clips and personal exports out of commits. Use a placeholder handle in examples. For sensitive reports use a private channel to the maintainer and omit secrets from public issues.


## License for contributions

Submit contributions under [GPL version 3 only](LICENSE) with the [finished media permission](OUTPUT-PERMISSION.md). Only contribute material you can license on those terms. If a third-party component has separate terms, document it in ASSETS.md and discuss it before including it.
