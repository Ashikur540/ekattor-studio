"""
config.py — all settings in ONE place.

If you want to change a folder, a video size, or the AI engine,
change it here. Every other file reads its settings from this file.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------
# Folders
# ---------------------------------------------------------------
# PROJECT_DIR = the "ekattor-studio" folder (the parent of "app")
PROJECT_DIR = Path(__file__).resolve().parent.parent

TEMPLATES_DIR = PROJECT_DIR / "templates"         # style recipes (.json)
STATIC_DIR = PROJECT_DIR / "static"               # the guide web page
UPLOAD_DIR = PROJECT_DIR / "storage" / "uploads"  # customer photos
OUTPUT_DIR = PROJECT_DIR / "storage" / "outputs"  # finished videos

# The AI model files (about 28 GB) are already downloaded in ~/Documents/ai-studio/model-lab.
# We point to them, so we do not download them again.
MODELS_DIR = Path(os.getenv("MODELS_DIR", Path.home() / "Documents" / "ai-studio" / "model-lab" / "models"))
LTX_MODEL_FILE = MODELS_DIR / "ltx" / "ltxv-2b-0.9.8-distilled.safetensors"
LTX_BASE_DIR = MODELS_DIR / "ltx-0.9.5"  # text encoder + tokenizer + scheduler

# ---------------------------------------------------------------
# Which engine makes the AI shots?
#   "demo"  -> no AI. A fast fake shot (slow zoom with FFmpeg). Takes seconds.
#             Good for learning and testing the flow.
#   "local" -> the real LTX model on this Mac. About 2 minutes per shot.
#   Later you can add "fal" or "replicate" for the cloud.
# Change it here, or start the server with: VIDEO_ENGINE=local ./run.sh
# ---------------------------------------------------------------
VIDEO_ENGINE = os.getenv("VIDEO_ENGINE", "demo")

# ---------------------------------------------------------------
# Video size
# Width and height must be multiples of 32 (the LTX model needs this).
# ---------------------------------------------------------------
VIDEO_WIDTH = 768
VIDEO_HEIGHT = 448
FPS = 24
FADE_SECONDS = 0.5  # cross-fade between two shots

# ---------------------------------------------------------------
# Fonts for the text on the video
# ---------------------------------------------------------------
FONT_ENGLISH = "/System/Library/Fonts/Supplemental/Didot.ttc"
FONT_BANGLA = "/System/Library/Fonts/Supplemental/Bangla Sangam MN.ttc"
