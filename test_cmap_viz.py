#!/usr/bin/env python3
"""Test script to generate CMAP visualization images."""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

def create_sample_cmap_xml(output_path: str, width: int = 12, height: int = 9):
    """Create a sample CMAP XML file for testing."""
    import xml.etree.ElementTree as ET
    
    root = ET.Element("map")
    data = ET.SubElement(root, "data")
    
    # Create sample grid with X and T markers
    num_rows = height * 3  # Make it larger so visualization is visible
    row_width = width * 5
    
    for r in range(num_rows):
        row_str = ""
        for c in range(row_width):
            # Place some X markers (red) every width positions
            if c % width == 0 and r % height == 0:
                row_str += "X"
            # Place T markers (cyan) in surrounding cells
            elif (c % width < 3) and (r % height < 3):
                row_str += "T"
            else:
                row_str += "."
        
        row_elem = ET.SubElement(data, "row")
        row_elem.text = row_str
    
    # Write XML
    tree = ET.ElementTree(root)
    tree.write(output_path, encoding='utf-8', xml_declaration=True)
    print(f"✅ Sample CMAP created: {output_path}")
    return output_path


def visualize_cmap_to_image(cmap_path: str, output_image_path: str):
    """Create visualization image from CMAP XML file."""
    import xml.etree.ElementTree as ET
    
    # Parse CMAP
    tree = ET.parse(cmap_path)
    root = tree.getroot()
    data_elem = root.find('.//data')
    
    grid_data = []
    if data_elem is not None:
        for row_elem in data_elem.findall('row'):
            text = row_elem.text or ""
            grid_data.append(text)
    
    if not grid_data:
        print("❌ No grid data found in CMAP")
        return None
    
    # Use PIL to create image
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("⚠️ PIL not available, creating simple version using PyQt5...")
        return visualize_with_pyqt5(grid_data, output_image_path)
    
    # Image parameters
    cell_size = 20
    ruler_width = 40
    ruler_height = 40
    
    num_cols = max(len(row) for row in grid_data)
    num_rows = len(grid_data)
    
    img_width = ruler_width + num_cols * cell_size + 20
    img_height = ruler_height + num_rows * cell_size + 20
    
    # Create white background
    img = Image.new('RGB', (img_width, img_height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Draw rulers
    # X ruler
    draw.rectangle([ruler_width, 0, ruler_width + num_cols * cell_size, ruler_height], 
                   fill=(240, 240, 240), outline='black')
    for col in range(0, num_cols, max(1, num_cols // 10)):
        x = ruler_width + col * cell_size + cell_size // 2
        draw.line([(x, ruler_height - 5), (x, ruler_height)], fill='black')
    
    # Y ruler
    draw.rectangle([0, ruler_height, ruler_width, ruler_height + num_rows * cell_size],
                   fill=(240, 240, 240), outline='black')
    for row in range(0, num_rows, max(1, num_rows // 10)):
        y = ruler_height + row * cell_size + cell_size // 2
        draw.line([(ruler_width - 5, y), (ruler_width, y)], fill='black')
    
    # Draw grid points
    for row_idx, row_text in enumerate(grid_data):
        for col_idx, char in enumerate(row_text):
            x = ruler_width + col_idx * cell_size
            y = ruler_height + row_idx * cell_size
            rect = [x, y, x + cell_size, y + cell_size]
            
            if char.upper() == 'X':
                # Red for X
                draw.rectangle(rect, fill=(255, 0, 0), outline='darkred')
            elif char.upper() == 'T':
                # Cyan for T
                draw.rectangle(rect, fill=(0, 200, 255), outline='darkblue')
            else:
                # Light gray for others
                draw.rectangle(rect, fill=(220, 220, 220), outline='gray')
    
    # Save image
    img.save(output_image_path)
    print(f"✅ CMAP visualization saved to: {output_image_path}")
    return output_image_path


def visualize_with_pyqt5(grid_data: list, output_image_path: str):
    """Fallback visualization using PyQt5 and QPixmap."""
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtGui import QPixmap, QPainter, QColor, QRect, QFont
    from PyQt5.QtCore import Qt
    
    # App for pixmap
    app = QApplication.instance() or QApplication([])
    
    # Image parameters
    cell_size = 20
    ruler_width = 40
    ruler_height = 40
    
    num_cols = max(len(row) for row in grid_data) if grid_data else 100
    num_rows = len(grid_data)
    
    img_width = ruler_width + num_cols * cell_size + 20
    img_height = ruler_height + num_rows * cell_size + 20
    
    pixmap = QPixmap(img_width, img_height)
    pixmap.fill(QColor('white'))
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    
    # Draw X ruler
    painter.fillRect(ruler_width, 0, num_cols * cell_size, ruler_height, QColor(240, 240, 240))
    painter.drawRect(ruler_width, 0, num_cols * cell_size, ruler_height)
    
    # Draw Y ruler
    painter.fillRect(0, ruler_height, ruler_width, num_rows * cell_size, QColor(240, 240, 240))
    painter.drawRect(0, ruler_height, ruler_width, num_rows * cell_size)
    
    # Draw grid points
    for row_idx, row_text in enumerate(grid_data):
        for col_idx, char in enumerate(row_text):
            x = ruler_width + col_idx * cell_size
            y = ruler_height + row_idx * cell_size
            rect = QRect(x, y, cell_size, cell_size)
            
            if char.upper() == 'X':
                painter.fillRect(rect, QColor(255, 0, 0))
                painter.drawRect(rect)
            elif char.upper() == 'T':
                painter.fillRect(rect, QColor(0, 200, 255))
                painter.drawRect(rect)
            else:
                painter.fillRect(rect, QColor(220, 220, 220))
                painter.drawRect(rect)
    
    painter.end()
    pixmap.save(output_image_path)
    print(f"✅ CMAP visualization saved (PyQt5): {output_image_path}")
    return output_image_path


if __name__ == '__main__':
    # Create sample CMAP
    sample_cmap = Path("test_sample_cmap.xml")
    create_sample_cmap_xml(str(sample_cmap), width=12, height=9)
    
    # Visualize to image
    output_img = Path("test_cmap_visualization.png")
    visualize_cmap_to_image(str(sample_cmap), str(output_img))
    
    if output_img.exists():
        print(f"\n✅ Test complete! Image saved to: {output_img}")
        print(f"   File size: {output_img.stat().st_size} bytes")
    else:
        print("❌ Failed to create image")
