"""
core/timestamp_ocr.py
─────────────────────
Reads the CCTV timestamp burned into the top-right corner of each frame.

Expected format:  DD/MM/YYYY HH:MM:SS
Example:          23/11/2024 14:35:07

Strategy (lightweight, no heavy models):
  1. Crop a fixed ROI from the top-right corner (~20% width, ~5% height).
  2. Pre-process: grayscale → upscale → adaptive threshold → invert if needed.
  3. Run pytesseract OCR (--psm 7 = single line) with digit + punctuation whitelist.
  4. Regex-match the expected pattern; return None on failure.

Requires: pytesseract + tesseract binary (installed in Dockerfile).
Falls back gracefully to None when timestamp cannot be parsed.
"""

import re
import cv2
import numpy as np
from typing import Optional

try:
    import pytesseract
    TESSERACT_OK = True
except ImportError:
    TESSERACT_OK = False

# Regex for dd/mm/yyyy hh:mm:ss (allows 1-2 digit day/month for flexibility)
_DT_RE = re.compile(
    r"(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{2}):(\d{2}):(\d{2})"
)

# Tesseract config: single line, digit + slash + colon + space whitelist
_TESS_CFG = r"--psm 7 -c tessedit_char_whitelist=0123456789/: "


def _preprocess_roi(roi: np.ndarray) -> np.ndarray:
    """
    Enhance OCR-ability of timestamp ROI.
    Handles both white-on-dark and dark-on-white overlays.
    """
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    # Upscale 3× for better character recognition
    h, w = gray.shape
    gray = cv2.resize(gray, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)

    # Adaptive threshold to handle varying backgrounds
    binary = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4
    )

    # Try both polarities; keep the one with more white pixels
    # (Tesseract works better with dark text on white background)
    inv = cv2.bitwise_not(binary)
    if np.sum(binary == 255) < np.sum(inv == 255):
        binary = inv

    # Light morphological cleanup
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

    return binary


def extract_timestamp(frame: np.ndarray,
                      roi_top: float    = 0.0,
                      roi_bottom: float = 0.07,
                      roi_left: float   = 0.55,
                      roi_right: float  = 1.0) -> Optional[str]:
    """
    Extract and parse the CCTV timestamp from the frame.

    Parameters
    ----------
    frame       : Full BGR frame.
    roi_top     : Fraction of frame height for top of ROI.
    roi_bottom  : Fraction of frame height for bottom of ROI.
    roi_left    : Fraction of frame width for left of ROI.
    roi_right   : Right edge (1.0 = full width).

    Returns
    -------
    str  : "DD/MM/YYYY HH:MM:SS" if parsed successfully.
    None : If OCR fails or pattern not found.
    """
    if not TESSERACT_OK:
        return None

    h, w = frame.shape[:2]
    y1 = int(h * roi_top);    y2 = int(h * roi_bottom)
    x1 = int(w * roi_left);   x2 = int(w * roi_right)

    roi = frame[y1:y2, x1:x2]
    if roi.size == 0:
        return None

    processed = _preprocess_roi(roi)

    try:
        raw = pytesseract.image_to_string(processed, config=_TESS_CFG).strip()
    except Exception:
        return None

    m = _DT_RE.search(raw)
    if not m:
        return None

    day, mon, yr, hh, mm, ss = m.groups()
    # Basic sanity: day 1-31, month 1-12, hour 0-23, min/sec 0-59
    try:
        if not (1 <= int(day) <= 31 and 1 <= int(mon) <= 12 and
                0 <= int(hh) <= 23 and 0 <= int(mm) <= 59 and
                0 <= int(ss) <= 59):
            return None
    except ValueError:
        return None

    return f"{day.zfill(2)}/{mon.zfill(2)}/{yr} {hh}:{mm}:{ss}"


# ── Cached reader (read every N frames to save CPU) ───────────────────────────

class TimestampReader:
    """
    Reads the timestamp at most once every `read_every` frames.
    Returns last known value in between; None if never successfully read.
    """

    def __init__(self, read_every: int = 15,
                 roi_top: float = 0.0, roi_bottom: float = 0.07,
                 roi_left: float = 0.55, roi_right: float = 1.0):
        self.read_every  = read_every
        self.roi_kwargs  = dict(roi_top=roi_top, roi_bottom=roi_bottom,
                                roi_left=roi_left, roi_right=roi_right)
        self._last_ts: Optional[str] = None
        self._last_read_frame: int   = -9999
        self._fail_streak: int       = 0    # consecutive failures

    def get(self, frame: np.ndarray, frame_num: int) -> Optional[str]:
        if frame_num - self._last_read_frame >= self.read_every:
            ts = extract_timestamp(frame, **self.roi_kwargs)
            self._last_read_frame = frame_num
            if ts is not None:
                self._last_ts   = ts
                self._fail_streak = 0
            else:
                self._fail_streak += 1
                # After 10 consecutive failures, expire cached value
                if self._fail_streak > 10:
                    self._last_ts = None
        return self._last_ts
