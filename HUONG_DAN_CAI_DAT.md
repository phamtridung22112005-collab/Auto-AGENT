# 🎬 Hướng Dẫn Cài Đặt VideoTrans Agent

## Tool Dịch Video Tự Động (Trung → Việt, có GPU NVIDIA)

---

## 📋 Yêu Cầu Máy Tính

| Thành phần | Yêu cầu tối thiểu | Khuyến nghị |
|---|---|---|
| **Windows** | Windows 10 64-bit | Windows 10/11 |
| **RAM** | 8 GB | 16 GB+ |
| **GPU** | NVIDIA GTX 1060+ | RTX 3060+ (12GB VRAM) |
| **Ổ cứng** | 10 GB trống | 20 GB+ (SSD) |
| **Internet** | Có (để cài thư viện) | Mạng nhanh |

> ⚠️ **QUAN TRỌNG**: Phải có card NVIDIA và đã cài **NVIDIA Driver** mới nhất!  
> Tải driver tại: https://www.nvidia.com/Download/index.aspx

---

## 🚀 Cài Đặt (CHỈ CẦN 2 BƯỚC)

### Bước 1: Giải nén
1. Giải nén file ZIP vào thư mục bất kỳ, ví dụ: `D:\VideoTrans\`
2. **KHÔNG** để trong thư mục có dấu cách hoặc tiếng Việt trong đường dẫn

### Bước 2: Chạy cài đặt tự động
1. Mở thư mục vừa giải nén
2. **Nhấp đúp** vào file `SETUP_1CLICK.bat`
3. Chờ khoảng 15-30 phút (tùy tốc độ mạng)
4. Script sẽ tự động:
   - Cài Python 3.11 (nếu chưa có)
   - Cài FFmpeg (nếu chưa có)
   - Cài UV (trình quản lý thư viện)
   - Tạo môi trường ảo + cài toàn bộ thư viện
   - Cài PyTorch với CUDA (hỗ trợ GPU NVIDIA)
   - Kiểm tra GPU

> 💡 **Lưu ý**: Nếu script yêu cầu đóng và mở lại (sau khi cài Python), hãy làm theo hướng dẫn.

---

## ▶️ Cách Chạy Tool

1. **Nhấp đúp** vào `start_agent_gui.bat`
2. Tool sẽ mở giao diện web trên trình duyệt
3. Hoặc truy cập: `http://localhost:8765`

### Lần đầu chạy:
- Tool sẽ tự tải model AI (~3-6 GB), cần kiên nhẫn chờ
- Sau lần đầu, các lần sau sẽ nhanh hơn

---

## ⚙️ Cấu Hình

File cấu hình nằm tại: `pyvideotrans-agent/agent_config.json`

### Các thông số quan trọng:

```json
{
  "asr": {
    "model": "medium",        // Model nhận diện: tiny/base/small/medium/large-v3
    "device": "cuda",         // "cuda" = dùng GPU, "cpu" = dùng CPU
    "compute_type": "float16" // Kiểu tính toán cho GPU
  },
  "translation": {
    "translate_type": 4,      // 4 = DeepSeek API
    "source_language_code": "zh",  // Ngôn ngữ nguồn (zh = Trung Quốc)
    "target_language_code": "vi"   // Ngôn ngữ đích (vi = Tiếng Việt)
  },
  "tts": {
    "voice": "HoaiMy(Female/VN)"  // Giọng đọc tiếng Việt
  }
}
```

### Cấu hình API DeepSeek (BẮT BUỘC cho dịch thuật):
- Tạo tài khoản tại: https://platform.deepseek.com/
- Lấy API Key và điền vào giao diện tool

---

## 🔧 Xử Lý Lỗi Thường Gặp

### ❌ "CUDA not available" / GPU không hoạt động
1. Kiểm tra NVIDIA Driver: Mở CMD → gõ `nvidia-smi`
2. Nếu lỗi → Cài driver mới nhất từ NVIDIA
3. Nếu OK nhưng tool vẫn dùng CPU → chạy `uv run check_cuda3.py` để kiểm tra

### ❌ "Python not found"
1. Tải Python 3.11 từ https://www.python.org/downloads/
2. **QUAN TRỌNG**: Khi cài, tick ✅ **"Add Python to PATH"**
3. Đóng CMD, mở lại và chạy lại `SETUP_1CLICK.bat`

### ❌ "uv sync" bị lỗi
1. Kiểm tra kết nối mạng
2. Thử lại: mở CMD → `cd đường_dẫn_tool` → `uv sync --extra agent`
3. Nếu vẫn lỗi, thử: `uv sync --extra agent --no-cache`

### ❌ Tool chạy chậm (không dùng GPU)
- Mở file `pyvideotrans-agent/agent_config.json`
- Đảm bảo `"device": "cuda"` (không phải `"cpu"`)
- Kiểm tra Task Manager → tab Performance → GPU khi đang chạy ASR

---

## 📁 Cấu Trúc Thư Mục

```
pyvideotrans/
├── SETUP_1CLICK.bat          ← Cài đặt 1 click
├── start_agent_gui.bat       ← Chạy tool
├── pyvideotrans-agent/       ← Code agent + API
│   ├── agent_config.json     ← File cấu hình chính
│   ├── worker.py             ← Pipeline xử lý video
│   └── api.py                ← REST API server
├── videotrans/               ← Core engine
├── models/                   ← Model AI (tự tải lần đầu)
├── output/                   ← Video đã dịch
├── tmp/                      ← File tạm
├── ffmpeg/                   ← FFmpeg binaries
└── pyproject.toml            ← Danh sách thư viện
```

---

## 💡 Mẹo Sử Dụng

1. **Model ASR**: 
   - `medium` = cân bằng tốc độ/chất lượng (khuyến nghị)
   - `large-v3` = chất lượng cao nhất nhưng chậm hơn, cần 6GB+ VRAM
   - `small` = nhanh nhất, phù hợp máy yếu

2. **GPU Memory**: 
   - RTX 3060 (12GB) → chạy được `large-v3`
   - GTX 1660 (6GB) → nên dùng `medium` hoặc `small`

3. **Tốc độ**: GPU nhanh hơn CPU khoảng 5-10 lần cho ASR

---

*Tool được xây dựng trên nền tảng pyVideoTrans - 2026*
