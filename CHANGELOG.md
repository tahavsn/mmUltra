# Changelog

## 0.3.0-alpha.1 · First open-source release

- Local rendering with six CLI templates, a guided workflow and direct commands.
- Creator profiles with optional localized closing cards.
- English and German physics lessons in quiz and explainer formats.
- JPEG frame previews, portrait MP4 exports and lesson subtitles.
- Optional browser interface running on loopback.
- GPL version 3 only with an additional permission for finished media.

### Known limitations

- Tested on Apple Silicon macOS with Node 24, npm 11 and Python 3.14. Other platforms have not been verified. FFmpeg and fonts require separate installation.
- Local speech synthesis currently uses Apple Silicon, Python 3.12 and model downloads. Narration can vary between scenes. Review pronunciation and caption timing before sharing.
- The npm package is unpublished. Run npx from the source directory or a project with the local tarball installed.
- Uploaded images, settings and outputs stay on disk. Use a private data folder and keep Studio on loopback. Studio uses the mine profile. Other named profiles are available from the terminal.
- Preview sheets show selected frames. The optional CTA appears in the finished export. No social account integration or automated publishing is included.
