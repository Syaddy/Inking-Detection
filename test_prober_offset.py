#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Test script for Prober Offset Detector

This script tests the prober offset detection logic with synthetic frames.
"""

import cv2
import numpy as np
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

import prober_offset_detector


def create_normal_frame(width=854, height=480):
    """Create a normal white frame with no anomalies."""
    return np.ones((height, width, 3), dtype=np.uint8) * 255


def create_x_offset_frame(width=854, height=480):
    """Create a frame with X-axis offset (dark margins on BOTH left and right)."""
    frame = np.ones((height, width, 3), dtype=np.uint8) * 255
    # Dark (black) margins on BOTH left and right
    frame[:, :30] = 50   # Left margin dark
    frame[:, -30:] = 50  # Right margin dark
    return frame


def create_y_offset_frame(width=854, height=480):
    """Create a frame with Y-axis offset (dark margins on BOTH top and bottom)."""
    frame = np.ones((height, width, 3), dtype=np.uint8) * 255
    # Dark margins on BOTH top and bottom
    frame[:30, :] = 50   # Top margin dark
    frame[-30:, :] = 50  # Bottom margin dark
    return frame


def create_asymmetric_frame(width=854, height=480):
    """Create a frame with asymmetric anomaly (only on right, NOT left)."""
    frame = np.ones((height, width, 3), dtype=np.uint8) * 255
    # Only right margin is dark, left is normal
    frame[:, -30:] = 50  # Right margin only
    return frame


def test_offset_detection():
    """Test the prober offset detection logic."""
    
    print("=" * 60)
    print("Prober Offset Detector - Test Suite")
    print("=" * 60)
    
    # Test 1: Normal frame (no offset)
    print("\n[Test 1] Normal white frame (no anomalies)")
    normal = create_normal_frame()
    result = prober_offset_detector.check_prober_offset(normal)
    status = prober_offset_detector.get_prober_offset_status_text(result)
    print(f"  Result: {status}")
    print(f"  X-Offset: {result['is_offset_x']}, Y-Offset: {result['is_offset_y']}")
    assert not result['is_offset_x'] and not result['is_offset_y'], "Normal frame should not detect offset!"
    print("  ✅ PASS")
    
    # Test 2: X-axis offset (dark on BOTH left and right)
    print("\n[Test 2] X-axis offset (dark margins on BOTH left & right)")
    x_offset = create_x_offset_frame()
    result = prober_offset_detector.check_prober_offset(x_offset)
    status = prober_offset_detector.get_prober_offset_status_text(result)
    print(f"  Result: {status}")
    print(f"  X-Offset: {result['is_offset_x']}, Y-Offset: {result['is_offset_y']}")
    print(f"  Left dark: {result['left_dark']}, Right dark: {result['right_dark']}")
    assert result['is_offset_x'], "Should detect X-axis offset (both left and right dark)!"
    assert not result['is_offset_y'], "Should NOT detect Y-axis offset!"
    print("  ✅ PASS")
    
    # Test 3: Y-axis offset (dark on BOTH top and bottom)
    print("\n[Test 3] Y-axis offset (dark margins on BOTH top & bottom)")
    y_offset = create_y_offset_frame()
    result = prober_offset_detector.check_prober_offset(y_offset)
    status = prober_offset_detector.get_prober_offset_status_text(result)
    print(f"  Result: {status}")
    print(f"  X-Offset: {result['is_offset_x']}, Y-Offset: {result['is_offset_y']}")
    print(f"  Top dark: {result['top_dark']}, Bottom dark: {result['bottom_dark']}")
    assert result['is_offset_y'], "Should detect Y-axis offset (both top and bottom dark)!"
    assert not result['is_offset_x'], "Should NOT detect X-axis offset!"
    print("  ✅ PASS")
    
    # Test 4: Asymmetric anomaly (only right, NOT left) - should NOT trigger offset
    print("\n[Test 4] Asymmetric anomaly (dark on RIGHT only, not left)")
    asymmetric = create_asymmetric_frame()
    result = prober_offset_detector.check_prober_offset(asymmetric)
    status = prober_offset_detector.get_prober_offset_status_text(result)
    print(f"  Result: {status}")
    print(f"  X-Offset: {result['is_offset_x']}, Y-Offset: {result['is_offset_y']}")
    print(f"  Left dark: {result['left_dark']}, Right dark: {result['right_dark']}")
    assert not result['is_offset_x'], "Should NOT detect X-axis offset (only one side dark)!"
    assert not result['is_offset_y'], "Should NOT detect Y-axis offset!"
    print("  ✅ PASS")
    
    print("\n" + "=" * 60)
    print("All tests passed! ✅")
    print("=" * 60)


if __name__ == '__main__':
    try:
        test_offset_detection()
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
