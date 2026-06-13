import cv2
import os

frames_dir = r'c:\Users\velik\broken_ranks_bot\assets\video_frames'
top_dir = r'c:\Users\velik\broken_ranks_bot\assets\video_frames_top'
if not os.path.exists(top_dir):
    os.makedirs(top_dir, exist_ok=True)

for name in sorted(os.listdir(frames_dir)):
    if not name.endswith('.png'):
        continue
    path = os.path.join(frames_dir, name)
    img = cv2.imread(path)
    if img is None:
        continue
    h, w = img.shape[:2]
    crop = img[0:120, w//4:w*3//4]
    out = os.path.join(top_dir, name)
    cv2.imwrite(out, crop)
print('wrote', len([f for f in os.listdir(frames_dir) if f.endswith('.png')]), 'top crops to', top_dir)
