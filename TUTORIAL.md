# Comic Panel Studio: User Tutorial

## 1. Installation on Windows

1. Install Python 3.10+ from the official Python website. During installation, check **Add Python to PATH**.
2. On GitHub, click **Code -> Download ZIP**. Extract the downloaded archive, rather than running it inside the ZIP.
3. Open the extracted project folder and double-click `Start.bat`.
4. On the first launch, allow a few minutes for the Python environment and dependencies to install.
5. Open `http://127.0.0.1:7860` if your browser does not open automatically.

Keep the terminal open while using the program.

## 2. Convert CBZ to JPEG full pages

1. Under **Import pages**, select your `.cbz` file and click **Process files**.
2. Wait for the page selector and preview to appear.
3. Under **Export**, choose **Full pages only**.
4. Under **Format**, select **JPEG**. Set quality to **90** for a practical starting point.
5. Click **Download ZIP**.
6. Extract the downloaded ZIP. The `full_pages/` folder contains `page_001.jpg`, `page_002.jpg`, etc.

JPEG conversion preserves page pixel dimensions, but JPEG compression is lossy. Use PNG for lossless output.

## 3. Extract every detected panel

1. Import your CBZ or image files.
2. Select each page from the **Page** menu.
3. Inspect the blue panel boxes. Click a box or panel row to select it.
4. Drag the box to reposition it. Drag the yellow corner to resize it.
5. Use **Add panel** if a panel was missed, or **Remove** to delete an incorrect box.
6. Choose **Panels only** and **PNG** or **JPEG**, then **Download ZIP**.
7. The ZIP contains `panels/page_001/panel_001.png` and similar filenames.

**Tip:** Choose **Full pages + panels** to export both sets in a single ZIP. Panel ordering is approximate and may need manual review.

## 4. Find panels visually similar to a character reference

1. Import your comic and review the panel boxes first.
2. Under **Character reference matching**, select a cropped PNG/JPEG/WEBP reference picture showing the character as clearly as possible.
3. Click **Set reference**.
4. Set **Max matches** (e.g., 20) and **Min score** (e.g., 0.45).
5. Click **Download matching PNGs**.
6. Open `character_matches/` in the ZIP. The `match_*.png` files are ranked candidate panels, and `match_scores.csv` records the scores.

**Important:** This compares whole panel appearance to the reference. It is not a character classifier, does not cut characters out of panels, and can return false positives. Lower the minimum score if you get too few candidates; raise it if you get too many.

## 5. Import a public comic URL

1. Paste a publicly accessible direct image URL or an HTML page containing ordinary image tags.
2. Click **Import URL**.
3. Review imported pages and export as above.

Many comic-reader sites use JavaScript, different image hosts, access controls, or anti-bot measures; these are not supported. The application does not bypass site protections. Use only content you are permitted to download.

## 6. Troubleshooting

- **Python not found:** Install Python 3.10+ and enable PATH, then reopen the launcher.
- **Install fails:** Check internet connectivity and the error text in the terminal; run `python -m pip install -r requirements.txt` in the project directory.
- **Port 7860 already in use:** Close the earlier running instance or change the port in `Start.bat` and the browser URL.
- **No panels detected:** Try a high-contrast page or add panel boxes manually.
- **No character matches:** Try a clearer reference crop or lower the similarity threshold.
- **CBZ rejected:** Confirm it is a valid ZIP-based CBZ with JPG/PNG/WEBP pages, and that it meets the size/page limits.
- **URL import fails:** Try uploading files directly; not all comic reader sites are supported.

## 7. Developers

Run automated tests with:

```bash
python -m unittest discover -s tests -v
```

This is a prototype. Before distributing as a hosted service, review security, memory limits, and permissions for remote content.
