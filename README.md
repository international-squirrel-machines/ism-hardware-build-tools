# ISM scripts

Device generators and shared Python helpers retain their original `scripts/` paths. Full regeneration needs the original hardware tree, its device directories and `common/kicad/`, KiCad 8 with Python `pcbnew` and `kicad-cli`, and OpenSCAD where a device uses it. The per-project shell checker also uses `tools/cad_verify.py`. This repository runs selector tests and source syntax checks.

Imported from the pinned hardware repository. Historical commits retain source IDs in `Source-commit` trailers.

[Original scripts at the migration revision](https://github.com/squirelworks/international-squirrel-machines/tree/80413a16e998a8346da3adf542d6badb1a64caca/scripts)
