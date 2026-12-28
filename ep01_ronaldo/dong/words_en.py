import sys, json, subprocess, numpy as np
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel
V = Path(__import__('os').environ.get('BO_DATA') or Path(__file__).parent.parent) / 'giong/en_fast'
m = WhisperModel('small', device='cpu', compute_type='int8'); out = {}
for i in [x for x in range(1, 29) if x != 13]:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(V / f'en_{i:02d}.mp3'), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    segs, _ = m.transcribe(a, language='en', word_timestamps=True, beam_size=5)
    ws = [(w.word.strip(), round(w.start, 2), round(w.end, 2)) for s in segs for w in s.words]
    out[f'{i:02d}'] = ws; print(i, ' '.join(f'{w}@{s}' for w, s, e in ws), flush=True)
json.dump(out, open('full_en/words.json', 'w', encoding='utf-8'), ensure_ascii=False)
