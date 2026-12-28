"""Bản hoàn chỉnh tập 1 (tiếng Việt) - cắt dán nâng cấp: nền nhiều lớp + camera trượt, chuyển động nhân vật theo lời,
popup chữ to nhấn nhá, hiệu ứng, tiếng động. Dùng:
  python full.py stills 3 21 22     (xuất khung kiểm tra)
  python full.py clip 5             (dựng riêng 1 cảnh)
  python full.py all                (dựng cả video)
  python full.py mux                (ghép + phụ đề + âm thanh từ các clip có sẵn)"""
import sys, re, json, math, subprocess, shutil, unicodedata, wave
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
cv2.setNumThreads(2)
import engine as E
from engine import W, H, FPS

P = Path(__file__).parent; B = P / 'full'; B.mkdir(exist_ok=True)
KB = Path(__import__('os').environ.get('BO_DATA') or P.parent); VOICE = KB / 'giong/vi_nhanh'
MUSIC = Path(__import__('os').environ.get('BO_MUSIC') or P.parent / 'assets/bgm-carefree.mp3')
LEAD, TAIL = 0.08, 0.05
SPEED = 1.05                      # đọc nhanh hơn 5% (giữ nguyên cao độ) để đủ 3 phút
SCN = [0] + [i for i in range(1, 29) if i != 13]   # canh 13 da cat
DUR = {k: v / 1.05 for k, v in json.load(open(KB / 'giong/vi/thoi_luong.json')).items()}
WORDS = {k: [(w, round(a / 1.05, 3), round(b / 1.05, 3)) for w, a, b in v] for k, v in json.load(open(B / 'words.json', encoding='utf-8')).items()}
_t = (KB / 'kich-ban.md').read_text(encoding='utf-8').split('## Biểu cảm của Bo')[0]
TEXT = [r[1] for r in re.findall(r'^\| (\d\d) \| (.+?) \| (.+?) \|$', _t, re.M)]
EXTRA = {21: 0.3, 28: 0.2}
HOOK_D = 3.5
D = {i: (HOOK_D if i == 0 else LEAD + DUR[f'{i:02d}'] + TAIL + EXTRA.get(i, 0)) for i in SCN}
START = {}; _c = 0.0
for i in SCN: START[i] = _c; _c += D[i]
TOTAL = _c
EMO = {1: 'vui_chao', 2: 'tinh_nghich', 3: 'soc', 4: 'soc', 5: 'hao_hung', 6: 'cuoi_pha', 7: 'tinh_nghich', 8: 'cuoi_pha', 9: 'tinh_nghich', 10: 'them',
       11: 'thuong_buon', 12: 'tinh_nghich', 13: 'vui_mo', 14: 'cuoi_pha', 15: 'suy_nghi', 16: 'kham_phuc', 17: 'tinh_nghich', 18: 'cuoi_pha', 19: 'kham_phuc',
       20: 'ngan_ngam', 21: 'hao_hung', 22: 'ngan_ngam', 23: 'dong_vui', 24: 'thuong_buon', 25: 'suy_nghi', 26: 'soc', 27: 'ngan_ngam', 28: 'chi_nguoi_xem'}
EMO_FILE = {'dong_vui': 'bo_dong_vui', 'chi_nguoi_xem': 'bo_chi_nguoi_xem'}
NO_BO = {0, 1, 28}
SPLIT = {8, 14}

# màu chữ popup
Y, R, G, WH, CY, OR = (255, 229, 0), (255, 64, 64), (80, 235, 120), (255, 255, 255), (90, 220, 255), (255, 160, 40)


def pk(key, text, col=Y, big=False, y=470, hold=1.5, off=-0.04, rot=None):
    return dict(key=key, text=text, col=col, big=big, y=y, hold=hold, off=off, rot=rot)


# ---------------------------------------------------------------- kịch bản chuyển động từng cảnh
# subj: kiểu chuyển động nhân vật | zoom: (đầu, cuối) | pan: px trượt ngang | pops: chữ nhấn | fx: hiệu ứng | sfx: tiếng
CFG = {
    0: dict(subj='siuuu', zoom=(1.0, 1.06), pops=[pk(2.1, 'NẾU BẠN LÀ CR7\n1 NGÀY?!', Y, True, 560, 1.3, 0)]),
    1: dict(subj='wave', zoom=(1.0, 1.07), pan=-30, pops=[pk(0.86, 'TUI LÀ BO\nKHÔNG GIỚI HẠN', Y, True, 560, 2.3), pk(5.0, 'THÀNH\nRONALDO?!', R, True, 560)],
            fx=[('sparkle', 1.6)]),
    2: dict(subj='shake', zoom=(1.0, 1.07), pops=[pk('Cái bụng', 'BỤNG HAI\nNGẤN ĐÂU?!', Y, True, 500), pk('cứng như đá', 'CỨNG NHƯ ĐÁ!', CY, False, 500)],
            fx=[('shock', 'đâu rồi'), ('sweat', 'đâu rồi')], sfx=[('sting', 'đâu rồi')]),
    3: dict(subj='shock', trig=0.75, zoom=(1.0, 1.08), pops=[pk(0.6, 'SÁU MÚI!', Y, True, 500, 1.4), pk(2.6, 'CAO 1M80+', G, False, 500, 1.0), pk(3.7, 'ĐẾM 3 LẦN!', OR, True, 500, 1.6)],
            fx=[('shock', 0.7, dict(pos=(0.25, 0.31))), ('sweat', 0.7, dict(pos=(0.25, 0.31))), ('sparkle', 2.7)], sfx=[('sting', 0.7)]),
    4: dict(subj='shock', trig=1.7, zoom=(1.0, 1.07), pan=24, pops=[pk(1.62, 'GEORGINA?!', R, True, 470, 1.2), pk('đứng hình', 'ĐỨNG HÌNH!', Y, False, 470, 1.0), pk(5.62, 'NẰM NHẦM\nGIƯỜNG?', OR, True, 470, 1.8)],
            fx=[('shock', 1.7, dict(pos=(0.79, 0.48))), ('sweat', 1.7, dict(pos=(0.79, 0.48)))], sfx=[('sting', 1.74)]),
    5: dict(subj='cheer', trig=0.9, zoom=(1.0, 1.08), pops=[pk(0.05, 'FACE ID', CY, False, 470, 0.9), pk(0.72, 'MỞ LUÔN!', G, True, 470, 1.3), pk(2.48, 'MẬT KHẨU\n123456?', OR, True, 470, 2.0), pk(6.24, 'LÀ CR7 THẬT!', Y, True, 470, 1.6)],
            fx=[('sparkle', 0.9), ('flash', 0.9)], sfx=[('ding', 0.9)]),
    6: dict(subj='phone', zoom=(1.0, 1.06), pops=[pk('số không', 'TOÀN SỐ 0!', Y, True, 860), pk('nghỉ việc', 'XIN NGHỈ\nVIỆC!', R, True, 860)],
            fx=[('coins', 'Tài khoản')], sfx=[('kaching', 'Tài khoản')]),
    7: dict(subj='wag', trig='Không', zoom=(1.0, 1.06), pan=26, pops=[pk('Không', 'KHÔNG!', R, True, 470), pk(3.6, '1 NGÀY\nCỦA RONALDO', Y, False, 470, 1.9)],
            sfx=[('bonk', 'Không')]),
    8: dict(subj='split', zoom=(1.0, 1.0), pops=[pk('Sáu giờ', '6 GIỜ SÁNG', Y, True, 420), pk('chạy bộ', 'CHẠY BỘ\nNÂNG TẠ\nTẬP CORE', G, False, 420, 2.2)],
            fx=[('zzz', None, dict(pos=(0.40, 0.30)))], sfx=[('whoosh', 0.0)]),
    9: dict(subj='lift', zoom=(1.0, 1.07), pops=[pk('ngủ nướng', 'KHÔNG NGỦ NƯỚNG!', R, True, 470), pk('Ferrari', 'FERRARI\nĐI ĐUA F1', Y, True, 470)],
            fx=[('sweat', 'Có tiền')]),
    10: dict(subj='sway', zoom=(1.0, 1.06), pops=[pk('hamburger', 'MƠ HAMBURGER?', OR, False, 470), pk('đời nào', 'KHÔNG ĐỜI NÀO!', R, True, 470)],
             fx=[('shake', 'đời nào')], sfx=[('bonk', 'đời nào')]),
    11: dict(subj='sad', zoom=(1.0, 1.08), pops=[pk('trứng', 'TRỨNG · CÁ\nRAU XANH', G, False, 470, 2.0), pk('nước lọc', 'NƯỚC LỌC =\nBẠN THÂN', CY, True, 470)]),
    12: dict(subj='sway', zoom=(1.0, 1.07), pops=[pk('Coca', 'COCA\nCOLA?', R, True, 470), pk('Nhớ lần', 'NHẤC CHAI\nKHỎI BÀN!', Y, True, 470, 1.9)],
             fx=[('camflash', 'Nhớ lần')], sfx=[('click', 'Nhớ lần')]),
    13: dict(subj='sway', zoom=(1.0, 1.06), pops=[pk('chuyên môn', 'TẬP CHUYÊN MÔN', Y, False, 470), pk('phục hồi', 'MASSAGE\nPHỤC HỒI', G, True, 470)],
             fx=[('sparkle', 'massage')]),
    14: dict(subj='split', zoom=(1.0, 1.0), pops=[pk(0.52, 'PHỤC HỒI', G, True, 420, 1.0), pk('Netflix', 'XEM NETFLIX', Y, False, 420, 1.3), pk(5.88, 'CẢ ĐỘI\nCHUYÊN\nGIA!', G, True, 420)],
             fx=[('zzz', None, dict(pos=(0.30, 0.42)))], sfx=[('whoosh', 0.0)]),
    15: dict(subj='sad', zoom=(1.0, 1.10), pops=[pk(0.0, 'TUI LÀ BO\nKHÔNG GIỚI HẠN', Y, True, 470, 1.5), pk(2.2, 'TÀI NĂNG\nMỘT PHẦN', Y, False, 470, 1.4), pk(3.66, 'KỶ LUẬT!', R, True, 470)],
             fx=[('sparkle', 0.3)]),
    16: dict(subj='cheer', trig='Biệt thự', zoom=(1.0, 1.07), pan=-24, pops=[pk('Biệt thự', 'BIỆT THỰ\nSIÊU XE\nCHUYÊN CƠ', Y, False, 470, 2.0), pk('phòng thay', 'PHÒNG\nTHAY ĐỒ\n= CỬA HÀNG', G, True, 470, 2.2), pk(6.12, 'LẠC ĐƯỜNG\n3 LẦN!', R, True, 470, 2.0)],
             fx=[('sparkle', 'Biệt thự')]),
    17: dict(subj='nod', zoom=(1.0, 1.07), pops=[pk(1.45, 'VÀI TRĂM\nNGHÌN ĐÔ!', Y, True, 470), pk(3.42, 'CÓ CẦN\nSUY NGHĨ?', CY, False, 470, 1.9)],
             fx=[('coins', 1.5 + 0.12)], sfx=[('kaching', 1.5 + 0.12)]),
    18: dict(subj='hop', zoom=(1.0, 1.08), pops=[pk('Không cần', 'KHÔNG CẦN!', R, True, 950, 1.2), pk('ngủ', 'NGỦ TRƯA\n90 PHÚT!', Y, True, 950, 1.8), pk(5.52, 'KỶ LUẬT\nKHÓC!', R, True, 950, 1.5)],
             fx=[('zzz', 'ngủ', dict(pos=(0.80, 0.18)))], sfx=[('bonk', 'ngủ')]),
    19: dict(subj='hop', zoom=(1.0, 1.07), pops=[pk(0.78, 'CR7 KHẮP NƠI', Y, True, 470, 1.8), pk('thương hiệu', 'CẢ MỘT\nTHƯƠNG HIỆU!', G, True, 470, 1.3), pk(4.58, 'THẤY MẶT\nMÌNH!', R, True, 470, 2.4)],
             fx=[('sparkle', 'thương hiệu')]),
    20: dict(subj='sway', zoom=(1.0, 1.08), pops=[pk(1.26, 'LÉN ĂN PHỞ!', Y, True, 470, 1.1), pk(2.42, 'MƯỜI CÁI\nĐIỆN THOẠI!', R, True, 470, 2.4), pk('quên đi', 'QUÊN ĐI!', Y, True, 470)],
             fx=[('camflash', 'phở')], sfx=[('click', 'phở')]),
    21: dict(subj='siuuu', zoom=(1.0, 1.05), pops=[pk(4.56, '41 TUỔI\nVẪN PRESSING!', Y, True, 470, 1.8)]),
    22: dict(subj='headshake', zoom=(1.0, 1.11), pops=[pk('Penaldo', 'PENALDO', R, True, 470, 1.4), pk(4.42, 'CHỊ BẢY', Y, True, 470, 1.2), pk('già rồi', 'GIÀ RỒI CÒN CỐ', OR, True, 470, 1.9)],
             fx=[('vig', None)], sfx=[('bonk', 0.5)]),
    23: dict(subj='hop', zoom=(1.0, 1.07), pops=[pk('về nhà', 'VỀ NHÀ!', G, True, 470, 1.2), pk(2.34, 'GEORGINA\n+ 5 NHÓC', Y, False, 470, 1.6), pk(4.18, 'CHƯA ĐỨA NÀO\nCHỊU NGỦ!', R, True, 470, 1.9)],
             fx=[('hearts', 2.4)], sfx=[('twinkle', 2.4)]),
    24: dict(subj='sway', zoom=(1.0, 1.07), pops=[pk('là bố', 'LÀ BỐ,\nLÀ CON!', Y, True, 470, 2.0)],
             fx=[('hearts', 'là bố')], sfx=[('twinkle', 'là bố')]),
    25: dict(subj='sad', zoom=(1.0, 1.08), pops=[pk('kỷ luật', 'KỶ LUẬT\nHY SINH', Y, True, 470, 1.8), pk(6.24, '1000 NGÀY\nKHÔNG NGHỈ', R, True, 470, 1.9)],
             fx=[('vig', None)]),
    26: dict(subj='wake', zoom=(1.0, 1.07), pops=[pk('tỉnh dậy', 'TỈNH DẬY!', Y, True, 470), pk('là mơ', 'HÓA RA\nLÀ MƠ!', CY, True, 470, 1.6), pk('bánh mì', 'BÁNH MÌ\n+ TRÀ ĐÁ', OR, False, 470, 1.9)],
             fx=[('shock', 'tỉnh dậy')], sfx=[('sting', 'tỉnh dậy')]),
    27: dict(subj='sad', zoom=(1.0, 1.08), pops=[pk('thở dài', 'THỞ DÀI...', WH, False, 470, 1.2), pk(3.32, 'LÀM DÂN\nTHƯỜNG!', Y, True, 470, 1.7), pk(6.42, 'KHỎI CHẠY\nLÚC 6 GIỜ!', R, True, 470, 2.0)],
             fx=[('sweat', 'thở dài')], sfx=[('bonk', 'chạy')]),
    28: dict(subj='wave', zoom=(1.0, 1.07), pops=[pk(0.0, 'TUI LÀ BO\nKHÔNG GIỚI HẠN', Y, True, 560, 1.7), pk(4.3, 'BẠN CHỌN AI?', Y, True, 560, 1.8), pk(7.8, 'THEO DÕI\nKÊNH BO!', G, True, 560, 3.2)],
             fx=[('sparkle', 0.3), ('confetti', 'theo dõi')], sfx=[('twinkle', 'theo dõi')]),
}


# ---------------------------------------------------------------- tìm mốc thời gian theo từ
def strip(s):
    s = unicodedata.normalize('NFD', s.lower().replace('đ', 'd'))
    return re.sub(r'[^a-z0-9 ]', '', ''.join(c for c in s if unicodedata.category(c) != 'Mn'))


def find_time(i, key, after=0.0):
    toks = strip(key).split()
    ws = WORDS.get(f'{i:02d}', [])
    sw = [strip(w[0]).replace(' ', '') for w in ws]
    for k in range(len(ws)):
        if ws[k][1] < after: continue
        t0 = toks[0]
        if sw[k] == t0 or (len(t0) >= 4 and sw[k][:4] == t0[:4]):
            ok = True
            for j in range(1, min(len(toks), 2)):
                if k + j >= len(ws) or not (sw[k + j][:3] == toks[j][:3]): ok = False
            if ok: return ws[k][1]
    disp = strip(TEXT[i - 1]); pos = disp.find(' '.join(toks))
    if pos < 0: pos = disp.find(toks[0])
    if pos < 0: return None
    return max(after, DUR[f'{i:02d}'] * pos / max(len(disp), 1))


def plan(i):
    """Danh sách popup, hiệu ứng, tiếng động của cảnh i, mọi mốc là giây trong cảnh."""
    cfg = CFG[i]; pops = []; last = 0.0
    for p in cfg.get('pops', []):
        ft = p['key'] / SPEED if isinstance(p['key'], (int, float)) else find_time(i, p['key'], after=max(last - 0.3, 0.0))
        if ft is None: ft = last + 0.5
        last = ft; t0 = max(LEAD + ft + p['off'], 0.2); pops.append(dict(p, t0=t0))
    for k, p in enumerate(pops):
        nxt = pops[k + 1]['t0'] - 0.06 if k + 1 < len(pops) else D[i] - 0.05
        p['t1'] = min(p['t0'] + p['hold'], nxt, D[i] - 0.05)
        if p['t1'] - p['t0'] < 0.5: p['t1'] = min(p['t0'] + 0.5, (pops[k + 1]['t0'] - 0.02) if k + 1 < len(pops) else D[i] - 0.02)
    tm = lambda key: (LEAD + (find_time(i, key) or 0.5)) if isinstance(key, str) else (key or 0.0)
    fx = []
    for f in cfg.get('fx', []):
        d = dict(k=f[0], t0=tm(f[1]) - (0.05 if isinstance(f[1], str) else 0)); d.update(f[2] if len(f) > 2 else {}); fx.append(d)
    sfx = [(s[0], tm(s[1]) - 0.04) for s in cfg.get('sfx', [])]
    trig = tm(cfg['trig']) if 'trig' in cfg else 1.0
    return dict(pops=pops, fx=fx, sfx=sfx, trig=trig)


# ---------------------------------------------------------------- chữ popup
_pc = {}
def pop_sprite(text, col, maxw=int(W * 0.95), maxh=780, size0=330):
    key = (text, col)
    if key in _pc: return _pc[key]
    lines = text.split('\n')
    if len(lines) == 1 and len(text) > 9 and ' ' in text:      # tự xuống dòng để chữ to hơn
        ws = text.split(' '); best = None
        for k in range(1, len(ws)):
            l1, l2 = ' '.join(ws[:k]), ' '.join(ws[k:]); sc = abs(len(l1) - len(l2))
            if best is None or sc < best[0]: best = (sc, [l1, l2])
        lines = best[1]
    size = size0
    while size > 60:
        font = ImageFont.truetype('C:/Windows/Fonts/seguibl.ttf', size); sw = max(int(size * 0.085), 6)
        wmax = max(font.getbbox(l, stroke_width=sw)[2] - font.getbbox(l, stroke_width=sw)[0] for l in lines)
        hh = len(lines) * int(size * 1.08)
        if wmax <= maxw - 2 * sw and hh <= maxh: break
        size -= 6
    lh = int(size * 1.08); pad = sw + 12
    im = Image.new('RGBA', (wmax + 2 * pad, lh * len(lines) + 2 * pad + 14), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines):
        bb = font.getbbox(l, stroke_width=sw); x = (im.width - (bb[2] - bb[0])) // 2 - bb[0]; y = pad + k * lh - bb[1] + int(size * 0.12)
        d.text((x, y + 12), l, font=font, fill=(0, 0, 0, 120), stroke_width=sw, stroke_fill=(0, 0, 0, 120))
        d.text((x, y), l, font=font, fill=col + (255,), stroke_width=sw, stroke_fill=(12, 12, 28, 255))
        # viền sáng nhẹ phía trên cho nổi
        d.text((x, y - 3), l, font=font, fill=tuple(min(c + 40, 255) for c in col) + (255,))
        d.text((x, y), l, font=font, fill=col + (255,))
    _pc[key] = np.array(im); return _pc[key]


def paste(f, spr, cx, cy, sc=1.0, rot=0.0, alpha=1.0):
    h, w = spr.shape[:2]; nw, nh = max(int(w * sc), 2), max(int(h * sc), 2)
    s2 = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_LINEAR if sc < 1.5 else cv2.INTER_CUBIC)
    if rot:
        Mr = cv2.getRotationMatrix2D((nw / 2, nh / 2), rot, 1.0); s2 = cv2.warpAffine(s2, Mr, (nw, nh), flags=cv2.INTER_LINEAR)
    x = int(cx - nw / 2); y = int(cy - nh / 2)
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + nw, W), min(y + nh, H)
    if x1 <= x0 or y1 <= y0: return
    sub = s2[y0 - y:y1 - y, x0 - x:x1 - x]; a = sub[..., 3:4].astype(np.float32) / 255.0 * alpha
    f[y0:y1, x0:x1] = (sub[..., :3] * a + f[y0:y1, x0:x1] * (1 - a)).astype(np.uint8)


def draw_pop(f, p, t):
    u = t - p['t0']
    if u < 0 or t > p['t1']: return
    spr = pop_sprite(p['text'], p['col'])
    sc = 0.2 + 0.8 * E.ease_out_back(u / 0.24)
    sc *= 1 + 0.025 * math.sin(2 * math.pi * 4.2 * u) * math.exp(-1.2 * u) + 0.012 * math.sin(2 * math.pi * 1.6 * u)
    rot = (p['rot'] if p['rot'] is not None else -2.5) + 3.0 * math.sin(2 * math.pi * 3.0 * u) * math.exp(-2.0 * u)
    left = p['t1'] - t; alpha = 1.0
    if left < 0.18: k = left / 0.18; sc *= 0.75 + 0.25 * k; alpha = k
    y = p['y'] - 14 * E.smooth(u / 0.3)
    paste(f, spr, W / 2, y, sc, rot, alpha)


# ---------------------------------------------------------------- sprite hiệu ứng
def _heart():
    S = 150; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); pts = []
    for a in np.linspace(0, 2 * np.pi, 90):
        pts.append((S / 2 + 16 * math.sin(a) ** 3 * 3.7, S / 2 + 6 - (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * 3.7))
    d.polygon(pts, fill=(255, 84, 122, 255)); d.line(pts + [pts[0]], fill=(120, 20, 50, 255), width=7, joint='curve')
    d.ellipse((38, 38, 62, 58), fill=(255, 190, 205, 255)); return np.array(im)


def _coin():
    S = 110; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6, 6, S - 6, S - 6), fill=(255, 196, 40, 255), outline=(110, 70, 10, 255), width=7)
    d.ellipse((22, 22, S - 22, S - 22), outline=(255, 235, 140, 255), width=5)
    f = ImageFont.truetype('C:/Windows/Fonts/seguibl.ttf', 52); d.text((S / 2, S / 2 + 2), '$', font=f, anchor='mm', fill=(120, 76, 10, 255)); return np.array(im)


def _z(size=110):
    return E.text_sprite('Z', size, fill=(255, 255, 255), stroke=(40, 60, 140), sw=10)


def _conf(col):
    im = np.zeros((26, 40, 4), np.uint8); im[..., :3] = col; im[..., 3] = 255; return im


HEART, COIN = _heart(), _coin()
CONF = [_conf(c) for c in [(255, 80, 90), (255, 220, 40), (80, 200, 255), (110, 230, 120), (255, 150, 220)]]
RNG = np.random.RandomState(11)
SPARK = [(int(RNG.uniform(40, W - 40)), int(RNG.uniform(120, H * 0.55)), RNG.uniform(0, 1), RNG.uniform(1.3, 2.6)) for _ in range(46)]
HEARTS = [(RNG.uniform(0.2, 0.8), RNG.uniform(0, 1), RNG.uniform(0.6, 1.2), RNG.uniform(0, 6.28)) for _ in range(14)]
COINS = [(RNG.uniform(0.05, 0.95), RNG.uniform(0, 1.2), RNG.uniform(500, 900), RNG.uniform(0, 6.28)) for _ in range(26)]
CONFS = [(RNG.uniform(0.02, 0.98), RNG.uniform(0, 1.0), RNG.uniform(420, 820), RNG.uniform(0, 6.28), RNG.randint(0, 5)) for _ in range(70)]
VIG = E.vignette_mask()


def run_fx(f, t, fx, S, head):
    k = fx['k']; u = t - fx['t0']
    if u < 0: return f
    pos = fx.get('pos'); hp = (int(pos[0] * W), int(pos[1] * H)) if pos else head
    if k == 'shock':
        f = E.shock_lines(f, hp, u / 0.7)
    elif k == 'sweat':
        for ox, t0 in [(-95, 0.15), (105, 0.5), (10, 0.85)]: f = E.sweat(f, hp[0] + ox, hp[1] - 20, u, t0)
    elif k == 'sparkle':
        if u < 2.4: f = E.sparkle(f, SPARK, u, H * 0.55)
    elif k == 'flash':
        f = E.blend_white(f, 0.45 * math.exp(-12 * u))
    elif k == 'shake':
        pass
    elif k == 'hearts' and u < 3.2:
        for (x, st, sp, ph) in HEARTS:
            uu = u - st * 1.4
            if uu < 0: continue
            y = H * 0.62 - 560 * uu * sp * 0.6; a = min(uu / 0.3, 1) * max(1 - uu / 1.9, 0)
            if a > 0: paste(f, HEART, x * W + 30 * math.sin(uu * 3 + ph), y, 0.45 + 0.35 * sp, 8 * math.sin(uu * 4 + ph), a)
    elif k == 'coins' and u < 3.0:
        for (x, st, sp, ph) in COINS:
            uu = u - st
            if uu < 0: continue
            y = -80 + sp * uu * 1.4 + 400 * uu * uu * 0.4
            if y < H + 80: paste(f, COIN, x * W, y, 0.55 + 0.3 * math.sin(ph) ** 2, math.degrees(ph + uu * 5), 1.0)
    elif k == 'confetti' and u < 4.0:
        for (x, st, sp, ph, ci) in CONFS:
            uu = u - st
            if uu < 0: continue
            y = -40 + sp * uu * 1.2 + 90 * uu * uu
            if y < H + 40: paste(f, CONF[ci], x * W + 40 * math.sin(uu * 4 + ph), y, 1.0, math.degrees(uu * 6 + ph), 1.0)
    elif k == 'zzz':
        x0, y0 = hp
        for n in range(3):
            uu = (u * 0.7 - n * 0.33) % 1.0
            paste(f, _z(80 + 50 * n), x0 + 70 * n + 20 * math.sin(uu * 6), y0 - 260 * uu, 0.6 + 0.6 * uu, 10 * math.sin(uu * 5), min(uu / 0.15, 1) * (1 - uu))
    elif k == 'camflash':
        rs = np.random.RandomState(int(u * 7) + 3)
        for n in range(3):
            ph = (u * 3.1 + n * 0.37) % 1.0
            if ph < 0.1:
                cx, cy = rs.uniform(60, W - 60), rs.uniform(500, 1200); r = int(70 + 90 * (1 - ph / 0.1))
                ov = f.copy(); cv2.circle(ov, (int(cx), int(cy)), r, (255, 255, 255), -1, cv2.LINE_AA)
                for ang in range(0, 360, 45): cv2.line(ov, (int(cx), int(cy)), (int(cx + 2.2 * r * math.cos(math.radians(ang))), int(cy + 2.2 * r * math.sin(math.radians(ang)))), (255, 255, 255), 5, cv2.LINE_AA)
                f = cv2.addWeighted(ov, 0.85 * (1 - ph / 0.1), f, 1 - 0.85 * (1 - ph / 0.1), 0)
    elif k == 'vig':
        v = VIG * (0.5 * E.smooth(u / 2.0)); f = (f.astype(np.float32) * (1 - v)).astype(np.uint8)
    return f


# ---------------------------------------------------------------- chuyển động nhân vật
def subj_params(kind, t, tr, env):
    dx = dy = th = 0.0; sx = sy = 1.0
    sy += 0.003 + 0.003 * math.sin(2 * math.pi * 0.8 * t)
    if kind == 'sway':
        th = 0.010 * math.sin(2 * math.pi * 0.45 * t); dx = 5 * math.sin(2 * math.pi * 0.3 * t)
    elif kind == 'wave':
        th = 0.018 * math.sin(2 * math.pi * 1.1 * t); dy = -4 * abs(math.sin(2 * math.pi * 0.9 * t))
    elif kind == 'shake':
        k = min(t / 0.5, 1); th = 0.022 * k * math.sin(2 * math.pi * 2.2 * t); dx = 6 * k * math.sin(2 * math.pi * 2.2 * t)
    elif kind == 'shock':
        a, u = tr - 0.35, t - tr
        if a <= t < tr:
            q = E.smooth((t - a) / 0.35); sy *= 1 - 0.045 * q; sx *= 1 + 0.03 * q
        elif t >= tr:
            q = u / 0.65; kk = E.ease_out_back(min(q * 1.4, 1)); sy *= 0.955 + 0.12 * kk - 0.07 * E.smooth(q); sx *= 1.03 - 0.05 * E.smooth(q)
            dy = -55 * math.sin(math.pi * min(q * 1.3, 1)); th = -0.03 * math.sin(math.pi * min(q * 1.3, 1))
            tr_ = math.exp(-0.45 * u); th += 0.012 * tr_ * math.sin(2 * math.pi * 14 * t); dx += 3.0 * tr_ * math.sin(2 * math.pi * 17 * t)
    elif kind == 'cheer':
        u = t - tr
        if 0 <= u < 0.55:
            q = u / 0.55; dy = -48 * math.sin(math.pi * q); sy *= 1 + 0.05 * math.sin(math.pi * q); sx *= 1 - 0.02 * math.sin(math.pi * q)
        elif u >= 0.55:
            v = u - 0.55; k = math.exp(-6 * v) * math.cos(2 * math.pi * 3 * v); sy *= 1 - 0.06 * k; sx *= 1 + 0.04 * k
            dy = -7 * abs(math.sin(2 * math.pi * 1.7 * t)) * (0.4 + 0.6 * math.exp(-0.5 * v))
        th = 0.012 * math.sin(2 * math.pi * 0.9 * t)
    elif kind == 'wag':
        u = t - tr
        if u >= 0: th = 0.035 * math.sin(2 * math.pi * 3.2 * u) * math.exp(-1.0 * u); dx = 8 * math.sin(2 * math.pi * 3.2 * u) * math.exp(-1.0 * u)
        else: th = 0.01 * math.sin(2 * math.pi * 0.5 * t)
    elif kind == 'sad':
        q = E.smooth(t / 1.4); dy = 10 * q; sy *= 1 - 0.008 * q; th = 0.008 * math.sin(2 * math.pi * 0.35 * t)
    elif kind == 'phone':
        th = 0.010 * math.sin(2 * math.pi * 0.7 * t); dy = -6 * abs(math.sin(2 * math.pi * 0.6 * t)); dx = 4 * math.sin(2 * math.pi * 1.3 * t)
    elif kind == 'lift':
        ph = 2 * math.pi * 0.85 * t; dy = -14 * abs(math.sin(ph / 2)); sy *= 1 + 0.015 * math.sin(ph); sx *= 1 - 0.008 * math.sin(ph)
    elif kind == 'hop':
        ph = 2 * math.pi * 1.1 * t; dy = -16 * abs(math.sin(ph / 2)); sy *= 1 + 0.012 * math.cos(ph); th = 0.012 * math.sin(ph / 2)
    elif kind == 'nod':
        th = 0.008 * math.sin(2 * math.pi * 0.5 * t); dy = 7 * math.sin(2 * math.pi * 1.0 * t) ** 2
    elif kind == 'headshake':
        k = min(t / 0.8, 1); th = 0.05 * math.sin(2 * math.pi * 0.9 * t) * k; dy = 18 * E.smooth(t / 0.7); sy *= 1 - 0.012 * E.smooth(t / 0.7)
    elif kind == 'wake':
        u = t
        if u < 0.7:
            kk = E.ease_out_back(u / 0.5); sy *= 0.88 + 0.12 * kk; sx *= 1.07 - 0.07 * kk
        th = 0.012 * math.sin(2 * math.pi * 0.7 * t)
    # nhép theo giọng
    sy *= 1 + 0.012 * env; sx *= 1 - 0.005 * env; dy -= 3.0 * env
    return dx, dy, sx, sy, th


# ---------------------------------------------------------------- âm thanh
SR = 44100
def load_audio(path, ss=0.0):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def put_audio(track, x, t0, gain=1.0):
    i = int(t0 * SR)
    if i < 0: return
    n = min(len(x), len(track) - i)
    if n > 0: track[i:i + n] += x[:n] * gain
def tone(f0, f1, dur, amp=0.5, decay=6.0):
    t = np.arange(int(dur * SR)) / SR; f = f0 + (f1 - f0) * t / dur
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * amp * np.exp(-decay * t)).astype(np.float32)
def noise_band(dur, lo, hi, amp=0.3, env=None, seed=5):
    n = int(dur * SR); x = np.random.RandomState(seed).randn(n).astype(np.float32)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR); X[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(X, n).astype(np.float32); y /= np.abs(y).max() + 1e-6
    return y * amp * (env(np.arange(n) / SR) if env else 1.0)
def s_pop(): return tone(520, 980, 0.10, 0.5, 14) + 0.0 * tone(1, 1, 0.10)
def s_boom(): return tone(95, 32, 0.9, 0.9, 4.5) + noise_band(0.9, 40, 400, 0.6, lambda t: np.exp(-9 * t))
def s_whoosh():
    d = 0.55; n = np.random.RandomState(9).randn(int(d * SR)).astype(np.float32); t = np.arange(len(n)) / SR
    out = np.zeros_like(n); lp = 0.0
    for i in range(len(n)): a = 0.03 + 0.55 * (i / len(n)) ** 2; lp += a * (n[i] - lp); out[i] = lp
    return out / (np.abs(out).max() + 1e-6) * 0.5 * np.sin(np.pi * t / d) ** 1.5
def s_sting(): return np.concatenate([tone(1100, 900, 0.14, 0.4, 8), tone(900, 650, 0.2, 0.4, 7)])
def s_bonk(): return tone(260, 150, 0.45, 0.5, 5)
def s_ding(): return tone(1320, 1320, 0.5, 0.35, 5) + tone(1980, 1980, 0.5, 0.2, 6)
def s_kaching(): return np.concatenate([noise_band(0.05, 2000, 8000, 0.4, lambda t: np.exp(-40 * t)), tone(2200, 2200, 0.5, 0.35, 5) * 0.8])
def s_click(): return noise_band(0.06, 1500, 9000, 0.7, lambda t: np.exp(-60 * t)) + tone(900, 400, 0.06, 0.3, 30)
def s_twinkle(): return np.concatenate([tone(1175, 1175, 0.12, 0.3, 9), tone(1480, 1480, 0.12, 0.3, 9), tone(1760, 1760, 0.3, 0.3, 6)])
def s_crowd(): return noise_band(1.8, 300, 3500, 0.5, lambda t: np.minimum(t / 0.15, 1) * np.exp(-1.6 * t))
SFX = {'pop': (s_pop, 0.30), 'boom': (s_boom, 0.55), 'whoosh': (s_whoosh, 0.55), 'sting': (s_sting, 0.5), 'bonk': (s_bonk, 0.5), 'ding': (s_ding, 0.5),
       'kaching': (s_kaching, 0.5), 'click': (s_click, 0.5), 'twinkle': (s_twinkle, 0.45)}


def build_audio(PL):
    tr = np.zeros(int(TOTAL * SR) + SR, np.float32)
    for i in SCN:
        if i: put_audio(tr, load_audio(VOICE / f'vi_{i:02d}.mp3'), START[i] + LEAD)
        pl = PL[i]
        for p in pl['pops']:
            put_audio(tr, SFX['boom' if p['big'] and p['text'] in ('SÁU MÚI!', 'PENALDO', 'KHÔNG ĐỜI NÀO!', 'CR7 KHẮP NƠI') else 'pop'][0](), START[i] + p['t0'], SFX['pop'][1] if not p['big'] else 0.38)
        for (name, t) in pl['sfx']:
            put_audio(tr, SFX[name][0](), START[i] + t, SFX[name][1])
        if i not in (0, 1, 8, 14) and i != 28: put_audio(tr, SFX['whoosh'][0](), START[i] - 0.1 if i > 1 else 0, 0.22)
    # hook cảnh 0
    h0 = START[0]; put_audio(tr, s_crowd(), h0, 0.30); put_audio(tr, s_whoosh(), h0 + HK['jump'] - 0.05, 0.8); put_audio(tr, s_boom(), h0 + HK['land'], 0.95); put_audio(tr, s_crowd(), h0 + HK['land'], 0.45)
    # cảnh 21: tiếng nhảy, bụp, khán giả
    t21 = START[21]; tl, tj = T21['land'], T21['jump']
    put_audio(tr, s_whoosh(), t21 + tj - 0.05, 0.8); put_audio(tr, s_boom(), t21 + tl, 0.9); put_audio(tr, s_crowd(), t21 + tl, 0.35)
    music = load_audio(MUSIC, 20.0)
    if len(music) < len(tr): music = np.tile(music, int(len(tr) / len(music)) + 1)
    music = music[:len(tr)]; fade = np.ones(len(music), np.float32); fi = int(1.5 * SR); fo = int(3 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    tr += music * fade * 0.10
    tr = tr / max(np.abs(tr).max(), 1.0) * 0.95
    with wave.open(str(B / 'audio.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((tr[:int(TOTAL * SR)] * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- cảnh 21 (Siuuu)
def _t21():
    ft = None
    for w, s, e in WORDS.get('21', []):
        if strip(w).startswith('siu') or strip(w).startswith('xiu') or strip(w).startswith('xu'): ft = s
    land = LEAD + (DUR['21'] - 0.43 if ft is None else ft + 0.55)
    return dict(land=land, jump=land - 0.9, crouch=land - 1.3)
T21 = _t21()
HK = dict(crouch=0.30, jump=0.55, land=1.25)


# ---------------------------------------------------------------- kết xuất cảnh
def load_env(i):
    if i == 0: return np.zeros(int(D[0] * FPS) + 2, np.float32)
    a = load_audio(VOICE / f'vi_{i:02d}.mp3'); n = int(D[i] * FPS) + 2; env = np.zeros(n, np.float32); hop = SR // FPS
    for k in range(n):
        s = int((k / FPS - LEAD) * SR)
        if 0 <= s < len(a): seg = a[s:s + hop * 2]; env[k] = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0
    env = env / (np.percentile(env, 95) + 1e-6); env = np.clip(env, 0, 1)
    return cv2.GaussianBlur(env[None, :], (0, 0), 1.2)[0]


def load_bo(i):
    nm = EMO_FILE.get(EMO[i], f'bo_{EMO[i]}')
    im = Image.open(P.parent / f'build_vi/{nm}.png').convert('RGBA'); im = im.resize((int(im.width * 330 / im.height), 330), Image.LANCZOS); return np.array(im)


def bo_draw(f, png, t, env):
    k = 0.72 + 0.88 * (1 - E.smooth((t - 1.4) / 0.4))   # to ~1.4s đầu (x1.6) rồi thu nhỏ (x0.72)
    png = cv2.resize(png, (int(png.shape[1] * k), int(png.shape[0] * k)), interpolation=cv2.INTER_AREA)
    h, w = png.shape[:2]; x = 14; y = int(1450 - h + 6 * math.sin(2 * math.pi * t * 2.4) - 10 * env)
    a = png[..., 3:4].astype(np.float32) / 255.0 * min(t / 0.18, 1.0)
    sub = f[y:y + h, x:x + w]; f[y:y + h, x:x + w] = (png[..., :3] * a + sub * (1 - a)).astype(np.uint8)


class Ctx: pass


def make_ctx(i):
    c = Ctx(); c.i = i; c.cfg = CFG[i]; c.pl = plan(i); c.env = load_env(i)
    c.bo = None if i in NO_BO else load_bo(i)
    if i in SPLIT:
        img = E.cover(cv2.cvtColor(cv2.imread(str(E.RAW / f's{i:02d}.jpg')), cv2.COLOR_BGR2RGB)); c.img = img
    else:
        c.S = E.Scene('s21' if i == 0 else f's{i:02d}', plate_path=E.RAW / 'p21.jpg' if i in (0, 21) else None)
    return c


def zoom_at(c, t):
    z0, z1 = c.cfg['zoom']; p = t / D[c.i]
    return z0 + (z1 - z0) * p + 0.05 * math.exp(-10 * t)


def frame_split(c, t):
    i = c.i; env = c.env[min(int(t * FPS), len(c.env) - 1)]; p = t / D[i]
    out = np.zeros((H, W, 3), np.uint8); hw = W // 2
    for side in (0, 1):
        pan = c.img[:, side * hw:(side + 1) * hw]
        z = 1.07 + 0.02 * p + 0.04 * math.exp(-9 * t)
        if side == 0:
            dy = 8 * math.sin(2 * math.pi * 0.5 * t); dx = -6 * p; th = 0.0
            if i == 8: z += 0.008 * math.sin(2 * math.pi * 0.35 * t)
        else:
            sl = 1 - E.smooth(t / 0.35); dx = 150 * sl + 5 * math.sin(2 * math.pi * 0.7 * t)
            dy = (-16 * abs(math.sin(2 * math.pi * 1.35 * t)) if i == 8 else 8 * math.sin(2 * math.pi * 0.6 * t + 1)); th = 0.0
        M = np.float32([[z, 0, hw / 2 * (1 - z) + dx], [0, z, H / 2 * (1 - z) + dy + (-env * 6 if side == 1 else 0)]])
        out[:, side * hw:(side + 1) * hw] = cv2.warpAffine(pan, M, (hw, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    cv2.rectangle(out, (hw - 6, 0), (hw + 6, H), (12, 12, 28), -1)
    return out


def frame(c, t):
    i = c.i; cfg = c.cfg; pl = c.pl; env = float(c.env[min(int(t * FPS), len(c.env) - 1)])
    if i in SPLIT:
        f = frame_split(c, t); head = (W // 2, H // 3)
    else:
        S = c.S; hgt = S.foot - S.head_y; p = t / D[i]
        z = zoom_at(c, t); pan = cfg.get('pan', 0) * (p - 0.5)
        sh = (0.0, 0.0)
        for pp in pl['pops']:
            if pp['big'] and t >= pp['t0']:
                a, b = E.shake(t, pp['t0'], 12); sh = (sh[0] + a, sh[1] + b)
        for fx in pl['fx']:
            if fx['k'] == 'shake' and t >= fx['t0']:
                a, b = E.shake(t, fx['t0'], 20); sh = (sh[0] + a, sh[1] + b)
        if i in (0, 21): f = frame21(c, t, z, pan, sh, env)
        else:
            dx, dy, sx, sy, th = subj_params(cfg['subj'], t, pl['trig'], env)
            zf = z + 0.012 * p
            bg = S.background(zoom=z, dx=pan * 0.55 + sh[0] * 0.5, dy=sh[1] * 0.5)
            f = bg
            if cfg['subj'] in ('hop', 'cheer', 'lift'):
                lift = max(-dy, 0) / 60.0; f = S.shadow(f, S.cx + dx, S.foot + 6, 150 * (1 - 0.3 * lift), 22, 0.28 * (1 - 0.3 * lift))
            f = S.put(f, dx=dx, dy=dy, sx=sx, sy=sy, th=th, zoom=zf, cam=(pan + sh[0] * 0.5, sh[1] * 0.5))
        head = (int(S.cx - 10), int(S.head_y + 0.12 * hgt))
    f = np.ascontiguousarray(f)
    for fx in pl['fx']: f = run_fx(f, t, fx, None, head)
    if c.bo is not None: bo_draw(f, c.bo, t, env)
    for pp in pl['pops']:
        if pp['big'] and 0 <= t - pp['t0'] < 0.09: f = E.blend_white(f, 0.28 * (1 - (t - pp['t0']) / 0.09))
        draw_pop(f, pp, t)
    return f


def frame21(c, t, z, pan, sh, env):
    S = c.S; hgt = S.foot - S.head_y; TT = HK if c.i == 0 else T21; tl, tj, tc = TT['land'], TT['jump'], TT['crouch']
    sx = sy = 1.0; dy = dx = th = 0.0; flip = 1.0; shk = 1.0
    if t < tc:
        ph = 2 * math.pi * 2.2 * t
        dy = -20 * abs(math.sin(ph)); dx = 8 * math.sin(ph / 2); th = 0.015 * math.sin(ph / 2)
        sy = 1 + 0.03 * math.cos(ph * 2); sx = 1 - 0.015 * math.cos(ph * 2); shk = 1 - 0.25 * abs(math.sin(ph))
    elif t < tj:
        u = E.smooth((t - tc) / (tj - tc)); sy = 1 - 0.14 * u; sx = 1 + 0.07 * u
    elif t < tl:
        u = (t - tj) / (tl - tj); dy = -360 * math.sin(math.pi * u); sy = 1.07 - 0.06 * u; sx = 0.99
        cs = math.cos(2 * math.pi * u); flip = cs if abs(cs) > 0.05 else (0.05 if cs >= 0 else -0.05); shk = 1 - 0.55 * math.sin(math.pi * u)
    else:
        u = t - tl; k = math.exp(-7 * u) * math.cos(2 * math.pi * 3.2 * u)
        sy = 1 - 0.15 * k + 0.012 * math.sin(2 * math.pi * 0.9 * t); sx = 1 + 0.10 * k
    z = z + (0.05 * math.exp(-7 * (t - tl)) if t >= tl else 0)
    a, b = E.shake(t, tl, 26); sh = (sh[0] + a * 0.6, sh[1] + b * 0.6)
    wave_amp = 4 + 12 * E.smooth((t - tl) / 0.5)
    f = S.background(zoom=z, dx=sh[0], dy=sh[1], waves=((0, H * 0.52, wave_amp, 170, 1.6, t),))
    if t >= tl - 0.05: f = E.sparkle(f, SPARK, t - tl, H * 0.5)
    f = S.shadow(f, S.cx + dx, S.foot + 6, 150 * shk, 22 * shk, 0.30 * shk)
    f = S.put(f, dx=dx, dy=dy, sx=sx * flip, sy=sy, th=th, zoom=z, cam=(sh[0], sh[1]))
    if t >= tl:
        u = t - tl
        f = E.dust(f, (S.foot_l + 20, S.foot_r - 20), S.foot, u / 0.8)
        f = E.speed_lines(f, (S.cx, (S.head_y + S.foot) / 2), t, 0.55 * math.exp(-3.0 * u), inner=300)
        f = E.blend_white(f, 0.6 * math.exp(-15 * u))
        sc = 0.3 + 0.7 * E.ease_out_back((u - 0.03) / 0.3) + (0.03 * math.sin(2 * math.pi * 3 * t) if u > 0.4 else 0)
        if u >= 0.03 and (c.i != 0 or u < 0.8): f = E.paste_rgba(f, E.text_sprite('SIUUU!', 270), (W / 2, 560), sc, rot=-3)
    return f


def render_clip(i):
    out = B / f'clip_{i:02d}.mp4'; c = make_ctx(i); n = int(round(D[i] * FPS))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    for k in range(n): p.stdin.write(np.ascontiguousarray(frame(c, k / FPS)).tobytes())
    p.stdin.close(); p.wait(); return i


# ---------------------------------------------------------------- phụ đề
GIU = ['đồng hồ', 'báo thức', 'Cristiano Ronaldo', 'Face ID', 'siêu xe', 'thay đồ', 'thương hiệu', 'ngủ trưa', 'chín mươi', 'bốn mươi', 'sáu múi', 'hai ngấn', 'tài khoản',
       'ngân hàng', 'một ngày', 'năm phút', 'đau lưng', 'xem Netflix', 'ghi bàn', 'phòng thay', 'cửa hàng', 'mấy chục', 'hàng triệu', 'nghìn đô', 'suy nghĩ', 'kỷ luật',
       'đỉnh cao', 'một phần', 'sự hy sinh', 'ngày làm việc', 'bánh mì', 'trà đá']
def _chunks(text, mx=36):
    parts = re.findall(r'[^.!?:,…]+[.!?:,…]*', text); out = []
    for p in parts:
        words = p.split(); n = -(-len(p.strip()) // mx)
        if n <= 1: out.append(p.strip()); continue
        target = len(p.strip()) / n; cur = ''
        for wd in words:
            if cur and len(cur) + 1 + len(wd) / 2 > target: out.append(cur); cur = wd
            else: cur = (cur + ' ' + wd).strip()
        if cur: out.append(cur)
    m = []
    for c in out:
        if m and len(c) < 9 and len(m[-1]) + 1 + len(c) <= mx + 6: m[-1] += ' ' + c
        else: m.append(c)
    return m
def chunks(text):
    for g in GIU: text = text.replace(g, g.replace(' ', '~'))
    return [c.replace('~', '\\h') for c in _chunks(text)]
def ts(x): return f'{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}'


def build_ass():
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Arial,64,&H00FFFFFF,&H000000FF,&H99000000,&H99000000,1,0,0,0,100,100,0,0,3,14,0,2,70,70,210,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev = []
    for i in SCN:
        if i == 0: continue
        a0 = START[i] + LEAD; a1 = a0 + DUR[f'{i:02d}']
        cs = chunks(TEXT[i - 1]); tot = sum(len(c) for c in cs); t0 = a0
        for k, cx in enumerate(cs):
            t1 = a1 if k == len(cs) - 1 else t0 + (a1 - a0) * len(cx) / tot
            ev.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},Cap,,0,0,0,,{cx}'); t0 = t1
    (B / 'cap.ass').write_text(hdr + '\n'.join(ev) + '\n', encoding='utf-8')


def sh(cmd, **kw): subprocess.run(cmd, check=True, **kw)


def mux(name='tap1_vi_dong.mp4'):
    (B / 'list.txt').write_text('\n'.join(f"file 'clip_{i:02d}.mp4'" for i in SCN), encoding='utf-8')
    sh(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'video.mp4'], cwd=B)
    PL = {i: plan(i) for i in SCN}; build_audio(PL); build_ass(); shutil.copy('C:/Windows/Fonts/arialbd.ttf', B / 'arialbd.ttf')
    out = P.parent / 'out'; out.mkdir(exist_ok=True)
    sh(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'video.mp4', '-i', 'audio.wav', '-vf', 'subtitles=cap.ass:fontsdir=.', '-map', '0:v', '-map', '1:a',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-shortest',
        '-movflags', '+faststart', str(out / name)], cwd=B)
    print('xong', round(TOTAL, 1), 's ->', out / name)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    if mode == 'plan':
        for i in SCN:
            pl = plan(i); print(i, round(D[i], 1), [(p['text'].replace('\n', '/'), round(p['t0'], 2), round(p['t1'], 2)) for p in pl['pops']])
    elif mode == 'stills':
        ids = [int(x) for x in sys.argv[2:]]; outs = []
        for i in ids:
            c = make_ctx(i)
            ts_ = sorted({0.5 * D[i], *[p['t0'] + 0.35 for p in c.pl['pops']], *[min(D[i] - 0.3, f['t0'] + 0.4) for f in c.pl['fx']]})[:5]
            for t in ts_:
                im = frame(c, t); small = cv2.resize(im, (360, 640)); cv2.putText(small, f'{i} t={t:.1f}', (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)
                cv2.putText(small, f'{i} t={t:.1f}', (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2); outs.append(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
        cols = 6; rows = -(-len(outs) // cols); sheet = np.full((rows * 640, cols * 360, 3), 255, np.uint8)
        for k, im in enumerate(outs): sheet[(k // cols) * 640:(k // cols + 1) * 640, (k % cols) * 360:(k % cols + 1) * 360] = im
        cv2.imwrite(str(B / 'stills.jpg'), sheet); print('xong', len(outs))
    elif mode == 'clip':
        for x in sys.argv[2:]: print('clip', render_clip(int(x)), flush=True)
    elif mode == 'all':
        from concurrent.futures import ProcessPoolExecutor
        ids = [int(x) for x in sys.argv[2:]] or list(SCN)
        with ProcessPoolExecutor(max_workers=3) as ex:
            for i in ex.map(render_clip, ids): print('clip', i, flush=True)
        mux()
    elif mode == 'mux':
        mux(*sys.argv[2:3])
