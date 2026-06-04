# ── CCTV Multi-Pipeline Tracker ──────────────────────────────────────────────
# Build:  docker build -t cctv-tracker .
# Run:    docker run --rm \
#           -v $(pwd)/footage:/app/footage \
#           -v $(pwd)/output:/app/output \
#           -v $(pwd)/calibration:/app/calibration \
#           cctv-tracker entry_exit --video footage/entry.mp4
#
# Interactive calibration (needs X11 forwarding or VNC):
#   docker run --rm -it -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
#           -v $(pwd)/footage:/app/footage \
#           cctv-tracker python calibration/calibrate.py \
#           --video footage/entry.mp4 --mode both

FROM python:3.11-slim

# ── System deps ───────────────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libsm6 \
        libxrender1 \
        libxext6 \
        tesseract-ocr \
        tesseract-ocr-eng \
        ffmpeg \
        curl \
    && rm -rf /var/lib/apt/lists/*

# ── Python deps ───────────────────────────────────────────────────────────────
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download YOLOv8n weights at build time so runtime doesn't need internet
RUN python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# ── App code ──────────────────────────────────────────────────────────────────
COPY . .

# Ensure output directories exist
RUN mkdir -p output footage calibration

# ── Entrypoint ────────────────────────────────────────────────────────────────
# Default: show help. Override with pipeline name + args.
ENTRYPOINT ["python", "run.py"]
CMD ["--help"]
