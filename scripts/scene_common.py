import json
import math
import re
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def read_json(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return json.load(stream)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


@contextmanager
def new_directory(destination):
    destination = Path(destination).absolute()
    if destination.exists():
        raise FileExistsError(f"Choose a new output directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent, prefix=".wem-") as stage:
        folder = Path(stage) / "result"
        folder.mkdir()
        yield folder
        if destination.exists():
            raise FileExistsError(destination)
        folder.rename(destination)


def local(root, relative):
    root = Path(root).resolve()
    target = (root / relative).resolve()
    if Path(relative).is_absolute() or not target.is_relative_to(root) or ":" in str(relative):
        raise ValueError(f"Expected a local file within {root}: {relative}")
    return target


def load_image(path, size=None, mode="RGBA"):
    with Image.open(path) as original:
        result = ImageOps.exif_transpose(original).convert(mode)
    if size and result.size != size:
        raise ValueError(f"{path}: expected {size}, got {result.size}")
    return result


def identifier(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,47}", name):
        raise ValueError(f"Use lowercase ASCII identifiers: {name!r}")
    if re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[0-9]", name):
        raise ValueError(f"Reserved Windows file name: {name}")
    return name


def number(value, minimum, maximum, field):
    if type(value) not in (int, float) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{field} must be in [{minimum}, {maximum}], got {value!r}")
    return value


def point(pair, size):
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        raise ValueError(f"Expected [x, y], got {pair!r}")
    return tuple(number(value, 0, limit, "pixel coordinate") for value, limit in zip(pair, size))


def rectangle(box, size):
    left, top = point(box[:2], size)
    right, bottom = point(box[2:], size)
    if left >= right or top >= bottom:
        raise ValueError(f"Invalid rectangle {box}")
    return tuple(map(round, (left, top, right, bottom)))
