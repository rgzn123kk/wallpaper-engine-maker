"""Build weight guides and an angle controller for named bones on a WE puppet."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from scene_common import ASSETS, identifier, load_image, local, new_directory, number, point, read_json, write_json


def make_rig(config, root, out):
    image = load_image(local(root, config["source"]))
    alpha = image.getchannel("A")
    if config.get("mask"):
        alpha = load_image(local(root, config["mask"]), image.size, "L")
    if not alpha.getbbox():
        raise ValueError("Rig mask is empty")
    overlay = image.copy()
    pen = ImageDraw.Draw(overlay)
    bones = config["bones"]
    names = set()
    tracks = []
    if not bones:
        raise ValueError("Provide at least one bone")
    for index, bone in enumerate(bones):
        name = identifier(bone["name"])
        if name in names or ("parent" in bone and bone["parent"] not in names):
            raise ValueError(f"Duplicate bone or parent missing before {name}")
        names.add(name)
        head = point(bone["head"], image.size)
        tip = point(bone["tip"], image.size)
        if head == tip:
            raise ValueError(f"Zero length bone: {name}")
        number(bone["radius"], 1, max(image.size), "radius")
        tracks.append({"name": name, "degrees": number(bone.get("degrees", 2), -90, 90, "degrees"),
                       "period": number(bone.get("period", 4), 0.3, 120, "period"),
                       "phase": number(bone.get("phase", 0), -1, 1, "phase")})
        pen.line((head, tip), fill="#186369", width=6)
        pen.line((head, tip), fill="#73ffdf", width=2)
        pen.ellipse((head[0] - 4, head[1] - 4, head[0] + 4, head[1] + 4), fill="#ffb048")
        pen.text((head[0] + 7, head[1]), name, fill="white", stroke_width=2, stroke_fill="#163d51")
    overlay.save(out / "joints.png")
    width, height = image.size
    maps = [Image.new("L", image.size) for bone in bones]
    for top in range(0, height, 96):
        bottom = min(height, top + 96)
        rows, cols = np.ogrid[top:bottom, :width]
        weights = []
        for bone in bones:
            head = np.asarray(bone["head"], dtype=np.float32)
            axis = np.asarray(bone["tip"], dtype=np.float32) - head
            along = np.clip(((cols - head[0]) * axis[0] + (rows - head[1]) * axis[1]) / axis.dot(axis), 0, 1)
            error = (cols - head[0] - along * axis[0]) ** 2 + (rows - head[1] - along * axis[1]) ** 2
            weights.append((-0.5 * error / bone["radius"] ** 2).astype("float32"))
        values = np.stack(weights)
        values -= values.max(axis=0)
        np.exp(values, out=values)
        values *= np.asarray(alpha.crop((0, top, width, bottom))) / values.sum(axis=0)
        cumulative = np.zeros_like(values[0])
        for canvas, weight in zip(maps, values):
            last = cumulative.round()
            cumulative += weight
            canvas.paste(Image.fromarray((cumulative.round() - last).astype("uint8")), (0, top))
    for bone, canvas in zip(bones, maps):
        canvas.save(out / ("weight-" + bone["name"] + ".png"))
    code = (ASSETS / "scenescript-templates/bones.js").read_text(encoding="utf-8")
    (out / "bones.js").write_text(code.replace("__TRACKS__", json.dumps(tracks)), encoding="utf-8")
    write_json(out / "joints.json", {"size": list(image.size), "bones": bones})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with new_directory(args.out) as folder:
        make_rig(read_json(args.config), args.config.parent, folder)
    print(f"Rig guides and bone driver -> {args.out}")


if __name__ == "__main__":
    main()
