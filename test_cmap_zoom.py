#!/usr/bin/env python3
"""Test CMAP visualization with zoom controls."""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from PyQt5 import QtWidgets
import xml.etree.ElementTree as ET
from pathlib import Path

def create_test_cmap():
    """Create a test CMAP XML file."""
    root = ET.Element("map")
    data = ET.SubElement(root, "data")
    
    # Create 75x78 grid (matching user's screenshot)
    for r in range(75):
        row_str = ""
        for c in range(78):
            if c % 12 == 0 and r % 9 == 0:
                row_str += "X"
            elif (r % 9 < 2) and (c % 12 < 3):
                row_str += "T"
            else:
                row_str += "."
        row_elem = ET.SubElement(data, "row")
        row_elem.text = row_str
    
    xml_path = Path("test_cmap_75x78.xml")
    tree = ET.ElementTree(root)
    tree.write(xml_path, encoding='utf-8', xml_declaration=True)
    return xml_path

if __name__ == '__main__':
    print("🔄 Creating test CMAP (75x78)...")
    cmap_path = create_test_cmap()
    print(f"✅ Test CMAP created: {cmap_path}")
    
    # Import from main app
    from Inking_Detection_1 import CMAPVisualizerWindow
    
    app = QtWidgets.QApplication(sys.argv)
    
    print("🔄 Launching visualization window...")
    viz = CMAPVisualizerWindow(str(cmap_path))
    viz.show()
    
    print("""
📊 ZOOM CONTROLS TEST:
  • Click 🔍+ button to ZOOM IN
  • Click 🔍− button to ZOOM OUT
  • Click 'Reset' to return to 100%
  • Click 'Fit' to auto-fit grid to window
  • Scroll mouse wheel to zoom while hovering over grid
  • Zoom percentage shown in toolbar
  • Large grid scrolls with scrollbars
    """)
    
    sys.exit(app.exec_())
