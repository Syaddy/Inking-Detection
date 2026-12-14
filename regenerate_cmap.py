import argparse
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_NETWORK_BASE = r"\\myse01ws2016\Setup_CM"
DEFAULT_OUTPUT_ROOT = Path("C:/Users/Public/Public Desktop")
DEFAULT_MARKING_CHAR = "X"

def get_desktop_root() -> Path:
    """Return the local desktop folder, preferring the public desktop if available."""
    public_desktop = Path("C:/Users/Public/Public Desktop")
    if public_desktop.exists():
        return public_desktop

    desktop = Path.home() / "Desktop"
    if desktop.exists() and "OneDrive" not in str(desktop):
        return desktop

    onedrive_base = os.environ.get("OneDrive")
    if onedrive_base:
        one_drive_desktop = Path(onedrive_base) / "Desktop"
        if one_drive_desktop.exists():
            return one_drive_desktop

    common_candidates = [
        Path.home() / "OneDrive - onsemi" / "Desktop",
        Path.home() / "OneDrive" / "Desktop",
        Path.home() / "OneDrive - onsemi",
        Path.home() / "OneDrive",
    ]
    for candidate in common_candidates:
        if candidate.exists():
            return candidate

    return desktop


def replace_existing_marks_with_T(text: str, marking_char: str) -> str:
    if not text:
        return text
    return text.replace(marking_char, "T")


def apply_mark_pattern(
    text: str,
    x_gap: int,
    start_index_1based: int,
    original_positions: set[int],
    marking_char: str,
) -> str:
    if not text:
        return text

    chars = list(text)

    # Convert 1-based start index to 0-based position
    if start_index_1based < 1:
        start_index_1based = 1

    i = start_index_1based - 1
    step = x_gap + 1

    while i < len(chars):
        block_start = i
        block_end = min(len(chars), i + x_gap)
        if any(idx in original_positions for idx in range(block_start, block_end)):
            chars[i] = marking_char
        else:
            chars[i] = '.'
        i += step

    return "".join(chars)


def parse_wxh(value: str) -> tuple[int, int]:
    if not value:
        raise ValueError("WXH value is required.")
    normalized = value.replace("x", "X").strip()
    if "X" not in normalized:
        raise ValueError("WXH must be provided as WIDTHxHEIGHT, for example 12x9.")
    width_str, height_str = normalized.split("X", 1)
    return int(width_str), int(height_str)


def rewrite_cmap_rows(input_path: str | Path, output_path: str | Path, row_transform) -> Path:
    """Rewrite a cmap XML by transforming each <row> text."""
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input cmap.xml not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(input_path)
    root = tree.getroot()

    data = root.find(".//data")
    if data is None:
        raise ValueError("No <data> element found in input cmap.xml.")

    rows = data.findall("row")
    if not rows:
        raise ValueError("No <row> elements found in input cmap.xml.")

    for row_index, row_elem in enumerate(rows):
        row_elem.text = row_transform(row_index, row_elem.text or "")

    tree.write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def generate_cmap(
    input_path: str | Path,
    output_path: str | Path,
    width: int,
    height: int,
    start_index: int = 1,
    marking_char: str = DEFAULT_MARKING_CHAR,
) -> Path:
    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input cmap.xml not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(input_path)
    root = tree.getroot()

    data = root.find(".//data")
    if data is None:
        raise ValueError("No <data> element found in input cmap.xml.")

    rows = data.findall("row")
    
    # Check if 1x1 configuration
    if width == 1 and height == 1:
        # Keep original 1x1 logic: simple per-row character-wise replacement
        for row_elem in rows:
            txt = row_elem.text or ""
            new_txt = []
            for ch in txt:
                if ch == 'T' or ch == '0':
                    new_txt.append(marking_char)
                else:
                    new_txt.append(ch)
            row_elem.text = "".join(new_txt)
    else:
        # For non-1x1 WXH, first convert any existing marking char (e.g. 'X')
        # to 'T' so that the adjacency expansion (2/3 refs) uses those as seeds.
        for row_elem in rows:
            row_elem.text = replace_existing_marks_with_T(row_elem.text or "", marking_char)

        # Perform 2D adjacency replacement on the input map so counts with 2 or 3
        # refs will grow T regions.
        matrix = [list(row_elem.text or "") for row_elem in rows]
        num_rows = len(matrix)
        new_matrix = [row.copy() for row in matrix]

        for r, row in enumerate(matrix):
            row_len = len(row)
            for i, ch in enumerate(row):
                if ch not in ('X', '0', '.'):
                    continue

                left_is_t = i > 0 and row[i - 1] == 'T'
                right_is_t = i < row_len - 1 and row[i + 1] == 'T'
                up_is_t = r > 0 and i < len(matrix[r - 1]) and matrix[r - 1][i] == 'T'
                down_is_t = r < num_rows - 1 and i < len(matrix[r + 1]) and matrix[r + 1][i] == 'T'

                if ch == '.':
                    if left_is_t and right_is_t and up_is_t and down_is_t:
                        new_matrix[r][i] = 'T'
                else:
                    if left_is_t or right_is_t:
                        new_matrix[r][i] = 'T'

        for row_elem, new_row in zip(rows, new_matrix):
            row_elem.text = "".join(new_row)

        # After adjacency expansion to 'T', apply stride-based placement of the
        # marking character (e.g. 'X') across the first row of each height-block.
        # For a height H, only rows 1, 1+H, 1+2H, ... receive the X replacements.
        # Before placing X, check if each region (width x height block) contains
        # at least one 'T'. Only keep X if T exists; otherwise replace with '.'.
        if width >= 1 and height >= 1:
            for r, row_elem in enumerate(rows):
                # Only apply X placement on the first row of each height block
                if (r % int(height)) != 0:
                    continue

                txt = row_elem.text or ""
                chars = list(txt)
                idx = max(1, int(start_index)) - 1
                step = int(width)
                while idx < len(chars):
                    # Check if the region starting at column idx has at least one 'T'
                    region_has_t = False
                    for region_r in range(r, min(r + int(height), num_rows)):
                        for region_c in range(idx, min(idx + int(width), len(new_matrix[region_r]))):
                            if new_matrix[region_r][region_c] == 'T':
                                region_has_t = True
                                break
                        if region_has_t:
                            break

                    # Keep X if region has T, otherwise mark as '.'
                    if region_has_t:
                        chars[idx] = marking_char
                    else:
                        chars[idx] = '.'
                    idx += step
                row_elem.text = "".join(chars)

    tree.write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Regenerate a cmap.xml file for IDC using the network source file and WXH from UI. "
            "Control Map should be the current Control Map value shown in the app UI. "
            "The generated output is written to C:/Users/Public/Public Desktop/<Control Map>/cmap.xml unless --output-dir is provided."
        )
    )
    parser.add_argument(
        "--control-map",
        "-c",
        dest="control_map",
        help="Control Map folder name from the UI state.",
    )
    parser.add_argument(
        "--wxh",
        dest="wxh",
        help="WXH value from the app after drawing the 3 refs, e.g. 12x9.",
    )
    parser.add_argument(
        "--width",
        "-w",
        type=int,
        help="Width count from the IDC WXH label.",
    )
    parser.add_argument(
        "--height",
        "-h",
        type=int,
        help="Height count from the IDC WXH label.",
    )
    parser.add_argument(
        "--input-file",
        "-i",
        dest="input_file",
        help="Optional override input XML file path instead of network source.",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        dest="output_dir",
        help="Optional output directory root instead of Desktop.",
    )
    parser.add_argument(
        "--start-index",
        "-s",
        dest="start_index",
        type=int,
        default=1,
        help="1-based start position for X placement in each processed row.",
    )
    parser.add_argument(
        "--marking-char",
        dest="marking_char",
        default=DEFAULT_MARKING_CHAR,
        help="Character used for selected placements, default is X.",
    )
    return parser.parse_args()


def get_input_file(control_map: str | None, input_file: str | None) -> Path:
    if input_file:
        return Path(input_file)
    if not control_map:
        raise ValueError("Control Map name is required when no input file override is provided.")
    return Path(DEFAULT_NETWORK_BASE) / control_map / "cmap.xml"


def get_output_file(control_map: str, output_dir: str | None) -> Path:
    if output_dir:
        root = Path(output_dir).expanduser()
    else:
        root = get_desktop_root()
    return root / control_map / "cmap.xml"


def main() -> int:
    args = parse_args()

    if args.wxh:
        width, height = parse_wxh(args.wxh)
    else:
        width = args.width
        height = args.height

    if width is None or height is None:
        print(
            "ERROR: WXH width and height must be provided. "
            "Draw the 3 IDC refs first in the app, then use the displayed WXH value."
        )
        return 1

    if not args.control_map and not args.input_file:
        print("ERROR: Control Map name is required unless you also provide --input-file.")
        return 1

    x_gap = width
    y_gap = height

    try:
        input_path = get_input_file(args.control_map, args.input_file)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    output_path = get_output_file(args.control_map or input_path.parent.name, args.output_dir)

    try:
        generated_path = generate_cmap(
            input_path=input_path,
            output_path=output_path,
            width=x_gap,
            height=y_gap,
            start_index=args.start_index,
            marking_char=args.marking_char,
        )
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 1

    print(f"Using input file: {input_path}")
    print(f"Writing output file to: {generated_path}")
    print(f"Desktop root: {generated_path.parent.parent}")
    print(f"Done. Output written to {generated_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
