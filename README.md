# Comic Panel Studio Desktop (alpha)

A **desktop application**, separate from the browser-based prototype. Import CBZ files or individual comic-page images and export complete pages, detected panels, or both to a ZIP. The default ZIP filename is inherited from a single CBZ file. Optional character-reference matching ranks visually similar **whole panels** and exports them as PNGs.

## Get the Windows executable

**GitHub Actions (recommended):** Open **Actions -> Windows desktop build -> Run workflow**. Once it finishes, download the `ComicPanelStudio-Windows` artifact containing `ComicPanelStudio.exe`. This build runs on GitHub's Windows runner and does not require Python on the end user's PC.

**Build locally on Windows:** Install Python 3.10+, extract this project, and double-click `Build_Windows_EXE.bat`. The result will be in `dist/ComicPanelStudio.exe`.

**Run from source:** Double-click `Run_Desktop.bat` on Windows. This installs Python packages and opens the desktop window.

## Tutorial

1. Open Comic Panel Studio.
2. Click **Open CBZ or image files** and select a CBZ, or one or more page images.
3. Click **Edit detected panels** to add, move, resize, or remove boxes page by page. Click **Done** to save the edits.
4. Choose export mode: **both**, **pages**, or **panels**.
5. Choose **JPEG** or **PNG** and set JPEG quality (70-100).
6. Optional: click **Choose character reference**, then select a cropped character picture. Adjust similarity threshold and maximum matches.
7. Click **Create ZIP** and select the destination. For one CBZ, the suggested ZIP name matches the CBZ filename.
8. The ZIP contains `full_pages/`, `panels/`, and (if a reference was supplied) `character_matches/` with a score CSV.

## Limitations

- The desktop app includes manual panel editing. PDF support and URL importing remain browser-only.
- The panel detector uses OpenCV contours; complex layouts can produce incorrect boxes.
- Character reference matching is a heuristic based on color and image features. It does **not** reliably identify characters or isolate them from panels.
- Maximum 500 pages per job, 25 MB per image, 35 megapixels per image.
- This is an unsigned prototype. Test before public release.

## Testing

```bash
python -m unittest discover -s tests -v
```

## Browser extractor

Run `Run_Browser.bat` to launch the browser interface. It supports multiple CBZ/image uploads, character reference matching, panel box editing and JPEG/PNG ZIP export with the original CBZ name. The desktop and browser versions share `core.py`.

See [RELEASE_NOTES.md](RELEASE_NOTES.md) for release text.

## Multiple chapters + one reference

Select several CBZ files together in the desktop file picker. All chapters are processed in one job. Their full pages and panels are organized under `chapters/<CBZ filename>/` in the exported ZIP. Multiple character references can be added to rank candidate panels across all selected chapters.

## Optional AI mode

Install `requirements-ai.txt` into the desktop Python environment, then select `semantic`. This uses OpenCLIP image embeddings to compare pose and appearance more flexibly. The pretrained weights download on first use and require internet access.
