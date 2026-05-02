"""
HEIC to JPG batch converter
---------------------------
Converteert alle HEIC-bestanden in een opgegeven map naar JPG, met behoud
van hoge kwaliteit en (indien aanwezig) EXIF-metadata.

Vereisten:
    pip install pillow pillow-heif

Gebruik:
    Pas de variabelen onderaan aan (INPUT_FOLDER, QUALITY, RECURSIVE) en
    voer het script uit:  python heic_to_jpg.py
"""

from pathlib import Path
from PIL import Image
import pillow_heif

# Registreer de HEIF-opener bij Pillow, zodat Image.open() ook .heic aankan.
pillow_heif.register_heif_opener()


def convert_heic_to_jpg(
    input_folder: str,
    output_folder: str | None = None,
    quality: int = 95,
    recursive: bool = False,
    keep_exif: bool = True,
) -> None:
    """
    Converteert alle HEIC-bestanden in `input_folder` naar JPG.

    Parameters
    ----------
    input_folder : str
        Pad naar de map met HEIC-bestanden.
    output_folder : str | None
        Doelmap voor de JPG's. Indien None, wordt een submap
        'converted_jpg' aangemaakt binnen `input_folder`.
    quality : int
        JPG-kwaliteit (1-100). 95 is praktisch visueel verliesvrij;
        100 levert grotere bestanden zonder noemenswaardige winst.
    recursive : bool
        Indien True, wordt ook in subfolders gezocht en de mapstructuur
        gespiegeld in de output.
    keep_exif : bool
        Indien True, wordt aanwezige EXIF-metadata meegekopieerd.
    """
    input_path = Path(input_folder).expanduser().resolve()
    if not input_path.is_dir():
        raise NotADirectoryError(f"'{input_folder}' is geen geldige map.")

    output_path = (
        Path(output_folder).expanduser().resolve()
        if output_folder is not None
        else input_path / "converted_jpg"
    )
    output_path.mkdir(parents=True, exist_ok=True)

    # Hoofdletter-ongevoelig zoeken op zowel .heic als .HEIC.
    pattern = "**/*" if recursive else "*"
    heic_files = [
        p for p in input_path.glob(pattern)
        if p.is_file() and p.suffix.lower() in {".heic", ".heif"}
    ]

    if not heic_files:
        print(f"Geen HEIC-bestanden gevonden in {input_path}.")
        return

    print(f"{len(heic_files)} HEIC-bestand(en) gevonden. Conversie gestart...\n")

    successes, failures = 0, 0
    for i, heic_file in enumerate(heic_files, start=1):
        try:
            with Image.open(heic_file) as image:
                # JPG ondersteunt geen alfa-kanaal: converteer naar RGB.
                if image.mode != "RGB":
                    image = image.convert("RGB")

                exif_data = image.info.get("exif", b"") if keep_exif else b""

                # Bouw outputpad op (spiegel mapstructuur bij recursive).
                if recursive:
                    relative = heic_file.relative_to(input_path)
                    jpg_file = output_path / relative.with_suffix(".jpg")
                    jpg_file.parent.mkdir(parents=True, exist_ok=True)
                else:
                    jpg_file = output_path / f"{heic_file.stem}.jpg"

                save_kwargs = {
                    "quality": quality,
                    "optimize": True,
                    "subsampling": 0,   # 4:4:4 — beste kleurkwaliteit.
                    "progressive": True,
                }
                if exif_data:
                    save_kwargs["exif"] = exif_data

                image.save(jpg_file, "JPEG", **save_kwargs)

            print(f"[{i}/{len(heic_files)}] {heic_file.name} -> {jpg_file.name}")
            successes += 1

        except Exception as exc:
            print(f"[{i}/{len(heic_files)}] FOUT bij {heic_file.name}: {exc}")
            failures += 1

    print(
        f"\nKlaar. Geslaagd: {successes} | Mislukt: {failures}"
        f"\nOutput-map: {output_path}"
    )


if __name__ == "__main__":
    # === Pas deze variabelen aan ==========================================
    INPUT_FOLDER  = r"path/to/your/heic/folder"   # bv. r"C:\Users\naam\Pictures\iPhone"
    OUTPUT_FOLDER = None     # None => submap 'converted_jpg' in INPUT_FOLDER
    QUALITY       = 95       # 1-100; 95 is in de praktijk visueel verliesvrij
    RECURSIVE     = False    # True => ook subfolders meenemen
    KEEP_EXIF     = True     # EXIF-metadata behouden (datum, camera, etc.)
    # ======================================================================

    convert_heic_to_jpg(
        input_folder=INPUT_FOLDER,
        output_folder=OUTPUT_FOLDER,
        quality=QUALITY,
        recursive=RECURSIVE,
        keep_exif=KEEP_EXIF,
    )
