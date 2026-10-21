"""Geometry-only guide for the generated ground layer; no final artwork."""
from pathlib import Path
from PIL import Image, ImageDraw

image = Image.new('RGB', (1350, 900), '#f8fbf2')
draw = ImageDraw.Draw(image)
scale = 1.5
offset_y = -50
def point(x, y):
    return (round(x * scale), round((y + offset_y) * scale))

draw.polygon([point(x,y) for x,y in [(75,325),(470,116),(832,331),(820,387),(476,607),(405,606),(83,381)]], fill='#8bd0dd')
draw.polygon([point(x,y) for x,y in [(95,330),(447,126),(807,331),(807,366),(463,586),(419,585),(95,372)]], fill='#958d72')
draw.polygon([point(x,y) for x,y in [(95,322),(419,117),(465,119),(802,322),(800,343),(462,550),(418,550),(100,343)]], fill='#9dba63')
root=Path(__file__).resolve().parent
destination=root/'raw/ground-layout-guide.png'
destination.parent.mkdir(parents=True,exist_ok=True)
image.save(destination)
print(destination)
