import os
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
VIDEO = ASSETS / "Videos" / "Брокен Рангс обучени.mp4"
SRC_IMAGES = ASSETS / "Грот с когтём"
TEMPLATES_OUT = ROOT / "templates" / "grot3"

TEMPLATE_FRAME_INTERVAL_SEC = 5


def ensure_out():
    TEMPLATES_OUT.mkdir(parents=True, exist_ok=True)


def copy_existing_images():
    if not SRC_IMAGES.exists():
        print(f"Source images folder not found: {SRC_IMAGES}")
        return
    for f in SRC_IMAGES.glob("*.png"):
        dest = TEMPLATES_OUT / f.name
        shutil.copyfile(f, dest)
        print(f"Copied {f.name} -> {dest}")


def extract_frames_from_video(interval_sec: int = TEMPLATE_FRAME_INTERVAL_SEC):
    try:
        import cv2
    except Exception:
        print("OpenCV (cv2) not installed — skipping frame extraction. Install packages from requirements.txt and re-run.")
        return
    if not VIDEO.exists():
        print(f"Video not found: {VIDEO}")
        return
    cap = cv2.VideoCapture(str(VIDEO))
    if not cap.isOpened():
        print("Failed to open video")
        return
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = total / fps if fps else 0
    print(f"Video FPS={fps:.2f}, total frames={total}, duration={duration:.1f}s")

    frame_no = 0
    saved = 0
    step = max(1, int(fps * interval_sec))
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_no % step == 0:
            p = TEMPLATES_OUT / f"frame_{frame_no:06d}.png"
            cv2.imwrite(str(p), frame)
            saved += 1
            print(f"Saved frame {frame_no} -> {p.name}")
        frame_no += 1
    cap.release()
    print(f"Saved {saved} frames to {TEMPLATES_OUT}")


if __name__ == '__main__':
    ensure_out()
    copy_existing_images()
    try:
        extract_frames_from_video()
    except Exception as e:
        print("Frame extraction error:", e)
