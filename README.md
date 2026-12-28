# Bo Không Giới Hạn

Kênh bóng đá hoạt hình dọc 9:16 (Facebook trước, sau đó YouTube/TikTok). Nhân vật dẫn truyện **Bo** (cậu bé chibi, mũ ngược "BO★", tai nghe sao vàng) kể chuyện bóng đá bằng kiểu "nếu bạn là… trong 1 ngày": hài ngoài lề, xen một đoạn cảm xúc thật. Làm hai bản: tiếng Việt và tiếng Anh.

Repo này chứa **mã dựng, kịch bản, danh sách lệnh vẽ và ảnh đã vẽ**. Video, giọng đọc và mô hình nặng không đưa lên (xem "Sinh lại").

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `docs/KENH.md` | Quy tắc kênh, khung kịch bản, chi phí, bài học |
| `docs/KENH_THAM_KHAO.md` | Bảng các kênh tham khảo (quét 28/12/2026) |
| `ep01_ronaldo/` | Tập 1 "Nếu bạn là Ronaldo trong 1 ngày": kịch bản Việt + Anh, jobs vẽ ảnh, ảnh cảnh, bộ dựng `dong/` |
| `ep02_messi/` | Tập 2 "Nếu bạn là Messi trong 1 ngày": kịch bản, jobs vẽ, 22 cảnh + 5 nhân vật (chưa thu giọng, chưa dựng) |
| `tools/` | Lệnh chạy Google Flow riêng cho kênh (Chrome cổng 9334) |

## Quy trình một tập

1. **Kịch bản** (`kich-ban.md`): bảng `| # | lời thoại | hình | biểu cảm Bo |`, tổng dưới 3 phút (~450 chữ tiếng Việt).
2. **Vẽ ảnh** bằng Google Flow (0 credit với ảnh): `python gen.py jobs_chars.json`, rồi `python gen.py jobs_canh.json`. Cần flow-mcp của repo Video_Chinh (`tools/flow-mcp`) đã build, đặt thư mục này cạnh `tools/` hoặc đặt `FLOW_MCP_DIR`. Với Flow riêng của kênh đặt:
   `FLOW_MCP_HOME`, `FLOW_MCP_CDP_PORT=9334`, `FLOW_MCP_PORT=8788`, `FLOW_MCP_OUTPUT`.
3. **Giọng đọc**: tiếng Việt Vbee Việt Bách (bé trai), tiếng Anh Gemini Puck. Mỗi câu một file `giong/vi/vi_XX.mp3`, kèm `thoi_luong.json`. Duyệt từng câu trước khi đọc, mỗi câu đọc một lần.
4. **Dựng động** (`ep01_ronaldo/dong/`): tách nhân vật bằng `seg.py` (isnet-anime ONNX), rồi
   `python full.py all` (tiếng Việt) hoặc `python full_en.py all` (tiếng Anh), `mux` để ghép phụ đề, âm thanh.

## Sinh lại những thứ không có trong repo

- `isnet-anime.onnx`: tải mô hình isnet-anime ONNX, đặt vào `ep01_ronaldo/dong/`.
- Giọng đọc `giong/`: tạo bằng Vbee và Gemini như trên, đặt biến `BO_DATA` trỏ tới thư mục tập (mặc định là thư mục tập).
- Nhạc nền: đặt `BO_MUSIC=<đường dẫn mp3>` (bản gốc dùng "Carefree" theo giấy phép CC-BY, phải ghi nguồn).
- Mặt nạ nhân vật: `python seg.py s03 s21 ...` sau khi có ảnh.
- Cài thư viện: `pip install -r requirements.txt`, cần thêm `ffmpeg` trong PATH. Máy ít RAM thì render tối đa 3 luồng.

## Lưu ý

Không có khoá API nào trong repo. Không đưa khoá Vbee, Gemini hay thông tin tài khoản Flow lên GitHub. Hình cầu thủ là hình biếm hoạ, không dùng logo câu lạc bộ.

## Giấy phép

MIT (xem `LICENSE`) cho mã, kịch bản và ảnh trong repo. Nhạc nền không kèm theo, người dùng tự lấy và ghi nguồn theo giấy phép của bài nhạc. Tên các cầu thủ chỉ dùng để kể chuyện, hình là hình biếm hoạ.
