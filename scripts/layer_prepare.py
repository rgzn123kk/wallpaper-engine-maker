"""Prepare aligned PNGs, eyelid replacements and weighted wind masks from one recipe."""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageOps

from mask_generator import LocalModels, selection
from scene_common import identifier, load_image, local, new_directory, number, point, read_json, rectangle, write_json


def sampled_skin(original, color):
    width, height = original.size
    fallback = ImageColor.getrgb(color)[:3]
    borders = []
    for row in (0, height-1):
        strip = original.crop((0, row, width, row+1)).convert("RGB")
        for column in range(width):
            pixel = strip.getpixel((column, 0))
            if max(abs(channel-base) for channel, base in zip(pixel, fallback)) > 82:
                strip.putpixel((column, 0), fallback)
        strip = strip.filter(ImageFilter.GaussianBlur(max(1, width / 14)))
        borders.append(strip.resize(original.size))
    gradient = Image.linear_gradient("L").resize(original.size)
    return Image.composite(borders[1], borders[0], gradient).convert("RGBA")


def eyelids(source, eyes, models):
    half = Image.new("RGBA", source.size)
    closed = half.copy()
    for eye in eyes:
        left, top, right, bottom = rectangle(eye["box"], source.size)
        width, height = right - left, bottom - top
        if width < 8 or height < 6:
            raise ValueError("Eye patch must cover the complete lashes and include a skin margin")
        region = (left, top, right, bottom)
        original = source.crop(region)
        matte = Image.new("L", (width, height))
        fade = max(1, round(min(width, height) * 0.07))
        ImageDraw.Draw(matte).rounded_rectangle((fade, fade, width-1-fade, height-1-fade),
                                                radius=2*fade, fill=255)
        matte = ImageOps.expand(matte, fade*2).filter(ImageFilter.GaussianBlur(fade * 0.65)).crop(
            (fade*2, fade*2, width+fade*2, height+fade*2))
        if "skin" in eye:
            clean = sampled_skin(original, eye["skin"])
        else:
            remove = Image.new("L", source.size)
            remove.paste(255, region)
            clean = models.fill(source, remove).crop(region)
        difference = ImageChops.difference(original.convert("RGB"), clean.convert("RGB"))
        coverage = difference.convert("L").point(lambda delta: min(255, max(0, (delta - 25) * 6)))
        matte = ImageChops.lighter(matte, coverage.filter(ImageFilter.MaxFilter(3)))
        color = ImageColor.getrgb(eye.get("ink", "#332338"))
        tilt = number(eye.get("tilt", 0), -0.3, 0.3, "tilt")
        thickness = number(eye.get("thickness", height * 0.07), 0.5, height * 0.3, "thickness")
        for destination, is_closed in ((half, False), (closed, True)):
            patch = clean.copy()
            curve = Image.new("RGBA", (4 * width, 4 * height))
            pen = ImageDraw.Draw(curve)
            path = []
            for index in range(65):
                distance = index / 64
                edge = 0.43 + (0.19 if is_closed else 0.065) * (4 * distance * (1 - distance))
                edge += tilt * (distance - 0.5)
                path.append((round(width * 4 * (0.09 + 0.82 * distance)), round(height * 4 * edge)))
            if not is_closed:
                opening = Image.new("L", curve.size)
                ImageDraw.Draw(opening).polygon([(0, path[0][1])] + path +
                                                [(width * 4, path[-1][1]), (width * 4, height * 4), (0, height * 4)],
                                                fill=255)
                patch.paste(original, (0, 0), opening.resize(patch.size, Image.Resampling.LANCZOS))
            pen.line(path, fill=color, width=round(4 * thickness), joint="curve")
            patch.alpha_composite(curve.resize(patch.size, Image.Resampling.LANCZOS))
            patch.putalpha(matte)
            destination.alpha_composite(patch, (left, top))
    return half, closed


def flow_weights(mask, spec):
    import numpy as np
    start = point(spec["root"], mask.size)
    end = point(spec["tip"], mask.size)
    delta = np.subtract(end, start)
    length_sq = np.dot(delta, delta)
    if length_sq < 1:
        raise ValueError("Flow root and tip must be different")
    bounds = mask.getbbox()
    left, top, right, bottom = bounds
    rows, cols = np.ogrid[top:bottom, left:right]
    along = np.clip(((cols - start[0]) * delta[0] + (rows - start[1]) * delta[1]) / length_sq, 0, 1)
    weight = along * along * (3 - 2 * along)
    values = np.asarray(mask.crop(bounds))
    packed = np.stack((weight * values, along * 255, values), axis=-1).round().astype("uint8")
    result = Image.new("RGB", mask.size)
    result.paste(Image.fromarray(packed), (left, top))
    return result


def place_file(spec, root, size):
    image = load_image(local(root, spec["file"]))
    if "at" not in spec and image.size != size:
        raise ValueError(f"{spec['id']}: cropped file needs at=[left,top]")
    left, top = map(round, point(spec.get("at", [0, 0]), size))
    if left + image.width > size[0] or top + image.height > size[1]:
        raise ValueError(f"{spec['id']}: file exceeds canvas")
    if image.size == size:
        return image
    layer = Image.new("RGBA", size)
    layer.alpha_composite(image, (left, top))
    return layer


def prepare(recipe, root, out, model_dir=None):
    source = load_image(local(root, recipe["source"]))
    size = source.size
    models = LocalModels(model_dir)
    manifest = {"title": recipe.get("title", Path(recipe["source"]).stem), "size": list(size),
                "preset": recipe.get("preset", "natural"), "layers": [], "flows": []}
    ids = set()

    def save_layer(spec, layer):
        name = identifier(spec["id"])
        if name in ids or not layer.getchannel("A").getbbox():
            raise ValueError(f"Empty or duplicate layer: {name}")
        ids.add(name)
        layer.save(out / (name + ".png"))
        settings = {key: spec[key] for key in ("id", "motion", "pivot", "parent", "period",
                                               "degrees", "phase", "lift", "zoom", "bleed") if key in spec}
        manifest["layers"].append(settings)

    hole = Image.new("L", size)
    for item in recipe.get("layers", []):
        if "file" in item:
            layer = place_file(item, root, size)
        else:
            mask = selection(source, item, root, models)
            layer = source.copy()
            layer.putalpha(ImageChops.multiply(source.getchannel("A"), mask))
            if item.get("cut", True):
                hole = ImageChops.lighter(hole, mask)
        save_layer(item, layer)
    if recipe.get("background"):
        background = load_image(local(root, recipe["background"]), size)
    elif hole.getbbox():
        if hole.getextrema()[0] > 0:
            raise ValueError("The selection covers the entire canvas. Provide a background plate.")
        padded = hole.point(lambda value: 255 if value > 12 else 0).filter(ImageFilter.MaxFilter(5))
        background = models.fill(source, padded)
    else:
        background = source
    base = {"motion": "static", **recipe.get("base", {}), "id": "background"}
    if base.get("parent"):
        raise ValueError("background cannot have a parent")
    save_layer(base, background)
    manifest["layers"].insert(0, manifest["layers"].pop())

    if recipe.get("eyes"):
        half, closed = eyelids(source, recipe["eyes"], models)
        for name, patch in (("half", half), ("closed", closed)):
            save_layer({"id": "eyes_" + name, "motion": name, "parent": recipe.get("eye_parent", "background")}, patch)

    for flow in recipe.get("flows", []):
        name = identifier(flow["id"])
        target = flow.get("target", "background")
        if name in ids or target not in ids or not (out / (target + ".png")).is_file():
            raise ValueError(f"Invalid flow or target: {name}/{target}")
        ids.add(name)
        mask = selection(source, flow, root, models)
        path = out / ("flow-" + name + ".png")
        flow_weights(mask, flow).save(path)
        manifest["flows"].append({"id": name, "target": target, "pixels": flow.get("pixels", 4),
                                  "period": flow.get("period", 4), "phase": flow.get("phase", 0)})
    if "audio_ring" in recipe:
        manifest["audio_ring"] = recipe["audio_ring"]
    write_json(out / "layers.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--models", type=Path, help="Local WE assets/datasets folder")
    args = parser.parse_args()
    with new_directory(args.out) as folder:
        data = prepare(read_json(args.recipe), args.recipe.parent, folder, args.models)
    print(f"{len(data['layers'])} layers, {len(data['flows'])} flow masks -> {args.out}")


if __name__ == "__main__":
    main()
