# TRACKER PIPELINE DESIGN:
## Tools & Technologies

### Language
- Python 3.11

### Computer Vision & Detection
- **ultralytics** — YOLOv8n model (person detection, class 0)
- **ByteTrack** — multi-object tracking (bundled inside ultralytics)
- **opencv-python** — video I/O, frame processing, drawing annotations, ROI cropping, adaptive thresholding, morphological operations

### OCR (Timestamp Extraction)
- **pytesseract** — Python wrapper for Tesseract OCR engine
- **tesseract-ocr** — system-level OCR binary (installed via apt)
- **tesseract-ocr-eng** — English language pack for Tesseract
- **Pillow** — required internally by pytesseract for image handling

### Tracking & Detection Logic
- **numpy** — array operations, centroid calculation, cross-product geometry, euclidean distance

### Data & Output
- **json** — event serialisation, config loading, atomic file writing (stdlib)
- **uuid** — UUID v4 generation for event_id and visitor_id (stdlib)
- **re** — regex pattern matching for timestamp format DD/MM/YYYY HH:MM:SS (stdlib)
- **datetime** — ISO-8601 UTC timestamp conversion (stdlib)

### Infrastructure
- **Docker** — containerised runtime
- **ffmpeg** — system-level video codec support (installed via apt)

### System Libraries (apt)
- **libgl1** — OpenCV OpenGL dependency
- **libglib2.0-0** — OpenCV GLib dependency
- **libsm6** — OpenCV session management
- **libxrender1** — OpenCV rendering
- **libxext6** — OpenCV X11 extension

### Calibration
- **opencv-python** (reused) — interactive GUI via `cv2.namedWindow`, `cv2.setMouseCallback` for click-to-calibrate line and drag-to-draw zone boxes

### Config & Storage
- **JSON files** — `calibration/config.json` (gate line + zone boxes), `store_layout.json` (store/camera/zone metadata), `output/events.json` (flat append-only event log)

---

## Version Pinning (from requirements.txt)

| Library | Minimum version |
| ultralytics | 8.2.0 |
| opencv-python | 4.9.0 |
| numpy | 1.24.0 |
| pytesseract | 0.3.10 |
| Pillow | 10.0.0 |
| Python | 3.11 |
| tesseract-ocr (system) | any recent |
| ffmpeg (system) | any recent |
# BACKEND PIPELINE DESIGN

## Tools & Technologies

### Language
- Python 3.11

### Backend Working
- fastapi: For backend
- uvicorn: 
- motor
- pymongo
- pydantic
- python-dotenv 
### Infrastructure
- **Docker** — containerised runtime
Docs and api available on Swagger UI

# DashBoard
A simple dashboard is prepared using streamlit 
Dashboard v0 is deployed and is available 
Dashboard v1 is available in github (better UI and analysis but was not able to deploy due to cloud failure)