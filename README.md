# ISM hardware build tools

Shared device generators and Python helpers for ISM hardware. Content lives at the repository root so device CI can pin this repo and expose it as `scripts/` (checkout or symlink), matching the pattern used by `case` and `cpu`. Invocations stay `python3 scripts/build_<device>.py` from a device tree.

Full regeneration needs the hardware tree (device directories and `common/kicad/`), KiCad 8 with Python `pcbnew` and `kicad-cli`, and OpenSCAD where a device uses it. The per-project shell checker also uses `tools/cad_verify.py`. This repository runs selector tests and source syntax checks.

Imported from the pinned hardware repository. Historical commits retain source IDs in `Source-commit` trailers.

[Original scripts at the migration revision](https://github.com/squirelworks/international-squirrel-machines/tree/80413a16e998a8346da3adf542d6badb1a64caca/scripts)
