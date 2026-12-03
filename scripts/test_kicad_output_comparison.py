import unittest

from kicad_gerber_geometry import geometry
from kicad_pcb_order import canonical_board


class OutputComparisonTests(unittest.TestCase):
    def test_pcb_reordering_and_generated_ids_preserve_associations(self):
        first = '(segment (start 0 1) (end 2 3) (net 1) (uuid "a1111111-1111-1111-1111-111111111111"))'
        second = '(segment (start 4 5) (end 6 7) (net 2) (uuid "b2222222-2222-2222-2222-222222222222"))'
        source = f"(kicad_pcb {first} {second})"
        reordered = f"(kicad_pcb {second} {first})".replace("a1111111", "c3333333")
        self.assertEqual(canonical_board(source), canonical_board(reordered))
        self.assertNotEqual(canonical_board(source), canonical_board(reordered.replace("(net 2)", "(net 3)")))
        with self.assertRaises(ValueError):
            canonical_board(source + '"')

    def test_gerber_compares_with_aperture_definition_and_plot_state(self):
        header = b"%FSLAX46Y46*%\n%MOMM*%\n%LPD*%\n"
        first = b"%ADD10C,0.4*%\n%ADD11C,0.8*%\nD10*\nX1Y2D03*\nD11*\nX3Y4D03*\nM02*"
        reordered = b"%ADD12C,0.8*%\n%ADD13C,0.4*%\nD12*\nX3Y4D03*\nD13*\nX1Y2D03*\nM02*"
        self.assertEqual(geometry(header + first), geometry(header + reordered))
        self.assertNotEqual(geometry(header + first), geometry(header + reordered.replace(b"X3Y4", b"X3Y5")))
        with self.assertRaises(ValueError):
            geometry(header + first.replace(b"M02*", b"%MOIN*%\nM02*"))
