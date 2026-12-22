from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MAPS = ROOT / 'docs/data/snow_grid/maps'
OUT = MAPS / 'christmas_preview.gif'
SIZE = (1200, 675)
BG = '#172b3b'
YEARS = range(1961, 2026)
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 66)


def main():
    frames = []
    for year in YEARS:
        with Image.open(MAPS / 'annual' / f'{year}.webp') as source:
            artwork = source.convert('RGBA')
        # Preserve the identical geographical extent of all original maps.
        artwork.thumbnail((1100, 535), Image.Resampling.LANCZOS)
        frame = Image.new('RGBA', SIZE, BG)
        frame.alpha_composite(artwork, ((1200-artwork.width)//2,
                                        125+(535-artwork.height)//2))
        ImageDraw.Draw(frame).text((600, 25), str(year), font=FONT,
                                   fill='white', anchor='mt')
        frames.append(frame.convert('RGB'))
    # One shared palette prevents flickering colors between years.
    sample = Image.new('RGB', (240*13, 135*5))
    for i, frame in enumerate(frames):
        sample.paste(frame.resize((240,135), Image.Resampling.LANCZOS),
                     ((i%13)*240,(i//13)*135))
    palette = sample.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(OUT, save_all=True, append_images=frames[1:],
                   duration=[200]*64+[1000], loop=0, disposal=2, optimize=False)
    with Image.open(OUT) as result:
        assert result.n_frames == 65 and result.size == SIZE
    print(f'{OUT}: {OUT.stat().st_size/1024/1024:.2f} MiB')


if __name__ == '__main__':
    main()
