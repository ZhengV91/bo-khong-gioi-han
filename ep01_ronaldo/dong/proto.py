"""Bản thử hoạt hình cắt dán ~20 giây: cảnh 03 (sốc), 21 (Siuuu), 22 (bỏ lỡ cơ hội).
Dùng: python proto.py stills   (xuất vài khung để kiểm)   |   python proto.py render"""
import sys, re, json, math, subprocess, shutil
from pathlib import Path
import numpy as np, cv2
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
import engine as E
from engine import W, H, FPS

P = Path(__file__).parent; B = P / 'build'; B.mkdir(exist_ok=True)
KB = Path(__import__('os').environ.get('BO_DATA') or P.parent); VOICE = KB / 'giong/vi'
DUR = json.load(open(VOICE / 'thoi_luong.json'))
LEAD, TAIL = 0.12, 0.22
CUT21 = 4.40; E21 = 9.66 - CUT21           # đoạn đọc Siuuu trong vi_21
D03 = LEAD + DUR['03'] + TAIL
D21 = LEAD + E21 + TAIL + 1.1
D22 = LEAD + DUR['22'] + TAIL
T_JUMP, T_LAND = 4.05, 4.95


def load_bo(name):
    im = np.array(Image.open(P.parent / f'build_vi/{name}.png').convert('RGBA')); return im


BO = {'soc': load_bo('bo_soc'), 'hao': load_bo('bo_hao_hung'), 'ngan': load_bo('bo_ngan_ngam')}
S03 = E.Scene('s03'); S21 = E.Scene('s21', plate_path=E.RAW / 'p21.jpg'); S22 = E.Scene('s22')
rng = np.random.RandomState(3)
SPARK = [(int(rng.uniform(40, W - 40)), int(rng.uniform(60, H * 0.5)), rng.uniform(0, 1), rng.uniform(1.3, 2.6)) for _ in range(46)]
VIG = E.vignette_mask()


def frame_s03(t):
    S = S03; hgt = S.foot - S.head_y
    # phản ứng sốc tại 0.85s
    sx = sy = 1.0; dy = 0.0; th = 0.0; dx = 0.0
    breath = 0.004 * math.sin(2 * math.pi * 0.8 * t)
    sy += breath
    if 0.5 <= t < 0.85:
        u = E.smooth((t - 0.5) / 0.35); sy *= 1 - 0.045 * u; sx *= 1 + 0.03 * u
    elif 0.85 <= t < 1.5:
        u = (t - 0.85) / 0.65; k = E.ease_out_back(min(u * 1.4, 1)); sy *= 0.955 + 0.12 * k - 0.07 * E.smooth(u); sx *= 1.03 - 0.05 * E.smooth(u)
        dy = -60 * math.sin(math.pi * min(u * 1.3, 1)) ; th = -0.03 * math.sin(math.pi * min(u * 1.3, 1))
    if t >= 1.0:
        tr = math.exp(-0.45 * (t - 1.0)); th += 0.012 * tr * math.sin(2 * math.pi * 14 * t); dx += 3.0 * tr * math.sin(2 * math.pi * 17 * t)
    zoom = 1.0 + 0.07 * t / D03
    sh = E.shake(t, 0.85, 16)
    bg = S.background(zoom=zoom, dx=sh[0] * 0.5, dy=sh[1] * 0.5)
    f = S.put(bg, dx=dx, dy=dy, sx=sx, sy=sy, th=th, zoom=zoom, cam=(sh[0] * 0.5, sh[1] * 0.5))
    head = (S.cx - 10, S.head_y + 0.07 * hgt)
    f = E.shock_lines(f, (int(head[0]), int(head[1])), (t - 0.85) / 0.7)
    for k, (ox, t0) in enumerate([(-95, 1.0), (105, 1.35), (10, 1.7)]):
        f = E.sweat(f, int(head[0] + ox), int(head[1] - 20), t, t0)
    f = E.bo_overlay(f, BO['soc'], t)
    return f


def frame_s21(t):
    S = S21; hgt = S.foot - S.head_y
    sx = sy = 1.0; dy = 0.0; dx = 0.0; th = 0.0; flip = 1.0; shadow_k = 1.0
    if t < 3.65:                                   # chạy nhún tại chỗ: pressing, bứt tốc
        ph = 2 * math.pi * 2.2 * t
        dy = -20 * abs(math.sin(ph)); dx = 8 * math.sin(ph / 2); th = 0.015 * math.sin(ph / 2)
        sy = 1 + 0.03 * math.cos(ph * 2); sx = 1 - 0.015 * math.cos(ph * 2); shadow_k = 1 - 0.25 * abs(math.sin(ph))
    elif t < T_JUMP:                               # ngồi lấy đà
        u = E.smooth((t - 3.65) / (T_JUMP - 3.65)); sy = 1 - 0.14 * u; sx = 1 + 0.07 * u
    elif t < T_LAND:                               # nhảy xoay
        u = (t - T_JUMP) / (T_LAND - T_JUMP)
        dy = -360 * math.sin(math.pi * u); sy = 1.07 - 0.06 * u; sx = 0.99
        c = math.cos(2 * math.pi * u); flip = c if abs(c) > 0.05 else (0.05 if c >= 0 else -0.05)
        shadow_k = 1 - 0.55 * math.sin(math.pi * u)
    else:                                          # tiếp đất: bẹp rồi bật lại
        u = t - T_LAND
        k = math.exp(-7 * u) * math.cos(2 * math.pi * 3.2 * u)
        sy = 1 - 0.15 * k + 0.012 * math.sin(2 * math.pi * 0.9 * t); sx = 1 + 0.10 * k
    z = 1.0 + 0.05 * t / D21 + (0.05 * math.exp(-7 * (t - T_LAND)) if t >= T_LAND else 0)
    sh = E.shake(t, T_LAND, 26)
    wave_amp = 4 + 12 * E.smooth((t - T_LAND) / 0.5)
    bg = S.background(zoom=z, dx=sh[0] * 0.6, dy=sh[1] * 0.6, waves=((0, H * 0.52, wave_amp, 170, 1.6, t),))
    f = bg
    if t >= T_LAND - 0.05:
        f = E.sparkle(f, SPARK, t - T_LAND, H * 0.5)
    f = S.shadow(f, S.cx + dx, S.foot + 6, 150 * shadow_k, 22 * shadow_k, 0.30 * shadow_k)
    f = S.put(f, dx=dx, dy=dy, sx=sx * flip, sy=sy, th=th, zoom=z, cam=(sh[0] * 0.6, sh[1] * 0.6))
    if t >= T_LAND:
        u = t - T_LAND
        f = E.dust(f, (S.foot_l + 20, S.foot_r - 20), S.foot, u / 0.8)
        f = E.speed_lines(f, (S.cx, (S.head_y + S.foot) / 2), t, 0.55 * math.exp(-3.0 * u), inner=300)
        f = E.blend_white(f, 0.6 * math.exp(-15 * u))
        sc = 0.3 + 0.7 * E.ease_out_back((u - 0.03) / 0.3) + (0.03 * math.sin(2 * math.pi * 3 * t) if u > 0.4 else 0)
        if u >= 0.03:
            f = E.paste_rgba(f, E.text_sprite('SIUUU!', 230), (W / 2, 470), sc, rot=-3)
    f = E.bo_overlay(f, BO['hao'], t)
    return f


def frame_s22(t):
    S = S22; hgt = S.foot - S.head_y
    u = E.smooth(t / 0.7)
    dy = 18 * u; sy = 1 - 0.012 * u + 0.008 * math.sin(2 * math.pi * 0.5 * t); sx = 1.0
    th = 0.05 * math.sin(2 * math.pi * 0.9 * t) * min(t / 0.8, 1)
    anchor = (S.cx, S.foot - 0.42 * hgt)
    zoom = 1.0 + 0.11 * (t / D22) ** 1.2
    bg = S.background(zoom=zoom, waves=((0, H * 0.34, 8, 230, 0.8, t),))
    f = S.put(bg, dy=dy, sx=sx, sy=sy, th=th, anchor=anchor, zoom=zoom)
    v = VIG * (0.45 * E.smooth(t / 2.5)); f = (f.astype(np.float32) * (1 - v)).astype(np.uint8)
    f = E.bo_overlay(f, BO['ngan'], t)
    return f


SCENES = [('s03', frame_s03, D03), ('s21', frame_s21, D21), ('s22', frame_s22, D22)]


def sh(cmd, **kw): subprocess.run(cmd, check=True, **kw)


def render_clip(name, fn, D):
    out = B / f'{name}.mp4'; n = int(round(D * FPS))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(np.ascontiguousarray(fn(i / FPS)).tobytes())
    p.stdin.close(); p.wait(); print('clip', name, n, 'khung', flush=True)


# ---------------- âm thanh ----------------
SR = 44100
def load_audio(path, ss=0.0):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', str(path), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def put_audio(track, x, t0, gain=1.0):
    i = int(t0 * SR); n = min(len(x), len(track) - i)
    if n > 0: track[i:i + n] += x[:n] * gain
def tone(f0, f1, dur, amp=0.5, decay=6.0):
    t = np.arange(int(dur * SR)) / SR; f = f0 + (f1 - f0) * t / dur
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * amp * np.exp(-decay * t)).astype(np.float32)
def noise_band(dur, lo, hi, amp=0.3, env=None):
    n = int(dur * SR); x = np.random.RandomState(5).randn(n).astype(np.float32)
    X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR); X[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(X, n).astype(np.float32); y /= np.abs(y).max() + 1e-6
    t = np.arange(n) / SR
    return y * amp * (env(t) if env else 1.0)
def boom():
    return tone(95, 32, 0.9, 0.9, 4.5) + noise_band(0.9, 40, 400, 0.6, lambda t: np.exp(-9 * t))
def whoosh():
    d = 0.55; n = np.random.RandomState(9).randn(int(d * SR)).astype(np.float32); t = np.arange(len(n)) / SR
    out = np.zeros_like(n); lp = 0.0
    for i in range(len(n)):
        a = 0.03 + 0.55 * (i / len(n)) ** 2; lp += a * (n[i] - lp); out[i] = lp
    return out / (np.abs(out).max() + 1e-6) * 0.5 * np.sin(np.pi * t / d) ** 1.5
def sting():
    return np.concatenate([tone(1100, 900, 0.14, 0.4, 8), tone(900, 650, 0.2, 0.4, 7)])
def bonk():
    return tone(260, 150, 0.45, 0.5, 5)


def build_audio(G):
    total = G['end']; tr = np.zeros(int(total * SR) + SR, np.float32)
    put_audio(tr, load_audio(VOICE / 'vi_03.mp3'), G['s03'] + LEAD)
    put_audio(tr, load_audio(VOICE / 'vi_21.mp3', CUT21), G['s21'] + LEAD)
    put_audio(tr, load_audio(VOICE / 'vi_22.mp3'), G['s22'] + LEAD)
    put_audio(tr, sting(), G['s03'] + 0.85, 0.7)
    put_audio(tr, whoosh(), G['s21'] + T_JUMP - 0.05, 0.8)
    put_audio(tr, boom(), G['s21'] + T_LAND, 0.9)
    put_audio(tr, noise_band(1.8, 300, 3500, 0.5, lambda t: np.minimum(t / 0.15, 1) * np.exp(-1.6 * t)), G['s21'] + T_LAND, 0.35)
    put_audio(tr, bonk(), G['s22'] + 0.5, 0.6)
    music = load_audio(str(Path(__import__('os').environ.get('BO_MUSIC') or P.parent / 'assets/bgm-carefree.mp3')), 20.0)[:len(tr)]
    fade = np.ones(len(music), np.float32); fi = int(1.5 * SR); fo = int(2.5 * SR); fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    tr[:len(music)] += music * fade * 0.10
    pk = np.abs(tr).max(); tr = tr / max(pk, 1.0) * 0.95
    import wave
    with wave.open(str(B / 'audio.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((tr[:int(total * SR)] * 32767).astype(np.int16).tobytes())


# ---------------- phụ đề ----------------
GIU = ['đồng hồ', 'báo thức', 'Cristiano Ronaldo', 'sáu múi', 'hai ngấn', 'một cơ hội', 'ăn chắc']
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
    return out
def chunks(text):
    for g in GIU: text = text.replace(g, g.replace(' ', '~'))
    return [c.replace('~', '\\h') for c in _chunks(text)]
def ts(x):
    return f'{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}'


def build_ass(G):
    tk = (KB / 'kich-ban.md').read_text(encoding='utf-8').split('## Biểu cảm của Bo')[0]
    rows = re.findall(r'^\| (\d\d) \| (.+?) \| (.+?) \|$', tk, re.M); TEXT = [r[1] for r in rows]
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Arial,66,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,6,0,2,60,60,540,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev = []
    def prop(sid, text, a0, a1):
        cs = chunks(text); tot = sum(len(c) for c in cs); t0 = a0
        for k, c in enumerate(cs):
            t1 = a1 if k == len(cs) - 1 else t0 + (a1 - a0) * len(c) / tot
            ev.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},Cap,,0,0,0,,{c}'); t0 = t1
    prop('s03', TEXT[2], G['s03'] + LEAD, G['s03'] + LEAD + DUR['03'])
    wins = [('Bốn mươi mốt tuổi vẫn phải pressing,', 4.56, 6.60), ('bứt tốc,', 6.78, 7.30), ('ghi bàn,', 7.42, 8.05), ('rồi ăn mừng đúng điệu: Siuuu!', 8.16, 9.66)]
    for text, a, b in wins:
        ev.append(f'Dialogue: 0,{ts(G["s21"] + LEAD + a - CUT21)},{ts(G["s21"] + LEAD + b - CUT21)},Cap,,0,0,0,,{text}')
    prop('s22', TEXT[21], G['s22'] + LEAD, G['s22'] + LEAD + DUR['22'])
    (B / 'cap.ass').write_text(hdr + '\n'.join(ev) + '\n', encoding='utf-8')


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'stills'
    if mode == 'stills':
        times = {'s03': [0.3, 0.9, 1.6, 3.0], 's21': [2.0, 3.9, 4.5, 5.0, 5.4, 6.2], 's22': [0.2, 2.0, 4.5, 7.5]}
        fns = {n: f for n, f, d in SCENES}; outs = []
        for n, ts_ in times.items():
            for t in ts_:
                im = fns[n](t); p = B / f'still_{n}_{t:.1f}.jpg'; cv2.imwrite(str(p), cv2.cvtColor(cv2.resize(im, (360, 640)), cv2.COLOR_RGB2BGR)); outs.append((n, t, p))
        cols = 5; rows = -(-len(outs) // cols); sheet = np.full((rows * 640, cols * 360, 3), 255, np.uint8)
        for k, (n, t, p) in enumerate(outs):
            im = cv2.imread(str(p)); cv2.putText(im, f'{n} t={t}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4); cv2.putText(im, f'{n} t={t}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            sheet[(k // cols) * 640:(k // cols + 1) * 640, (k % cols) * 360:(k % cols + 1) * 360] = im
        cv2.imwrite(str(B / 'stills.jpg'), sheet); print('xong stills', len(outs))
    else:
        only = sys.argv[2:] 
        for n, f, d in SCENES:
            if only and only[0] == 'mux': continue
            if only and only[0] != 'all' and n not in only: continue
            render_clip(n, f, d)
        G = {'s03': 0.0, 's21': D03, 's22': D03 + D21, 'end': D03 + D21 + D22}
        (B / 'list.txt').write_text('\n'.join(f"file '{n}.mp4'" for n, _, _ in SCENES), encoding='utf-8')
        sh(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'video.mp4'], cwd=B)
        build_audio(G); build_ass(G); shutil.copy('C:/Windows/Fonts/arialbd.ttf', B / 'arialbd.ttf')
        out = P.parent / 'out'; out.mkdir(exist_ok=True)
        sh(['ffmpeg', '-y', '-loglevel', 'error', '-i', 'video.mp4', '-i', 'audio.wav', '-vf', 'subtitles=cap.ass:fontsdir=.', '-map', '0:v', '-map', '1:a',
            '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-shortest',
            '-movflags', '+faststart', str(out / 'thu_dong_20s.mp4')], cwd=B)
        print('xong', round(G['end'], 1), 's ->', out / 'thu_dong_20s.mp4')
