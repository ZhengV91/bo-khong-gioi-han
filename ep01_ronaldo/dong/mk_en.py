import re
s = open('full.py', encoding='utf-8').read()
def R(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:60], s.count(a)); s = s.replace(a, b)
R("B = P / 'full'; B.mkdir(exist_ok=True)", "B = P / 'full_en'; B.mkdir(exist_ok=True)")
R("VOICE = KB / 'giong/vi_nhanh'", "VOICE = KB / 'giong/en_fast'")
R("SPEED = 1.05 ", "SPEED = 1.0 ")
R("DUR = {k: v / 1.05 for k, v in json.load(open(KB / 'giong/vi/thoi_luong.json')).items()}", "DUR = json.load(open(KB / 'giong/en_fast/thoi_luong.json'))")
R("WORDS = {k: [(w, round(a / 1.05, 3), round(b / 1.05, 3)) for w, a, b in v] for k, v in json.load", "WORDS = {k: [(w, a, b) for w, a, b in v] for k, v in json.load")
R("""_t = (KB / 'kich-ban.md').read_text(encoding='utf-8').split('## Biểu cảm của Bo')[0]
TEXT = [r[1] for r in re.findall(r'^\\| (\\d\\d) \\| (.+?) \\| (.+?) \\|$', _t, re.M)]""",
"""_t = (KB / 'kich-ban-tieng-anh.md').read_text(encoding='utf-8')
_d = {int(a): b for a, b in re.findall(r'^\\| (\\d\\d) \\| (.+?) \\|$', _t, re.M)}
TEXT = [_d.get(k, '') for k in range(1, 29)]""")
s = s.replace("f'vi_{i:02d}.mp3'", "f'en_{i:02d}.mp3'")
R("('SÁU MÚI!', 'PENALDO', 'KHÔNG ĐỜI NÀO!', 'CR7 KHẮP NƠI')", "('SIX-PACK!', 'PENALDO', 'NO WAY!', 'CR7 EVERYWHERE')")
R("if strip(w).startswith('siu') or strip(w).startswith('xiu') or strip(w).startswith('xu'): ft = s", "if strip(w).startswith('siu') or strip(w).startswith('see') or strip(w).startswith('xiu'): ft = s")
R("def mux(name='tap1_vi_dong.mp4')", "def mux(name='tap1_en_dong.mp4')")
R("GIU = [", "GIU = []; _GIU_OLD = [")
a = s.index("CFG = {\n"); b = s.index("\n}\n", a) + 3
cfg = open('cfg_en.txt', encoding='utf-8').read()
s = s[:a] + cfg + s[b:]
open('full_en.py', 'w', encoding='utf-8').write(s)
print('ok')
