"""Lossless extraction only: regularize the generated sheet's uneven gutters.

The image model used uneven rows. These visually reviewed boundaries lie in
empty magenta gutters; no plant is resized, repainted or cut by this step.
The standard sprite processor handles chroma keying and shared scaling next.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
source = Image.open(ROOT / 'raw/crops.png').convert('RGB')
xs = [0, 370, 660, 970, 1280, source.width]
ys = [0, 285, 570, source.height]
cell = 420
sheet = Image.new('RGB', (cell * 5, cell * 3), '#ff00ff')
for row in range(3):
    for col in range(5):
        frame = source.crop((xs[col], ys[row], xs[col+1], ys[row+1]))
        sheet.paste(frame, (col*cell + (cell-frame.width)//2,
                            row*cell + cell-frame.height-8))
sheet.save(ROOT / 'raw/crops-grid.png')
