"""Check generated 2D image scenes without running their scripts or launching WE."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

from PIL import Image

from scene_common import identifier, load_image, local, number, read_json


def require(test, message):
    if not test:
        raise ValueError(message)


def check_texture(root, name):
    prefix = "materials/" + name
    path = local(root, prefix + ".tex")
    image = load_image(local(root, prefix + ".png"))
    read_json(local(root, prefix + ".tex-json"))
    with path.open("rb") as stream:
        header = stream.read(87)
        require(header[:18] == b"TEXV0005\x00TEXI0001\x00" and header[46:55] == b"TEXB0003\x00",
                f"{path}: expected the builder's raw TEX format")
        width, height = image.size
        expected = width * height * 4
        require(struct.unpack_from("<6I", header, 18) == (0, 2, width, height, width, height),
                f"Texture size/flags differ from source: {name}")
        require(struct.unpack_from("<Ii6I", header, 55) == (1, -1, 1, width, height, 0, expected, expected),
                f"Unsupported mip layout: {name}")
        require(stream.read(expected+1) == image.tobytes(), f"Stale or damaged texture: {name}")
    return image.size


def check_controller(script, objects, properties):
    def read_constant(key):
        marker = f"const {key} = "
        require(marker in script, f"Missing generated SceneScript constant: {key}")
        return json.JSONDecoder().raw_decode(script.split(marker, 1)[1])[0]
    tracks = read_constant("tracks")
    defaults = read_constant("props")
    require("export function update(" in script, "Missing update hook")
    require({track["id"] for track in tracks} == set(objects) and len(tracks) == len(objects),
            "Controller and scene layer names differ")
    require(set(defaults) == set(properties), "Controller property binding mismatch")
    for index, track in enumerate(tracks):
        require(-1 <= track["parent"] < index, f"Invalid attachment on {track['id']}")
        require(not track["control"] or track["control"] in properties, "Unknown control")
        number(track["period"], 0.3, 120, "period")


def validate(root):
    project = read_json(local(root, "project.json"))
    require(project["type"] == "scene" and project["file"] == "scene.json", "Expected a native scene")
    scene = read_json(local(root, project["file"]))
    projection = scene["general"]["orthogonalprojection"]
    for key in ("width", "height"):
        require(isinstance(projection[key], int) and projection[key] > 0, "Invalid canvas")
    with Image.open(local(root, project["preview"])) as preview:
        require(preview.width == preview.height, "Preview should be square")
        preview.verify()
    properties = project["general"]["properties"]
    for key, item in properties.items():
        if item["type"] == "slider":
            number(item["value"], item["min"], item["max"], key)
        else:
            require(item["type"] == "bool" and type(item["value"]) is bool, f"Unexpected control: {key}")
    objects, ids = {}, set()
    for obj in scene["objects"]:
        name = identifier(obj["name"])
        require(name not in objects and obj["id"] not in ids, f"Duplicate object ID/name: {name}")
        ids.add(obj["id"])
        objects[name] = obj
        for key in ("angles", "scale", "origin"):
            coordinates = list(map(float, obj[key].split()))
            require(len(coordinates) == 3 and all(map(math.isfinite, coordinates)), f"{name}: bad {key}")
        model = read_json(local(root, obj["image"]))
        material = read_json(local(root, model["material"]))
        render = material["passes"][0]
        require(render["shader"] == "genericimage2" and render["textures"] == [name], f"Material mismatch: {name}")
        size = check_texture(root, name)
        require((model["width"], model["height"]) == size == tuple(map(float, obj["size"].split())),
                f"Model size mismatch: {name}")
        if name == "background":
            require(size == (projection["width"], projection["height"]), "Background size mismatch")
        for effect in obj.get("effects", []):
            require(effect["id"] not in ids, "Duplicate effect ID")
            ids.add(effect["id"])
            config = read_json(local(root, effect["file"]))
            for dependency in config["dependencies"]:
                require(local(root, dependency).is_file(), f"Missing effect dependency: {dependency}")
            for render in config["passes"]:
                material = read_json(local(root, render["material"]))
                for entry in material["passes"]:
                    for suffix in (".vert", ".frag"):
                        path = local(root, "shaders/" + entry["shader"] + suffix)
                        require(path.is_file() and path.stat().st_size, f"Missing shader: {path}")
            settings = effect["passes"][0]
            require(check_texture(root, settings["textures"][1]) == size, f"Misaligned flow mask: {name}")
            require(settings["constantshadervalues"]["gain"]["user"] in properties, "Wind gain is unbound")
    visible = objects["background"]["visible"]
    if isinstance(visible, dict):
        check_controller(visible["script"], objects, properties)
    else:
        require(not properties or set(properties) == {"hairpower"} and len(ids) > len(objects),
                "Missing motion controller")
    return f"{len(objects)} images, {len(ids) - len(objects)} effects, {len(properties)} controls"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    try:
        print("OK:", validate(args.project))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, struct.error) as error:
        print(f"Invalid scene: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
