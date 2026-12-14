#!/usr/bin/env python3
"""Generate a more detailed example CMAP visualization."""

import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw

def create_detailed_cmap_example():
    """Create a 12x9 grid CMAP with realistic marking pattern."""
    
    # Create XML
    root = ET.Element("map")
    data = ET.SubElement(root, "data")
    
    width, height = 12, 9
    num_rows = height * 3  # 27 rows total
    row_width = width * 5  # 60 columns total
    
    for r in range(num_rows):
        row_str = ""
        for c in range(row_width):
            # X markers: every width positions, every height rows
            if c % width == 0 and r % height == 0:
                row_str += "X"
            # T markers: form rectangular regions around X
            elif (r % height < 2) and (c % width < 3):
                row_str += "T"
            elif (r % height < 3) and (c % width < 2):
                row_str += "T"
            # Empty space
            else:
                row_str += "."
        
        row_elem = ET.SubElement(data, "row")
        row_elem.text = row_str
    
    # Save XML
    xml_path = Path("example_cmap_12x9.xml")
    tree = ET.ElementTree(root)
    tree.write(xml_path, encoding='utf-8', xml_declaration=True)
    
    return xml_path, grid_data_from_xml(xml_path)


def grid_data_from_xml(xml_path):
    """Extract grid data from XML."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    data_elem = root.find('.//data')
    grid_data = []
    if data_elem is not None:
        for row_elem in data_elem.findall('row'):
            grid_data.append(row_elem.text or "")
    return grid_data


def render_to_image(grid_data, output_path, cell_size=20):
    """Render grid data to high-quality image."""
    
    ruler_width = 45
    ruler_height = 45
    
    num_cols = max(len(row) for row in grid_data) if grid_data else 60
    num_rows = len(grid_data)
    
    img_width = ruler_width + num_cols * cell_size + 20
    img_height = ruler_height + num_rows * cell_size + 20
    
    # Create image
    img = Image.new('RGB', (img_width, img_height), color='white')
    draw = ImageDraw.Draw(img)
    
    # === Draw X Ruler ===
    # Ruler background
    draw.rectangle(
        [ruler_width, 0, ruler_width + num_cols * cell_size, ruler_height],
        fill=(245, 245, 245),
        outline='black',
        width=1
    )
    
    # X ruler ticks and numbers
    tick_interval = max(1, num_cols // 10)
    for col in range(0, num_cols, tick_interval):
        x = ruler_width + col * cell_size + cell_size // 2
        # Tick mark
        draw.line([(x, ruler_height - 8), (x, ruler_height - 2)], fill='black', width=1)
        # Text label
        if col % (tick_interval * 2) == 0:
            try:
                draw.text((x - 5, ruler_height - 35), str(col), fill='black')
            except:
                pass
    
    # === Draw Y Ruler ===
    # Ruler background
    draw.rectangle(
        [0, ruler_height, ruler_width, ruler_height + num_rows * cell_size],
        fill=(245, 245, 245),
        outline='black',
        width=1
    )
    
    # Y ruler ticks and numbers
    tick_interval = max(1, num_rows // 10)
    for row in range(0, num_rows, tick_interval):
        y = ruler_height + row * cell_size + cell_size // 2
        # Tick mark
        draw.line([(ruler_width - 8, y), (ruler_width - 2, y)], fill='black', width=1)
        # Text label
        if row % (tick_interval * 2) == 0:
            try:
                draw.text((10, y - 5), str(row), fill='black')
            except:
                pass
    
    # === Draw Grid Points ===
    for row_idx, row_text in enumerate(grid_data):
        for col_idx, char in enumerate(row_text):
            x0 = ruler_width + col_idx * cell_size
            y0 = ruler_height + row_idx * cell_size
            x1 = x0 + cell_size
            y1 = y0 + cell_size
            
            if char.upper() == 'X':
                # Red for X markers
                draw.rectangle([x0, y0, x1-1, y1-1], fill=(255, 40, 40), outline=(180, 0, 0), width=1)
            elif char.upper() == 'T':
                # Cyan for T markers
                draw.rectangle([x0, y0, x1-1, y1-1], fill=(50, 220, 255), outline=(0, 150, 200), width=1)
            else:
                # Light gray for empty cells
                draw.rectangle([x0, y0, x1-1, y1-1], fill=(230, 230, 230), outline=(180, 180, 180), width=1)
    
    # Save
    img.save(output_path)
    print(f"✅ Image saved: {output_path}")
    print(f"   Dimensions: {img_width} x {img_height} pixels")
    print(f"   Grid size: {num_cols} x {num_rows} cells")
    print(f"   Cell size: {cell_size}px")
    return output_path


if __name__ == '__main__':
    print("🔄 Generating detailed CMAP example...")
    xml_path, grid_data = create_detailed_cmap_example()
    print(f"✅ XML created: {xml_path}")
    
    img_path = Path("CMAP_VISUALIZATION_EXAMPLE.png")
    render_to_image(grid_data, str(img_path), cell_size=16)
    
    print("\n📊 CMAP Visualization Features:")
    print("  • Red cells (X): Marking positions")
    print("  • Cyan cells (T): Filled detection regions")
    print("  • Gray cells (.): Empty space")
    print("  • Top ruler: Column index (0, 10, 20, ...)")
    print("  • Left ruler: Row index (0, 10, 20, ...)")
    print("  • Minimizable popup in application")
