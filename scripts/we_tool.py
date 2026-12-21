#!/usr/bin/env python3
"""we_tool.py - inspect and unpack Wallpaper Engine items (stdlib only).

Works on:
  * a Steam Workshop item folder  (steamapps/workshop/content/431960/<id>/)
  * a local WE project folder     (steamapps/common/wallpaper_engine/projects/.../<name>/)
  * a scene.pkg file directly

Commands:
  inspect <path>            summary: metadata, property table, scene/web analysis
  props   <path>            property table only (works for scene + web + video items)
  unpack  <scene.pkg> <dir> extract a scene.pkg into a project folder
  list    <scene.pkg>       list entries inside a scene.pkg

scene.pkg container layout (PKGV0001, little endian):
  uint32 siglen (=8) | b"PKGV0001" | uint32 entry_count
  then entry_count * { uint32 name_len, name (utf-8), uint32 offset, uint32 size }
  file data starts right after the entry table; offsets are relative to that start.
"""
import argparse
import io
import json
import os
import re
import struct
import sys
from collections import Counter

PKG_SIG_RE = re.compile(rb"^PKGV\d{4}$")


def load_json(path):
    with io.open(path, encoding="utf-8-sig", errors="replace") as f:
        return json.load(f)


def read_pkg(path):
    with open(path, "rb") as f:
        b = f.read()
    siglen = struct.unpack_from("<I", b, 0)[0]
    sig = b[4:4 + siglen]
    if not PKG_SIG_RE.match(sig):
        raise ValueError("not a PKG package: %r" % (sig[:16],))
    count = struct.unpack_from("<I", b, 4 + siglen)[0]
    p = 8 + siglen
    entries = []
    for _ in range(count):
        n = struct.unpack_from("<I", b, p)[0]; p += 4
        name = b[p:p + n].decode("utf-8", "replace"); p += n
        off, size = struct.unpack_from("<II", b, p); p += 8
        entries.append((name, off, size))
    return b, entries, p  # p = data start


def fmt_props(props):
    if not props:
        return "  (no properties)"
    rows = sorted(props.items(), key=lambda kv: (kv[1].get("order", 9999), kv[0]))
    out = []
    for key, v in rows:
        t = v.get("type", "?")
        if t == "groupend":
            out.append("  [groupend]")
            continue
        if t == "group":
            out.append("  [group] %s" % v.get("text", ""))
            continue
        if t == "divider":
            out.append("  [divider:%s] %s" % (v.get("style", "fade"), v.get("text", "")))
            continue
        if t == "title":
            out.append("  [title] %s" % v.get("text", ""))
            continue
        if t == "text":
            out.append("  [text:%s] %s" % (v.get("alerttype", "none"), str(v.get("text", ""))[:60]))
            continue
        if t == "image":
            out.append("  [image] %s (%s)" % (v.get("image", "?"), v.get("alignment", "")))
            continue
        extra = []
        for f in ("min", "max", "step", "precision", "fraction", "fileType", "mode"):
            if f in v:
                extra.append("%s=%s" % (f, v[f]))
        if v.get("condition"):
            extra.append("if:%s" % v["condition"])
        if t == "combo":
            opts = ", ".join("%s->%s" % (o.get("value"), o.get("label")) for o in v.get("options", []))
            extra.append("options=[%s]" % opts)
        val = json.dumps(v.get("value"), ensure_ascii=False)
        out.append("  %-34s %-9s default=%-16s %s" % (key, t, val, "  ".join(extra)))
    return "\n".join(out)


def eff_label(path):
    """effects/pulse/effect.json -> pulse ; effects/workshop/123/name/effect.json -> name"""
    parts = [x for x in str(path or "").replace("\\", "/").split("/") if x]
    if parts and parts[-1] == "effect.json":
        parts = parts[:-1]
    return parts[-1] if parts else "?"


def scene_summary(sj):
    out = []
    objs = sj.get("objects") or []
    out.append("  objects: %d" % len(objs))
    effect_counter = Counter()
    for o in objs:
        for e in o.get("effects") or []:
            f = e.get("file") or "?"
            effect_counter[f.split("/")[-2] if f.endswith("/effect.json") else f] += 1
    if effect_counter:
        out.append("  effects used: " + ", ".join("%s x%d" % (k, v) for k, v in effect_counter.most_common(12)))
    for o in objs[:16]:
        bits = []
        if o.get("image"):
            bits.append("image=%s" % o["image"])
        if o.get("model"):
            bits.append("model=%s" % o["model"])
        if o.get("particle"):
            bits.append("particle=%s" % o["particle"])
        effs = [str(e.get("name") or eff_label(e.get("file"))) for e in (o.get("effects") or [])]
        if effs:
            bits.append("effects=[%s]" % ", ".join(effs[:10]))
        out.append("    #%s %r %s" % (o.get("id", "?"), o.get("name", ""), " ".join(bits)))
    if len(objs) > 16:
        out.append("    ... (%d more objects)" % (len(objs) - 16))
    return "\n".join(out)


def web_notes(root, entry_file):
    html_path = os.path.join(root, entry_file) if entry_file else None
    if not html_path or not os.path.isfile(html_path):
        return "  (main html not found: %r)" % entry_file
    with io.open(html_path, encoding="utf-8", errors="replace") as f:
        html = f.read()
    all_text = html
    for dirpath, _dirs, files in os.walk(root):
        for fn in files:
            if fn.lower().endswith((".js", ".css")):
                try:
                    with io.open(os.path.join(dirpath, fn), encoding="utf-8", errors="replace") as f:
                        all_text += "\n" + f.read()
                except OSError:
                    pass
    notes = []
    remote = re.findall(r'(?:src|href)\s*=\s*["\']https?://[^"\']+|@import\s+["\']?https?://[^"\')]+|from\s+["\']https?://[^"\']+', all_text)
    if remote:
        notes.append("  ! loads remote resources (%d): %s" % (len(remote), remote[:3]))
    rootpaths = re.findall(r'(?:src|href)\s*=\s*["\']/(?!/)[^"\']+', html)
    if rootpaths:
        notes.append("  ! root-relative paths (blocked under file://): %s" % rootpaths[:3])
    for api in ("wallpaperPropertyListener", "wallpaperRegisterAudioListener",
                "wallpaperRegisterMediaPropertiesListener", "wallpaperRegisterMediaPlaybackListener",
                "wallpaperRegisterMediaThumbnailListener", "wallpaperRegisterMediaStatusListener",
                "wallpaperRequestRandomFileForProperty", "applyGeneralProperties", "setPaused"):
        c = all_text.count(api)
        if c:
            notes.append("  api %-42s x%d" % (api, c))
    if "wallpaperPropertyListener" in all_text and "onload" in html:
        idx = html.find("wallpaperPropertyListener")
        if "window.onload" in html and html.find("window.onload") < idx:
            notes.append("  ! listener may be registered inside/after onload - must be top level")
    return "\n".join(notes) or "  (nothing notable)"


def inspect(path, props_only=False):
    path = os.path.abspath(path)
    if os.path.isfile(path) and path.lower().endswith(".pkg"):
        b, es, ds = read_pkg(path)
        print("scene.pkg: %s  (%.2f MB, %d entries)" % (path, len(b) / 1048576.0, len(es)))
        print("  " + ", ".join("%s x%d" % (k, v) for k, v in Counter(e[0].split("/")[0] if "/" in e[0] else "(root)" for e in es).most_common()))
        return

    if os.path.isfile(path):
        path = os.path.dirname(path)
    pj = os.path.join(path, "project.json")
    if not os.path.isfile(pj):
        print("no project.json in", path); return
    d = load_json(pj)
    wtype = str(d.get("type") or d.get("file", "")).lower()
    title = d.get("title", "?")
    print("title      :", title)
    print("type       :", d.get("type"), "| file:", d.get("file"), "| rating:", d.get("contentrating"),
          "| tags:", d.get("tags"), "| visibility:", d.get("visibility"))
    print("workshopid :", d.get("workshopid"), "| version:", d.get("version"))
    desc = (d.get("description") or "").strip().replace("\r", "")
    if desc and not props_only:
        print("description: " + " / ".join(desc.splitlines()[:4])[:300])
    general = d.get("general") or {}
    props = general.get("properties") or {}
    print("properties : %d" % len(props))
    if props:
        print(fmt_props(props))
    if props_only:
        return

    files = []
    for dirpath, _dirs, fns in os.walk(path):
        for fn in fns:
            fp = os.path.join(dirpath, fn)
            files.append((os.path.relpath(fp, path).replace("\\", "/"), os.path.getsize(fp)))
    print("files      : %d on disk, %.1f MB" % (len(files), sum(s for _, s in files) / 1048576.0))

    pkg = os.path.join(path, "scene.pkg")
    if os.path.isfile(pkg):
        b, es, ds = read_pkg(pkg)
        print("scene.pkg  : %.2f MB, %d entries" % (len(b) / 1048576.0, len(es)))
        by_top = Counter(e[0].split("/")[0] if "/" in e[0] else "(root)" for e in es)
        print("  layout   : " + ", ".join("%s x%d" % (k, v) for k, v in by_top.most_common()))
        for name, off, size in es:
            if name == "scene.json":
                sj = json.loads(b[ds + off:ds + off + size].decode("utf-8-sig", "replace"))
                print("  scene.json: %.1f KB, keys=%s" % (size / 1024.0, list(sj.keys())))
                print(scene_summary(sj))
                break
    elif os.path.isfile(os.path.join(path, "scene.json")):
        sj = load_json(os.path.join(path, "scene.json"))
        print("scene.json : keys=%s" % list(sj.keys()))
        print(scene_summary(sj))
    elif str(d.get("file", "")).lower().endswith((".html", ".htm")) or d.get("type") == "web":
        print("web notes  :")
        print(web_notes(path, d.get("file", "")))
    else:
        print("(video or other non-scene item; no scene.json)")


def do_list(pkg):
    b, es, ds = read_pkg(pkg)
    print("%s: %d entries, data starts at %d" % (pkg, len(es), ds))
    for name, off, size in es:
        print("  %10d  %s" % (size, name))


def do_unpack(pkg, outdir):
    b, es, ds = read_pkg(pkg)
    os.makedirs(outdir, exist_ok=True)
    root = os.path.abspath(outdir)
    written = 0
    for name, off, size in es:
        rel = name.replace("\\", "/")
        dest = os.path.abspath(os.path.join(root, rel))
        try:
            inside = os.path.commonpath([root, dest]) == root
        except ValueError:  # different drive / mixed absolute-relative paths
            inside = False
        if not inside or dest == root:
            print("skip unsafe path", name); continue
        parent = os.path.dirname(dest)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(dest, "wb") as f:
            f.write(b[ds + off:ds + off + size])
        written += 1
    print("unpacked %d/%d files into %s" % (written, len(es), outdir))


def main():
    ap = argparse.ArgumentParser(description="Inspect Wallpaper Engine items")
    sub = ap.add_subparsers(dest="cmd")
    p1 = sub.add_parser("inspect"); p1.add_argument("path")
    p2 = sub.add_parser("props"); p2.add_argument("path")
    p3 = sub.add_parser("unpack"); p3.add_argument("pkg"); p3.add_argument("outdir")
    p4 = sub.add_parser("list"); p4.add_argument("pkg")
    a = ap.parse_args()
    if a.cmd == "inspect":
        inspect(a.path)
    elif a.cmd == "props":
        inspect(a.path, props_only=True)
    elif a.cmd == "unpack":
        do_unpack(a.pkg, a.outdir)
    elif a.cmd == "list":
        do_list(a.pkg)
    else:
        ap.print_help()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    main()
