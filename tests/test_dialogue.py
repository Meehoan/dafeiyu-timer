import random
import unittest
from dialogue import Dialogue, LINES

class DialogueTests(unittest.TestCase):
    def test_every_line_before_repeat(self):
        d=Dialogue(random.Random(7))
        for phase, lines in LINES.items():
            self.assertEqual(set(d.next(phase) for _ in lines),set(lines))
    def test_deck_boundary_never_immediate_repeat(self):
        d=Dialogue(random.Random(11))
        for phase in LINES:
            lines=[d.next(phase) for _ in range(100)]
            self.assertTrue(all(a!=b for a,b in zip(lines,lines[1:])))
    def test_short_phrases_and_unknown_phase(self):
        d=Dialogue(random.Random(5))
        self.assertIn(d.next("unknown"),LINES["ready"])
        self.assertTrue(all(len(line)<=12 for lines in LINES.values() for line in lines))
