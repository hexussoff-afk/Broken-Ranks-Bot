import cv2, os
path = r'c:\Users\velik\broken_ranks_bot\assets\Videos\Брокен Рангс обучени.mp4'
print('EXISTS' if os.path.exists(path) else 'MISSING')
cap = cv2.VideoCapture(path)
print('OPEN', cap.isOpened())
frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
duration = frames / fps if fps > 0 else 0
print(frames, fps, duration, int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
cap.release()
