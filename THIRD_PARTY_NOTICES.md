# Third-party notices

PDF Tools is MIT licensed; the full text is installed next to the application
as `LICENSE`. The license texts for the components below are installed in the
`licenses` folder:

| Component | License | Text |
| --- | --- | --- |
| Qt 6, PySide6, Shiboken6 | LGPL-3.0 (also GPL-3.0 / commercial) | `licenses/LGPL-3.0.txt` |
| PyMuPDF / MuPDF | AGPL-3.0 (also commercial) | `licenses/AGPL-3.0.txt` |
| Pillow (with its bundled libraries) | MIT-CMU and others | `licenses/Pillow.txt` |
| python-docx | MIT | `licenses/MIT-python-docx.txt` |
| python-pptx | MIT | `licenses/MIT-python-pptx.txt` |
| openpyxl | MIT | `licenses/MIT-openpyxl.txt` |
| et_xmlfile | MIT | `licenses/MIT-et_xmlfile.txt` |
| lxml | BSD-3-Clause | `licenses/BSD-3-Clause-lxml.txt` and `licenses/lxml-LICENSES.txt` |
| iconv bundled by lxml | LGPL-2.1 | `licenses/LGPL-2.1.txt` |
| Inter typeface | SIL Open Font License 1.1 | `licenses/OFL-1.1-Inter.txt` |
| Python runtime (CPython) | PSF-2.0 | `licenses/PSF-2.0-Python.txt` |
| PyInstaller bootloader | GPL-2.0 with the PyInstaller bootloader exception | `licenses/PyInstaller-bootloader.txt` |

Project pages:

- Qt: https://www.qt.io/
- Qt for Python (PySide6): https://doc.qt.io/qtforpython-6/
- PyMuPDF: https://pymupdf.readthedocs.io/
- Pillow: https://python-pillow.org/
- python-docx: https://python-docx.readthedocs.io/
- python-pptx: https://python-pptx.readthedocs.io/
- openpyxl: https://openpyxl.readthedocs.io/
- lxml: https://lxml.de/
- Inter: https://rsms.me/inter/

Qt's own source distribution carries the notices for the additional
third-party components it bundles (for example ICU); see
https://code.qt.io/cgit/qt/qtbase.git/tree/src/3rdparty.

The application source, including the build scripts used for the installer, is
available at https://github.com/Pablo1901/pdftools. Qt, PySide6 and Shiboken6
are dynamically linked, and their libraries can be replaced in the installation
folder as the LGPL requires. PyMuPDF's AGPL-3.0 terms apply to the combined
work; the corresponding source is the repository above.

See [`licenses/README.md`](licenses/README.md) for the file index.
