import importlib.util
for name in ['pytesseract', 'PIL', 'cv2']:
    print(name, importlib.util.find_spec(name) is not None)
