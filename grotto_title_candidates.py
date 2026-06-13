import cv2
import os
import numpy as np
from glob import glob

path = r'c:\Users\velik\broken_ranks_bot\assets\video_frames_top'
files = sorted(glob(os.path.join(path, '*.png')))
results = []
for f in files:
    img = cv2.imread(f)
    if img is None:
        continue
    h, w = img.shape[:2]
    center = img[:, w*2//5:w*3//5]
    red = center[:, :, 2].astype(np.int32)
    green = center[:, :, 1].astype(np.int32)
    blue = center[:, :, 0].astype(np.int32)
    red_pixels = np.sum((red > 120) & (red - green > 30) & (red - blue > 30))
    results.append((os.path.basename(f), red_pixels, np.mean(center[:,:,2]), np.mean(center[:,:,1]), np.mean(center[:,:,0])))
results.sort(key=lambda x: x[1], reverse=True)
for item in results[:20]:
    print(item)
