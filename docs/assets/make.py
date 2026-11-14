# /// script
# dependencies = ["playwright", "pillow"]
# ///
"""Draws the pictures in the README and docs/, each in light and dark.

loop.html makes the README's GIF. history.html and fails.html make the stills in
examples/README.md, and merge.html makes the one in docs/architecture.md.

Run `uv run docs/assets/make.py` with Chrome installed. loop.html has the frames
and their times, and `loop.html?n=3&dark` opens one in a browser.
"""

import asyncio
import io
import itertools
import pathlib

from PIL import Image, ImageColor, ImageDraw
from playwright.async_api import async_playwright

HERE = pathlib.Path(__file__).resolve().parent
# Colors on only a few pixels, such as the terminal's dots. Each gets a band in the palette's sheet so it's kept.
SMALL = ["#ff3621", "#fd8c73", "#5e6ad2", "#8b95f0", "#ffc83d", "#c98a00", "#9a6700", "#f2c94c", "#ff5f57", "#febc2e", "#28c840", "#d97757", "#1a7f37", "#3fb950", "#ffffff"]
# The progress bar under the GIF: its unplayed and played colors, and how often it moves, in milliseconds.
BAR = {"light": ("#d1d9e0", "#59636e"), "dark": ("#3d444d", "#9198a1")}
BAR_HEIGHT = 28
TICK = 100


async def shoot(browser, theme):
    page = await browser.new_page(viewport={"width": 920, "height": 600}, device_scale_factor=2)
    # Each frame's time, in milliseconds, is the fifth value of its entry in F.
    await page.goto((HERE / "loop.html").as_uri())
    times = await page.evaluate("F.map(f => f[4])")
    frames = []
    for n in range(len(times)):
        await page.goto(f"{(HERE / 'loop.html').as_uri()}?n={n}" + ("&dark" if theme == "dark" else ""))
        frames.append(Image.open(io.BytesIO(await page.locator("body").screenshot())).convert("RGB"))
    return frames, times


def ticks(times):
    """Splits each frame's time into steps of about TICK, as (frame, milliseconds). A GIF counts in 10 ms."""
    for n, ms in enumerate(times):
        steps = max(1, round(ms / TICK))
        edges = [round(ms * i / steps / 10) * 10 for i in range(steps + 1)]
        yield from ((n, b - a) for a, b in itertools.pairwise(edges))


def bar(width, done, background, theme):
    strip = Image.new("RGB", (width, BAR_HEIGHT), background)
    draw = ImageDraw.Draw(strip)
    track, played = BAR[theme]
    left, right = 16, width - 17
    draw.rounded_rectangle((left, 4, right, 15), 6, fill=track)
    draw.rounded_rectangle((left, 4, max(left + 11, left + round((right - left) * done)), 15), 6, fill=played)
    return strip


def save(frames, times, theme):
    width, height = frames[0].size
    # One palette for every frame, so the colors don't shift between them.
    sheet = Image.new("RGB", (width, height * len(frames) + 60 * len(SMALL)))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (0, i * height))
    for i, color in enumerate(SMALL):
        sheet.paste(color, (0, height * len(frames) + 60 * i, width, height * len(frames) + 60 * (i + 1)))
    # The bar isn't in the screenshots, so its colors are added by name.
    colors = sheet.quantize(200).getpalette()[: 200 * 3] + [c for hex_ in BAR[theme] for c in ImageColor.getrgb(hex_)]
    palette = Image.new("P", (1, 1))
    palette.putpalette(colors)
    screens = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    background = frames[0].getpixel((0, height - 1))
    steps = list(ticks(times))
    played = itertools.accumulate(ms for _, ms in steps)

    def draw(n, done):
        image = Image.new("P", (width, height + BAR_HEIGHT))
        image.putpalette(colors)
        image.paste(screens[n], (0, 0))
        strip = bar(width, done / sum(times), background, theme)
        image.paste(strip.quantize(palette=palette, dither=Image.Dither.NONE), (0, height))
        return image

    images = (draw(n, done) for (n, _), done in zip(steps, played, strict=True))
    first = next(images)
    first.save(HERE / f"loop-{theme}.gif", save_all=True, append_images=images, duration=[ms for _, ms in steps], loop=0)


STILLS = ("history", "fails", "merge")


async def still(browser, name, theme):
    page = await browser.new_page(viewport={"width": 720, "height": 400}, device_scale_factor=2)
    await page.goto((HERE / f"{name}.html").as_uri() + ("?dark" if theme == "dark" else ""))
    await page.locator("body").screenshot(path=HERE / f"{name}-{theme}.png")


async def main():
    themes = ("light", "dark")
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome")
        shots = await asyncio.gather(*(shoot(browser, theme) for theme in themes))
        await asyncio.gather(*(still(browser, name, theme) for name in STILLS for theme in themes))
        await browser.close()
    for (frames, times), theme in zip(shots, themes, strict=True):
        save(frames, times, theme)


asyncio.run(main())
