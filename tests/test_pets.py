import json
import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from pets import PET_ROOT, load_pet


def write_png(path, size):
    def chunk(kind, data):
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    width, height = size
    scanlines = b"".join(b"\0" + b"\0\0\0\0" * width for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


class PetManifestTests(unittest.TestCase):
    def test_invalid_manifest_encoding_has_readable_error(self):
        with TemporaryDirectory() as directory:
            pet = Path(directory) / "test"
            pet.mkdir()
            (pet / "manifest.json").write_bytes(b"\xff")
            with self.assertRaisesRegex(ValueError, "Invalid pet manifest"):
                load_pet(directory, "test")

    def test_manifest_resolves_frames_and_rejects_missing_assets(self):
        manifest = {
            "size": [128, 128],
            "anchor": [64, 112],
            "animations": {
                state: {"frames": [f"{state}.png"], "durations_ms": [200]}
                for state in ("idle", "focus", "celebrate", "walk")
            },
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            pet = root / "test"
            pet.mkdir()
            (pet / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            for state in manifest["animations"]:
                write_png(pet / f"{state}.png", (128, 128))
            loaded = load_pet(root, "test")
            self.assertEqual(loaded["anchor"], (64, 112))
            self.assertEqual(loaded["animations"]["walk"]["frames"], [pet / "walk.png"])
            (pet / "walk.png").unlink()
            with self.assertRaisesRegex(ValueError, "walk.png"):
                load_pet(root, "test")

    def test_manifest_rejects_non_png_frame(self):
        manifest = {
            "size": [128, 128],
            "anchor": [64, 112],
            "animations": {
                state: {"frames": [f"{state}.png"], "durations_ms": [200]}
                for state in ("idle", "focus", "celebrate", "walk")
            },
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            pet = root / "test"
            pet.mkdir()
            (pet / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            for state in manifest["animations"]:
                write_png(pet / f"{state}.png", (128, 128))
            (pet / "walk.png").write_bytes(b"not a png")
            with self.assertRaisesRegex(ValueError, "Invalid pet frame: walk.png"):
                load_pet(root, "test")

    def test_manifest_rejects_wrong_sized_frame(self):
        manifest = {
            "size": [128, 128],
            "anchor": [64, 112],
            "animations": {
                state: {"frames": [f"{state}.png"], "durations_ms": [200]}
                for state in ("idle", "focus", "celebrate", "walk")
            },
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            pet = root / "test"
            pet.mkdir()
            (pet / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            for state in manifest["animations"]:
                write_png(pet / f"{state}.png", (128, 128))
            write_png(pet / "walk.png", (64, 64))
            with self.assertRaisesRegex(ValueError, "Pet frame size: walk.png"):
                load_pet(root, "test")

    def test_real_pet_frames_match_manifest_dimensions(self):
        pet = load_pet(PET_ROOT, "dafeiyu")
        frames = [
            frame
            for animation in pet["animations"].values()
            for frame in animation["frames"]
        ]
        self.assertEqual(len(frames), 32)
        for frame in frames:
            with self.subTest(frame=frame.name), frame.open("rb") as image:
                header = image.read(24)
                self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", header[16:24]), pet["size"])


if __name__ == "__main__":
    unittest.main()
