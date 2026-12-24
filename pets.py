"""Load pet manifests and ensure their declared PNG artwork is usable."""

import json
import struct
from pathlib import Path


PET_ROOT = Path(__file__).resolve().parent / "pets"
REQUIRED_ANIMATIONS = ("idle", "focus", "celebrate", "walk")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _integer_pair(value, positive=False):
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(not isinstance(item, int) or isinstance(item, bool) for item in value)
        or (positive and any(item <= 0 for item in value))
    ):
        raise TypeError("pair")
    return tuple(value)


def _png_size(frame):
    """Read a PNG signature and IHDR dimensions without decoding the image."""
    with frame.open("rb") as image:
        header = image.read(24)
    if len(header) != 24 or header[:8] != PNG_SIGNATURE:
        raise ValueError(f"Invalid pet frame: {frame.name}")
    return struct.unpack(">II", header[16:24])


def load_pet(root, name):
    """Load one pet directory and validate its required animation frames.

    The manifest supplies ``size``, ``anchor``, and four named animations.
    Frame paths stay inside the selected pet directory and must match the
    declared PNG dimensions.
    """
    directory = Path(root) / name
    manifest_path = directory / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        size = _integer_pair(manifest["size"], positive=True)
        anchor = _integer_pair(manifest["anchor"])
        animations = {}
        for state in REQUIRED_ANIMATIONS:
            animation = manifest["animations"][state]
            filenames = animation["frames"]
            if not all(
                isinstance(filename, str) and Path(filename).name == filename
                for filename in filenames
            ):
                raise TypeError(state)
            frames = [directory / filename for filename in filenames]
            durations = animation["durations_ms"]
            if not frames or len(frames) != len(durations) or any(
                not isinstance(ms, int) or ms < 16 for ms in durations
            ):
                raise TypeError(state)
            missing = next((frame for frame in frames if not frame.is_file()), None)
            if missing:
                raise ValueError(f"Missing pet frame: {missing.name}")
            for frame in frames:
                if _png_size(frame) != size:
                    raise ValueError(f"Pet frame size: {frame.name}")
            animations[state] = {"frames": frames, "durations_ms": durations}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise ValueError(f"Invalid pet manifest: {manifest_path}") from error
    return {
        "size": size,
        "anchor": anchor,
        "animations": animations,
    }
