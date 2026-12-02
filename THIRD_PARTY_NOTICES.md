# Third-party notices

PDF Tools is MIT licensed (see `LICENSE`). The Windows installer also ships
the following components, which keep their own licenses:

| Component | License | Project |
| --- | --- | --- |
| Qt / Qt Quick (bundled by PySide6) | LGPL-3.0 (also GPL-3.0 / commercial) | https://www.qt.io/ |
| PySide6 | LGPL-3.0 (also GPL-3.0 / commercial) | https://doc.qt.io/qtforpython-6/ |
| PyMuPDF (MuPDF) | AGPL-3.0 (also commercial) | https://pymupdf.readthedocs.io/ |
| Pillow | MIT-CMU | https://python-pillow.org/ |
| python-docx | MIT | https://python-docx.readthedocs.io/ |
| python-pptx | MIT | https://python-pptx.readthedocs.io/ |
| openpyxl | MIT | https://openpyxl.readthedocs.io/ |
| Inter typeface | SIL Open Font License 1.1 | https://rsms.me/inter/ |

The application source, including the build scripts used for the installer, is
available at https://github.com/Pablo1901/pdftools. Qt and PySide6 are
dynamically linked and their libraries can be replaced in the installation
folder, as the LGPL requires. PyMuPDF's AGPL-3.0 terms apply to the combined
work; the corresponding source is the repository above.
