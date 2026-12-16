"""Export copyable test inputs and original geometric listing icons.

These are review materials; they are intentionally excluded from runtime ZIPs.
Pillow is a development-side dependency only.
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT.parents[2] / "output" / "migration-assistants"


def icon(name, background):
    image = Image.new("RGB", (1024, 1024), background)
    draw = ImageDraw.Draw(image)
    if name == "skill-migration-diagnose":
        draw.rounded_rectangle((230, 180, 680, 800), radius=50, fill="white")
        for y, end in ((300, 570), (400, 570), (500, 440)):
            draw.line((320, y, end, y), fill="#BBCFEF", width=28)
        draw.ellipse((450, 470, 770, 790), fill="#E1EBFF", outline="#173C73", width=34)
        draw.line((725, 745, 845, 865), fill="#173C73", width=58)
        draw.line((538, 633, 595, 688, 688, 584), fill="#245CBE", width=28)
    else:
        draw.rounded_rectangle((135, 200, 475, 695), radius=42, fill="#D4F2EB")
        draw.rounded_rectangle((545, 330, 885, 825), radius=42, fill="white")
        for y in (315, 410, 505):
            draw.line((215, y, 390, y), fill="#468E7D", width=22)
        for y in (460, 555, 650):
            draw.line((625, y, 800, y), fill="#9DCDBF", width=22)
        draw.line((375, 780, 375, 815, 505, 815), fill="white", width=27)
        draw.polygon(((490, 768), (540, 815), (490, 862)), fill="white")
        draw.line((650, 210, 650, 180, 515, 180), fill="white", width=27)
        draw.polygon(((530, 133), (480, 180), (530, 227)), fill="white")
    image.resize((512, 512), Image.Resampling.LANCZOS).save(OUTPUT / f"{name}-icon.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))
    prompts = OUTPUT / "test-prompts"
    prompts.mkdir(exist_ok=True)
    for case in data["cases"]:
        (prompts / f"{case['id']}.txt").write_text(case["prompt"] + "\n", encoding="utf-8")
    icon("skill-migration-diagnose", "#245CBE")
    icon("xiaoyi-skill-adapter", "#147E6C")
    print(f"Exported {len(data['cases'])} test prompts and 2 original PNG icons to {OUTPUT}")


if __name__ == "__main__":
    main()
