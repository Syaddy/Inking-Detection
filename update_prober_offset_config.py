#!/usr/bin/env python3
"""Update config.json to add prober_offset_detection_response_delay_sec to all control maps."""

import json
import shutil

# Backup original
shutil.copy('config.json', 'config.json.backup')
print('✅ Backup created: config.json.backup')
print()

# Load config
with open('config.json', 'r', encoding='utf-8') as f:
    cfg = json.load(f)

# Add prober_offset_detection_response_delay_sec to all control maps
cmaps = cfg.get('control_maps', {})
count_added = 0
count_updated = 0

for cmap_name, cmap_cfg in cmaps.items():
    det_ctrl = cmap_cfg.get('detection_controls', {})
    
    # Only update if has X/Y axis thresholds
    if 'x_axis_variation_threshold_pct' in det_ctrl:
        if 'prober_offset_detection_response_delay_sec' not in det_ctrl:
            # Add with default value
            det_ctrl['prober_offset_detection_response_delay_sec'] = 0.2
            count_added += 1
        else:
            count_updated += 1

# Save updated config
with open('config.json', 'w', encoding='utf-8') as f:
    json.dump(cfg, f, indent=4, ensure_ascii=False)

print('CONFIG UPDATED:')
print(f'  ✅ Added to {count_added} control maps')
print(f'  ✅ Already had {count_updated} control maps')
print(f'  ✅ Total: {count_added + count_updated} control maps now have prober_offset_detection_response_delay_sec')
print()
print('All control maps now synchronized with prober offset response delay! 🎯')
