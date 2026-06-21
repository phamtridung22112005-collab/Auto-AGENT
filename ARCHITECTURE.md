# pyVideoTrans — Kiến trúc tổng quan

## Cấu trúc thư mục chính

```
pyvideotrans-main/
├── videotrans/              ← Engine core (KHÔNG SỬA khi làm Desktop GUI)
│   ├── configure/           ← Config, hằng số, exception, app state
│   ├── recognition/         ← ASR — Nhận dạng giọng nói → SRT
│   ├── translator/          ← Dịch thuật (DeepSeek, ChatGPT, Google, ...)
│   ├── tts/                 ← Text-to-Speech (Edge-TTS, GPT-SoVITS, ...)
│   ├── task/                ← Pipeline xử lý video (TransCreate là trung tâm)
│   ├── util/                ← FFmpeg, SRT helpers, GPU detect, ...
│   ├── process/             ← Xử lý audio/subtitle nâng cao
│   └── params.json          ← API keys (deepseek_key, ...) — QUAN TRỌNG
│
├── pyvideotrans-agent/      ← Agent mode: API server + Queue + Notification
│   ├── main.py              ← Entry point khởi động FastAPI server
│   ├── api.py               ← REST endpoints (/translate-video, /jobs, /queue, ...)
│   ├── worker.py            ← Pipeline worker + Job Scheduler + Auto-notification
│   ├── job_manager.py       ← SQLite job tracking (CRUD + callback_url)
│   ├── config.py            ← Agent config loader (agent_config.json)
│   ├── agent_gui.py         ← GUI client (gọi qua API, cần server)
│   └── agent_config.json    ← Config: ASR, TTS, paths, notifications, ...
│
├── pyvideotrans-desktop/    ← Desktop GUI standalone (gọi trực tiếp engine)
│   └── desktop_gui.py       ← PySide6 GUI, KHÔNG cần API server
│
├── cli.py                   ← Command-line interface
├── run_api.py               ← Wrapper khởi động API server
├── start_agent_gui.bat      ← Batch file chạy server + GUI
└── ffmpeg/                  ← FFmpeg binary bundled
```

## Luồng xử lý video (Pipeline)

```
Input Video
    │
    ▼
┌─────────────┐
│  prepare()  │  Tách audio, separate vocals/BGM (nếu bật)
└──────┬──────┘
       ▼
┌─────────────┐
│  recogn()   │  ASR: faster-whisper → SRT (nhận dạng giọng nói)
└──────┬──────┘
       ▼
┌─────────────┐
│  diariz()   │  Speaker diarization (phân biệt người nói)
└──────┬──────┘
       ▼
┌─────────────┐
│  trans()    │  Dịch SRT sang ngôn ngữ đích (DeepSeek/ChatGPT/...)
└──────┬──────┘
       ▼
┌─────────────┐
│  dubbing()  │  TTS: tổng hợp giọng nói từ SRT đã dịch
└──────┬──────┘
       ▼
┌─────────────┐
│  align()    │  SpeedRate: co giãn audio khớp timestamp SRT
└──────┬──────┘
       ▼
┌──────────────┐
│ assembling() │  FFmpeg ghép video + audio + subtitle → output MP4
└──────┬───────┘
       ▼
┌─────────────┐
│ task_done() │  Cleanup cache, di chuyển output
└─────────────┘
```

## Cách gọi engine từ code bên ngoài

```python
import os, sys, re
from pathlib import Path
from dataclasses import asdict

# 1. Thêm project root vào path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ['VT_NO_GUI'] = '1'

# 2. Init engine
from videotrans.configure.config import app_cfg, settings, TEMP_DIR
from videotrans.util.help_ffmpeg import format_video
from videotrans.task.trans_create import TransCreate
from videotrans.task.taskcfg import TaskCfgVTT
from videotrans.util.gpus import getset_gpu

app_cfg.exec_mode = 'cli'
app_cfg.current_status = 'ing'
getset_gpu()

# 3. Chuẩn bị file
file_obj = format_video("/path/to/video.mp4")
cache_folder = os.path.join(TEMP_DIR, file_obj.uuid)
os.makedirs(cache_folder, exist_ok=True)

# 4. Build params và chạy pipeline
params = {"name": "/path/to/video.mp4", "cache_folder": cache_folder}
params.update(asdict(file_obj))
params.update({
    "source_language_code": "zh",
    "target_language_code": "vi",
    "recogn_type": 0,           # 0 = faster-whisper
    "model_name": "large-v3",
    "tts_type": 0,              # 0 = Edge-TTS
    "voice_role": "HoaiMy(Female/VN)",
    "translate_type": 4,        # 4 = DeepSeek
    # ... (xem TaskCfgVTT cho full params)
})

trk = TransCreate(cfg=TaskCfgVTT(**params))
trk.prepare()
trk.recogn()
trk.trans()
trk.dubbing()
trk.align()
trk.assembling()
trk.task_done()
```

## Config quan trọng

| File | Mô tả |
|------|--------|
| `videotrans/params.json` | API keys (deepseek_key, deepseek_model, ...) |
| `videotrans/cfg.json` | App settings (proxy, paths, ...) |
| `pyvideotrans-agent/agent_config.json` | Agent-specific config |

## Lưu ý cho AI

- **TransCreate** (`task/trans_create.py`, ~77KB) là file LỚN NHẤT, chứa toàn bộ logic pipeline
- **TaskCfgVTT** (`task/taskcfg.py`) định nghĩa tất cả params cho pipeline
- **_rate.py** (`task/_rate.py`) xử lý SpeedRate — co giãn audio khớp timestamp
- **exec_mode = 'cli'** là BẮT BUỘC khi chạy ngoài GUI Qt gốc
- **settings['max_audio_speed_rate']** kiểm soát tốc độ tối đa co giãn audio
