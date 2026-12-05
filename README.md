# ISM hardware build tools

Shared Python helpers, CI tools, and the canonical storage / 60% keyboard generators for ISM hardware. Content lives at the repository root so device CI can pin this repo and expose it as `scripts/` (checkout or symlink). Invocations stay `python3 scripts/build_<name>.py` from a device tree with `common/` (ism-kicad-library) and this pin as `scripts/`.

This repository owns:

- the shared `ism_hw` package, project discovery, the per-project shell checker, and the pinned KiCad container helper
- storage generators: `build_ide.py`, `build_sata.py`, `build_scsi.py`, `build_nvme.py`, `build_flash_cards.py`, `build_thumbdrives.py` (outputs under the flattened storage device dirs `ide/`, `sata/`, …)
- `build_keyboard_60_mod.py` (output under `60-percent/`; keyboard variants import its schematic builder)
- `compare_openscad_stl.py` for exact OpenSCAD STL facet comparison (used by trackball and other mechanical parity)

Device repositories pin these assets and delete local generator copies once they consume this pin. The shell checker also uses `tools/cad_verify.py` from the CAD verifier.

Full regeneration uses KiCad 8 with Python `pcbnew` and `kicad-cli`, the shared KiCad assets, and OpenSCAD for projects with mechanical exports. This repository verifies Python syntax, the shell checker, and project selection.

Imported from the pinned hardware repository. Historical commits retain source IDs in `Source-commit` trailers.

[Original scripts at the migration revision](https://github.com/squirelworks/international-squirrel-machines/tree/80413a16e998a8346da3adf542d6badb1a64caca/scripts)
