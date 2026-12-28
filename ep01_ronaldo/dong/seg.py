"""Tách nhân vật chính khỏi nền bằng isnet-anime (onnxruntime, chạy trên máy). Dùng: python seg.py s03 s21 s26"""
import sys, numpy as np, cv2, onnxruntime as ort
from pathlib import Path
from PIL import Image
P = Path(__file__).parent; RAW = P.parent / 'art/raw'
sess = ort.InferenceSession(str(P / 'isnet-anime.onnx'), providers=['CPUExecutionProvider'])
def mask_of(img_rgb):
    h, w = img_rgb.shape[:2]
    x = cv2.resize(img_rgb, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = (x - [0.485, 0.456, 0.406]) / [1.0, 1.0, 1.0]
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    m = sess.run(None, {'img': x})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min() + 1e-8)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)
if __name__ == '__main__':
    for nm in sys.argv[1:]:
        im = np.array(Image.open(RAW / f'{nm}.jpg').convert('RGB'))
        m = mask_of(im)
        np.save(P / f'{nm}_mask.npy', m.astype(np.float16))
        vis = (im * (m[..., None] > 0.5) + 255 * (m[..., None] <= 0.5) * np.array([0.2, 0.8, 0.2])).astype('uint8')
        Image.fromarray(vis).resize((im.shape[1] // 2, im.shape[0] // 2)).save(P / f'{nm}_maskvis.jpg')
        print(nm, 'xong', (m > 0.5).mean().round(3))
