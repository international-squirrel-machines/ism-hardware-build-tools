# ISM hardware build tools

Shared Python helpers and CI tools for ISM hardware. Content lives at the repository root so device CI can pin this repo and expose it as `scripts/` (checkout or symlink), matching the pattern used by `case` and `cpu`. Invocations stay `python3 scripts/build_<device>.py` from a device tree that keeps its own generator.

This repository provides the shared `ism_hw` package, project discovery, the per-project shell checker, and the pinned KiCad container helper. The shell checker also uses `tools/cad_verify.py` from the CAD verifier. Device repositories pin these assets and maintain their own generators alongside their inputs.

`build_keyboard_60_mod.py` is retained here because keyboard variants, macro pad, and typewriter import its schematic builder. Storage generators remain on this revision while the storage device repository finishes taking ownership of them (including SATA).

Full regeneration uses KiCad 8 with Python `pcbnew` and `kicad-cli`, the shared KiCad assets, and OpenSCAD for projects with mechanical exports. This repository verifies Python syntax, the shell checker, and project selection.

Imported from the pinned hardware repository. Historical commits retain source IDs in `Source-commit` trailers.

[Original scripts at the migration revision](https://github.com/squirelworks/international-squirrel-machines/tree/80413a16e998a8346da3adf542d6badb1a64caca/scripts)
