import unittest
from pets import PET_ROOT, load_pet
class WhalePackTests(unittest.TestCase):
    def test_four_states_and_32_frames(self):
        pet = load_pet(PET_ROOT, "dafeiyu")
        self.assertEqual(pet["size"], (160,160))
        self.assertEqual(pet["anchor"], (120,140))
        self.assertEqual(set(pet["animations"]), {"idle","focus","celebrate","walk"})
        for anim in pet["animations"].values():
            self.assertEqual(len(anim["frames"]),8)
            self.assertEqual(len(anim["durations_ms"]),8)
if __name__ == "__main__":
    unittest.main()
