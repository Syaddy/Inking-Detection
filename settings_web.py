import json
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

_DEFAULT_SITE_PORT = 8765
_SERVER_STATE = {"httpd": None, "url": None, "config_path": None}


def _normalize_scalar(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.lower() in {"true", "false"}:
            return stripped.lower() == "true"
        if stripped == "":
            return ""
        try:
            if "." in stripped or "e" in stripped.lower():
                return float(stripped)
            return int(stripped)
        except ValueError:
            return stripped
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, list):
        return [_normalize_scalar(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _normalize_scalar(val) for key, val in value.items()}
    return value


def merge_settings_state(current: dict, refreshed: dict) -> dict:
    """Keep the server/refreshed config authoritative while preserving newly-created mask sets."""
    current_default = current.get("default", {}) if isinstance(current.get("default"), dict) else {}
    refreshed_default = refreshed.get("default", {}) if isinstance(refreshed.get("default"), dict) else {}
    merged_default = {**current_default, **refreshed_default}

    current_maps = current.get("control_maps", {}) if isinstance(current.get("control_maps"), dict) else {}
    refreshed_maps = refreshed.get("control_maps", {}) if isinstance(refreshed.get("control_maps"), dict) else {}
    merged_maps = {}
    for name in sorted(set(refreshed_maps) | set(current_maps), key=lambda value: str(value).lower()):
        if name not in refreshed_maps:
            merged_maps[name] = current_maps[name]
            continue
        if name not in current_maps:
            merged_maps[name] = refreshed_maps[name]
            continue

        refreshed_entry = refreshed_maps[name]
        current_entry = current_maps[name]
        if isinstance(refreshed_entry, dict) and isinstance(current_entry, dict):
            merged_entry = {**current_entry, **refreshed_entry}
            refreshed_controls = refreshed_entry.get("detection_controls", {}) if isinstance(refreshed_entry.get("detection_controls"), dict) else {}
            current_controls = current_entry.get("detection_controls", {}) if isinstance(current_entry.get("detection_controls"), dict) else {}
            if isinstance(refreshed_controls, dict) or isinstance(current_controls, dict):
                merged_entry["detection_controls"] = {**current_controls, **refreshed_controls}
            merged_maps[name] = merged_entry
        else:
            merged_maps[name] = refreshed_entry

    return {"default": merged_default, "control_maps": merged_maps}


def build_settings_payload(config: dict) -> dict:
    payload = {"default": {}, "control_maps": {}, "session_active": False, "active_control_map_name": ""}
    default_cfg = config.get("default", {}) if isinstance(config.get("default"), dict) else {}
    payload["default"] = {key: _normalize_scalar(value) for key, value in default_cfg.items()}

    active_map_name = str(config.get("active_control_map_name", "") or "").strip()
    payload["active_control_map_name"] = active_map_name
    payload["session_active"] = bool(active_map_name)
    # Mask values are editable at any time; START_LOT only matters for creating a new mask name.
    # The app should still save edits for existing control maps without forcing a live session.

    control_maps = config.get("control_maps", {}) if isinstance(config.get("control_maps"), dict) else {}
    for name, entry in sorted(control_maps.items(), key=lambda item: str(item[0]).lower()):
        if not isinstance(entry, dict):
            continue
        controls = entry.get("detection_controls", {}) if isinstance(entry.get("detection_controls"), dict) else {}
        payload["control_maps"][str(name)] = {
            "control_map_name": str(entry.get("control_map_name", name) or name),
            "detection_controls": {key: _normalize_scalar(value) for key, value in controls.items()},
        }
    return payload


def _apply_updates(dst: dict, updates: dict) -> dict:
    merged = dict(dst)
    for key, value in updates.items():
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"true", "false"}:
                merged[key] = lowered == "true"
            elif value.startswith("[") or value.startswith("{"):
                try:
                    merged[key] = json.loads(value)
                except json.JSONDecodeError:
                    merged[key] = value
            else:
                try:
                    if "." in value or "e" in value.lower():
                        merged[key] = float(value)
                    else:
                        merged[key] = int(value)
                except ValueError:
                    merged[key] = value
        else:
            merged[key] = value
    return merged


def save_settings_payload(config_path: str | Path, incoming: dict) -> dict:
    path = Path(config_path)
    if path.exists():
        try:
            with path.open("r", encoding="utf-8") as fh:
                current = json.load(fh)
        except (json.JSONDecodeError, OSError):
            current = {}
    else:
        current = {}

    if not isinstance(current, dict):
        current = {}

    if isinstance(incoming, dict):
        if isinstance(incoming.get("default"), dict):
            current["default"] = _apply_updates(current.get("default", {}), incoming["default"])

        if "active_control_map_name" in incoming:
            active = str(incoming.get("active_control_map_name") or "").strip()
            current["active_control_map_name"] = active if active and active.upper() != "DEFAULT" else ""

        control_maps = incoming.get("control_maps")
        if isinstance(control_maps, dict):
            current.setdefault("control_maps", {})
            if not isinstance(current["control_maps"], dict):
                current["control_maps"] = {}
            for name, payload in control_maps.items():
                if not isinstance(payload, dict):
                    continue
                controls = payload.get("detection_controls", {})
                if not isinstance(controls, dict):
                    continue
                target = current["control_maps"].setdefault(str(name), {})
                target["control_map_name"] = payload.get("control_map_name", str(name)) or str(name)
                target["detection_controls"] = _apply_updates(
                    target.get("detection_controls", {}), controls
                )

    with path.open("w", encoding="utf-8") as fh:
        json.dump(current, fh, indent=4)
        fh.write("\n")
    return current


def load_settings_file(config_path: str | Path) -> dict:
    path = Path(config_path)
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def get_field_range_info(key: str, value: Any) -> tuple[float | None, float | None]:
    if key in {"greyscale_intensity_range", "greyscale_coverage_range"}:
        return 0.0, 100.0

    if isinstance(value, (list, tuple)) and len(value) == 2:
        try:
            values = [float(v) for v in value]
            return min(values), max(values)
        except (TypeError, ValueError):
            pass

    ranges = {
        "ink_conf_pct": (0.0, 100.0),
        "shape_conf_pct": (0.0, 100.0),
        "area_pct": (0.0, 100.0),
        "blur_variance": (0.0, 1000.0),
        "ref1_label_margin_pct": (0.0, 100.0),
        "small_min_pct": (0.0, 100.0),
        "small_max_pct": (0.0, 100.0),
        "reink_intersect_coverage_threshold_pct": (0.0, 100.0),
        "contamination_size_pct": (0.0, 100.0),
        "greyscale_intensity_range": (0.0, 100.0),
        "greyscale_coverage_range": (0.0, 100.0),
        "missing_detection_response_delay_sec": (0.0, 10.0),
        "inference_detection_response_delay_sec": (0.0, 10.0),
        "iou_nms_threshold": (0.0, 1.0),
    }

    if key in ranges:
        return ranges[key]
    if key.endswith("_pct"):
        return 0.0, 100.0
    if key.endswith("_sec"):
        return 0.0, 10.0
    if key.endswith("_threshold"):
        return 0.0, 1.0
    return None, None


def _build_page() -> str:
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Detection Settings</title>
    <style>
        :root {
            --bg: #f3f6fb;
            --panel: #ffffff;
            --panel-alt: #f8fafc;
            --line: #e2e8f0;
            --line-strong: #cbd5e1;
            --text: #0f172a;
            --muted: #475569;
            --primary: #0f766e;
            --primary-dark: #115e59;
            --primary-soft: #e6fffb;
            --shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
        }

        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: "Segoe UI", Arial, sans-serif;
            background: linear-gradient(180deg, #eef3f9 0%, #f8fafc 100%);
            color: var(--text);
            padding: 28px 18px;
        }

        .wrap {
            max-width: 980px;
            margin: 0 auto;
        }

        .topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
            padding: 8px 4px;
        }

        h1 {
            margin: 0;
            font-size: 2.05rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            color: #111827;
        }

        .status {
            padding: 11px 14px;
            border-radius: 10px;
            font-size: 0.92rem;
            font-weight: 600;
            margin-bottom: 18px;
            min-height: 22px;
            border: 1px solid transparent;
            background: #edf2f7;
            color: var(--muted);
        }
        .status.success {
            background: #eafaf3;
            border-color: #bbf7d0;
            color: #166534;
        }
        .status.error {
            background: #fef2f2;
            border-color: #fecaca;
            color: #b91c1c;
        }

        .section {
            background: rgba(255,255,255,0.9);
            border: 1px solid var(--line);
            border-radius: 16px;
            box-shadow: var(--shadow);
            margin-bottom: 18px;
            padding: 18px 20px 14px;
        }

        .section h2 {
            margin: 0 0 14px;
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: -0.01em;
            color: #1f2937;
        }

        .field {
            display: grid;
            grid-template-columns: minmax(150px, 1.5fr) 200px;
            gap: 12px 16px;
            align-items: center;
            padding: 6px 4px;
            border-bottom: 1px solid #f1f5f9;
        }
        .field:last-child { border-bottom: none; }

        label {
            font-weight: 600;
            font-size: 0.95rem;
            line-height: 1.28;
            color: #111827;
            white-space: normal;
            word-break: break-word;
            overflow-wrap: anywhere;
            padding-right: 8px;
        }

        .control-stack {
            display: flex;
            flex-direction: column;
            gap: 3px;
            width: 100%;
            max-width: 200px;
            justify-self: end;
        }

        input, select {
            width: 100%;
            height: 34px;
            padding: 7px 10px;
            border: 1px solid var(--line-strong);
            border-radius: 10px;
            background: #fff;
            color: var(--text);
            font-size: 0.92rem;
            box-sizing: border-box;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        input:focus, select:focus {
            outline: none;
            border-color: rgba(15, 118, 110, 0.8);
            box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.12);
        }

        .field-range {
            color: var(--muted);
            font-size: 0.68rem;
            line-height: 1.2;
            letter-spacing: 0.01em;
            text-align: left;
            padding-left: 2px;
        }

        .actions {
            display: flex;
            justify-content: flex-end;
            margin-top: 18px;
        }

        button {
            background: linear-gradient(180deg, var(--primary) 0%, var(--primary-dark) 100%);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 10px 18px;
            font-size: 0.94rem;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 6px 14px rgba(15, 118, 110, 0.18);
            transition: transform 0.12s ease, box-shadow 0.12s ease;
        }
        button:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 16px rgba(15, 118, 110, 0.2);
        }
        button:active { transform: translateY(0); }

        .muted {
            color: var(--muted);
            font-size: 0.77rem;
            margin: 0 0 12px;
            line-height: 1.45;
        }

        .selector-row {
            display: flex;
            gap: 12px;
            align-items: center;
            margin-bottom: 8px;
        }
        .selector-row .mask-input { flex: 1; }
        .selector-row input, .selector-row select { flex: 1; }
        .selector-row button { padding: 9px 16px; min-width: 96px; }
        .selector-row select { max-width: none; }

        @media (max-width: 700px) {
            body { padding: 18px 12px; }
            .field {
                grid-template-columns: 1fr;
                gap: 6px;
                padding: 8px 2px;
            }
            .control-stack {
                max-width: none;
                justify-self: stretch;
            }
            .selector-row {
                flex-direction: column;
                align-items: stretch;
            }
            .topbar {
                align-items: flex-start;
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="wrap">
        <div class="topbar">
            <h1>Detection Settings</h1>
            <button id="refreshBtn" type="button">Refresh</button>
        </div>
        <div id="status" class="status">Loading settings…</div>

        <div class="section">
            <h2>Mask Search</h2>
            <div class="selector-row">
                <input id="maskInput" class="mask-input" type="text" placeholder="Type mask name or select below" aria-label="Mask name" />
                <button id="addMaskBtn" type="button">Add</button>
            </div>
            <div class="selector-row" style="margin-top: 16px;">
                <select id="maskSelector" aria-label="Select mask set" style="flex: 1;"></select>
            </div>
            <div id="maskSessionHint" class="muted">Mask editing is available anytime; press Save to apply changes.</div>
        </div>

        <div id="sections"></div>
        <div class="actions">
            <button id="saveBtn" type="button">Save Settings</button>
        </div>
    </div>

    <script>
        const state = { default: {}, control_maps: {}, selectedMask: '', sessionActive: false, activeControlMap: '' };
        function setStatus(text, kind = 'success') {
            const el = document.getElementById('status');
            el.textContent = text;
            el.className = 'status ' + kind;
        }
        function updateMaskSessionState() {
            const maskInput = document.getElementById('maskInput');
            const selector = document.getElementById('maskSelector');
            const addBtn = document.getElementById('addMaskBtn');
            const hint = document.getElementById('maskSessionHint');
            if (maskInput) maskInput.disabled = false;
            if (selector) selector.disabled = false;
            if (addBtn) addBtn.disabled = false;
            if (hint) {
                hint.textContent = 'Mask editing is available anytime; press Save to apply changes.';
                hint.style.color = '#475569';
            }
        }
        const FIELD_RANGE_HINTS = {
            ink_conf_pct: [0, 100],
            shape_conf_pct: [0, 100],
            area_pct: [0, 100],
            blur_variance: [0, 1000],
            ref1_label_margin_pct: [0, 100],
            small_min_pct: [0, 100],
            small_max_pct: [0, 100],
            reink_intersect_coverage_threshold_pct: [0, 100],
            contamination_size_pct: [0, 100],
            greyscale_intensity_range: [0, 100],
            greyscale_coverage_range: [0, 100],
            missing_detection_response_delay_sec: [0, 10],
            inference_detection_response_delay_sec: [0, 10],
            iou_nms_threshold: [0, 1],
        };
        const FIELD_LABELS = {
            ink_conf_pct: "Ink Dot Confidence",
            shape_conf_pct: "Shape Confidence",
            area_pct: "Area %",
            blur_variance: "Blur Variance",
            detect_shape: "Detect 'Shape'",
            detect_small: "Detect 'Small Ink Dot'",
            detect_intersect: "Detect 'Intersect'",
            detect_missing: "Detect 'Missing'",
            show_grid_refs: "Show Grid / Refs",
            force_pass_mode: "Force Pass Mode",
            ref1_label_margin_pct: "Distance Label from Ref",
            greyscale_intensity_range: "Greyscale Intensity Range",
            greyscale_coverage_range: "Greyscale Coverage Range",
            small_min_pct: "Small Min %",
            small_max_pct: "Small Max %",
            reink_intersect_coverage_threshold_pct: "Reink Intersect Coverage %",
            contamination_size_pct: "Contamination Size %",
            missing_detection_response_delay_sec: "Missing Detection Response Delay (sec)",
            inference_detection_response_delay_sec: "Inference Detection Response Delay (sec)",
            iou_nms_threshold: "IOU NMS Threshold",
        };
        function getFieldLabel(key) {
            return FIELD_LABELS[key] || key.replace(/_/g, ' ');
        }
        function getFieldRangeHint(key, value) {
            if (key === 'greyscale_intensity_range' || key === 'greyscale_coverage_range') {
                return { min: 0, max: 100, text: '0 to 100' };
            }
            if (Array.isArray(value) && value.length === 2) {
                const numbers = value.map(Number).filter((n) => Number.isFinite(n));
                if (numbers.length === 2) {
                    const minValue = Math.min(...numbers);
                    const maxValue = Math.max(...numbers);
                    return { min: minValue, max: maxValue, text: minValue + ' to ' + maxValue };
                }
            }
            const bound = FIELD_RANGE_HINTS[key];
            if (bound) {
                return { min: Number(bound[0]), max: Number(bound[1]), text: bound[0] + ' to ' + bound[1] };
            }
            if (typeof value === 'number') {
                return { min: 0, max: 100, text: '0 to 100' };
            }
            return null;
        }
        function valueToInput(value) {
            if (typeof value === 'boolean') return { type: 'select', options: ['true', 'false'], value: String(value) };
            if (Array.isArray(value)) return { type: 'text', value: JSON.stringify(value) };
            if (typeof value === 'number') return { type: 'number', value: String(value), step: 'any' };
            return { type: 'text', value: String(value) };
        }
        function createField(section, key, value) {
            const field = document.createElement('div');
            field.className = 'field';
            const label = document.createElement('label');
            label.textContent = getFieldLabel(key);
            const controlWrap = document.createElement('div');
            controlWrap.className = 'control-stack';
            const config = valueToInput(value);
            let input;
            if (config.type === 'select') {
                input = document.createElement('select');
                for (const option of config.options) {
                    const opt = document.createElement('option');
                    opt.value = option;
                    opt.textContent = option;
                    if (option === config.value) opt.selected = true;
                    input.appendChild(opt);
                }
            } else {
                input = document.createElement('input');
                input.type = config.type;
                input.value = config.value;
                if (config.step) input.step = config.step;
            }
            const hint = getFieldRangeHint(key, value);
            if (hint && (config.type === 'number' || config.type === 'text')) {
                input.min = String(hint.min);
                input.max = String(hint.max);
                input.title = 'Allowed range: ' + hint.text;
            }
            input.dataset.section = section;
            input.dataset.key = key;

            controlWrap.appendChild(input);

            const shouldShowRangeText = !!hint && (config.type === 'number' || Array.isArray(value) || key === 'greyscale_intensity_range' || key === 'greyscale_coverage_range');
            if (shouldShowRangeText) {
                const rangeText = document.createElement('div');
                rangeText.className = 'field-range';
                rangeText.textContent = hint.text;
                controlWrap.appendChild(rangeText);
            }

            field.appendChild(label);
            field.appendChild(controlWrap);
            return field;
        }
        function parseInputValue(raw, originalValue) {
            if (typeof originalValue === 'boolean') {
                return String(raw).trim().toLowerCase() === 'true';
            }
            if (Array.isArray(originalValue)) {
                try {
                    const parsed = JSON.parse(raw);
                    return Array.isArray(parsed) ? parsed : originalValue;
                } catch (e) {
                    return originalValue;
                }
            }
            if (typeof originalValue === 'number') {
                const n = Number(raw);
                return Number.isFinite(n) ? n : originalValue;
            }
            return raw;
        }
        function renderDefaultSection() {
            const section = document.createElement('div');
            section.className = 'section';
            const title = document.createElement('h2');
            title.textContent = 'Default Settings';
            section.appendChild(title);
            for (const key of Object.keys(state.default || {})) {
                section.appendChild(createField('default', key, state.default[key]));
            }
            return section;
        }
        function renderMaskSection(name, values) {
            const section = document.createElement('div');
            section.className = 'section';
            const title = document.createElement('h2');
            title.textContent = 'Mask Set: ' + name;
            section.appendChild(title);
            const meta = document.createElement('div');
            meta.className = 'muted';
            meta.textContent = 'Edit all values for this mask set. Booleans use a dropdown selector.';
            section.appendChild(meta);
            for (const key of Object.keys(values || {})) {
                section.appendChild(createField('control_maps.' + name, key, values[key]));
            }
            return section;
        }
        function renderMaskSelector() {
            const selector = document.getElementById('maskSelector');
            selector.innerHTML = '';
            const names = Object.keys(state.control_maps || {});
            const defaultOpt = document.createElement('option');
            defaultOpt.value = 'DEFAULT';
            defaultOpt.textContent = 'Default';
            selector.appendChild(defaultOpt);
            for (const name of names) {
                const opt = document.createElement('option');
                opt.value = name;
                opt.textContent = name;
                if (name === state.selectedMask) opt.selected = true;
                selector.appendChild(opt);
            }
            if (state.selectedMask === 'DEFAULT' || !state.selectedMask) {
                selector.value = 'DEFAULT';
            } else if (state.control_maps[state.selectedMask]) {
                selector.value = state.selectedMask;
            } else {
                const opt = document.createElement('option');
                opt.value = state.selectedMask;
                opt.textContent = state.selectedMask;
                opt.selected = true;
                selector.appendChild(opt);
                selector.value = state.selectedMask;
            }
            const maskInput = document.getElementById('maskInput');
            if (state.selectedMask === 'DEFAULT') {
                maskInput.value = '';
            } else {
                maskInput.value = state.selectedMask;
            }
        }
        function renderAll() {
            const container = document.getElementById('sections');
            container.innerHTML = '';

            if (!state.selectedMask || state.selectedMask === 'DEFAULT') {
                container.appendChild(renderDefaultSection());
            }

            if (state.selectedMask && state.selectedMask !== 'DEFAULT' && state.control_maps[state.selectedMask]) {
                const entry = state.control_maps[state.selectedMask] || {};
                const values = entry.detection_controls || {};
                container.appendChild(renderMaskSection(state.selectedMask, values));
            }
            renderMaskSelector();
        }
        async function loadSettings(silent = false) {
            try {
                const response = await fetch('/api/config');
                if (!response.ok) throw new Error('Request failed');
                const data = await response.json();
                const rememberedSelection = state.selectedMask || 'DEFAULT';

                state.default = data.default || {};
                state.control_maps = data.control_maps || {};
                state.sessionActive = Boolean(data.session_active);
                state.activeControlMap = data.active_control_map_name || '';

                if (rememberedSelection !== 'DEFAULT' && state.control_maps[rememberedSelection]) {
                    state.selectedMask = rememberedSelection;
                } else if (data.active_control_map_name && state.control_maps[data.active_control_map_name]) {
                    state.selectedMask = data.active_control_map_name;
                } else if (state.activeControlMap && state.control_maps[state.activeControlMap]) {
                    state.selectedMask = state.activeControlMap;
                } else {
                    state.selectedMask = 'DEFAULT';
                }

                const maskInput = document.getElementById('maskInput');
                if (maskInput) {
                    maskInput.value = state.selectedMask === 'DEFAULT' ? '' : state.selectedMask;
                }

                updateMaskSessionState();
                renderAll();
                if (!silent) {
                    setStatus('Settings loaded successfully.');
                }
            } catch (error) {
                console.error(error);
                setStatus('Unable to load settings from the app configuration.', 'error');
            }
        }
        function collectPayload() {
            const payload = { default: {}, control_maps: {}, active_control_map_name: '' };
            const selected = state.selectedMask || 'DEFAULT';
            if (selected !== 'DEFAULT') {
                payload.active_control_map_name = selected;
            }
            const elements = document.querySelectorAll('[data-key]');
            for (const el of elements) {
                const section = el.dataset.section;
                const key = el.dataset.key;
                const originalValue = section === 'default'
                    ? state.default[key]
                    : (state.control_maps[section.replace('control_maps.', '')] || {}).detection_controls?.[key];
                const parsed = parseInputValue(el.value, originalValue);
                if (section === 'default') {
                    payload.default[key] = parsed;
                } else {
                    const maskName = section.replace('control_maps.', '');
                    payload.control_maps[maskName] = payload.control_maps[maskName] || { detection_controls: {} };
                    payload.control_maps[maskName].detection_controls[key] = parsed;
                }
            }
            return payload;
        }
        async function saveSettings() {
            try {
                const selected = state.selectedMask || 'DEFAULT';
                if (selected !== 'DEFAULT' && !state.control_maps[selected]) {
                    setStatus('Please choose a valid saved mask or Default before saving.', 'error');
                    return;
                }

                const payload = collectPayload();
                const response = await fetch('/api/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                if (!response.ok) throw new Error('Save failed');
                setStatus('Settings saved successfully.');
                await loadSettings(true);
            } catch (error) {
                console.error(error);
                setStatus('Failed to save settings. Please retry.', 'error');
            }
        }
        document.getElementById('saveBtn').addEventListener('click', saveSettings);
        document.getElementById('refreshBtn').addEventListener('click', async () => {
            setStatus('Refreshing settings page...');
            await loadSettings(true);
            setStatus('Page refreshed successfully.');
        });
        function ensureMaskCreated(value, source = 'add') {
            if (!value || value === 'DEFAULT') {
                state.selectedMask = 'DEFAULT';
                setStatus('Default settings selected.');
                renderAll();
                return;
            }
            const normalized = value.trim();
            if (!normalized) {
                setStatus('Please enter a mask name before adding.', 'error');
                return;
            }
            if (!state.control_maps[normalized]) {
                state.control_maps[normalized] = {
                    detection_controls: { ...state.default }
                };
                setStatus('New mask set added using the default settings.', 'success');
            } else if (source === 'add') {
                setStatus('Mask already exists in the list.', 'success');
            }
            state.selectedMask = normalized;
            renderAll();
        }
        document.getElementById('addMaskBtn').addEventListener('click', () => {
            const typed = document.getElementById('maskInput').value.trim();
            const value = typed || document.getElementById('maskSelector').value || 'DEFAULT';
            ensureMaskCreated(value, 'add');
        });
        document.getElementById('maskSelector').addEventListener('change', () => {
            const selected = document.getElementById('maskSelector').value || 'DEFAULT';
            state.selectedMask = selected;
            const maskInput = document.getElementById('maskInput');
            if (selected === 'DEFAULT') {
                maskInput.value = '';
            } else {
                maskInput.value = selected;
            }
            renderAll();
        });
        updateMaskSessionState();
        loadSettings();
    </script>
</body>
</html>
'''


def _find_free_port(start_port: int = _DEFAULT_SITE_PORT, max_tries: int = 50) -> int:
    for port in range(start_port, start_port + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start_port


class SettingsWebsiteHandler(BaseHTTPRequestHandler):
    config_path = None

    def do_GET(self):
        if self.path.startswith("/api/config"):
            data = load_settings_file(self.config_path)
            body = json.dumps(build_settings_payload(data)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        body = _build_page().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path.startswith("/api/config"):
            length = int(self.headers.get("Content-Length", "0"))
            incoming = self.rfile.read(length).decode("utf-8") if length else "{}"
            try:
                payload = json.loads(incoming or "{}")
            except json.JSONDecodeError:
                payload = {}
            save_settings_payload(self.config_path, payload)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(b'{"status": "ok"}')
            return

        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args):
        return


def ensure_settings_server_running(config_path: str | Path) -> str:
    global _SERVER_STATE
    config_path = str(Path(config_path))
    if _SERVER_STATE["httpd"] is not None and _SERVER_STATE["config_path"] == config_path:
        return _SERVER_STATE["url"]

    host = "127.0.0.1"
    port = _find_free_port()
    handler = SettingsWebsiteHandler
    handler.config_path = config_path
    httpd = ThreadingHTTPServer((host, port), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    _SERVER_STATE = {"httpd": httpd, "url": f"http://{host}:{port}/", "config_path": config_path}
    return _SERVER_STATE["url"]


def open_settings_website(config_path: str | Path) -> str:
    url = ensure_settings_server_running(config_path)
    webbrowser.open(url, new=2)
    return url
