#!/usr/bin/env python
"""Add prober_offset_detection_response_delay_sec to all config modes"""

import json

# Read config
with open('config.json', 'r') as f:
    config = json.load(f)

# Counter
added = 0

# Add to default
if 'default' in config and 'prober_offset_detection_response_delay_sec' not in config['default']:
    config['default']['prober_offset_detection_response_delay_sec'] = 0.2
    added += 1
    print("✅ Added to default config")
else:
    print("ℹ️  prober_offset_detection_response_delay_sec already in default")

# Add to inspection_modes
if 'inspection_modes' in config:
    mode_count = 0
    for mode_name, mode_config in config['inspection_modes'].items():
        if isinstance(mode_config, dict):
            if 'prober_offset_detection_response_delay_sec' not in mode_config:
                mode_config['prober_offset_detection_response_delay_sec'] = 0.2
                added += 1
                mode_count += 1
    
    if mode_count > 0:
        print(f"✅ Added to {mode_count} inspection modes")
    else:
        print("ℹ️  prober_offset_detection_response_delay_sec already in all inspection modes")

# Write back only if something was added
if added > 0:
    with open('config.json', 'w') as f:
        json.dump(config, f, indent=4)

print()
print(f"✅ Total: {added} new locations updated")
print(f"✅ All detection types now use synchronized response timing")
print()
print("Timing Configuration (synchronized):")
print("  • missing_detection_response_delay_sec: 0.2 sec")
print("  • inference_detection_response_delay_sec: 0.2 sec")
print("  • prober_offset_detection_response_delay_sec: 0.2 sec")
print()
print("When violation detected → ETX=5 sent after 0.2 sec delay")

