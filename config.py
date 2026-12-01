"""Application settings and shared labels."""
from pathlib import Path

APP_NAME = "ContradictIQ"
TAGLINE = "Document Consistency & Verification System"
ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "data" / "uploads"
PROCESSED_DIR = ROOT / "data" / "processed"
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_UPLOAD_MB = 50
NAV_ITEMS = [
    "Home",
    "My Documents",
    "Findings",
    "Table Analysis",
    "Ask ContradictIQ",
    "Review & Correct",
    "Reports",
    "Settings",
]
WORKSPACE_NAV_ITEMS = NAV_ITEMS
for directory in (UPLOAD_DIR, PROCESSED_DIR):
    directory.mkdir(parents=True, exist_ok=True)
