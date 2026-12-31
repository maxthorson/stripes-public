"""Lay a film of Stripes and his toy next to the real video, on the same clock.

beside.py NAME above|low [FIRST LAST]    seconds of the video from above, 0 to 11.9 by default

NAME is a film made with VIEW=above or VIEW=low (see film.py). The first frame of the bout is the first frame of
the video from above. The one from the side began 71.5 frames later. The videos are private: they are only read, and
what this writes goes into build/, which git ignores.
"""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/ue"
STUDY = Path(os.environ.get("STUDY", ROOT.parent / "meow astra claude/build/study"))
VIDEO = {"above": ("toy_a", 0.0), "low": ("toy_c", 71.5)}
FPS = 30
# The part of the picture that is him and his toy: left, top, width and height as shares. The rest of the side view is
# someone's room with a person in it, which is never copied anywhere.
PART = {"above": (0, 0, 1, 1), "low": (207 / 720, 490 / 1280, 454 / 720, 312 / 1280)}

def main():
    name, view = sys.argv[1:3]; first, last = map(float, sys.argv[3:5] or (0, 11.93))
    folder, late = VIDEO[view]; real = sorted((STUDY / folder / "f").glob("*.jpg"))
    log = (OUT / f"{name}_dry.log").read_text(errors="replace"); bout = os.environ.get("BOUT", "toy_play")
    m = re.search(rf"takes his toy in {bout} .*frame (\d+)", log)
    if not m: sys.exit(f"No {bout} in {name}")
    pairs = []
    for row in range(round(first * FPS), round(last * FPS) + 1):
        ours, theirs = OUT / "frames" / name / f"{int(m[1]) + row:05d}.png", round(row - late)
        if ours.exists() and 0 <= theirs < len(real): pairs.append((row, real[theirs], ours))
    if not pairs: sys.exit("The film and the video share no moment.")
    for side, n in (("real", 1), ("ours", 2)):
        (OUT / f"{name}_{side}.txt").write_text("".join(f"file '{p[n]}'\nduration {1 / FPS:.6f}\n" for p in pairs))
    x, y, w, h = PART[view]
    fit = f"crop=iw*{w:.5f}:ih*{h:.5f}:iw*{x:.5f}:ih*{y:.5f},scale=-2:720:flags=lanczos,setsar=1,fps={FPS}"
    clock = f"drawtext=text='%{{eif\\:trunc(t+{pairs[0][0] / FPS:.4f})\\:d}}.%{{eif\\:trunc(mod((t+{pairs[0][0] / FPS:.4f})*10\\,10))\\:d}} s':x=16:y=14:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.4"
    draws = "drawtext" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    graph = f"[0]{fit}[a];[1]{fit}[b];[a][b]hstack=2" + ("," + clock if draws else "")
    lists = [x for side in ("real", "ours") for x in ("-f", "concat", "-safe", "0", "-i", str(OUT / f"{name}_{side}.txt"))]
    film = OUT / f"{name}_beside.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *lists, "-filter_complex", graph, "-pix_fmt", "yuv420p", "-crf", "18", str(film)], check=True)
    # A sheet of both at a dozen moments, real first.
    every = max(1, -(-len(pairs) // 12))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-vf", f"select=not(mod(n\\,{every})),scale=-2:360,tile=3x4", "-frames:v", "1", "-update", "1", str(OUT / f"{name}_beside.jpg")], check=True)
    print(f"{len(pairs)} moments from {pairs[0][0] / FPS:.2f} to {pairs[-1][0] / FPS:.2f} s, build/ue/{name}_beside.mp4 and .jpg, every {every} frames")

if __name__ == "__main__": main()
