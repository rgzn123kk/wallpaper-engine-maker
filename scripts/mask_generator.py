"""Generate editable masks from hand-drawn selections or local SAM 2.1 prompts."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from scene_common import identifier, load_image, local, new_directory, number, point, read_json, rectangle


class LocalModels:
    def __init__(self, models):
        self.models = models
        self.features = None
        self.sessions = {}

    def session(self, name):
        if not self.models:
            raise ValueError(f"Pass --models <wallpaper_engine/assets/datasets> for {name}, or use an explicit mask/plate")
        if name not in self.sessions:
            import onnxruntime as runtime
            options = runtime.SessionOptions()
            options.intra_op_num_threads = 4
            options.log_severity_level = 3
            self.sessions[name] = runtime.InferenceSession(
                str(Path(self.models) / (name + ".onnx")), options, providers=["CPUExecutionProvider"])
        return self.sessions[name]

    def segment(self, image, spec):
        import numpy as np
        if self.features is None:
            encoder = self.session("sam2.1_hiera_tiny.encoder")
            rgb = image.convert("RGB").resize((1024, 1024), Image.Resampling.BILINEAR)
            pixels = np.asarray(rgb, dtype=np.float32) / 255
            pixels = (pixels - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
            values = encoder.run(None, {"image": pixels.transpose(2, 0, 1)[None].astype("float32")})
            self.features = dict(zip((entry.name for entry in encoder.get_outputs()), values))
            del self.sessions["sam2.1_hiera_tiny.encoder"]
        coords, labels = [], []
        if "box" in spec:
            box = rectangle(spec["box"], image.size)
            coords.extend([box[:2], box[2:]])
            labels.extend([2, 3])
        for prompt in spec.get("points", []):
            coords.append(point(prompt[:2], image.size))
            if len(prompt) != 3 or prompt[2] not in (0, 1):
                raise ValueError("Use [x,y,1] to include and [x,y,0] to exclude")
            labels.append(prompt[2])
        if 1 not in labels and 2 not in labels:
            raise ValueError("Expected a foreground point or box")
        if "box" not in spec:
            coords.append((0, 0))
            labels.append(-1)
        decoder = self.session("sam2.1_hiera_tiny.decoder")
        scaled = np.asarray(coords) * 1024 / image.size
        masks, scores = decoder.run(["masks", "iou_predictions"], dict(
            self.features, point_coords=scaled[None].astype("float32"),
            point_labels=np.asarray([labels], dtype=np.float32),
            mask_input=np.zeros((1, 1, 256, 256), dtype=np.float32),
            has_mask_input=np.zeros(1, dtype=np.float32)))
        best = int(scores[0].argmax())
        print(f"SAM {spec.get('id', 'area')}: candidate {best}, estimated IoU {scores[0, best]:.3f}")
        result = Image.fromarray(masks[0, best].astype("float32")).resize(image.size, Image.Resampling.BILINEAR)
        return Image.fromarray((np.asarray(result) > 0).astype("uint8") * 255)

    def fill(self, image, mask):
        import numpy as np
        model = self.session("inpainting_lama_2025jan")
        bounds = mask.getbbox()
        if not bounds:
            return image.copy()
        left, top, right, bottom = bounds
        margin = max(32, max(right - left, bottom - top) // 3)
        crop = (max(0, left - margin), max(0, top - margin),
                min(image.width, right + margin), min(image.height, bottom + margin))
        patch = image.crop(crop).convert("RGB")
        alpha = mask.crop(crop)
        pixels = np.asarray(patch.resize((512, 512)), dtype=np.float32) / 255
        matte = np.asarray(alpha.resize((512, 512), Image.Resampling.BOX)) > 8
        output = model.run(["output"], {"image": pixels.transpose(2, 0, 1)[None],
                                        "mask": matte[None, None].astype("float32")})[0]
        rgb = np.moveaxis(output[0], 0, -1)
        if rgb.max() < 2:
            rgb = rgb * 255
        patch = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).resize(patch.size, Image.Resampling.LANCZOS)
        result = image.copy()
        result.paste(patch, crop[:2], alpha)
        return result


def selection(image, spec, root, models):
    choices = ("polygon" in spec, "mask" in spec, "box" in spec or "points" in spec)
    if sum(choices) != 1:
        raise ValueError("Choose exactly one selection: polygon, mask, or SAM box/points")
    if "polygon" in spec:
        polygon = [point(pair, image.size) for pair in spec["polygon"]]
        if len(polygon) < 3:
            raise ValueError("A polygon needs at least three vertices")
        mask = Image.new("L", image.size)
        ImageDraw.Draw(mask).polygon(polygon, fill=255)
    elif "mask" in spec:
        mask = load_image(local(root, spec["mask"]), image.size, "L")
    else:
        mask = models.segment(image, spec)
    if spec.get("invert"):
        mask = ImageOps.invert(mask)
    expand = round(number(spec.get("expand", 0), -20, 20, "expand"))
    if expand:
        method = ImageFilter.MaxFilter if expand > 0 else ImageFilter.MinFilter
        mask = mask.filter(method(2 * abs(expand) + 1))
    blur = number(spec.get("feather", 0.6), 0, 100, "feather")
    if not mask.getbbox():
        raise ValueError(f"Empty selection in {spec.get('id', 'area')}")
    return mask.filter(ImageFilter.GaussianBlur(blur)) if blur else mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--models", type=Path)
    args = parser.parse_args()
    recipe = read_json(args.recipe)
    root = args.recipe.parent
    source = load_image(local(root, recipe["source"]))
    models = LocalModels(args.models)
    with new_directory(args.out) as out:
        for item in recipe.get("layers", []) + recipe.get("flows", []):
            if "file" in item:
                continue
            path = out / (identifier(item["id"]) + ".png")
            if path.exists():
                raise ValueError(f"Duplicate mask: {item['id']}")
            selection(source, item, root, models).save(path)
        if not any(out.iterdir()):
            raise ValueError("No selections found in recipe")
    print(args.out)


if __name__ == "__main__":
    main()
