#!/usr/bin/env python3
"""
Clean up verbose terminal logs by converting INFO to DEBUG for emoji-prefixed messages.
Keep [COMMAND_RECEIVE] and [RESPONSE_SENT] as INFO for clarity.
"""

import os

file_path = os.path.abspath('Inking_Detection_1.py')

# Read file
with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
    content = f.read()

# All replacements: INFO -> DEBUG for verbose logs
replacements = [
    # Emoji prefixed INFO logs - these should be DEBUG
    ('logging.info(f"✅ HWND initialized: 0x{hwnd:08X} ({hwnd})")',
     'logging.debug(f"✅ HWND initialized: 0x{hwnd:08X} ({hwnd})")'),
    ('logging.info(f"✅ Clicked button on HWND=0x{hwnd:08X}")',
     'logging.debug(f"✅ Clicked button on HWND=0x{hwnd:08X}")'),
    ('logging.info(f"✅ Connection Server started on {self.host}:{self.port}")',
     'logging.debug(f"✅ Connection Server started on {self.host}:{self.port}")'),
    ('logging.info(f"✅ Server listening on {self.host}:{self.port}")',
     'logging.debug(f"✅ Server listening on {self.host}:{self.port}")'),
    ('logging.info(f"✅ Frame tested on-demand: {len(filtered_detections)} detections, violations={bool(any(violations.values()))}")',
     'logging.debug(f"✅ Frame tested on-demand: {len(filtered_detections)} detections, violations={bool(any(violations.values()))}")'),
    ('logging.info(f"✅ Saved {command_type} image ({subfolder_name}): {filename}")',
     'logging.debug(f"✅ Saved {command_type} image ({subfolder_name}): {filename}")'),
    ('logging.info(f"✅ Added thumbnail for {command_type} image: {thumbnail_label}")',
     'logging.debug(f"✅ Added thumbnail for {command_type} image: {thumbnail_label}")'),
    ('logging.info(f"✅ Violation image saved to active_die: {filename}")',
     'logging.debug(f"✅ Violation image saved to active_die: {filename}")'),
    ('logging.info("✅ ETX=0: START_WAFER ready after model load - all conditions satisfied")',
     'logging.debug("✅ ETX=0: START_WAFER ready after model load - all conditions satisfied")'),
    ('logging.info("✅ ETX=0: Reference box drawing completed, system ready")',
     'logging.debug("✅ ETX=0: Reference box drawing completed, system ready")'),
    ('logging.info("📋 Subsequent wafer session - checking if references already exist")',
     'logging.debug("📋 Subsequent wafer session - checking if references already exist")'),
    ('logging.info("✅ References already drawn - skipping dialog, reusing them")',
     'logging.debug("✅ References already drawn - skipping dialog, reusing them")'),
    ('logging.info(f"📋 Reference drawing dialog shown for WAFER_ID={wafer_id}")',
     'logging.debug(f"📋 Reference drawing dialog shown for WAFER_ID={wafer_id}")'),
    ('logging.info("✅ Reference drawing dialog closed - waiting for user to draw both boxes on video")',
     'logging.debug("✅ Reference drawing dialog closed - waiting for user to draw both boxes on video")'),
    ('logging.info("✅ Both references drawn on video - proceeding")',
     'logging.debug("✅ Both references drawn on video - proceeding")'),
    ('logging.info("✅ Using existing references - no need to redraw")',
     'logging.debug("✅ Using existing references - no need to redraw")'),
    ('logging.info("✅ Both references ready (newly drawn or reused) - ready for detection")',
     'logging.debug("✅ Both references ready (newly drawn or reused) - ready for detection")'),
    ('logging.info(f"✅ Model loaded and ETX checked: ETX={etx_after_load}")',
     'logging.debug(f"✅ Model loaded and ETX checked: ETX={etx_after_load}")'),
    ('logging.info(f"🔑 Stored ControlMap for INKDOT_DISTANCE: CMAP_NAME=\'{control_map_ret}\'")',
     'logging.debug(f"🔑 Stored ControlMap for INKDOT_DISTANCE: CMAP_NAME=\'{control_map_ret}\'")'),
    ('logging.info(f"✅ START_LOT: Updated UI - ControlMap={control_map_ret}, Device={device_name_ret}, Lot={lot_name_ret}")',
     'logging.debug(f"✅ START_LOT: Updated UI - ControlMap={control_map_ret}, Device={device_name_ret}, Lot={lot_name_ret}")'),
    ('logging.info(f"🆕 NEW WAFER DETECTED: prev={self.main_window._prev_wafer_id}, new={wafer_id_ret}")',
     'logging.debug(f"🆕 NEW WAFER DETECTED: prev={self.main_window._prev_wafer_id}, new={wafer_id_ret}")'),
    ('logging.info("🎨 STEP 1: UI update - updating wafer label")',
     'logging.debug("🎨 STEP 1: UI update - updating wafer label")'),
    ('logging.info(f"✅ UI updated - Wafer={wafer_id_ret}")',
     'logging.debug(f"✅ UI updated - Wafer={wafer_id_ret}")'),
    ('logging.info("📁 STEP 2: Folder creation - creating session folders")',
     'logging.debug("📁 STEP 2: Folder creation - creating session folders")'),
    ('logging.info("🔗 Simulating connection...")',
     'logging.debug("🔗 Simulating connection...")'),
    ('logging.info("✅ Connection: Ready for input")',
     'logging.debug("✅ Connection: Ready for input")'),
    ('logging.info(f"✅ Created wafer folder: {wafer_folder}")',
     'logging.debug(f"✅ Created wafer folder: {wafer_folder}")'),
    ('logging.info(f"✅ Created active_die folder: {active_die_folder}")',
     'logging.debug(f"✅ Created active_die folder: {active_die_folder}")'),
    ('logging.info(f"✅ Created non_active_die folder: {non_active_die_folder}")',
     'logging.debug(f"✅ Created non_active_die folder: {non_active_die_folder}")'),
    ('logging.info(f"✅ Created detection_state_log folder: {detection_state_folder}")',
     'logging.debug(f"✅ Created detection_state_log folder: {detection_state_folder}")'),
    ('logging.info(f"✅ Session initialized in wafer folder: {wafer_folder}")',
     'logging.debug(f"✅ Session initialized in wafer folder: {wafer_folder}")'),
    ('logging.info(f"✅ wafer.log created at: {wafer_log_path}")',
     'logging.debug(f"✅ wafer.log created at: {wafer_log_path}")'),
    ('logging.info("✅ Reference drawn - loading model now")',
     'logging.debug("✅ Reference drawn - loading model now")'),
    ('logging.info("✅ Model loaded and reference box set - detection ready")',
     'logging.debug("✅ Model loaded and reference box set - detection ready")'),
    ('logging.info("✅ Ref1 set - dialog flag reset")',
     'logging.debug("✅ Ref1 set - dialog flag reset")',
]

# Apply all replacements
count = 0
for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        count += 1

# Write back
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"✅ Cleanup completed! {count} verbose logs converted to DEBUG")
print(f"📝 File: {file_path}")
print("\nTerminal will now only show:")
print("  - [COMMAND_RECEIVE] - Commands received from Mapper.NET")
print("  - [RESPONSE_SENT] - Responses sent back")
print("  - [COMMAND_SEQUENCE] - Command sequence markers")

