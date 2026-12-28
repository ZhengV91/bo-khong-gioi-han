"""Vẽ ảnh theo danh sách jobs.json qua Google Flow (flow-mcp): 0 credit với tài khoản Flow, không cần khoá API.
Mỗi job: id, prompt, refs[] (tối đa 10 ảnh), aspect ("16:9", "3:4"...), bg, no_style. Ảnh ra art/raw/<id>.jpg.
Bỏ qua job đã có ảnh.
Mặc định chế độ NHANH: Agent của Flow vẽ song song, mỗi lượt tối đa 50 ảnh cùng tỉ lệ và tối đa 10 ảnh tham chiếu khác
nhau (đo được 12 ảnh khoảng 4,6 phút); Agent tự viết lại prompt cho hợp. Thêm --tung-anh để vẽ từng ảnh đúng nguyên văn
prompt (chậm: nghỉ 25-70 giây giữa hai ảnh) cho cảnh khó.

Cần: chạy cai_dat.bat ở thư mục gốc repo một lần (cài flow-mcp bản kèm repo ở tools/flow-mcp và mở Chrome để
đăng nhập Google Flow). Xem HUONG_DAN_CAI_DAT.md.

Cách chạy:  python gen.py jobs_full.json            (mọi job chưa có ảnh)
            python gen.py jobs_full.json id1 id2    (chỉ các job này)
            python gen.py jobs_full.json --tung-anh id1  (vẽ lại một cảnh, đúng nguyên văn prompt)
            python gen.py jobs_full.json --nb3      (dùng Nano Banana 3: đẹp hơn, ảnh 2K, nhưng chỉ ~75 ảnh/ngày)"""
import json, os, re, subprocess, sys, threading, time
from pathlib import Path
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
P = Path(__file__).parent
# flow-mcp: biến môi trường FLOW_MCP_DIR nếu có; không thì bản kèm repo (tools/flow-mcp, cai_dat.bat build sẵn);
# cuối cùng %USERPROFILE%\flow-mcp.
_BUNDLED = P.parent / 'tools' / 'flow-mcp'
FLOW = Path(os.environ.get('FLOW_MCP_DIR') or (_BUNDLED if (_BUNDLED / 'dist' / 'index.js').exists() else Path.home() / 'flow-mcp'))
STYLE = (P / 'art/prompts/_style.txt').read_text(encoding='utf8')
# Mỗi model có hạn mức ảnh/ngày riêng. Gói Google AI Pro: Nano Banana 2.1 (chung với 2 Lite) ~1.000 ảnh/ngày;
# Nano Banana 3 chỉ ~75 ảnh 2K/ngày, không đủ cho một tập ~100 ảnh. Mặc định 2.1; thêm --nb3 để dùng Nano Banana 3.
MODEL = 'Nano Banana 2.1'
ASPECTS = {'21:9', '16:9', '4:3', '3:2', '5:4', '4:1', '8:1', '9:16', '3:4', '2:3', '4:5', '1:4', '1:8', '1:1'}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


class Flow:
    """Gọi flow-mcp qua MCP (JSON-RPC từng dòng qua stdin/stdout của `node dist/index.js`)."""

    def __init__(self):
        entry = FLOW / 'dist' / 'index.js'
        if not entry.exists():
            raise SystemExit(f'Không thấy flow-mcp đã build ở {FLOW}. Chạy cai_dat.bat ở thư mục gốc repo (xem HUONG_DAN_CAI_DAT.md).')
        (P / 'logs').mkdir(exist_ok=True)
        self.err = open(P / 'logs' / 'flow-mcp.log', 'ab')
        self.p = subprocess.Popen(['node', str(entry)], cwd=FLOW, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err)
        self.n = 0
        self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'quan-oc-gen', 'version': '1'}})
        self.send({'jsonrpc': '2.0', 'method': 'notifications/initialized'})

    def send(self, msg):
        self.p.stdin.write((json.dumps(msg) + '\n').encode())
        self.p.stdin.flush()

    def rpc(self, method, params, timeout=300):
        self.n += 1
        self.send({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params})
        timer = threading.Timer(timeout, self.p.kill)
        timer.start()
        try:
            while True:
                line = self.p.stdout.readline()
                if not line:
                    raise SystemExit('flow-mcp dừng bất ngờ, xem logs/flow-mcp.log')
                msg = json.loads(line)
                if msg.get('id') == self.n:
                    if 'error' in msg:
                        raise RuntimeError(msg['error'].get('message'))
                    return msg['result']
        finally:
            timer.cancel()

    def call(self, tool, args=None):
        res = self.rpc('tools/call', {'name': tool, 'arguments': args or {}})
        text = res['content'][0]['text']
        if res.get('isError'):
            raise RuntimeError(text)
        try:
            return json.loads(text)
        except ValueError:
            return {'text': text}

    def close(self):
        # flow-mcp giữ máy chủ nội bộ (cổng 8787) nên không tự thoát khi đóng stdin: đợi chút rồi tắt hẳn.
        try:
            self.p.stdin.close()
            self.p.wait(5)
        except (subprocess.TimeoutExpired, OSError):
            self.p.kill()
            self.p.wait(5)
        self.err.close()


def scene(job):
    text = job['prompt']
    if not job.get('no_style'):
        text = STYLE.replace('{BG}', job.get('bg', 'cutout')) + '\n\n' + text
    refs = [str(Path(r) if Path(r).is_absolute() else (P / r).resolve()) for r in job.get('refs', [])]
    missing = [r for r in refs if not Path(r).exists()]
    if missing:
        raise SystemExit(f"Job {job['id']}: thiếu ảnh tham chiếu {missing}")
    if len(refs) > 10:
        raise SystemExit(f"Job {job['id']}: Flow nhận tối đa 10 ảnh tham chiếu, job này có {len(refs)}")
    s = {'type': 'image', 'prompt': text, 'max_credits': 0, 'model': MODEL}
    if job.get('aspect'):
        if job['aspect'] not in ASPECTS:
            raise SystemExit(f"Job {job['id']}: Flow không có tỉ lệ {job['aspect']} (có: {', '.join(sorted(ASPECTS))})")
        s['aspect_ratio'] = job['aspect']
    if refs:
        s['reference_images'] = refs
    return s


ORDINALS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth']


def ref_name(path):
    return Path(path).stem[:40]


def agent_text(job, sc):
    """Prompt cho chế độ Agent: 'the third attached image' -> tên ảnh tham chiếu, vì Agent nhận ảnh theo tên."""
    text = sc['prompt']
    for i, r in enumerate(sc.get('reference_images', [])):
        text = re.sub(rf'\b(the )?{ORDINALS[i]} attached (reference )?image\b', f'the reference image "{ref_name(r)}"', text, flags=re.I)
    return text


def batches(todo, scenes):
    """Gom job theo tỉ lệ khung: mỗi lượt tối đa 50 cảnh và tối đa 10 ảnh tham chiếu khác nhau."""
    out = []
    for job, sc in zip(todo, scenes):
        refs = set(sc.get('reference_images', []))
        b = next((b for b in out if b['aspect'] == sc.get('aspect_ratio', '16:9') and len(b['jobs']) < 50 and len(b['refs'] | refs) <= 10), None)
        if not b:
            b = {'aspect': sc.get('aspect_ratio', '16:9'), 'jobs': [], 'scenes': [], 'refs': set()}
            out.append(b)
        b['jobs'].append(job)
        b['scenes'].append(sc)
        b['refs'] |= refs
    return out


def save(job, img, raw, note=''):
    Image.open(img).convert('RGB').save(raw / f"{job['id']}.jpg", quality=95)
    log(job['id'], 'ok', note)


def run_agent(flow, todo, scenes, raw):
    """Chế độ nhanh: Agent của Flow vẽ song song cả lượt (khoảng 20 ảnh trong 3-4 phút)."""
    failed = []
    for n, b in enumerate(batches(todo, scenes), 1):
        refs = sorted(b['refs'])
        names = {r: ref_name(r) for r in refs}
        if len(set(names.values())) < len(names):  # hai ảnh trùng tên file: thêm số thứ tự
            names = {r: f'{ref_name(r)[:36]}-{i + 1}' for i, r in enumerate(refs)}
        args = {
            'project': f'quan_oc-{P.name}',
            'aspect_ratio': b['aspect'],
            'model': MODEL,
            'scenes': [agent_text(j, sc) for j, sc in zip(b['jobs'], b['scenes'])],
        }
        if refs:
            args['references'] = [{'image': r, 'name': names[r], 'kind': 'character'} for r in refs]
            args['scene_references'] = [[names[r] for r in sc.get('reference_images', [])] for sc in b['scenes']]
        t0 = time.time()
        log(f'Lượt {n}: {len(b["jobs"])} ảnh {b["aspect"]}, {len(refs)} ảnh tham chiếu.')
        fj = flow.call('flow_agent_images', args)['jobs'][0]
        base = int(re.search(r'\d+', fj['scene']).group())
        while True:
            w = flow.call('flow_wait', {'job_ids': [fj['id']], 'timeout_seconds': 40})
            cur = next((j for j in w.get('jobs', []) if j['id'] == fj['id']), {})
            if cur.get('status') in ('done', 'failed', 'cancelled'):
                break
            if cur.get('progress'):
                log('…', cur['progress'])
        got = {}
        for f in cur.get('files', []):
            m = re.search(r'scene-(\d+)\.(png|jpe?g|webp)$', f, re.I)
            if m:
                got[int(m.group(1)) - base] = f
        for i, job in enumerate(b['jobs']):
            if i in got:
                save(job, got[i], raw)
            else:
                failed.append(job['id'])
                log(job['id'], 'LỖI', cur.get('error') or 'Agent không vẽ được cảnh này')
        log(f'Lượt {n} xong sau {round(time.time() - t0)} giây. {cur.get("note", "")}')
    return failed


def run_one_by_one(flow, todo, scenes, raw):
    """Chế độ từng ảnh: đúng nguyên văn prompt, tham chiếu riêng từng ảnh, nghỉ 25-70 giây giữa hai ảnh."""
    by_job = {}
    for i in range(0, len(todo), 100):
        gen = flow.call('flow_generate', {'project': f'quan_oc-{P.name}', 'max_credits': 0, 'scenes': scenes[i:i + 100]})
        for j, fj in zip(todo[i:i + 100], gen['jobs']):
            by_job[fj['id']] = j
    reported, failed = set(), []
    while True:
        w = flow.call('flow_wait', {'job_ids': list(by_job), 'timeout_seconds': 40})
        for fj in w.get('jobs', []):
            if fj['id'] not in by_job or fj['id'] in reported or fj['status'] not in ('done', 'failed', 'cancelled'):
                continue
            reported.add(fj['id'])
            job = by_job[fj['id']]
            img = next((f for f in fj.get('files', []) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))), None)
            if fj['status'] == 'done' and img:
                save(job, img, raw, fj.get('note', ''))
            else:
                failed.append(job['id'])
                log(job['id'], 'LỖI', fj.get('error') or fj['status'])
        if w.get('finished') or len(reported) == len(by_job):
            break
        if w.get('pacing'):
            log('…', w['pacing'])
    return failed


def main():
    global MODEL
    args = sys.argv[1:]
    one_by_one = '--tung-anh' in args
    if '--nb3' in args:
        MODEL = 'Nano Banana 3'
    args = [a for a in args if a not in ('--tung-anh', '--nb3')]
    jobs = json.loads((P / args[0]).read_text(encoding='utf8'))
    only = set(args[1:])
    jobs = [j for j in jobs if not only or j['id'] in only]
    raw = P / 'art/raw'
    raw.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs if not (raw / f"{j['id']}.jpg").exists()]
    for j in jobs:
        if j not in todo:
            log(j['id'], 'skip')
    if not todo:
        return
    scenes = [scene(j) for j in todo]
    flow = Flow()
    try:
        st = flow.call('flow_status')
        if st.get('flow', {}).get('hint'):
            raise SystemExit('Flow chưa sẵn sàng: ' + st['flow']['hint'])
        log(f'Flow sẵn sàng, còn {st["flow"].get("credits_remaining", "?")} credit. Vẽ {len(todo)} ảnh (0 credit), chế độ {"từng ảnh" if one_by_one else "nhanh (Agent, song song)"}, model {MODEL}. flow-mcp: {FLOW}')
        failed = (run_one_by_one if one_by_one else run_agent)(flow, todo, scenes, raw)
        log(f'Xong {len(todo) - len(failed)}/{len(todo)} ảnh.' + (f' Lỗi: {" ".join(failed)} (chạy lại lệnh để vẽ lại)' if failed else ''))
    finally:
        flow.close()


if __name__ == '__main__':
    main()
