![FrameProof — Oncilla Digital Archive, illustrative cover](docs/brand/cover.jpg)

# FrameProof

**[Open the app online →](https://oncillaa.github.io/apps/frameproof/)** · [Downloads](https://github.com/Oncillaa/frameproof/releases) · [All 15 portable tools](https://github.com/Oncillaa/oncilla-offline-studio/releases/tag/v1.1.0)

[Русский README](README.ru.md) · [MIT license](LICENSE)


**A local screenshot finishing desk.** Draw arrows, frames and labels, or cover pixels with solid, fully opaque rectangles. Export a newly rendered PNG at the original decoded dimensions, without copying original metadata or retaining hidden layers.

![Actual FrameProof desktop screenshot](docs/desktop.png)

<details>
<summary>Mobile interface (Russian)</summary>
<img src="docs/mobile.png" width="390" alt="FrameProof on a 390px mobile Chromium viewport, Russian interface">
</details>

[View an actual flattened PNG export of the original fictional demo](docs/export.png).

## Start

With Node.js 20+ installed:

```sh
npm start
```

Open [http://127.0.0.1:8793](http://127.0.0.1:8793/). No packages to install; the static server binds to loopback only. The app can also be served under a static HTTPS subdirectory.

1. Choose **Open image** (PNG, JPEG or WebP), or drag one file onto the canvas. The default mock workspace is entirely fictional original artwork.
2. Select **Cover**, **Rectangle**, **Arrow**, or **Label**. Drag on the canvas to draw a shape. For a label, enter its text in Tool settings, then click the canvas.
3. For an exact cover, enter pixel-space **X, Y, Width, Height** and press **Add cover**.
4. Use **Pan** for a zoomed image. The canvas has zoom controls, and marks have undo/redo, a selection list and removal.
5. Check every sensitive region. Click **Download PNG**, then review the downloaded file itself before posting.

The English/Russian switch preserves your language setting. **Save offline** optionally caches the application shell for later offline reopening; imported images and marks are never in that cache.

## Pixel-cover behaviour

FrameProof deliberately does not offer a blur or mosaic mode. A cover is a rectangle filled with `#11151c` at full opacity, rendered in the actual decoded pixel coordinate space. Drag-based covers round outward to whole pixels; typed coordinates must lie wholly inside the image. All covers render after all arrows, labels and frames, regardless of creation order. The export renderer does not include editing guides.

The app **does not detect or identify sensitive data automatically**. It cannot certify that a screenshot is safe to share. Cover all sensitive text and pixels yourself, including repeated values elsewhere, and verify the exported PNG in a separate viewer. If a cover is undone, deleted or too small, the missing protection is not restored automatically.

The working canvas still contains the original image locally, allowing undo and editing. Do not send the original file, share your editor state as a substitute for the export, or post a screenshot of the editor. Share the downloaded, reviewed flat PNG only. The source is re-encoded as part of the export rather than copying source file chunks. Standard metadata produced by the browser's new encoder may be present; original EXIF/PNG text and other source metadata are not copied.

## Keyboard and drawing controls

- Focus the canvas and move the coordinate cursor using arrows (Shift moves 10 px). Home and End go to image corners.
- Choose Cover, Rectangle or Arrow, press Enter to begin, move the cursor, and press Enter again to commit. Escape cancels a draft. The export button is disabled while a draft is pending.
- With Label selected, Enter places the current label at the cursor. Pan uses arrows or pointer drag.
- Ctrl/⌘+Z undoes; Ctrl/⌘+Shift+Z redoes. Text fields keep normal editing behavior.

Annotation colours and widths affect normal marks, never cover opacity. Cover dimensions, count and every committed mark are visible in the editor.

## Limits and privacy

- One explicitly selected static PNG, JPEG or WebP at a time. Animated images, unsupported container variants and corrupted data are rejected. The format is checked from bytes, not extension alone.
- Up to 12 MiB encoded source, 4,096 px on each side and 4,194,304 decoded pixels. A full-size 4K screenshot may exceed this pixel budget.
- Up to 256 marks, 48 undo snapshots and 72 label characters. Per-source history is cleared when replacing the image.
- No account, telemetry, external scripts/fonts or uploads. The app never scans or captures your device; it opens the single local file you select. The source, marks and history stay in the current tab and reset on reload. Original files are never overwritten.
- The only persisted user preference is the language. The optional service worker caches **only** the exact allowlisted application assets in its own directory.

## Development

```sh
npm test                        # dependency-free core tests
python -m pip install playwright
python -m playwright install chromium
python test/browser.py          # integration test using a real Chromium
python test/browser.py --screenshots
```

Set `CHROMIUM` to an existing executable to avoid a second browser download. The browser test generates its own source PNG with a synthetic text-metadata marker, imports it through the picker, verifies the exact cover bytes at the mask boundaries, confirms subsequent annotations cannot replace covered pixels, proves the marker is absent from the flattened PNG, and tests undo/redo, zoom/pan, real JPEG/WebP imports, RU/EN touch UI and offline reopens. Mobile screenshots were captured in a 390 px-wide emulated Chromium viewport, not a physical phone.

### Static deployment

Copy only these runtime files, retaining the relative structure:

```
index.html  style.css  app.mjs  core.mjs  preflight.mjs  renderer.mjs  demo.mjs  i18n.mjs
manifest.webmanifest  sw.js
assets/icon.svg  assets/install-192.png  assets/install-512.png
```

Deploy in a dedicated subdirectory. Bump the service-worker cache version in `sw.js` on each runtime release. Rebuild install icons with `node scripts/build-icons.mjs`.

[MIT](LICENSE) © Oncilla Lab contributors.
