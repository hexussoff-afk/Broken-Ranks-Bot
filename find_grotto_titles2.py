import cv2
import os
from pathlib import Path
import numpy as np

frames_dir = Path(r'c:\Users\velik\broken_ranks_bot\assets\video_frames_top')
results = []
for file in sorted(frames_dir.glob('*.png')):
    img = cv2.imread(str(file))
    if img is None:
        continue
    h, w = img.shape[:2]
    crop = img[:, w // 4 : w * 3 // 4]
    red = crop[:, :, 2].astype(np.int32)
    green = crop[:, :, 1].astype(np.int32)
    blue = crop[:, :, 0].astype(np.int32)
    mask = (red > 100) & (red - green > 20) & (red - blue > 20)
    count = int(mask.sum())
    if count > 0:
        results.append((file.name, count, float(red.mean()), float(green.mean()), float(blue.mean())))
print('found', len(results))
for item in sorted(results, key=lambda x: x[1], reverse=True):
    print(item)
