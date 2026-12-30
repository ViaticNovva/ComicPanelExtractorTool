# Comic Panel Studio v0.5.0-alpha

This update adds multiple-chapter imports and reference matching across chapters, along with a manual panel editor for the desktop app and a refreshed browser extractor.

## What's new

- Expanded character matching with multiple references and crop-aware matching.
- Up to 1,000 ranked candidate panels.
- Optional semantic matching using OpenCLIP.
- Per-job limit raised to 500 pages.
- Browser upload limit raised to 500 MB.
- Multiple chapter support with chapter-organized ZIP output.
- Desktop manual panel editor.
- CBZ-named ZIP exports.
- Full-page and panel JPEG/PNG exports.
- GitHub Actions workflow for a Windows EXE.

## How to use

**Desktop:** Run `Run_Desktop.bat`, import a CBZ or images, edit panel boxes if needed, and create a ZIP.

**Browser:** Run `Run_Browser.bat`, then open `http://127.0.0.1:7860`.

## Known limitations

Panel detection can miss unusual layouts. Character matching compares entire panels, not individual character cutouts, and may return false matches. The desktop version does not currently import PDF or website URLs. Windows EXE builds and GUI interactions still need hands-on testing.
