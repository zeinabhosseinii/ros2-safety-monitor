"""Render a side-by-side GIF using traces captured by tools/smoke.py."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("brake", type=Path)
    parser.add_argument("coast", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    traces = [json.loads(path.read_text()) for path in (args.brake, args.coast)]
    times = [[sample["time"] for sample in trace["samples"]] for trace in traces]
    duration = max(series[-1] for series in times)
    frames = []
    for frame_number in range(int(duration * 12) + 2):
        elapsed = frame_number / 12
        frame = Image.new("RGB", (880, 300), "#0b141e")
        draw = ImageDraw.Draw(frame)
        draw.text((22, 18), "ROS 2 Runtime Safety Monitor", fill="#e5edf5", font_size=25)
        draw.text((22, 53), f"{args.label}  |  recorded ROS 2 telemetry", fill="#a7bacb", font_size=15)
        for column, (trace, series) in enumerate(zip(traces, times)):
            left = 22 + column * 435
            zero = left + 22
            scale = 116
            index = max(0, bisect_right(series, elapsed) - 1)
            sample = trace["samples"][index]
            margin = sample["margin"]
            boundary = zero + (2.8 - trace["clearance"]) * scale
            wall = zero + 3 * scale
            robot_x = zero + sample["x"] * scale
            color = "#62ead3" if margin >= 0 else "#ffc07a"
            draw.rounded_rectangle((left, 86, left + 403, 277), radius=13, fill="#102131")
            draw.text((zero, 102), trace["scenario"].upper(), fill="#e5edf5", font_size=17)
            draw.rectangle((boundary, 136, wall, 190), fill="#613423")
            draw.line((zero, 190, wall, 190), fill="#688197", width=2)
            draw.line((wall, 131, wall, 193), fill="#bbc9d8", width=4)
            radius = 0.2 * scale
            draw.ellipse((robot_x - radius, 164 - radius, robot_x + radius, 164 + radius), fill=color)
            draw.text((zero, 205), f"x = {sample['x']:.2f} m  |  margin = {margin:+.2f} m", fill="#e5edf5", font_size=16)
            draw.text((zero, 236), "Within clearance" if margin >= 0 else "Clearance violation", fill=color, font_size=15)
        frames.append(frame)
    frames[0].save(args.output, save_all=True, append_images=frames[1:],
                   duration=[80] * (len(frames) - 1) + [1400], loop=0)


if __name__ == "__main__":
    main()
