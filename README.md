# Comic Panel Studio

**Version 0.3 alpha** | Local browser-based comic page and panel extractor for Windows, Linux, and macOS.

Import CBZ, PDF, PNG, JPEG, or WEBP files, extract detected panels, and download organized ZIP archives. You can also provide a character reference image to rank visually similar panels and export candidates as PNGs.

> **Alpha software:** This is a Python application with a local browser UI, not a standalone `.exe` or hosted website. Panel detection and character matching are experimental. Review results before relying on them.

## Features

- Import **CBZ, PDF, JPG, PNG, WEBP**, including multiple files.
- Import public direct-image URLs or simple HTML pages with same-host image tags.
- Automatically detect comic panels using OpenCV contours.
- Add, move, resize, or remove panel boxes.
- Export **full pages**, **detected panels**, or **both** to ZIP.
- Output **JPEG** (quality 70-100) or **PNG**; original page dimensions retained for full-page export.
- Upload a reference image and rank similar panels; export candidate PNGs and `match_scores.csv`.

**Character matching is not character identification.** It uses color histograms and ORB feature similarity across whole panels. It cannot isolate a character within a panel, and false matches are expected. No internet-wide character search is implemented.

## Quick start (Windows)

1. Install **Python 3.10 or newer**. Select **Add Python to PATH** during installation.
2. Download this repository (Code -> Download ZIP), then extract it.
3. Double-click `Start.bat` in the extracted project folder.
4. Allow dependencies to install on first launch.
5. If the browser does not open automatically, visit **http://127.0.0.1:7860**.
6. Import your comic and use the controls to review/export it.

The command window must remain open while using the app. Close it to stop the local server.

## Step-by-step tutorial

See **[TUTORIAL.md](TUTORIAL.md)** for CBZ-to-JPEG conversion, full-page/panel ZIP exports, and reference-image matching with troubleshooting.

## Run manually (Linux/macOS/Windows)

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 7860
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project files

- `app.py`: local FastAPI backend and import/export endpoints
- `engine.py`: image parsing, panel detection, JPEG/PNG ZIP export, reference matching
- `static/index.html`: browser UI
- `Start.bat`: Windows launcher
- `requirements.txt`: Python dependencies
- `tests/`: unit tests
- `TUTORIAL.md`: user guide

## Limits and safety

- Up to 60 pages per job; upload limit 120 MB total; individual decoded images limited to 35 megapixels.
- URL importer handles public direct images and ordinary same-host HTML `<img>` links only. No JavaScript rendering, paywall bypass, DRM bypass, authentication, or arbitrary-site support.
- URL fetch safeguards are basic; **do not expose this development server to the public internet**.
- In-memory sessions expire after approximately one hour; no database or persistent upload storage.
- Panel reading order is approximate. The Re-detect button is a placeholder; reimport to re-run detection.
- Processing large books may use substantial memory. For copyrighted material, only process or download content you have permission to use.

## Credits

Inspired by [adenzu/Manga-Panel-Extractor](https://github.com/adenzu/Manga-Panel-Extractor), an MIT-licensed project. **No source code or model weights from that repository are included here.** This version uses a separate classical OpenCV implementation and does not bundle a YOLO model.

## Roadmap

- Improve panel detection and reading-order controls.
- Add reliable image-model-based character detection and region cropping.
- Add progress feedback and cancellation for large jobs.
- Package as a standalone Windows executable after Windows compatibility testing.
- Add screenshot examples and CI testing.

## License

**License not yet selected.** Before publishing publicly, choose and add an appropriate `LICENSE` file to tell others what reuse is permitted. Third-party dependencies retain their own licenses.
