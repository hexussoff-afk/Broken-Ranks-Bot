import cv2
import os
import numpy as np
from glob import glob

path = r'c:\Users\velik\broken_ranks_bot\assets\video_frames_top'
files = sorted(glob(os.path.join(path, '*.png')))
found = []
for f in files:
    img = cv2.imread(f)
    if img is None:
        continue
    crop = img[0:100]
    r = float(np.mean(crop[:, :, 2]))
    g = float(np.mean(crop[:, :, 1]))
    b = float(np.mean(crop[:, :, 0]))
    if r > 140 and g > 110 and (r - g) > 10:
        found.append((os.path.basename(f), r, g, b))
print('found', len(found))
for item in found:
    print(item)
