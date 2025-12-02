"""Generate a simple icon for PyDupe."""
from PIL import Image, ImageDraw

# Create 256x256 image with transparency
size = 256
img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Background circle (blue)
margin = 10
draw.ellipse([margin, margin, size-margin, size-margin], fill='#1976D2')

# Draw two overlapping document shapes to represent duplicates
# First document (back)
doc1 = [(70, 50), (170, 50), (170, 190), (70, 190)]
draw.polygon(doc1, fill='#BBDEFB', outline='white', width=3)

# Second document (front, offset)
doc2 = [(90, 70), (190, 70), (190, 210), (90, 210)]
draw.polygon(doc2, fill='#E3F2FD', outline='white', width=3)

# Lines on front document
for y in [100, 130, 160]:
    draw.line([(110, y), (170, y)], fill='#1976D2', width=4)

# Save as ICO with multiple sizes
img.save('assets/icon.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("Icon created: assets/icon.ico")
