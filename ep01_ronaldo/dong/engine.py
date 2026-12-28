"""Bộ máy hoạt hình cắt dán: tách nhân vật (isnet-anime) + nền bù + chuyển động + hiệu ứng, xuất khung hình 1080x1920."""
import math, numpy as np, cv2
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

P = Path(__file__).parent
RAW = P.parent / 'art/raw'
W, H, FPS = 1080, 1920, 30


def ease_out_back(u):
    u = min(max(u, 0.0), 1.0); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def smooth(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def cover(img, interp=cv2.INTER_CUBIC):
    h, w = img.shape[:2]; s = max(W / w, H / h)
    img = cv2.resize(img, (int(round(w * s)), int(round(h * s))), interpolation=interp)
    oy = (img.shape[0] - H) // 2; ox = (img.shape[1] - W) // 2
    return img[oy:oy + H, ox:ox + W]


class Scene:
    def __init__(self, name, plate_path=None):
        self.name = name
        img = cv2.cvtColor(cv2.imread(str(RAW / f'{name}.jpg')), cv2.COLOR_BGR2RGB)
        self.img = cover(img)
        m = np.load(P / f'{name}_mask.npy').astype(np.float32)
        m = cover(m, cv2.INTER_LINEAR)
        b = (m > 0.5).astype(np.uint8)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
        k = 1 + int(stats[1:, cv2.CC_STAT_AREA].argmax())
        b = (lab == k).astype(np.uint8)
        b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        b = cv2.morphologyEx(b, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        alpha = cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1.3)
        alpha = np.clip((alpha - 0.35) / 0.45, 0, 1)
        self.alpha = alpha
        ys, xs = np.where(alpha > 0.02)
        pad = 10
        self.x0, self.x1 = max(xs.min() - pad, 0), min(xs.max() + pad, W)
        self.y0, self.y1 = max(ys.min() - pad, 0), min(ys.max() + pad, H)
        rgb = self.img.astype(np.float32) * alpha[..., None]
        spr = np.dstack([rgb, alpha * 255.0]).astype(np.float32)
        self.spr = np.ascontiguousarray(spr[self.y0:self.y1, self.x0:self.x1])
        # nền bù chỗ nhân vật
        dil = cv2.dilate(b, np.ones((17, 17), np.uint8))
        s = 0.5
        small = cv2.resize(self.img, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)
        msk = cv2.resize(dil, (int(W * s), int(H * s)), interpolation=cv2.INTER_NEAREST)
        inp = cv2.inpaint(small, msk, 7, cv2.INPAINT_TELEA)
        up = cv2.resize(inp, (W, H), interpolation=cv2.INTER_CUBIC)
        soft = cv2.GaussianBlur(dil.astype(np.float32), (0, 0), 3)[..., None]
        self.plate = (self.img * (1 - soft) + up * soft).astype(np.uint8)
        if plate_path and Path(plate_path).exists():
            pl = cv2.cvtColor(cv2.imread(str(plate_path)), cv2.COLOR_BGR2RGB); self.plate = cover(pl)
        self.cx = (self.x0 + self.x1) / 2.0
        band = alpha[int(self.y1 - 10 - 0.06 * (self.y1 - self.y0)):int(self.y1 - 10), :]
        bx = np.where(band.max(axis=0) > 0.3)[0]
        self.foot_l, self.foot_r = (float(bx.min()), float(bx.max())) if len(bx) else (self.cx - 150, self.cx + 150)
        self.foot = float(self.y1 - pad)
        self.head_y = float(self.y0 + pad)
        self.base = np.stack(np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)), -1)

    # ---- nền: zoom + dịch + (tuỳ chọn) sóng
    def background(self, zoom=1.0, dx=0.0, dy=0.0, waves=()):
        src = self.plate
        if waves:
            mx = self.base[..., 0].copy(); my = self.base[..., 1].copy()
            for (y_top, y_bot, amp, lam, speed, t) in waves:
                yy = self.base[..., 1]
                wgt = np.clip((y_bot - yy) / max(y_bot - y_top, 1), 0, 1) ** 0.7 * (yy <= y_bot)
                my += amp * np.sin(2 * np.pi * (self.base[..., 0] / lam + speed * t)) * wgt
            src = cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        M = np.float32([[zoom, 0, W / 2 * (1 - zoom) + dx], [0, zoom, H / 2 * (1 - zoom) + dy]])
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    # ---- bóng dưới chân
    def shadow(self, frame, cx, y, rx, ry, alpha):
        ov = frame.copy()
        cv2.ellipse(ov, (int(cx), int(y)), (max(int(rx), 1), max(int(ry), 1)), 0, 0, 360, (20, 20, 30), -1, cv2.LINE_AA)
        return cv2.addWeighted(ov, alpha, frame, 1 - alpha, 0)

    # ---- đặt nhân vật: dịch, co giãn quanh chân, xoay quanh điểm neo
    def put(self, frame, dx=0.0, dy=0.0, sx=1.0, sy=1.0, th=0.0, anchor=None, zoom=1.0, cam=(0.0, 0.0)):
        ax, ay = anchor if anchor else (self.cx, self.foot)
        c, s = math.cos(th), math.sin(th)
        T = lambda x, y: np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], np.float64)
        Rm = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float64)
        S = np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], np.float64)
        Z = np.array([[zoom, 0, W / 2 * (1 - zoom) + cam[0]], [0, zoom, H / 2 * (1 - zoom) + cam[1]], [0, 0, 1]], np.float64)
        M = Z @ T(dx, dy) @ T(ax, ay) @ Rm @ S @ T(-ax, -ay) @ T(self.x0, self.y0)
        warped = cv2.warpAffine(self.spr, M[:2], (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        a = warped[..., 3:4] / 255.0
        return (warped[..., :3] + frame.astype(np.float32) * (1 - a)).clip(0, 255).astype(np.uint8)


# ---------------- hiệu ứng ----------------
def blend_white(frame, a):
    a = float(np.clip(a, 0, 1)); return (frame.astype(np.float32) * (1 - a) + 255 * a).astype(np.uint8)


def speed_lines(frame, center, t, alpha, inner=260, n=44, seed=7, color=(255, 255, 255)):
    if alpha <= 0.01: return frame
    rng = np.random.RandomState(seed); ov = np.zeros((H, W), np.uint8)
    cx, cy = center
    for k in range(n):
        ang = rng.uniform(0, 2 * np.pi); wid = rng.uniform(0.012, 0.035); r0 = inner * rng.uniform(1.0, 1.6) + 40 * math.sin(t * 25 + k)
        r1 = 2600
        p = np.array([[cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)],
                      [cx + r1 * math.cos(ang - wid), cy + r1 * math.sin(ang - wid)],
                      [cx + r1 * math.cos(ang + wid), cy + r1 * math.sin(ang + wid)]], np.int32)
        cv2.fillConvexPoly(ov, p, 255, cv2.LINE_AA)
    a = (ov.astype(np.float32) / 255.0 * alpha)[..., None]
    col = np.array(color, np.float32)[None, None, :]
    return (frame.astype(np.float32) * (1 - a) + col * a).astype(np.uint8)


def dust(frame, feet, y, u, size=1.0):
    """u: 0..1 tiến độ. Khói bụi bung ra từ từng bàn chân (feet = [x_trái, x_phải])."""
    if u <= 0 or u >= 1: return frame
    ov = frame.copy(); fade = (1 - u) ** 1.5
    for side, fx in zip((-1, 1), feet):
        for (ox, oy, r) in [(0, 0, 44), (70, -12, 34), (150, -4, 26)]:
            rr = int((r + 60 * u) * size); px = int(fx + side * ox * (0.6 + 1.4 * u) * size); py = int(y + oy - 50 * u)
            cv2.circle(ov, (px, py), rr, (236, 230, 216), -1, cv2.LINE_AA)
            cv2.circle(ov, (px, py), rr, (120, 110, 100), 4, cv2.LINE_AA)
    return cv2.addWeighted(ov, 0.85 * fade, frame, 1 - 0.85 * fade, 0)


def sparkle(frame, pts, t, y_max):
    ov = frame.copy(); hit = False
    for (x, y, ph, sp) in pts:
        if y > y_max: continue
        v = math.sin(2 * np.pi * (sp * t + ph))
        if v < 0.72: continue
        hit = True; r = int(10 + 26 * (v - 0.72) / 0.28)
        cv2.line(ov, (x - r, y), (x + r, y), (255, 255, 255), 4, cv2.LINE_AA); cv2.line(ov, (x, y - r), (x, y + r), (255, 255, 255), 4, cv2.LINE_AA)
        cv2.circle(ov, (x, y), max(r // 3, 3), (255, 250, 200), -1, cv2.LINE_AA)
    return ov if hit else frame


def shock_lines(frame, center, u, r0=170, n=14):
    if u <= 0 or u >= 1: return frame
    ov = frame.copy(); grow = ease_out_back(u * 1.6) ; fade = 1 - smooth((u - 0.55) / 0.45)
    for k in range(n):
        ang = -math.pi / 2 + (k - (n - 1) / 2) * (math.pi * 1.5 / n)
        a0 = r0 + 20 * grow; a1 = r0 + 110 * grow
        p0 = (int(center[0] + a0 * math.cos(ang)), int(center[1] + a0 * math.sin(ang)))
        p1 = (int(center[0] + a1 * math.cos(ang)), int(center[1] + a1 * math.sin(ang)))
        cv2.line(ov, p0, p1, (20, 20, 30), 9, cv2.LINE_AA)
    return cv2.addWeighted(ov, fade, frame, 1 - fade, 0)


def sweat(frame, x, y, t, t0, cycle=0.9):
    u = ((t - t0) % cycle) / cycle
    if t < t0: return frame
    yy = y + 160 * u * u; a = 1 - smooth((u - 0.6) / 0.4)
    pts = np.array([[x, yy - 34], [x - 17, yy + 8], [x + 17, yy + 8]], np.int32)
    ov = frame.copy(); cv2.fillConvexPoly(ov, pts, (150, 215, 255), cv2.LINE_AA); cv2.circle(ov, (x, int(yy + 8)), 17, (150, 215, 255), -1, cv2.LINE_AA)
    cv2.polylines(ov, [pts], True, (30, 70, 120), 3, cv2.LINE_AA)
    return cv2.addWeighted(ov, a, frame, 1 - a, 0)


_font_cache = {}
def text_sprite(text, size, fill=(255, 229, 0), stroke=(10, 10, 20), sw=14):
    key = (text, size)
    if key in _font_cache: return _font_cache[key]
    font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', size)
    bb = font.getbbox(text, stroke_width=sw); w, h = bb[2] - bb[0] + 2 * sw, bb[3] - bb[1] + 2 * sw
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((sw - bb[0], sw - bb[1]), text, font=font, fill=fill + (255,), stroke_width=sw, stroke_fill=stroke + (255,))
    _font_cache[key] = np.array(im); return _font_cache[key]


def paste_rgba(frame, spr, center, scale=1.0, rot=0.0):
    h, w = spr.shape[:2]; nw, nh = max(int(w * scale), 2), max(int(h * scale), 2)
    s2 = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_LINEAR)
    if rot:
        M = cv2.getRotationMatrix2D((nw / 2, nh / 2), rot, 1.0); s2 = cv2.warpAffine(s2, M, (nw, nh), flags=cv2.INTER_LINEAR)
    x = int(center[0] - nw / 2); y = int(center[1] - nh / 2)
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + nw, W), min(y + nh, H)
    if x1 <= x0 or y1 <= y0: return frame
    sub = s2[y0 - y:y1 - y, x0 - x:x1 - x]; a = sub[..., 3:4].astype(np.float32) / 255.0
    out = frame.copy(); out[y0:y1, x0:x1] = (sub[..., :3] * a + out[y0:y1, x0:x1] * (1 - a)).astype(np.uint8)
    return out


def shake(t, t0, amp, decay=6.0, f1=23.0, f2=19.0):
    if t < t0: return 0.0, 0.0
    e = amp * math.exp(-decay * (t - t0))
    return e * math.sin(2 * np.pi * f1 * t), e * math.cos(2 * np.pi * f2 * t)


def vignette_mask():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return np.clip((d - 0.55) / 0.9, 0, 1)[..., None]


def bo_overlay(frame, png, t, fade=0.18):
    h, w = png.shape[:2]; x = 14; y = int(H - h - 8 + 7 * math.sin(2 * math.pi * t * 2.4))
    a = png[..., 3:4].astype(np.float32) / 255.0 * min(t / fade, 1.0)
    out = frame.copy(); sub = out[y:y + h, x:x + w]
    out[y:y + h, x:x + w] = (png[..., :3] * a + sub * (1 - a)).astype(np.uint8); return out
