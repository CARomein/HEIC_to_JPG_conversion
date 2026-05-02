"""
HEIC to JPG batch converter — met grafische interface
-----------------------------------------------------
Opent een venster waarin de gebruiker de invoer- en uitvoermap kan
selecteren, de JPG-kwaliteit kan instellen, en kan kiezen voor
recursieve verwerking. Conversie behoudt EXIF-metadata.

Vereisten:
    pip install pillow pillow-heif

Gebruik:
    python heic_to_jpg_gui.py
"""

import threading
from pathlib import Path
from tkinter import (
    Tk, StringVar, IntVar, BooleanVar, filedialog, messagebox,
    Frame, Label, Entry, Button, Checkbutton, Scale, Text, Scrollbar,
    HORIZONTAL, END, DISABLED, NORMAL, W, E, N, S,
)

from PIL import Image
import pillow_heif

pillow_heif.register_heif_opener()


# --------------------------------------------------------------------------
# Conversie-logica (los van de GUI gehouden, zodat herbruikbaar)
# --------------------------------------------------------------------------
def convert_folder(
    input_folder: Path,
    output_folder: Path,
    quality: int,
    recursive: bool,
    keep_exif: bool,
    log,                     # callable: log(str) -> None
    on_done=None,            # callable: on_done(successes, failures) -> None
) -> None:
    output_folder.mkdir(parents=True, exist_ok=True)

    pattern = "**/*" if recursive else "*"
    heic_files = [
        p for p in input_folder.glob(pattern)
        if p.is_file() and p.suffix.lower() in {".heic", ".heif"}
    ]

    if not heic_files:
        log(f"Geen HEIC-bestanden gevonden in {input_folder}.")
        if on_done:
            on_done(0, 0)
        return

    log(f"{len(heic_files)} HEIC-bestand(en) gevonden. Conversie gestart...\n")

    successes, failures = 0, 0
    for i, heic_file in enumerate(heic_files, start=1):
        try:
            with Image.open(heic_file) as image:
                if image.mode != "RGB":
                    image = image.convert("RGB")

                exif_data = image.info.get("exif", b"") if keep_exif else b""

                if recursive:
                    relative = heic_file.relative_to(input_folder)
                    jpg_file = output_folder / relative.with_suffix(".jpg")
                    jpg_file.parent.mkdir(parents=True, exist_ok=True)
                else:
                    jpg_file = output_folder / f"{heic_file.stem}.jpg"

                save_kwargs = {
                    "quality": quality,
                    "optimize": True,
                    "subsampling": 0,     # 4:4:4 voor beste kleurkwaliteit
                    "progressive": True,
                }
                if exif_data:
                    save_kwargs["exif"] = exif_data

                image.save(jpg_file, "JPEG", **save_kwargs)

            log(f"[{i}/{len(heic_files)}] {heic_file.name} -> {jpg_file.name}")
            successes += 1

        except Exception as exc:
            log(f"[{i}/{len(heic_files)}] FOUT bij {heic_file.name}: {exc}")
            failures += 1

    log(f"\nKlaar. Geslaagd: {successes} | Mislukt: {failures}")
    log(f"Output-map: {output_folder}")
    if on_done:
        on_done(successes, failures)


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
class HeicConverterApp:
    def __init__(self, root: Tk) -> None:
        self.root = root
        root.title("HEIC -> JPG converter")
        root.geometry("700x520")

        self.input_var     = StringVar()
        self.output_var    = StringVar()
        self.quality_var   = IntVar(value=95)
        self.recursive_var = BooleanVar(value=False)
        self.exif_var      = BooleanVar(value=True)

        pad = {"padx": 8, "pady": 4}

        # Invoermap
        frm_in = Frame(root)
        frm_in.pack(fill="x", **pad)
        Label(frm_in, text="Invoermap (HEIC):", width=20, anchor=W).pack(side="left")
        Entry(frm_in, textvariable=self.input_var).pack(
            side="left", fill="x", expand=True, padx=4
        )
        Button(frm_in, text="Bladeren...", command=self.choose_input).pack(side="left")

        # Uitvoermap
        frm_out = Frame(root)
        frm_out.pack(fill="x", **pad)
        Label(frm_out, text="Uitvoermap (JPG):", width=20, anchor=W).pack(side="left")
        Entry(frm_out, textvariable=self.output_var).pack(
            side="left", fill="x", expand=True, padx=4
        )
        Button(frm_out, text="Bladeren...", command=self.choose_output).pack(side="left")
        Label(
            root,
            text="(Leeg laten => submap 'converted_jpg' in de invoermap)",
            fg="gray",
        ).pack(anchor=W, padx=8)

        # Kwaliteit
        frm_q = Frame(root)
        frm_q.pack(fill="x", **pad)
        Label(frm_q, text="JPG-kwaliteit (1-100):", width=20, anchor=W).pack(side="left")
        Scale(
            frm_q, from_=1, to=100, orient=HORIZONTAL,
            variable=self.quality_var, length=300,
        ).pack(side="left", padx=4)

        # Opties
        frm_opt = Frame(root)
        frm_opt.pack(fill="x", **pad)
        Checkbutton(
            frm_opt, text="Subfolders meenemen (recursief)",
            variable=self.recursive_var,
        ).pack(side="left", padx=4)
        Checkbutton(
            frm_opt, text="EXIF-metadata behouden",
            variable=self.exif_var,
        ).pack(side="left", padx=12)

        # Startknop
        self.start_btn = Button(
            root, text="Start conversie",
            command=self.start_conversion,
            bg="#2563eb", fg="white", height=2,
        )
        self.start_btn.pack(fill="x", padx=8, pady=8)

        # Logvenster
        Label(root, text="Voortgang:", anchor=W).pack(fill="x", padx=8)
        frm_log = Frame(root)
        frm_log.pack(fill="both", expand=True, padx=8, pady=4)
        self.log_text = Text(frm_log, height=12, wrap="word", state=DISABLED)
        scrollbar = Scrollbar(frm_log, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(side="left", fill="both", expand=True)

    # ----- Callbacks -------------------------------------------------------
    def choose_input(self) -> None:
        folder = filedialog.askdirectory(title="Kies de map met HEIC-bestanden")
        if folder:
            self.input_var.set(folder)

    def choose_output(self) -> None:
        folder = filedialog.askdirectory(title="Kies de uitvoermap voor JPG-bestanden")
        if folder:
            self.output_var.set(folder)

    def log(self, msg: str) -> None:
        # Tkinter is niet thread-safe; gebruik after() om vanuit de
        # werkthread veilig te schrijven naar het Text-widget.
        self.root.after(0, self._append_log, msg)

    def _append_log(self, msg: str) -> None:
        self.log_text.configure(state=NORMAL)
        self.log_text.insert(END, msg + "\n")
        self.log_text.see(END)
        self.log_text.configure(state=DISABLED)

    def start_conversion(self) -> None:
        input_folder_str = self.input_var.get().strip()
        if not input_folder_str:
            messagebox.showwarning("Geen invoermap", "Kies eerst een invoermap.")
            return

        input_folder = Path(input_folder_str).expanduser().resolve()
        if not input_folder.is_dir():
            messagebox.showerror(
                "Ongeldige map",
                f"'{input_folder}' bestaat niet of is geen map.",
            )
            return

        output_folder_str = self.output_var.get().strip()
        output_folder = (
            Path(output_folder_str).expanduser().resolve()
            if output_folder_str
            else input_folder / "converted_jpg"
        )

        # Reset log en blokkeer de startknop tijdens conversie.
        self.log_text.configure(state=NORMAL)
        self.log_text.delete("1.0", END)
        self.log_text.configure(state=DISABLED)
        self.start_btn.configure(state=DISABLED, text="Bezig...")

        # Conversie in een aparte thread, zodat de GUI responsief blijft.
        thread = threading.Thread(
            target=convert_folder,
            kwargs=dict(
                input_folder=input_folder,
                output_folder=output_folder,
                quality=int(self.quality_var.get()),
                recursive=self.recursive_var.get(),
                keep_exif=self.exif_var.get(),
                log=self.log,
                on_done=self._on_done,
            ),
            daemon=True,
        )
        thread.start()

    def _on_done(self, successes: int, failures: int) -> None:
        def finish() -> None:
            self.start_btn.configure(state=NORMAL, text="Start conversie")
            if successes or failures:
                messagebox.showinfo(
                    "Conversie voltooid",
                    f"Geslaagd: {successes}\nMislukt: {failures}",
                )
        self.root.after(0, finish)


def main() -> None:
    root = Tk()
    HeicConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
