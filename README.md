# PDF Tools

[![tests](https://github.com/Pablo1901/pdftools/actions/workflows/tests.yml/badge.svg)](https://github.com/Pablo1901/pdftools/actions/workflows/tests.yml)

PDF Tools is a desktop PDF editor for Windows 10 and 11. Open, edit, sign, print and combine
PDFs, convert Word, PowerPoint, Excel, text, Markdown, HTML and CSV files into PDFs, and keep
everything on your own computer — no account. The only network request is the update check you
start yourself from the status bar.

The interface follows the Windows 11 Fluent look, with a Mica backdrop over the real Windows
window frame (rounded corners, shadow and resize borders), rounded surfaces and the system
accent colour, plus a matching light and dark theme.

![PDF Tools editor](docs/screenshots/editor.jpg)

| Home | Signing | Combine |
| --- | --- | --- |
| ![Home](docs/screenshots/home.jpg) | ![Signature placement](docs/screenshots/signature.jpg) | ![Combine files](docs/screenshots/combine.jpg) |

## Install on Windows

PDF Tools ships as a single Windows installer and needs no Python installation.

1. Open the [latest build](https://github.com/Pablo1901/pdftools/releases/tag/latest), which is
   rebuilt from every push to `main`.
2. Download `PDFTools-Setup-<version>.exe` and run it.
3. Follow the wizard. The default install is per-user, so it needs no administrator rights and
   shows no UAC prompt.

Versioned installers are published from `v*` tags on the
[Releases page](https://github.com/Pablo1901/pdftools/releases).

The installer adds Start menu entries, an optional desktop shortcut, and can add PDF Tools to
the **Open with** menu for PDF files without changing the default PDF app (that last task
is unchecked by default). Uninstall it from **Settings → Apps**.

The build is not code-signed, so Windows SmartScreen may show *"Windows protected your PC"* on
first launch: choose **More info → Run anyway**.

## Features

**Documents**
- Open PDFs directly, and open Word, PowerPoint, Excel, text, Markdown, HTML and CSV
  documents by converting them to an editable PDF with a real text layer (button,
  drag-and-drop, recent files, command line); the original document is never modified
- Password unlock and an unsaved-changes guard on close, open, new-document, recent-file and
  combine actions
- Drag any supported files onto the window to add them to a combined PDF; dropping one PDF,
  Word or text document with no document open simply opens it
- Single-page canvas with a thumbnail rail, fit-width/fit-page/free zoom, page navigation
- New blank document (A4, Letter, Legal, A3) with 1–20 pages
- Save in place (preserving protection) and Save As, plus document properties
- Undo/redo with 18 snapshots, dirty tracking, recent files, search with jump-to-hit
- Light and dark themes: follows the system on first launch, with a one-click sun/moon toggle
  that is remembered between sessions

**Pages**
- Reorder by dragging thumbnails, insert blank page, duplicate, delete, rotate
- Extract a page range, split every *N* pages, split by range groups, export pages as PNG

**Writing and marking up**
- Text boxes with size, colour, bold, alignment and an optional background fill
- Select text with the cursor (Text tool) and highlight, copy or clear it from the floating
  action bar; selection is line-aware and works on any real text layer, including PDFs
  opened from Word, PowerPoint, Excel, text, Markdown, HTML and CSV documents
- Converted documents open in Text mode and Save As to a PDF, so marking text never changes
  the original Word or text file
- Freehand pen and highlighter with smoothed strokes
- The marker snaps its highlight to the text lines it crosses, so marks follow the layout
  instead of floating diagonally over the page
- Eraser tool: sweep over ink to remove whole ink strokes, with an on-canvas size ring
- Shapes (rectangle, ellipse, arrow, line) and sticky notes
- Text markups: highlight, underline, strikeout, squiggly
- Select an annotation to jump to it, then delete it; every edit is undoable

**Signing**
- Draw a signature with the pointer, type one, or upload an image
- Place it at 80–320 pt, choose ink colour, optionally flatten it into the page
- Signature appearances are real PDF content, not a screenshot overlay

**Pictures and other files**
- Place PNG/JPEG/WebP/BMP/GIF/TIFF images anywhere on a page
- Combine PDFs, images, Word, Excel, PowerPoint, text, Markdown, HTML and CSV into a single
  PDF, with per-file page ranges and ordering (RTF and legacy/ODF Office formats use LibreOffice)
- Office formats use native Python renderers; install LibreOffice for higher-fidelity conversion

**Organise and optimise**
- Compress with three presets (Web, Balanced, Print), custom DPI/quality, metadata removal,
  and a guarantee that the output never grows
- Protect with user/owner passwords and print/copy/modify/annotate/form permissions;
  remove protection from an unlocked document

**Forms and security**
- Inspect and fill existing AcroForm fields (text, checkbox, dropdown, list), then save;
  radio groups are handled best-effort
- Mark redactions and permanently apply them: covered text, images and vector graphics are
  removed from the file, not just blacked out
- Export the document text, or a page as a PNG

**Printing and updates**
- Print any page range, with copies, on an installed Windows printer (`Ctrl+P`); pages are
  rendered at 300 DPI and scaled to fit the paper
- Check for updates from the status bar: the app reads the newest build on GitHub, downloads
  its installer and starts setup for you

## Requirements

- **Windows 10 or 11 (64-bit).** The installer includes everything the app needs.
- Python **3.11+** (tested on 3.12) only when running from source.
- Linux and macOS can run from source with the painted backdrop fallback.
- Optional: LibreOffice (`soffice` on `PATH`) for the most faithful Office conversion.

## Run from source

The installer above is all you need to use the app. This section is for running or building it
yourself.

```bash
git clone https://github.com/Pablo1901/pdftools.git
cd pdftools
```

### Windows 10/11 (PowerShell)

Use the official Python 3.12 from [python.org](https://www.python.org/downloads/windows/);
the Microsoft Store build is not supported by PySide6 (see the troubleshooting note below).
After installing Python, **close and reopen PowerShell** so `py -3.12` resolves to it, and
verify it is not the Store build before recreating the environment:

```powershell
py -0p
py -3.12 -c "import sys; print(sys.executable)"
```

Only continue if that path is outside `WindowsApps`. If it still points into the Store
folder, install Python from [python.org](https://www.python.org/downloads/windows/) and use
that interpreter's full path (see the troubleshooting note below).

```powershell
if (Test-Path .venv) { Remove-Item -Recurse -Force .venv }
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

To activate the environment instead, PowerShell uses `.` and the PowerShell script —
not the Unix `source` command:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

**QML plugin error?** If startup fails with
`qtquickcontrols2basicstyleplugin.dll: The specified module could not be found`,
this is the Microsoft Store Python. Install Python 3.12 from
[python.org](https://www.python.org/downloads/windows/) or run
`winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements`,
then close and reopen PowerShell, verify `py -3.12 -c "import sys; print(sys.executable)"`
is outside `WindowsApps`, delete `.venv`, recreate it, and install `requirements.txt`
again. The app also detects this build and prints the remedy directly.

If `winget` is unavailable, install Python 3.12 from
[python.org](https://www.python.org/downloads/windows/) instead. If `py -3.12` still
points into `WindowsApps`, create the environment with the new interpreter's full path,
for example:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv
```

Then keep using `.\\.venv\Scripts\\python.exe` for pip and `run.py`.

If the window still fails with an official interpreter, capture the plugin loader
output with `$env:QT_DEBUG_PLUGINS=1; .\\.venv\\Scripts\\python.exe run.py`.

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open a document directly with `python run.py "brief.pdf"` or `python run.py "brief.docx"`,
or check the install with `python -m pdftools --version`.

Install it as a command:

```bash
pip install .
pdftools
```

Development checks:

```bash
pip install -r requirements-dev.txt
pytest
```

## Keyboard shortcuts

| Action | Shortcut |
| --- | --- |
| Open | `Ctrl+O` |
| Save | `Ctrl+S` |
| Save As | `Ctrl+Shift+S` |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` or `Ctrl+Shift+Z` |
| Find | `Ctrl+F` |
| Print | `Ctrl+P` |
| Delete selected annotation | `Delete` |
| Next / previous page | `Page Down` / `Page Up` |
| Copy selected text | `Ctrl+C` |
| Fullscreen (animated) | `F11`, exit with `F11` or `Esc` |

The page toolbar also exposes zoom, fit width, fit page and rotation. The inspector on the right
switches between tool options, annotations, document properties, forms and security.

Window controls are animated rather than appearing instantly: maximize/restore and fullscreen
move the window geometry with an ease-out curve on the frameless shell, while minimize and
close fade and scale the interface. View changes, panels, dialogs, tool hints and page changes
use the same short, light motion language.

## Project layout

```
pdftools/
  core/            Qt-free PyMuPDF engine
    document.py    open/save, pages, rendering, search, metadata
    markup.py      text, ink, shapes, notes, markups, signatures, annotations
    redaction.py   true content redaction
    forms.py       AcroForm reading and filling
    security.py    AES-256 protection, permission flags, decryption
    compress.py    image downsampling, font subsetting, garbage collection
    combine.py     merge, split, extract, export text/images
    convert.py     images/Office/Markdown/HTML -> PDF
    session.py     undo/redo snapshots and dirty state
    text.py        word extraction and per-page cursor text selection
  bridge.py        QObject API exposed to QML, plus page-image provider ids
  app.py           application bootstrap, fonts, palette, DWM Mica
  ui/qml/          Fluent component set and all views/dialogs
  assets/          icon (SVG and ICO), Inter font, Mica artwork
packaging/         PyInstaller spec, Inno Setup script, icon generator, build script
tests/             engine, bridge, QML, updater and packaging tests (81 tests)
docs/screenshots/ README screenshots
.github/           CI workflows (tests and the Windows installer)
artifacts/         local demo, QTest harnesses and probe output (git-ignored)
```

The QML layer never manipulates PDFs directly: every action goes through `EditorBridge`, which
keeps selection, history, rendering revisions and QML-friendly values in sync.

## Build the installer

The installer is built by
[`.github/workflows/windows-installer.yml`](.github/workflows/windows-installer.yml) on every
push to `main` and for every `v*` tag. Each run

- freezes the app with PyInstaller ([`packaging/PDFTools.spec`](packaging/PDFTools.spec)),
  including the QML views, Inter font, Mica artwork, Qt's QML modules and the multi-size icon,
- checks the frozen bundle and starts it offscreen with a PDF to prove it keeps running, then
- compiles [`packaging/windows/PDFTools.iss`](packaging/windows/PDFTools.iss) with Inno Setup
  into `PDFTools-Setup-<version>.exe`,
- installs that installer silently, checks `<LocalAppData>\Programs\PDF Tools`, its Start menu
  shortcut, its optional Open with entries and its installed license files, launches the
  installed app with a PDF, then uninstalls it and checks the files, shortcut, registry entries
  and license folder are gone.

The build, bundle checks, smoke test and installer compile live in
[`packaging/windows/build-installer.ps1`](packaging/windows/build-installer.ps1), which the
workflow calls; the silent install/uninstall test and publishing are workflow steps. Pushes to
`main` upload the installer as a workflow artifact and refresh the rolling
[latest build](https://github.com/Pablo1901/pdftools/releases/tag/latest); a `v*` tag publishes a
versioned release with the same file.

Build it yourself on Windows (Python 3.12 and [Inno Setup 6](https://jrsoftware.org/isdl.php)):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build-installer.ps1
```

The script installs [`requirements-build.txt`](requirements-build.txt), runs PyInstaller,
checks the frozen bundle, smoke-tests it and writes `dist\PDFTools-Setup-<version>.exe`
(`-SkipSmokeTest` skips the offscreen launch). The script reads the version from
`pdftools.__version__` and passes it to both PyInstaller and Inno Setup, so a version bump
is one edit. The installer is per-user and ships `LICENSE`, `THIRD_PARTY_NOTICES.md` and
`licenses/` with the full Qt (LGPL-3.0), PyMuPDF (AGPL-3.0), Pillow, lxml, Inter, Python
runtime and PyInstaller bootloader license texts. `packaging/make_icon.py` regenerates
`pdftools/assets/app_icon.ico` from the SVG artwork when the icon changes.

The executable is unsigned, so SmartScreen warns on first run. Signing needs a code-signing
certificate; sign `dist\PDF Tools\PDF Tools.exe` and the installer with `signtool` before
distribution if you have one.

## Known limitations

- This build was developed and exercised on **Linux**. Windows CI builds the installer and
  smoke-tests it (the frozen app starts, loads its QML and opens a PDF offscreen), but the
  interactive Windows-only path — real DWM Mica, the native window frame (resize borders,
  shadow, Aero snap), the Fluent title bar drawn inside the caption band, Explorer
  drag-and-drop and the installed `.exe` in daily use — has not been exercised by hand here.
- The Windows caption is drawn by the app on the window's real frame, so the Snap Layouts
  flyout over the maximize button and the title-bar system menu are not native yet; they
  need a Win32 `WM_NCHITTEST` hook, and the caption buttons keep their own Fluent look.
- The installer is unsigned, so Windows SmartScreen warns on first run. There is no
  code-signing certificate. Updates install through the in-app updater, which downloads the
  newest build from GitHub.
- Windows CI installs, launches and uninstalls the installer silently on every build, but
  the interactive wizard, the desktop shortcut and Office file conversion inside the installed
  app have not been clicked through by hand.
- Signatures are appearance signatures (drawn/typed/image). They are not cryptographic
  certificate signatures and carry no PKI validation.
- Cursor text selection is per page and rectangular: a drag selects the words it touches on
  that page, and cannot continue across a page boundary. Scanned/image-only pages have no
  selectable text, so the marker falls back to a plain rectangle there. Word and other
  supported documents are converted to PDF with real text when opened; their marks are saved
  into the new PDF, not back into the original `.docx` or other source file.
- The eraser removes whole PDF ink annotations under its path; PDF ink is not splittable, so a
  long stroke disappears in full rather than being trimmed where the eraser crossed it.
- Scanned documents are not OCR'd; text search and redaction only cover real PDF text objects.
- Existing forms can be filled (text, checkbox, dropdown, list), but new form fields cannot
  be created. Radio buttons depend on a well-formed radio group in the source PDF.
- Saving a protected PDF in place or with Save As keeps its original password and permissions;
  repeated saves and saving after an undo are covered by tests.
- Office conversion is simplified without LibreOffice, and complex layouts may reflow.
  Opening legacy or OpenDocument Office formats (`.doc`, `.rtf`, `.odt`, `.odp`, `.ods`)
  requires LibreOffice; images and SVG files are not opened directly because they have no
  text layer, but can still be combined into a PDF.
- Printing uses the installed Windows printer drivers at 300 DPI; page orientation follows
  the first printed page, and PDF/A export is not available yet.
- Update checks need an internet connection and use GitHub's public release API; the in-app
  updater always follows the rolling `latest` build.

## License

MIT — see [LICENSE](LICENSE).
