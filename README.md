# HEIC to JPG Converter

A small Python utility for converting HEIC (and HEIF) image files to high-quality JPG, either via a graphical interface or directly from a configured script. Designed for users who need to bulk-convert iPhone photographs — or comparable HEIC archives — without sacrificing image fidelity or losing EXIF metadata.

## Overview

The repository contains two scripts. `heic_to_jpg.py` is a configuration-driven script in which the input folder, quality, and recursion options are set as variables at the bottom of the file; it suits scripted or repeated workflows. `heic_to_jpg_gui.py` opens a Tkinter window with folder pickers, a quality slider, and a live progress log; it is the more comfortable option for occasional use.

Both scripts preserve EXIF metadata by default, save with `quality=95` and 4:4:4 chroma subsampling for visually lossless output, and can optionally traverse subdirectories whilst mirroring the original folder structure in the output. (The GUI version exposes these settings as controls; the plain script exposes them as variables.)

## Installation

The scripts depend on Pillow and pillow-heif. Tkinter is bundled with Python on most platforms and requires no separate installation.

```bash
pip install pillow pillow-heif
```

## Usage

For the graphical version, run:

```bash
python heic_to_jpg_gui.py
```

A window appears in which the input folder is selected via the **Bladeren...** button. The output folder is optional; if left empty, a subfolder `converted_jpg` is created inside the input folder. Conversion is launched with the **Start conversie** button and runs in a background thread, so the window remains responsive throughout.

For the plain script, edit the variables under the `if __name__ == "__main__":` block — at minimum `INPUT_FOLDER` — and run:

```bash
python heic_to_jpg.py
```

## Notes

The `quality` parameter accepts values between 1 and 100; in practice, anything above 95 yields larger files without perceptible gains, and values below 85 begin to introduce visible artefacts. The default of 95, combined with 4:4:4 subsampling, has been chosen as a sensible compromise for archival and reproduction purposes.

Should the conversion fail on individual files, the error is logged and the script continues with the remaining files; a summary of successes and failures is printed at the end.
