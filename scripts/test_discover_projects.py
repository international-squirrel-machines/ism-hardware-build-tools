"""Regression coverage for conservative PR matrix selection."""

import contextlib
import io
import subprocess
import unittest
from unittest.mock import patch

from discover_projects import changed_files_from_git, main, map_files_to_projects


PROJECTS = ["mouse/kicad", "mouse/shell", "printer/kicad", "storage/thumbdrives/kicad"]


class ProjectSelectionTests(unittest.TestCase):
    def test_independent_pr_paths_need_no_device_cad(self):
        self.assertEqual(map_files_to_projects([
            "mouse/firmware/src/main.c",
            "storage/thumbdrives/firmware/CMakeLists.txt",
            "mouse/README.md",
            "docs/roadmap.md",
            "networking/routers/check_results.py",
            "storage/backend/block_media.py",
        ], PROJECTS), [])

    def test_device_inputs_stay_targeted(self):
        for path in ("scripts/build_mouse.py", "mouse/kicad/board.kicad_pcb", "mouse/fab/README.md"):
            with self.subTest(path=path):
                self.assertEqual(map_files_to_projects([path], PROJECTS), PROJECTS[:2])
        self.assertEqual(map_files_to_projects(["printer/firmware/src/main.c"], PROJECTS),
                         ["printer/kicad"])

    def test_recognized_generator_without_a_discovered_target_checks_all(self):
        self.assertEqual(map_files_to_projects(["scripts/build_monitor.py"], PROJECTS), PROJECTS)

    def test_fab_manifests_in_host_roots_keep_device_coverage(self):
        for root in ("networking/switches", "storage/backend"):
            with self.subTest(root=root):
                project = f"{root}/kicad"
                projects = PROJECTS + [project]
                manifest = f"{root}/fab/manifest.json"
                self.assertEqual(map_files_to_projects([manifest], projects), [project])
                self.assertEqual(map_files_to_projects([manifest], PROJECTS), PROJECTS)

    def test_shared_or_unknown_paths_select_every_project(self):
        for path in ("common/symbols.lib", "tools/cad_verify.py", ".github/workflows/example.yml",
                     "scripts/new-generator.py", "unmapped/model.step", "unmapped/README.md"):
            with self.subTest(path=path):
                self.assertEqual(map_files_to_projects(["README.md", path], PROJECTS), PROJECTS)

    def test_wide_diff_keeps_cad_when_pico_filter_might_miss_firmware(self):
        files = [f"docs/page-{index}.md" for index in range(300)]
        self.assertEqual(map_files_to_projects(files, PROJECTS), [])
        files.append("mouse/firmware/src/main.c")
        self.assertEqual(map_files_to_projects(files, PROJECTS), PROJECTS)

    def test_git_diff_preserves_names_and_both_sides_of_moves(self):
        response = subprocess.CompletedProcess([], 0, b"mouse/kicad/old name.kicad_pcb\0printer/kicad/new name.kicad_pcb\0")
        with patch("discover_projects.subprocess.run", return_value=response) as run:
            files = changed_files_from_git("base", "head")
        self.assertEqual(files, ["mouse/kicad/old name.kicad_pcb", "printer/kicad/new name.kicad_pcb"])
        command = run.call_args.args[0]
        self.assertIn("--no-renames", command)
        self.assertIn("-z", command)
        self.assertEqual(map_files_to_projects(files, PROJECTS), PROJECTS[:3])

    def test_failed_git_diff_reports_full_matrix(self):
        with patch("discover_projects.find_projects", return_value=PROJECTS), \
                patch("discover_projects.changed_files_from_git",
                      side_effect=subprocess.CalledProcessError(1, "git diff")), \
                contextlib.redirect_stdout(io.StringIO()) as output, \
                contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(["--base", "base", "--head", "head"]), 0)
        self.assertIn("Checking all projects", errors.getvalue())
        for project in PROJECTS:
            self.assertIn(project, output.getvalue())
