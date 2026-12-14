import os
import cv2
import numpy as np
from Inking_Detection_1 import normalize_class

# Create white image
img = np.ones((300, 400, 3), dtype=np.uint8) * 255

# Sample detections: (class, confidence, area_pct, (x1,y1,x2,y2))
detections = [
    ('inkdot', 0.85, 0.1, (50, 50, 120, 120)),
    ('shape', 0.92, 0.05, (200, 80, 260, 140)),
    ('junk', 0.6, 0.02, (10, 10, 30, 30)),
]

for idx, det in enumerate(detections):
    if not det or len(det) < 4:
        continue
    _cls, _conf, _area, box = det[0], det[1], det[2], det[3]
    ncls = normalize_class(_cls)
    if ncls not in ("shape", "ink_dot"):
        print(f"Skipping {ncls}")
        continue

    box_color = (255, 0, 255) if ncls == "shape" else (0, 255, 0)

    x1, y1, x2, y2 = map(int, box)
    h_img, w_img = img.shape[:2]

    # Clamp
    x1 = max(0, min(w_img - 1, x1))
    x2 = max(0, min(w_img - 1, x2))
    y1 = max(0, min(h_img - 1, y1))
    y2 = max(0, min(h_img - 1, y2))

    if x2 <= x1 or y2 <= y1:
        print(f"Invalid coords for det {idx}")
        continue

    cv2.rectangle(img, (x1, y1), (x2, y2), box_color, 2)

    label = f"{ncls} {int(_conf*100)}%"
    (lw, lh), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    label_y = max(15, y1 - 5)
    label_x = max(3, x1)
    cv2.rectangle(img, (label_x - 2, label_y - lh - 2), (label_x + lw + 2, label_y + 2), box_color, -1)
    cv2.putText(img, label, (label_x, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)

out = os.path.join(os.path.dirname(__file__), 'test_draw_output.png')
cv2.imwrite(out, img)
print('Wrote', out)
