# -*- coding: utf-8 -*-
"""
Prober Offset Detection Module

Detects when camera image has prober offset anomalies:
- X-axis offset: Black/anomalies on BOTH left AND right margins (symmetric)
- Y-axis offset: Black/anomalies on BOTH top AND bottom margins (symmetric)
- NOT offset: Anomalies on only ONE side (asymmetric)

If offset detected on either axis, detection should STOP.
"""

import cv2
import numpy as np
import logging


def check_prober_offset(frame, margin_width=20, color_variance_threshold=0.15,
                        dark_intensity_threshold=100,
                        x_variation_threshold_pct=50.0,
                        y_variation_threshold_pct=50.0):
    """
    Detect random color variation along the X or Y axis of the frame.

    X-axis offset: left OR right margin has color variation at or above
    the X threshold.
    Y-axis offset: top OR bottom margin has color variation at or above
    the Y threshold.

    Threshold percentage is deliberately direct:
    - 0%: any detected variation is enough
    - 100%: only maximum variation is enough
    """
    if frame is None:
        return {
            'is_offset_x': False, 'is_offset_y': False,
            'left_dark': False, 'right_dark': False,
            'top_dark': False, 'bottom_dark': False,
            'left_color_var': 0.0, 'right_color_var': 0.0,
            'top_color_var': 0.0, 'bottom_color_var': 0.0,
        }

    h, w = frame.shape[:2]
    margin_width = max(1, int(margin_width))

    if h < margin_width * 2 or w < margin_width * 2:
        logging.warning(f"Frame too small for prober offset check: {w}x{h}")
        return {
            'is_offset_x': False, 'is_offset_y': False,
            'left_dark': False, 'right_dark': False,
            'top_dark': False, 'bottom_dark': False,
            'left_color_var': 0.0, 'right_color_var': 0.0,
            'top_color_var': 0.0, 'bottom_color_var': 0.0,
        }

    try:
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    except Exception as e:
        logging.warning(f"Failed to convert frame to LAB: {e}")
        return {
            'is_offset_x': False, 'is_offset_y': False,
            'left_dark': False, 'right_dark': False,
            'top_dark': False, 'bottom_dark': False,
            'left_color_var': 0.0, 'right_color_var': 0.0,
            'top_color_var': 0.0, 'bottom_color_var': 0.0,
        }

    x_threshold = _clamp_variation_threshold(x_variation_threshold_pct)
    y_threshold = _clamp_variation_threshold(y_variation_threshold_pct)

    left_margin = lab[:, :margin_width, :]
    right_margin = lab[:, -margin_width:, :]
    top_margin = lab[:margin_width, :, :]
    bottom_margin = lab[-margin_width:, :, :]

    left_analysis = _analyze_color_variation(left_margin)
    right_analysis = _analyze_color_variation(right_margin)
    top_analysis = _analyze_color_variation(top_margin)
    bottom_analysis = _analyze_color_variation(bottom_margin)

    left_var = left_analysis['color_variance']
    right_var = right_analysis['color_variance']
    top_var = top_analysis['color_variance']
    bottom_var = bottom_analysis['color_variance']

    is_offset_x = (left_var > x_threshold) or (right_var > x_threshold)
    is_offset_y = (top_var > y_threshold) or (bottom_var > y_threshold)

    # Calculate max variations for display (convert to percentage 0-100)
    x_variation_pct = max(left_var, right_var) * 100.0
    y_variation_pct = max(top_var, bottom_var) * 100.0

    return {
        'is_offset_x': is_offset_x,
        'is_offset_y': is_offset_y,
        'left_dark': left_var > x_threshold,
        'right_dark': right_var > x_threshold,
        'top_dark': top_var > y_threshold,
        'bottom_dark': bottom_var > y_threshold,
        'left_color_var': left_var,
        'right_color_var': right_var,
        'top_color_var': top_var,
        'bottom_color_var': bottom_var,
        'x_threshold': x_threshold,
        'y_threshold': y_threshold,
        'x_variation_pct': x_variation_pct,
        'y_variation_pct': y_variation_pct,
    }


def _clamp_variation_threshold(threshold_pct):
    try:
        pct = float(threshold_pct)
    except (TypeError, ValueError):
        pct = 50.0
    pct = max(0.0, min(100.0, pct))
    return pct / 100.0


def _analyze_color_variation(margin_lab):
    if margin_lab is None or margin_lab.size == 0:
        return {'color_variance': 0.0}

    a_channel = margin_lab[:, :, 1].astype(np.float32)
    b_channel = margin_lab[:, :, 2].astype(np.float32)

    # Combine channel spread and use its normalized standard deviation.
    color_std = np.sqrt(a_channel.var() + b_channel.var())
    color_variance = min(1.0, color_std / 127.0)
    return {'color_variance': float(color_variance)}


def get_prober_offset_status_text(offset_result):
    """
    Convert offset detection result to human-readable status text with real-time comparison.
    
    Shows variation percentage vs threshold with comparison symbols for clarity.
    
    Args:
        offset_result: Result dict from check_prober_offset() with keys:
            - is_offset_x, is_offset_y: Detection flags
            - left_color_var, right_color_var, top_color_var, bottom_color_var: Variation (0-1 scale)
            - x_threshold, y_threshold: Thresholds (0-1 scale)
    
    Returns:
        str: Status text with comparison format
        Examples:
            "✅ Normal (L:2.1% < 5.0%)"
            "⚠️ X-Axis Offset (R:5.8% > 5.0%)"
            "⚠️ XY-Offset (L:6.2% > 5.0%, T:8.5% > 10.0%)"
    """
    # Convert 0-1 scale to percentage
    left_pct = offset_result.get('left_color_var', 0.0) * 100.0
    right_pct = offset_result.get('right_color_var', 0.0) * 100.0
    top_pct = offset_result.get('top_color_var', 0.0) * 100.0
    bottom_pct = offset_result.get('bottom_color_var', 0.0) * 100.0
    
    x_threshold_pct = offset_result.get('x_threshold', 0.5) * 100.0
    y_threshold_pct = offset_result.get('y_threshold', 0.5) * 100.0
    
    is_offset_x = offset_result.get('is_offset_x', False)
    is_offset_y = offset_result.get('is_offset_y', False)
    
    # Build comparison strings
    def compare_format(var_pct, threshold_pct, margin_name):
        """Create comparison format: '5.8% > 5.0%' or '2.1% < 5.0%'"""
        symbol = '>' if var_pct >= threshold_pct else '<'
        return f"{margin_name}:{var_pct:.1f}% {symbol} {threshold_pct:.1f}%"
    
    # Determine which margins triggered
    details = []
    
    if is_offset_x:
        # Show which side(s) triggered X-axis offset
        if offset_result.get('left_dark', False):
            details.append(compare_format(left_pct, x_threshold_pct, 'L'))
        if offset_result.get('right_dark', False):
            details.append(compare_format(right_pct, x_threshold_pct, 'R'))
        # If both are below threshold but one triggered, show the one that triggered
        if not details and left_pct >= x_threshold_pct:
            details.append(compare_format(left_pct, x_threshold_pct, 'L'))
        elif not details and right_pct >= x_threshold_pct:
            details.append(compare_format(right_pct, x_threshold_pct, 'R'))
    
    if is_offset_y:
        # Show which side(s) triggered Y-axis offset
        if offset_result.get('top_dark', False):
            details.append(compare_format(top_pct, y_threshold_pct, 'T'))
        if offset_result.get('bottom_dark', False):
            details.append(compare_format(bottom_pct, y_threshold_pct, 'B'))
        # If both are below threshold but one triggered, show the one that triggered
        if not details and top_pct >= y_threshold_pct:
            details.append(compare_format(top_pct, y_threshold_pct, 'T'))
        elif not details and bottom_pct >= y_threshold_pct:
            details.append(compare_format(bottom_pct, y_threshold_pct, 'B'))
    
    # Build status message
    if is_offset_x and is_offset_y:
        detail_str = ", ".join(details) if details else f"X: L:{left_pct:.1f}% > {x_threshold_pct:.1f}%, Y: T:{top_pct:.1f}% > {y_threshold_pct:.1f}%"
        return f"⚠️ XY-Offset ({detail_str})"
    elif is_offset_x:
        detail_str = ", ".join(details) if details else f"{compare_format(max(left_pct, right_pct), x_threshold_pct, 'X')}"
        return f"⚠️ X-Axis Offset ({detail_str})"
    elif is_offset_y:
        detail_str = ", ".join(details) if details else f"{compare_format(max(top_pct, bottom_pct), y_threshold_pct, 'Y')}"
        return f"⚠️ Y-Axis Offset ({detail_str})"
    else:
        # Normal - show all margins are below threshold
        max_x = max(left_pct, right_pct)
        max_y = max(top_pct, bottom_pct)
        return f"✅ Normal (X:{max_x:.1f}% < {x_threshold_pct:.1f}%, Y:{max_y:.1f}% < {y_threshold_pct:.1f}%)"
