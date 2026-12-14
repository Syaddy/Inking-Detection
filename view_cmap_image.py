#!/usr/bin/env python3
"""Display the generated CMAP visualization image."""

from PIL import Image
import os

img_path = "test_cmap_visualization.png"

if os.path.exists(img_path):
    img = Image.open(img_path)
    print(f"✅ Image: {img_path}")
    print(f"   Size: {img.width} x {img.height} pixels")
    print(f"   Format: {img.format}")
    print(f"   Mode: {img.mode}")
    img.show()
else:
    print(f"❌ File not found: {img_path}")
