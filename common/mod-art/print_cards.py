"""Remove uniform bleed from exported print faces without resampling."""
from PIL import Image

def trim_print_face(source, dest, *, portrait_size=(1300, 1800), landscape=False, bleed=30):
    expected = portrait_size[::-1] if landscape else portrait_size
    with Image.open(source) as image:
        if image.size != expected or not 0 <= bleed < min(image.size)/2:
            raise ValueError(f"{source} has size {image.size}, expected {expected}, bleed {bleed}")
        image.crop((bleed, bleed, image.width-bleed, image.height-bleed)).save(dest)
