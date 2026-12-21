"""Create an unpacked Wallpaper Engine 2D scene from an image, recipe or prepared folder."""
import argparse
import json
import random
import shutil
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps

from layer_prepare import prepare
from scene_common import ASSETS, identifier, load_image, new_directory, number, point, read_json, write_json

CONTROLS = {"breath": "breathpower", "zoom": "breathpower", "hair": "hairpower",
            "limb": "limbpower", "drift": "driftpower"}
LABELS = {"breathpower": "呼吸幅度 (%)", "hairpower": "发丝与风力 (%)", "limbpower": "肢体摆幅 (%)",
          "eyeblink": "自然眨眼", "driftpower": "光点漂移 (%)"}


def texture(out, name, image):
    directory = out / "materials"
    directory.mkdir(exist_ok=True)
    image = image.convert("RGBA")
    width, height = image.size
    pixels = image.tobytes()
    image.save(directory / (name + ".png"))
    write_json(directory / (name + ".tex-json"), {"nonpoweroftwo": True, "nomip": True,
                                                 "clampuvs": True, "format": "rgba8888"})
    with (directory / (name + ".tex")).open("wb") as stream:
        stream.write(b"TEXV0005\x00TEXI0001\x00")
        stream.write(struct.pack("<7I", 0, 2, width, height, width, height, 0xff000000))
        stream.write(b"TEXB0003\x00")
        stream.write(struct.pack("<Ii6I", 1, -1, 1, width, height, 0, len(pixels), len(pixels)))
        stream.write(pixels)


def controller(manifest):
    width, height = manifest["size"]
    preset = read_json(ASSETS / "animation-presets/motion.json")[manifest["preset"]]
    layers = manifest["layers"]
    remaining = {identifier(layer["id"]): layer for layer in layers}
    if len(layers) != len(remaining) or layers[0]["id"] != "background":
        raise ValueError("Require unique layer IDs, background first")
    if remaining["background"].get("motion", "static") not in ("static", "zoom"):
        raise ValueError("Use static or zoom on background to keep edges covered")
    motions = {layer.get("motion", "static") for layer in layers}
    if ("half" in motions or "open" in motions) and "closed" not in motions:
        raise ValueError("An eye sequence needs a closed layer")
    props = {}
    for key, label in LABELS.items():
        if key == "eyeblink" and "closed" in motions:
            prop = {"type": "bool", "value": True}
        elif key in {CONTROLS.get(mode) for mode in motions} or (key == "hairpower" and manifest["flows"]):
            prop = {"type": "slider", "min": 0, "max": 200, "value": 100, "step": 1}
        else:
            continue
        props[key] = dict(prop, order=100 + len(props), text=label)
    tracks, indices = [], {}
    while remaining:
        count = len(remaining)
        for name, layer in list(remaining.items()):
            parent = layer.get("parent")
            if parent is not None and parent not in indices:
                continue
            mode = layer.get("motion", "static")
            if mode not in (*CONTROLS, "static", "closed", "half", "open"):
                raise ValueError(f"{name}: unknown motion {mode}")
            if mode in ("hair", "limb") and "pivot" not in layer:
                raise ValueError(f"{name}: specify a pivot in canvas pixels")
            anchor = point(layer.get("pivot", [width / 2, height / 2]), (width, height))
            defaults = preset.get(mode, {})
            settings = {}
            for key, low, high, fallback in (("period", 0.3, 120, 4), ("phase", -1, 1, 0),
                                             ("degrees", -90, 90, 0), ("zoom", 0, 0.25, 0),
                                             ("lift", -height, height, 0)):
                if key in layer and key not in defaults and key not in ("period", "phase"):
                    raise ValueError(f"{name}: {mode} does not use {key}")
                settings[key] = number(layer.get(key, defaults.get(key, fallback)), low, high, key)
            if "lift" in defaults and "lift" not in layer:
                settings["lift"] *= height / 1080
            indices[name] = len(tracks)
            tracks.append(dict(settings, id=name, motion=mode, px=anchor[0], py=height-anchor[1],
                               eye=mode in ("half", "closed", "open"), control=CONTROLS.get(mode),
                               fixed=mode not in CONTROLS and parent is None, parent=indices.get(parent, -1)))
            del remaining[name]
        if count == len(remaining):
            raise ValueError("Missing parent or cyclic attachment: " + ", ".join(remaining))
    code = (ASSETS / "scenescript-templates/motion.js").read_text(encoding="utf-8")
    blink = dict(preset["blink"], half="half" in motions)
    for token, data in (("__TRACKS__", tracks), ("__BLINK__", blink),
                        ("__PROPS__", {key: prop["value"] for key, prop in props.items()})):
        code = code.replace(token, json.dumps(data, separators=(",", ":")))
    return props, code


def crop_with_bleed(image, bounds):
    left, top, right, bottom = bounds
    result = image.crop(bounds)
    for axis, low, high, length in ((0, left, right, image.width), (1, top, bottom, image.height)):
        for start, end, source in [(0, -low, -low), (length-low, high-low, length-low-1)]:
            if start >= end:
                continue
            region = [0, 0, *result.size]
            region[axis], region[axis+2] = source, source + 1
            strip = result.crop(region)
            dimensions = list(strip.size)
            dimensions[axis] = end - start
            region[axis] = start
            result.paste(strip.resize(dimensions, Image.Resampling.NEAREST), tuple(region[:2]))
    return result


def wind(out, prepared, size, flow, bounds, effect_id):
    name = identifier(flow["id"])
    field = crop_with_bleed(load_image(prepared / ("flow-" + name + ".png"), size, "RGB"), bounds)
    if not field.getchannel("R").getbbox():
        raise ValueError(f"No wind weights over layer: {name}")
    token = "wem-" + name
    texture(out, token, field)
    span = number(flow["pixels"], -field.width * 0.1, field.width * 0.1, "pixels") / field.width
    settings = {"gain": {"user": "hairpower", "value": 100}, "span": span,
                "cycle": number(flow["period"], 0.3, 120, "period"),
                "shift": number(flow["phase"], -1, 1, "phase")}
    return {"id": effect_id, "file": "effects/wemwind/effect.json", "name": name,
            "passes": [{"textures": [None, token], "constantshadervalues": settings}]}


def build(prepared, out):
    data = read_json(prepared / "layers.json")
    props, script = controller(data)
    size = tuple(data["size"])
    layers = data["layers"]
    flow_ids = set()
    targets = {layer["id"] for layer in layers}
    for flow in data["flows"]:
        if flow["id"] in flow_ids or flow["target"] not in targets:
            raise ValueError("Check flow IDs and targets")
        flow_ids.add(flow["id"])
    if flow_ids:
        shutil.copytree(ASSETS / "scene-templates/wind", out, dirs_exist_ok=True)
    objects = []
    preview = Image.new("RGBA", size, "#171d32")
    effect_id = len(layers)
    for index, layer in enumerate(layers, 1):
        name = layer["id"]
        image = load_image(prepared / (name + ".png"), size)
        bounds = image.getchannel("A").getbbox()
        if not bounds:
            raise ValueError(f"Empty layer: {name}")
        effects = []
        flows = [flow for flow in data["flows"] if flow["target"] == name]
        margin = max([2] + [round(abs(flow["pixels"]) * 2) + 4 for flow in flows])
        bleed = round(number(layer.get("bleed", 0), 0, 512, "bleed"))
        bounds = (-bleed if not bounds[0] else max(0, bounds[0] - margin),
                  -bleed if not bounds[1] else max(0, bounds[1] - margin),
                  size[0]+bleed if bounds[2] == size[0] else min(size[0], bounds[2] + margin),
                  size[1]+bleed if bounds[3] == size[1] else min(size[1], bounds[3] + margin))
        if index == 1:
            bounds = (0, 0, *size)
        for flow in flows:
            effect_id += 1
            effects.append(wind(out, prepared, size, flow, bounds, effect_id))
        visible = layer.get("motion") not in ("half", "closed")
        if visible:
            preview.alpha_composite(image)
        cropped = crop_with_bleed(image, bounds)
        width, height = cropped.size
        center_x = (bounds[0] + bounds[2]) / 2
        center_y = size[1] - (bounds[1] + bounds[3]) / 2
        texture(out, name, cropped)
        material = f"materials/{name}.json"
        model = f"models/{name}.json"
        write_json(out / material, {"passes": [{"blending": "translucent", "combos": {"version": 2},
                   "depthtest": "disabled", "depthwrite": "disabled", "cullmode": "nocull",
                   "shader": "genericimage2", "textures": [name]}]})
        write_json(out / model, {"material": material, "width": width, "height": height, "nopadding": True})
        obj = {"id": index, "image": model, "name": name, "size": f"{width} {height}",
               "origin": f"{center_x} {center_y} 0", "angles": "0 0 0", "scale": "1 1 1",
               "visible": visible, "alignment": "center", "locktransforms": False}
        if effects:
            obj["effects"] = effects
        if index == 1 and (set(props) - {"hairpower"} or any(item.get("motion") == "hair" for item in layers)):
            obj["visible"] = {"value": True, "script": script}
        objects.append(obj)
    write_json(out / "scene.json", {"camera": {"center": "0 0 -1", "eye": "0 0 0", "up": "0 1 0"},
               "general": {"orthogonalprojection": {"width": size[0], "height": size[1]},
                           "bloom": False, "cameraparallax": False, "clearenabled": True, "clearcolor": "0.04 0.06 0.12",
                           "ambientcolor": "0.3 0.3 0.3", "skylightcolor": "0.3 0.3 0.3", "zoom": 1.0},
               "objects": objects})
    write_json(out / "project.json", {"title": data["title"], "type": "scene", "file": "scene.json",
               "preview": "preview.jpg", "general": {"properties": props}})
    ImageOps.fit(preview.convert("RGB"), (512, 512), Image.Resampling.LANCZOS).save(out / "preview.jpg", quality=92)
    return len(objects)


def quick(source, prepared, preset):
    image = load_image(source)
    image.save(prepared / "background.png")
    width, height = image.size
    layers = [{"id": "background", "motion": "zoom"}]
    randomizer = random.Random(87)
    for index in range(3):
        width_tile, height_tile = max(1, width // 3), max(1, height // 3)
        patch = Image.new("RGBA", image.size)
        draw = ImageDraw.Draw(patch)
        for _ in range(12):
            center_x = randomizer.randrange(width_tile) + index * width_tile
            center_y = randomizer.randrange(height_tile) + (2 - index) * height_tile
            radius = max(1, round(height * randomizer.uniform(0.0006, 0.002)))
            draw.ellipse((center_x-radius, center_y-radius, center_x+radius, center_y+radius),
                         fill=(255, 242, 198, randomizer.randint(50, 174)))
        name = f"motes_{index}"
        patch.save(prepared / (name + ".png"))
        layers.append({"id": name, "motion": "drift", "phase": (index + 1) * 0.28})
    write_json(prepared / "layers.json", {"size": list(image.size), "title": source.stem, "preset": preset,
                                          "layers": layers, "flows": []})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Image for quick mode, recipe JSON or prepared folder")
    parser.add_argument("out", type=Path)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--preset", choices=["natural", "calm", "breeze"], help="Image/recipe preset")
    args = parser.parse_args()
    with new_directory(args.out) as out, TemporaryDirectory() as scratch:
        prepared = Path(scratch)
        if args.input.is_dir():
            if args.preset:
                parser.error("For a prepared directory, choose the preset in layers.json")
            prepared = args.input
        elif args.input.suffix.lower() == ".json":
            recipe = read_json(args.input)
            if args.preset:
                recipe["preset"] = args.preset
            prepare(recipe, args.input.parent, prepared, args.models)
        else:
            quick(args.input, prepared, args.preset or "natural")
        count = build(prepared, out)
    print(f"Built {count} image layers -> {args.out / 'project.json'}")


if __name__ == "__main__":
    main()
