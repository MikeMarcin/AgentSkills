"""Render the exercise's measured 3D points as synchronized, offline APNG pairs."""
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

INK, GRID, PAPER = "#163039", "#D8E1DF", "#F3F7F5"
CONTROL, EDIT, GOLD = "#BE4D38", "#007568", "#E59B30"


def draw_frame(index, series, marker, pad):
    image = Image.new("RGB", (960, 720), PAPER)
    draw = ImageDraw.Draw(image)

    def label(x, y, text, size=17, color=INK):
        draw.text((x, y), text, fill=color, font=ImageFont.load_default(size=size))

    draw.rectangle((0, 0, 960, 65), fill=INK)
    label(22, 17, "STEP + REACH     /     SYNTHETIC", 24, "white")
    label(713, 20, f"FRAME  {index:02}    /    24 Hz", 20, "white")
    for column, (name, frames, color) in enumerate(series):
        ox = 18 + 472 * column
        pose = frames[index]
        label(ox, 80, name, 21, color)
        for row, view in enumerate(("SIDE", "AUDIENCE")):
            top = 114 + 278 * row
            floor = top + 244
            draw.rounded_rectangle((ox, top, ox + 452, top + 266), 12, fill="white")
            label(ox + 15, top + 13, view, 14)

            def project(point):
                x, y, z = point
                u, v = (z, y) if not row else (.72 * z + .694 * x, y - .10 * z + .104 * x)
                return ox + 185 + 141 * u, floor - 141 * v

            def dot(point, r, fill):
                x, y = project(point)
                draw.ellipse((x-r, y-r, x+r, y+r), fill=fill)

            for h in (0, .5, 1):
                draw.line((ox + 16, floor - 141*h, ox + 436, floor - 141*h), GRID, 2)
            x, y = project(pad)
            draw.rounded_rectangle((x-19, y, x+19, y+6), 3, fill=GOLD)
            mx, my = project(marker)
            draw.ellipse((mx-11, my-11, mx+11, my+11), outline=GOLD, width=3)
            for other in frames[max(index-6, 0):index]:
                dot(other["tip"], 2, "#A4BFBC")
            if "elbow" in pose:
                paths = [("rear", "rear_knee", "body"), ("plant", "plant_knee", "body"),
                         ("body", "shoulder", "elbow", "tip")]
                sx, sy, sz = pose["shoulder"]
                dot([sx, sy + .15, sz], 13, INK)
            else:
                paths = [(p, "body") for p in ("rear", "third", "plant", "tip")]
                x, y = project(pose["body"])
                draw.rounded_rectangle((x-23, y-12, x+23, y+12), 7, fill=INK)
            for path in paths:
                shade = "#809598" if path[0] in ("rear", "third") else color
                draw.line([project(pose[p]) for p in path], fill=shade, width=7, joint="curve")
                for p in path:
                    dot(pose[p], 6, shade)
            for p in ("plant", "tip"):
                dot(pose[p], 7, INK)
                dot(pose[p], 4, "white")
    draw.line((30, 687, 930, 687), GRID, width=3)
    for i in (0, 6, 12, 15, 22, 24):
        x = 30 + 900*i/24
        draw.line((x, 681, x, 693), INK, width=2)
        label(x - 6, 696, str(i), 13)
    x = 30 + 900*index/24
    draw.ellipse((x-7, 680, x+7, 694), fill=GOLD)
    return image


def strips(control, candidate, marker, pad):
    series = [("CONTROL", control, CONTROL), ("CORRECTION", candidate, EDIT)]
    frames = [draw_frame(i, series, marker, pad) for i in range(25)]
    for name, scale in (("normal.png", 1), ("quarter.png", 4)):
        stream = BytesIO()
        times = [round(i*1000*scale/24) for i in range(26)]
        frames[0].save(stream, format="PNG", save_all=True, append_images=frames[1:], loop=0,
                       duration=[b-a for a, b in zip(times, times[1:])])
        data = stream.getvalue()
        with Image.open(BytesIO(data)) as check:
            assert check.n_frames == 25
            for index, frame in enumerate(frames):
                check.seek(index)
                assert check.tobytes() == frame.tobytes()
                assert check.info["duration"] == times[index+1] - times[index]
        yield name, data
