import cv2
import os

video = r'c:\Users\velik\broken_ranks_bot\assets\Videos\Брокен Рангс обучени.mp4'
output_dir = r'c:\Users\velik\broken_ranks_bot\assets\video_frames'
if not os.path.exists(output_dir):
    os.makedirs(output_dir, exist_ok=True)

cap = cv2.VideoCapture(video)
if not cap.isOpened():
    raise SystemExit('cannot open video')

fps = cap.get(cv2.CAP_PROP_FPS)
frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
duration = frames / fps if fps > 0 else 0
interval = 10.0
count = 0
for t in range(0, int(duration) + 1, int(interval)):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ret, frame = cap.read()
    if not ret:
        continue
    fname = os.path.join(output_dir, f'frame_{t:04d}.png')
    cv2.imwrite(fname, frame)
    count += 1
print('saved', count, 'frames, duration', duration)
cap.release()
