#!/usr/bin/env python3
"""
Prober Offset Threshold Display Examples

Shows how the real-time comparison format displays for different scenarios.
Run this to see practical examples of threshold behavior.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from prober_offset_detector import get_prober_offset_status_text


def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


def show_example(description, result):
    """Show an example with description and result."""
    status = get_prober_offset_status_text(result)
    print(f"\n{description}")
    print(f"→ {status}")


# ===================================================================
# SCENARIO 1: Normal Operation (Different Threshold Levels)
# ===================================================================

print_section("SCENARIO 1: Normal Operation (No Offset)")
print("Frame shows minor color variations on all margins (below threshold)")

# 5% threshold
show_example(
    "Threshold = 5%: Variation 2.1% and 1.5%",
    {
        'is_offset_x': False, 'is_offset_y': False,
        'left_color_var': 0.021, 'right_color_var': 0.018,
        'top_color_var': 0.015, 'bottom_color_var': 0.012,
        'left_dark': False, 'right_dark': False,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 0.05, 'y_threshold': 0.05,
    }
)

# 50% threshold (default)
show_example(
    "Threshold = 50%: Variation 30% and 25%",
    {
        'is_offset_x': False, 'is_offset_y': False,
        'left_color_var': 0.30, 'right_color_var': 0.28,
        'top_color_var': 0.25, 'bottom_color_var': 0.22,
        'left_dark': False, 'right_dark': False,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 0.50, 'y_threshold': 0.50,
    }
)

# ===================================================================
# SCENARIO 2: X-Axis Offset Detection
# ===================================================================

print_section("SCENARIO 2: X-Axis Offset (Left or Right Margin Black/Anomaly)")
print("Left margin shows color variation exceeding X-threshold")

show_example(
    "Left margin 6.2% exceeds 5.0% threshold",
    {
        'is_offset_x': True, 'is_offset_y': False,
        'left_color_var': 0.062, 'right_color_var': 0.018,
        'top_color_var': 0.015, 'bottom_color_var': 0.012,
        'left_dark': True, 'right_dark': False,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 0.05, 'y_threshold': 0.05,
    }
)

show_example(
    "Right margin 7.8% exceeds 5.0% threshold",
    {
        'is_offset_x': True, 'is_offset_y': False,
        'left_color_var': 0.025, 'right_color_var': 0.078,
        'top_color_var': 0.015, 'bottom_color_var': 0.012,
        'left_dark': False, 'right_dark': True,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 0.05, 'y_threshold': 0.05,
    }
)

# ===================================================================
# SCENARIO 3: Y-Axis Offset Detection
# ===================================================================

print_section("SCENARIO 3: Y-Axis Offset (Top or Bottom Margin Black/Anomaly)")
print("Top/bottom margin shows color variation exceeding Y-threshold")

show_example(
    "Top margin 11.5% exceeds 10.0% threshold",
    {
        'is_offset_x': False, 'is_offset_y': True,
        'left_color_var': 0.021, 'right_color_var': 0.018,
        'top_color_var': 0.115, 'bottom_color_var': 0.012,
        'left_dark': False, 'right_dark': False,
        'top_dark': True, 'bottom_dark': False,
        'x_threshold': 0.05, 'y_threshold': 0.10,
    }
)

show_example(
    "Bottom margin 12.3% exceeds 10.0% threshold",
    {
        'is_offset_x': False, 'is_offset_y': True,
        'left_color_var': 0.021, 'right_color_var': 0.018,
        'top_color_var': 0.015, 'bottom_color_var': 0.123,
        'left_dark': False, 'right_dark': False,
        'top_dark': False, 'bottom_dark': True,
        'x_threshold': 0.05, 'y_threshold': 0.10,
    }
)

# ===================================================================
# SCENARIO 4: Both X & Y Offset
# ===================================================================

print_section("SCENARIO 4: Both X & Y Offset (Prober Significantly Off)")
print("Multiple margins exceeding their respective thresholds")

show_example(
    "Left margin 6.2% > 5.0% (X-offset) + Top margin 11.5% > 10.0% (Y-offset)",
    {
        'is_offset_x': True, 'is_offset_y': True,
        'left_color_var': 0.062, 'right_color_var': 0.018,
        'top_color_var': 0.115, 'bottom_color_var': 0.012,
        'left_dark': True, 'right_dark': False,
        'top_dark': True, 'bottom_dark': False,
        'x_threshold': 0.05, 'y_threshold': 0.10,
    }
)

show_example(
    "Both left & right margins exceed X-threshold + both top & bottom exceed Y-threshold",
    {
        'is_offset_x': True, 'is_offset_y': True,
        'left_color_var': 0.062, 'right_color_var': 0.078,
        'top_color_var': 0.115, 'bottom_color_var': 0.123,
        'left_dark': True, 'right_dark': True,
        'top_dark': True, 'bottom_dark': True,
        'x_threshold': 0.05, 'y_threshold': 0.10,
    }
)

# ===================================================================
# SCENARIO 5: Extreme Sensitivity (Threshold = 0%)
# ===================================================================

print_section("SCENARIO 5: Maximum Sensitivity (Threshold = 0%)")
print("ANY color variation will trigger offset detection")

show_example(
    "Even tiny 0.1% variation exceeds 0% threshold → TRIGGERS!",
    {
        'is_offset_x': True, 'is_offset_y': False,
        'left_color_var': 0.001, 'right_color_var': 0.0,
        'top_color_var': 0.0, 'bottom_color_var': 0.0,
        'left_dark': True, 'right_dark': False,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 0.0, 'y_threshold': 0.5,
    }
)

# ===================================================================
# SCENARIO 6: Extreme Stability (Threshold = 100%)
# ===================================================================

print_section("SCENARIO 6: Maximum Stability (Threshold = 100%)")
print("Only extreme 100% variation will trigger - almost never happens")

show_example(
    "Even 99% variation < 100% threshold → NO trigger (stays NORMAL)",
    {
        'is_offset_x': False, 'is_offset_y': False,
        'left_color_var': 0.99, 'right_color_var': 0.80,
        'top_color_var': 0.70, 'bottom_color_var': 0.60,
        'left_dark': False, 'right_dark': False,
        'top_dark': False, 'bottom_dark': False,
        'x_threshold': 1.0, 'y_threshold': 1.0,
    }
)

# ===================================================================
# SUMMARY TABLE
# ===================================================================

print_section("THRESHOLD INTERPRETATION QUICK REFERENCE")

table_data = [
    ("Threshold", "Sensitivity", "Behavior", "Best For"),
    ("-" * 10, "-" * 12, "-" * 25, "-" * 20),
    ("0%", "Max", "ANY variation triggers", "Align checks"),
    ("5%", "Very High", "Tiny variations trigger", "Critical parts"),
    ("25%", "High", "Small variations trigger", "High precision"),
    ("50%", "Medium", "Moderate variations only", "Standard ops"),
    ("75%", "Low", "Only large variations", "Tolerance test"),
    ("100%", "Min", "Only extreme variations", "Stress test"),
]

for row in table_data:
    print(f"{row[0]:<12} {row[1]:<14} {row[2]:<27} {row[3]:<20}")

# ===================================================================
# FOOTER
# ===================================================================

print(f"\n{'='*70}")
print(f"  UNDERSTANDING THE DISPLAY SYMBOLS")
print(f"{'='*70}")
print("""
  < (Less Than)      = Variation is BELOW threshold → NO trigger
  > (Greater Than)   = Variation EXCEEDS threshold → TRIGGER ETX=5
  
  Margin Names:
  - L = Left margin    | R = Right margin
  - T = Top margin     | B = Bottom margin
  
  Colors:
  - ✅ Green = Normal (all margins below threshold)
  - ⚠️  Red  = Offset detected (at least one margin exceeds threshold)
  
  Actions:
  - On offset detection → Detection pauses
  - User sees popup warning
  - ETX=5 sent to Mapper.NET
  - User clicks Continue after cooldown (2 seconds)
""")

print(f"\n{'='*70}")
print(f"  ✅ All examples generated successfully!")
print(f"{'='*70}\n")
