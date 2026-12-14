import cv2
import numpy as np

# Create blank image
h, w = 600, 900
img = np.zeros((h, w, 3), dtype=np.uint8) + 40

# Example ref1 box (x1,y1,x2,y2)
ref1 = (220, 240, 520, 420)
(x1, y1, x2, y2) = map(int, ref1)

# Draw the box (blue)
color_box = (255, 128, 0)  # BGR-ish blue/orange for visibility
thick = 2
cv2.rectangle(img, (x1, y1), (x2, y2), color_box, thick, cv2.LINE_AA)

# Simulate violation label drawing logic (same as app)
violation_type = 'intersect'
color = (0, 0, 255)

parts = ["offset 62.3%"]
label = ", ".join(parts) if parts else violation_type

font = cv2.FONT_HERSHEY_SIMPLEX
font_scale = 0.6
thickness = 2
(text_w, text_h), baseline = cv2.getTextSize(label, font, font_scale, thickness)

pad_x = 6
pad_y = 4
# Use 70% of box height as margin so label is well above the box
margin_above = int(0.70 * (y2 - y1))

h_img, w_img = img.shape[:2]

# Primary: place ABOVE the ref box, centered horizontally
ty = y1 - margin_above
tx = x1 + (x2 - x1) / 2 - text_w / 2

rect_tl_x = int(max(tx - pad_x, 0))
rect_tl_y = int(max(ty - text_h - pad_y, 0))
rect_br_x = int(min(tx + text_w + pad_x, w_img - 1))
rect_br_y = int(min(ty + baseline + pad_y, h_img - 1))

# Draw background and text
cv2.rectangle(img, (rect_tl_x, rect_tl_y), (rect_br_x, rect_br_y), color, cv2.FILLED)
cv2.putText(img, label, (int(tx), int(ty)), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

# Save preview
out_path = 'ref1_label_preview.png'
cv2.imwrite(out_path, img)
print('Saved preview to', out_path)
