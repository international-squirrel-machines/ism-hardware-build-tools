#!/usr/bin/env python3
"""Discover ISM device projects for CI matrix.

A project is a deepest directory that directly contains a ``.kicad_pro`` or
``.scad`` file. Emits GitHub Actions matrix JSON on stdout.

Usage:
  discover_projects.py --all
  discover_projects.py --base <sha> --head <sha>
  discover_projects.py --changed-files file1 file2 ...
"""

from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

SKIP_DIR_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    "build",
    "gerbers_tmp",
    ".pico-sdk",
}

SHARED_TRIGGERS = (
    "common/",
    ".github/workflows/",
    "tools/cad_verify.py",
)

# Device generators under scripts/ map to a device prefix — do NOT expand to all projects.
# Only shared CI/helpers under scripts/ should force a full matrix.
SCRIPT_DEVICE_PREFIXES = (
    ("scripts/build_keyboard_xl.py", "keyboard/extra-large/"),
    ("scripts/build_keyboard_large.py", "keyboard/large/"),
    ("scripts/build_keyboard_40.py", "keyboard/40-percent/"),
    ("scripts/build_keyboard_full.py", "keyboard/full-size/"),
    ("scripts/build_keyboard_tkl.py", "keyboard/tkl/"),
    ("scripts/build_keyboard_75.py", "keyboard/75-percent/"),
    ("scripts/build_keyboard_65.py", "keyboard/65-percent/"),
    ("scripts/build_keyboard_final.py", "keyboard/60-percent/"),
    ("scripts/build_keyboard_60_mod.py", "keyboard/60-percent/"),
    ("scripts/build_macro_pad.py", "macro-pad/"),
    ("scripts/build_typewriter.py", "typewriter/"),
    ("scripts/build_drawing_pads.py", "drawing-pads/"),
    ("scripts/build_monitor.py", "monitor/"),
    ("scripts/build_printer.py", "printer/"),
    ("scripts/build_plotter.py", "plotter/"),
    ("scripts/build_camera.py", "camera/"),
    ("scripts/build_case.py", "case/"),
    ("scripts/build_motherboard.py", "motherboard/"),
    ("scripts/build_cpu.py", "cpu/"),
    ("scripts/build_graphics_card.py", "graphics-card/"),
    ("scripts/build_sound_card.py", "sound-card/"),
    ("scripts/build_network_card.py", "network-card/"),
    ("scripts/build_power_supply.py", "power-supply/"),
    ("scripts/build_memory.py", "memory/"),
    ("scripts/build_flash_cards.py", "storage/flash-cards/"),
    ("scripts/build_thumbdrives.py", "storage/thumbdrives/"),
    ("scripts/build_nvme.py", "storage/nvme/"),
    ("scripts/build_ide.py", "storage/ide/"),
    ("scripts/build_scsi.py", "storage/scsi/"),
    ("scripts/build_sata.py", "storage/sata/"),
    ("scripts/build_trackball.py", "trackball/"),
    ("scripts/build_mouse.py", "mouse/"),
)

SHARED_SCRIPTS = (
    "scripts/ci_check_project.sh",
    "scripts/discover_projects.py",
    "scripts/ism_hw/",
)


def _is_skipped(path: Path) -> bool:
    return any(part in SKIP_DIR_NAMES for part in path.parts)


def find_projects(root: Path | None = None) -> list[str]:
    root = root or REPO_ROOT
    projects: set[Path] = set()
    for dirpath, dirnames, filenames in os.walk(root):
        p = Path(dirpath)
        rel_parts = p.relative_to(root).parts if p != root else ()
        if any(part in SKIP_DIR_NAMES for part in rel_parts):
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
        has_pro = any(f.endswith(".kicad_pro") for f in filenames)
        has_scad = any(f.endswith(".scad") for f in filenames)
        if has_pro or has_scad:
            projects.add(p.relative_to(root))

    # Deepest only: skip a dir if a descendant project exists under it
    kept: list[Path] = []
    for cand in sorted(projects, key=lambda x: (-len(x.parts), str(x))):
        if any(other != cand and str(other).startswith(str(cand) + "/") for other in projects):
            continue
        kept.append(cand)
    return sorted(str(p).replace("\\", "/") for p in kept)


def changed_files_from_git(base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", f"{base}...{head}", "--"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )
    return [os.fsdecode(path) for path in proc.stdout.split(b"\0") if path]


# These paths have their own firmware build jobs on main. Keep unregistered
# firmware in the normal device selection until its build coverage lands.
PICO_FIRMWARE = ("mouse/firmware/", "storage/thumbdrives/firmware/")
FIRMWARE_SUFFIXES = {".c", ".h", ".cpp", ".hpp"}


PICO_WORKFLOW = ".github/workflows/consumer-rp2040.yml"
PICO_WORKFLOW_PATH = f"      - '{PICO_WORKFLOW}'"
PICO_BUILD_STEPS = "    steps:"


def is_pico_target_addition(before: str, after: str) -> bool:
    """Permit only new, paired firmware triggers and rows in the existing workflow."""
    old, new = before.split("\n"), after.split("\n")
    if old.count(PICO_WORKFLOW_PATH) != 1 or old.count(PICO_BUILD_STEPS) != 1:
        return False

    inserted = {}
    for kind, start, _, first, last in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if kind == "equal":
            continue
        if kind != "insert" or start >= len(old) or old[start] in inserted:
            return False
        if old[start] not in (PICO_WORKFLOW_PATH, PICO_BUILD_STEPS):
            return False
        inserted[old[start]] = new[first:last]
    if set(inserted) != {PICO_WORKFLOW_PATH, PICO_BUILD_STEPS}:
        return False

    paths = inserted[PICO_WORKFLOW_PATH]
    rows = inserted[PICO_BUILD_STEPS]
    if len(rows) != len(paths) * 2:
        return False
    roots, targets = set(), set()
    for i, trigger in enumerate(paths):
        source = re.fullmatch(r"          - source: ((?:[a-z0-9][a-z0-9-]*/)+firmware)", rows[2 * i])
        target = re.fullmatch(r"            target: ([a-z][a-z0-9_]*)", rows[2 * i + 1])
        if not source or not target:
            return False
        root, name = source[1], target[1]
        if trigger != f"      - '{root}/**'" or root in roots or name in targets:
            return False
        if trigger in old or rows[2 * i] in old or rows[2 * i + 1] in old:
            return False
        roots.add(root)
        targets.add(name)
    return True


def read_pico_workflow(ref: str) -> str:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, check=True,
                              capture_output=True, encoding="utf-8").stdout

    entry = git("ls-tree", ref, "--", PICO_WORKFLOW)
    if not entry.startswith(("100644 blob ", "100755 blob ")):
        raise ValueError("Pico workflow is missing or not a regular file")
    return git("show", f"{ref}:{PICO_WORKFLOW}")


def map_files_to_projects(
    files: list[str], all_projects: list[str], *, pico_target_addition: bool = False
) -> list[str]:
    if not files or (pico_target_addition and set(files) == {PICO_WORKFLOW}):
        return []
    # GitHub evaluates at most 300 files for the firmware workflow's path
    # filter. Beyond that window, retain device coverage for every project.
    if len(set(files)) > 300:
        return list(all_projects)

    # Shared / unclear deps → all projects
    for f in files:
        norm = f.replace("\\", "/")
        if any(norm == t.rstrip("/") or norm.startswith(t) for t in SHARED_TRIGGERS):
            return list(all_projects)
        if norm.endswith(".kicad_sym") or "/ISM.pretty/" in norm or norm.endswith(".kicad_mod"):
            if norm.startswith("common/"):
                return list(all_projects)

    selected: set[str] = set()
    device_dirs = {Path(project).parent for project in all_projects} - {Path(".")}
    for f in files:
        norm = f.replace("\\", "/")
        matched_any = False

        # Shared CI helpers → full matrix
        if any(norm == s.rstrip("/") or norm.startswith(s) for s in SHARED_SCRIPTS):
            return list(all_projects)

        # Device-specific generators → that device's projects only
        for script, prefix in SCRIPT_DEVICE_PREFIXES:
            if norm == script:
                targets = {
                    proj for proj in all_projects
                    if proj == prefix.rstrip("/") or proj.startswith(prefix)
                }
                if not targets:
                    return list(all_projects)
                selected.update(targets)
                matched_any = True
                break
        if matched_any:
            continue

        if norm.startswith("scripts/"):
            return list(all_projects)

        path = Path(norm)
        is_fab = "fab" in path.parts[:-1]
        if (
            not is_fab
            and norm.startswith(PICO_FIRMWARE)
            and (path.suffix in FIRMWARE_SUFFIXES or path.name == "CMakeLists.txt")
        ):
            continue
        if path.suffix == ".md" and not is_fab and (
            norm == "README.md"
            or norm.startswith(("docs/", "networking/", "storage/backend/"))
            or (path.name == "README.md" and path.parent in device_dirs)
        ):
            continue
        if (
            not is_fab
            and norm.startswith(("networking/", "storage/backend/"))
            and path.suffix in {".py", ".json"}
        ):
            continue

        for proj in all_projects:
            if norm == proj or norm.startswith(proj + "/"):
                selected.add(proj)
                matched_any = True
                continue
            # Sibling paths under the same device folder as a project
            # e.g. mouse/README.md → mouse/shell; keyboard/60-percent/firmware → …
            parent = str(Path(proj).parent).replace("\\", "/")
            if parent not in ("", ".") and (norm == parent or norm.startswith(parent + "/")):
                selected.add(proj)
                matched_any = True
        if not matched_any:
            # A path with no recognized owner may be a dependency or a removed project.
            return list(all_projects)
    return sorted(selected)


def matrix_payload(projects: list[str]) -> dict:
    if not projects:
        return {"include": [{"project": "__none__"}]}
    return {"include": [{"project": p} for p in projects]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true", help="Emit every discovered project")
    ap.add_argument("--base", help="Git base SHA/ref for PR discovery")
    ap.add_argument("--head", help="Git head SHA/ref for PR discovery")
    ap.add_argument("--changed-files", nargs="*", help="Explicit changed file list")
    ap.add_argument("--pretty", action="store_true")
    args = ap.parse_args(argv)

    projects = find_projects()

    if args.all:
        selected = projects
    elif args.changed_files is not None:
        selected = map_files_to_projects(args.changed_files, projects)
    elif args.base and args.head:
        try:
            changed = changed_files_from_git(args.base, args.head)
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"Could not determine PR changes. Checking all projects: {error}", file=sys.stderr)
            selected = projects
        else:
            pico_target_addition = False
            if set(changed) == {PICO_WORKFLOW}:
                try:
                    pico_target_addition = is_pico_target_addition(
                        read_pico_workflow(args.base), read_pico_workflow(args.head)
                    )
                except (OSError, subprocess.CalledProcessError, ValueError) as error:
                    print(f"Could not verify Pico workflow edit: {error}", file=sys.stderr)
                if pico_target_addition:
                    print("Verified additive Pico target registration; device CAD is unaffected.",
                          file=sys.stderr)
            selected = map_files_to_projects(changed, projects,
                                             pico_target_addition=pico_target_addition)
    else:
        # Default: all (safe for local runs)
        selected = projects

    payload = matrix_payload(selected)
    if args.pretty:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
