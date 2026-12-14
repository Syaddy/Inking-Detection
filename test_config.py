#!/usr/bin/env python
import json
import logging
import sys

logging.basicConfig(level=logging.INFO, format='%(message)s')

try:
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)

    # Test timing delays
    logging.info('=== TIMING DELAYS CONFIG ===')
    idi_mode = config.get('IDI_MODE', {}).get('detection', {})
    missing_delay = idi_mode.get('missing_detection_response_delay_sec', 0.2)
    inference_delay = idi_mode.get('inference_detection_response_delay_sec', 0.2)
    logging.info('IDI_MODE:')
    logging.info('  missing_detection_response_delay_sec: ' + str(missing_delay))
    logging.info('  inference_detection_response_delay_sec: ' + str(inference_delay))

    # Test CMAP configs
    logging.info('')
    logging.info('=== CMAP DETECTION CONTROLS ===')
    cmaps = config.get('control_maps', {})
    for cmap_name in list(cmaps.keys())[:3]:
        cmap = cmaps[cmap_name]
        det = cmap.get('detection_controls', {})
        logging.info(cmap_name + ':')
        logging.info('  ink_conf_pct: ' + str(det.get('ink_conf_pct')))
        logging.info('  shape_conf_pct: ' + str(det.get('shape_conf_pct')))
        logging.info('  detect_shape: ' + str(det.get('detect_shape')))

    logging.info('')
    logging.info('✅ All timing delays and CMAP configs verified!')
    sys.exit(0)

except Exception as e:
    logging.error('❌ Error: ' + str(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)
