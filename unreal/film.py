"""Film one unbroken take of Stripes: play.sh film [dry] [NAME] [extra flags].

A long capture once ran out of Metal memory, so the take is filmed in short windows.
Every window plays the same seeded take from its first moment, draws nothing until
just before its own frames, and shares a few frames with the window before, which
have to match. A run without pictures comes first: it says how long the take is and
measures every hand-over. Nothing here knows how long any movement lasts.
"""
import json, math, os, re, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/ue"
FPS, WINDOW, SHARED = 30, 270, 6
LEAD = 75      # Frames he stands before the film begins, so that his fur is there from the first one.
# Each part waits for the one before to be over. See Film.cpp for the words.
# wash@sit and wash@prop take whichever wash he knows sitting, or lying propped on an elbow, and are left out if there is none.
TAKE = os.environ.get("TAKE", "walk:50/look:3/walk:40/run:ledge/jump/pause:3/sit/still:.4/wash@sit:8/stretch_bow/still:.3/lie/still:.5/wash@prop:8/loaf/still:5")
START = os.environ.get("START", "1330,162,0,180")      # Towards the window light, the ledge ahead.
# VIEW=above or VIEW=low: a camera that stays where the phone was in the two videos of him with his toy (x to his left,
# y ahead of him, z, yaw, pitch, roll, degrees across, picture size). Worked out from the floor boards and from marked
# points on him and the toy. The phones were held by hand, so these are where they were on average.
# SEEN is where the toy lay in the same measure: seconds, x, y, degrees. The movement is laid over it, since its
# own zero is somewhere else.
SEEN = ((0, 4.93, 45.54, -28.4), (4, 4.70, 46.68, -56.1), (6.67, -3.72, 42.04, -87.1), (10, -3.32, 35.03, -48.1))
VIEWS = {"above": ((-7.8, 74.9, 78.2, 293.0, -57.0, 8.0, 66.1), 1920, 1080), "low": ((153.3, 136.9, 50.1, 216.9, -11.3, -20.6, 40.2), 1080, 1920)}
BOUT = os.environ.get("BOUT", "toy_play")
JOINTS = "pelvis withers head tail9 toes_l toes_r fingers_l fingers_r".split()

# Play is drawn at 55% and scaled up to keep its speed. A film has the time to be drawn whole.
SHARP = "r.ScreenPercentage=100"

def flags(extra):
    own = [e.removeprefix("-dpcvars=") for e in extra if e.startswith("-dpcvars=")]
    return [f"-Take=still:{LEAD / FPS + .4}/{TAKE}", f"-At={START}", "-Seed=3", *(e for e in extra if not e.startswith("-dpcvars=")), "-dpcvars=" + ",".join([SHARP, *own])]

def rows(log):
    """The FILM lines: frame, clip, moment, speed, camera and joints."""
    out = []
    for line in Path(log).read_text(errors="replace").splitlines():
        m = re.search(r"FILM (\d+) (\S+) (.*)", line)
        if m: out.append((int(m[1]), m[2], [float(x) for x in m[3].split()]))
    return out

def far(a, b): return sum((x - y) ** 2 for x, y in zip(a, b)) ** .5

def measure(take):
    """How sharply each joint's speed changes, everywhere and at each change of movement."""
    joint = lambda i, j: take[i][2][8 + 3 * j:11 + 3 * j]
    print(f"{len(take) - LEAD} frames, {(len(take) - LEAD) / FPS:.1f} s; nearest any joint comes to the edge of the picture {max(r[2][7] for r in take):.2f} (1 is the edge)")
    eye = [r[2][2:5] for r in take]
    jerk = max((far([a - 2 * b + c for a, b, c in zip(eye[i - 1], eye[i], eye[i + 1])], (0, 0, 0)), i) for i in range(1, len(eye) - 1))
    print(f"camera: fastest {max(far(a, b) for a, b in zip(eye, eye[1:])):.2f} cm a frame, sharpest change {jerk[0]:.3f} cm at frame {jerk[1]}")
    print("hand-overs: the most any joint's step differs from the step before, in cm, within two frames of the change, and the worst inside the movement that follows")
    turns = [i for i in range(1, len(take)) if take[i][1] != take[i - 1][1]]
    def kick(i, j): return far([a - 2 * b + c for a, b, c in zip(joint(i - 1, j), joint(i, j), joint(i + 1, j))], (0, 0, 0))
    for n, i in enumerate(turns):
        end = turns[n + 1] if n + 1 < len(turns) else len(take) - 1
        at = {name: max(kick(k, j) for k in range(max(1, i - 2), min(len(take) - 1, i + 3))) for j, name in enumerate(JOINTS)}
        inside = max((kick(k, j), JOINTS[j]) for k in range(i, max(i + 1, min(end, len(take) - 1))) for j in range(len(JOINTS)))
        print(f"  {i:5d} {take[i - 1][1]:>12} > {take[i][1]:<12} " + " ".join(f"{name} {v:.2f}" for name, v in at.items()) + f"   within {inside[0]:.2f} {inside[1]}")

def laid(folder):
    """How far the measured place is turned and moved from the movement's own, by where the toy lies in each."""
    clip = {c["name"]: c for c in json.loads((folder / "clips.json").read_text())}[BOUT]
    data = (folder / clip["toy"]).read_bytes(); rows = [struct.unpack_from("<9f", data, i) for i in range(0, len(data) - 35, 36)]; root = clip.get("root") or [[0, 0, 0, 0]] * len(rows)
    ends = lambda x, y, a: [complex(x, y) + s * 11 * complex(-math.sin(math.radians(a)), math.cos(math.radians(a))) for s in (-1, 1)]
    seen, ours = [], []
    for t, x, y, a in SEEN:
        i = min(round(t * FPS), len(rows) - 1); q = rows[i]; f = root[min(i, len(root) - 1)]; w = math.radians(f[3])
        at = complex(q[0], q[1]) * complex(math.cos(w), math.sin(w)) + complex(f[0], f[1])
        seen += ends(x, y, a); ours += ends(at.real, at.imag, math.degrees(2 * math.atan2(q[5], q[6])) + f[3])
    a, b = sum(seen) / len(seen), sum(ours) / len(ours)
    turn = sum((v - b) * (u - a).conjugate() for u, v in zip(seen, ours)); turn /= abs(turn)
    print(f"the toy keeps to its measured path within {max(abs((u - a) * turn + b - v) for u, v in zip(seen, ours)):.1f} cm")
    return turn, b - a * turn

def beside(view, log, folder):
    """The view's camera in the room, for where he began the bout in this take."""
    m = re.search(rf"takes his toy in {BOUT} at (\S+),(\S+) heading (\S+), frame (\d+)", Path(log).read_text(errors="replace"))
    if not m: sys.exit(f"He never began {BOUT} in this take.")
    x, y, heading = map(float, m.groups()[:3]); (u, v, z, yaw, *rest), wide, high = VIEWS[view]; a = math.radians(heading - 90)
    turn, move = laid(folder); at = complex(u, v) * turn + move; u, v, yaw = at.real, at.imag, yaw + math.degrees(math.atan2(turn.imag, turn.real))
    eye = (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), z, yaw + heading - 90, *rest)
    print(f"{BOUT} begins at frame {m[4]}"); return "-Eye=" + ",".join(f"{e:.3f}" for e in eye), wide, high

def psnr(a, b):
    r = subprocess.run(["ffmpeg", "-i", str(a), "-i", str(b), "-lavfi", "psnr", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"average:(\S+)", r); return m[1] if m else "?"

def main():
    args = sys.argv[1:]; dry = args[:1] == ["dry"]; args = args[dry:]
    name = args.pop(0) if args and not args[0].startswith("-") else "film"
    OUT.mkdir(parents=True, exist_ok=True)
    said = subprocess.run([str(ROOT / "unreal/play.sh"), "test", "dry", name + "_dry", "300", "", *flags(args)], capture_output=True, text=True, cwd=ROOT).stdout
    print("\n".join(l for l in said.splitlines() if not re.search("knows|frames a second", l)))
    take = rows(OUT / f"{name}_dry.log")
    if not take or "take ends" not in said or "stuck" in said: sys.exit("The take did not finish.")
    measure(take)
    wide, high = os.environ.get("WIDE", 1920), os.environ.get("HIGH", 1200)
    if view := os.environ.get("VIEW"):
        eye, across, up = beside(view, OUT / f"{name}_dry.log", Path(next((a[8:] for a in args if a.startswith("-Motion=")), ROOT / "unreal/MeowAstra/Content/Motion"))); args.append(eye)
        wide, high = os.environ.get("WIDE", across), os.environ.get("HIGH", up)
    if dry: return
    frames = OUT / "frames" / name; shots = ROOT / "unreal/MeowAstra/Saved/Screenshots/MacEditor"; spare = frames / "shared"
    for folder in (frames, spare, shots):
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"): old.unlink()
    # ONLY="440,350" films just those frames of the same take, 12 seconds at most.
    only = [int(x) for x in os.environ.get("ONLY", "0,0").split(",")]
    begin = only[0] or LEAD; total, first = min(len(take), begin + min(only[1], 360)) if only[1] else len(take), begin
    while first < total:
        count = total - first if only[1] else min(WINDOW, total - first)
        print(f"filming frames {first} to {first + count - 1}", flush=True)
        log = OUT / f"{name}_{first}.log"
        with open(log, "w") as to:
            subprocess.run([str(ROOT / "unreal/editor.sh"), "/Game/Stripes/Room", "-game", "-windowed", f"-ResX={wide}", f"-ResY={high}", "-ForceRes", "-NoSplash", "-unattended", "-nosound",
                "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False", "-stdout", "-FullStdOutLogOutput", "-benchmark", f"-fps={FPS}", "-benchmarkseconds=300", "-DumpMovie", f"-Shoot={first},{count}", *flags(args)], stdout=to, stderr=subprocess.STDOUT, cwd=ROOT)
        for line in log.read_text(errors="replace").splitlines():
            if re.search(r"Fatal|Ensure|out of memory|LogMetal: Error|LogHair.*(Error|Warning)", line): print("  " + line[:200])
        # The same take, joint for joint?
        same = {r[0]: r for r in rows(log)}; off = max((far(r[2][8:], same[r[0]][2][8:]) for r in take if r[0] in same), default=-1)
        shot = sorted(shots.glob("MovieFrame*.png"))[-count:]
        print(f"  {len(shot)} frames kept, joints differ from the run without pictures by {off:.4f} cm at most")
        if len(shot) != count: sys.exit("Some frames are missing.")
        for i, png in enumerate(shot):
            to = frames / f"{first + i:05d}.png"
            if to.exists(): to = spare / to.name
            png.rename(to)
            if to.parent == spare: print(f"  shared frame {to.stem}: {psnr(frames / to.name, to)} dB")
        for old in shots.glob("MovieFrame*.png"): old.unlink()
        if first + count >= total: break
        first += count - SHARED
    got = len(list(frames.glob("*.png"))); print(f"{got} of {total - begin} frames")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", str(begin), "-i", str(frames / "%05d.png"), "-pix_fmt", "yuv420p", "-crf", "16", str(OUT / f"{name}.mp4")], check=True)
    every = max(1, (total - begin) // 30 + 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-start_number", str(begin), "-i", str(frames / "%05d.png"), "-vf", f"select=not(mod(n\\,{every})),scale=480:-1,tile=5x6", "-frames:v", "1", "-update", "1", str(OUT / f"{name}.jpg")], check=True)
    print(f"build/ue/{name}.mp4  build/ue/{name}.jpg")

if __name__ == "__main__": main()
