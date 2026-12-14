#!/usr/bin/env python3
"""
Generate a PNG visualization showing how greyscale intensity labels will appear on detections.
"""
import cv2
import numpy as np
import os

def create_visualization():
    # Create a mock video frame (gray background simulating a PCB/wafer)
    frame = np.ones((480, 640, 3), dtype=np.uint8) * 180
    
    # Add some texture to make it look more realistic
    noise = np.random.randint(150, 200, (480, 640, 3), dtype=np.uint8)
    frame = cv2.addWeighted(frame, 0.7, noise, 0.3, 0)
    
    # Define colors (BGR)
    COLOR_REF = (0, 255, 255)      # Yellow for ref box
    COLOR_INK = (0, 255, 0)        # Green for ink dot
    COLOR_SHAPE = (0, 255, 0)      # Green for shape
    COLOR_MISSING = (0, 0, 255)    # Red for missing text
    
    # Draw Ref Box (yellow) at center
    ref_x1, ref_y1 = 100, 80
    ref_x2, ref_y2 = 500, 380
    cv2.rectangle(frame, (ref_x1, ref_y1), (ref_x2, ref_y2), COLOR_REF, 2)
    cv2.putText(frame, "{65%-90%}", (ref_x1, max(ref_y1 - 10, 20)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_REF, 1)
    
    # Draw Ink Dot detection (inside ref box)
    ink_x1, ink_y1 = 150, 150
    ink_x2, ink_y2 = 200, 200
    cv2.rectangle(frame, (ink_x1, ink_y1), (ink_x2, ink_y2), COLOR_INK, 2)
    cv2.putText(frame, "{75%-85%}", (ink_x1, max(ink_y1 - 10, 20)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, COLOR_INK, 1)
    cv2.putText(frame, "INK DOT", (ink_x1 + 10, ink_y1 + 25), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COLOR_INK, 1)
    
    # Draw Shape detection (inside ref box)
    shape_x1, shape_y1 = 350, 200
    shape_x2, shape_y2 = 420, 270
    cv2.rectangle(frame, (shape_x1, shape_y1), (shape_x2, shape_y2), COLOR_SHAPE, 2)
    cv2.putText(frame, "{70%-88%}", (shape_x1, max(shape_y1 - 10, 20)), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, COLOR_SHAPE, 1)
    cv2.putText(frame, "SHAPE", (shape_x1 + 10, shape_y1 + 35), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.35, COLOR_SHAPE, 1)
    
    # Draw Missing Detection Indicator
    missing_label = "-> (missing, 45.2%, {68%-82%})"
    cv2.putText(frame, missing_label, (ref_x1, ref_y1 - 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_MISSING, 2)
    
    # Add title
    cv2.putText(frame, "Greyscale Intensity Visualization", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # Add legend
    legend_y = 420
    cv2.putText(frame, "Legend: {min%-max%} = Greyscale Intensity Range", (10, legend_y), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    cv2.putText(frame, "0% = White (light), 100% = Black (dark)", (10, legend_y + 25), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    
    # Save the image
    output_path = os.path.join(os.path.dirname(__file__), "visualization.png")
    cv2.imwrite(output_path, frame)
    print(f"✅ Visualization saved to: {output_path}")
    print(f"   Size: {frame.shape[1]}x{frame.shape[0]} pixels")
    
    return output_path

if __name__ == "__main__":
    create_visualization()
