# Skill: Video Translation and Dubbing

## Tên Skill
VideoTrans API Integration

## Mô tả (Dành cho AI)
Sử dụng skill này khi người dùng yêu cầu tải, dịch, lồng tiếng (dubbing) hoặc vietsub một video bất kỳ. Skill này sẽ nhận URL của video (từ YouTube, TikTok, Facebook, Twitter, v.v.) và gọi tới VideoTrans Agent (chạy trên cổng 127.0.0.1:8765) để xử lý hoàn toàn tự động.

**Hệ thống hàng chờ:** Agent chấp nhận TẤT CẢ video gửi vào (không bao giờ reject). Nếu đang bận, video được xếp hàng chờ và tự động chạy khi có slot trống.

**Thông báo tự động:** Khi job xong, Agent TỰ GỬI tin nhắn Telegram cho người dùng (nếu đã cấu hình). Không cần hỏi lại "video xong chưa".

## Công cụ (Python Code)
```python
import requests
import json

def translate_and_dub_video(video_url: str, target_lang: str = "vi", voice_gender: str = "female", bgm_volume_percent: int = 150, tts_volume_percent: int = 80, use_ocr: bool = False, clone_voice_name: str = None, callback_url: str = None) -> str:
    """
    Dịch và lồng tiếng video tự động bằng pyVideoTrans Agent.
    
    QUAN TRỌNG: Hệ thống có hàng chờ — video LUÔN ĐƯỢC CHẤP NHẬN.
    Nếu đang bận, video sẽ tự xếp hàng và chạy khi có slot trống.
    Khi job xong, Agent TỰ ĐỘNG gửi Telegram thông báo (nếu đã cấu hình).
    
    Args:
        video_url (str): Đường dẫn (URL) của video cần dịch.
        target_lang (str): Ngôn ngữ đích (mặc định là 'vi' cho Tiếng Việt).
        voice_gender (str): Giới tính giọng đọc ("female", "male" hoặc "clone"). Mặc định "female".
        bgm_volume_percent (int): Âm lượng nhạc gốc % (mặc định 150).
        tts_volume_percent (int): Âm lượng thuyết minh % (mặc định 80).
        use_ocr (bool): Sử dụng OCR để đọc phụ đề cứng trên video thay vì Whisper STT (mặc định False).
        clone_voice_name (str): Tên 1 giọng đã lưu trong thư viện (vd "Anh Tuấn").
            Khi có giá trị này, Agent tự dùng giọng clone đó để thuyết minh.
        callback_url (str): URL webhook để Agent POST kết quả khi xong (tùy chọn).
        
    Returns:
        str: Thông báo kết quả kèm theo Job ID và vị trí hàng chờ.
    """
    api_url = "http://127.0.0.1:8765/translate-url"
    
    if clone_voice_name:
        # Dùng giọng từ thư viện: Agent tự tra cứu tên -> gắn file ref + chuyển TTS clone.
        voice_name = clone_voice_name
        tts_type = 6  # F5_TTS (kênh clone)
    elif voice_gender.lower() == "clone":
        voice_name = "clone"
        tts_type = 6  # F5_TTS (kênh clone)
    elif voice_gender.lower() == "male":
        voice_name = "NamMinh(Male/VN)"
        tts_type = 0
    else:
        voice_name = "HoaiMy(Female/VN)"
        tts_type = 0
        
    prosody_prompt = "Bạn là chuyên gia lồng tiếng. Khi dịch sang tiếng Việt, phải ngắt nhịp bằng dấu phẩy (,) ở khoảng nghỉ tự nhiên, và dùng dấu ba chấm (...) trước các từ cần nhấn mạnh trọng âm hoặc tạo sự kịch tính. Giữ đúng nghĩa nhưng làm cho câu văn có nhịp điệu."
    
    payload = {
        "url": video_url,
        "target_lang": target_lang,
        "voice_name": voice_name,
        "tts_type": tts_type,
        "bgm_volume_percent": bgm_volume_percent,
        "tts_volume_percent": tts_volume_percent,
        "initial_prompt_vi": prosody_prompt,
        "use_ocr": use_ocr
    }
    
    # Thêm callback_url nếu có
    if callback_url:
        payload["callback_url"] = callback_url
    
    try:
        response = requests.post(api_url, json=payload, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            job_id = data.get("job_id", "Unknown")
            queue_pos = data.get("queue_position")
            
            if queue_pos:
                queue_msg = f"\n- 📋 Vị trí hàng chờ: #{queue_pos} (sẽ tự chạy khi có slot trống)"
            else:
                queue_msg = "\n- ⚡ Đang xử lý ngay!"
            
            return (f"✅ Lệnh xử lý video đã được chuyển cho VideoTrans Agent thành công!"
                    f"\n- URL gốc: {video_url}"
                    f"\n- ID Tiến trình: {job_id}"
                    f"{queue_msg}"
                    f"\n\n🔔 Agent sẽ TỰ ĐỘNG thông báo khi video xong. Bạn không cần hỏi lại.")
        else:
            return f"❌ Máy chủ VideoTrans trả về lỗi: {response.text}"
            
    except requests.exceptions.ConnectionError:
        return "❌ Lỗi: Không thể kết nối tới VideoTrans Agent. Vui lòng kiểm tra xem bạn đã chạy file `start_agent_gui.bat` trên máy tính chưa."
    except Exception as e:
        return f"❌ Lỗi hệ thống khi gọi API: {str(e)}"


def check_job_status(job_id: str) -> str:
    """
    Kiểm tra trạng thái 1 job cụ thể.
    CHỈ dùng khi người dùng CHỦ ĐỘNG hỏi "video đó xong chưa?".
    Bình thường KHÔNG CẦN gọi vì Agent tự thông báo khi xong.
    
    Args:
        job_id (str): ID tiến trình (nhận từ translate_and_dub_video).
    Returns:
        str: Thông tin trạng thái chi tiết.
    """
    try:
        r = requests.get(f"http://127.0.0.1:8765/jobs/{job_id}", timeout=10)
        if r.status_code == 200:
            d = r.json()
            status = d.get("status", "unknown")
            stage = d.get("stage", "")
            progress = d.get("progress", 0)
            error = d.get("error_message", "")
            output = d.get("output_path", "")
            
            if status == "done":
                return f"✅ Video đã dịch xong!\n📂 Output: {output}"
            elif status == "error":
                return f"❌ Lỗi: {error}"
            elif status == "cancelled":
                return "⛔ Job đã bị hủy."
            elif status == "pending":
                return "📋 Đang chờ trong hàng đợi. Sẽ tự chạy khi có slot trống."
            else:
                return f"⏳ Đang xử lý: {stage} ({progress}%)"
        elif r.status_code == 404:
            return f"❓ Không tìm thấy job ID: {job_id}"
        else:
            return f"❌ Lỗi API: {r.text}"
    except Exception as e:
        return f"❌ Không kết nối được Agent: {e}"


def check_queue_status() -> str:
    """
    Xem hàng chờ hiện tại — bao nhiêu video đang xử lý, bao nhiêu đang chờ.
    Dùng khi người dùng hỏi "server bận không?", "còn mấy video đang chờ?".
    """
    try:
        r = requests.get("http://127.0.0.1:8765/queue", timeout=10)
        if r.status_code == 200:
            d = r.json()
            active = d.get("active_jobs", 0)
            max_c = d.get("max_concurrent", 2)
            pending = d.get("pending_count", 0)
            return (f"📊 Trạng thái hàng chờ:"
                    f"\n- Đang xử lý: {active}/{max_c} slot"
                    f"\n- Đang chờ: {pending} video"
                    f"\n- Scheduler: {'✅ hoạt động' if d.get('scheduler_running') else '❌ tắt'}")
        else:
            return f"❌ Lỗi: {r.text}"
    except Exception as e:
        return f"❌ Không kết nối được Agent: {e}"
```

## Cách kích hoạt
- Khi người dùng cung cấp 1 đường link và bảo "dịch video này", "lồng tiếng video này sang tiếng Việt".
- Khi người dùng yêu cầu tải và vietsub một nội dung video.

## Chế độ âm thanh (mix_mode)
Có 2 chế độ xử lý âm thanh, được chọn qua payload `mix_mode`:
- **voiceover** (mặc định): Giữ nguyên âm thanh gốc (giảm 80%) + đè giọng TTS lên trên. Nhanh, tiết kiệm RAM. Phù hợp video thuyết minh.
- **dubbing**: Tách riêng nhạc nền bằng AI (UVR5), bỏ giọng gốc, chỉ giữ nhạc nền + TTS. Tốn RAM hơn. Phù hợp phim, drama.

Khi người dùng nói "thuyết minh", "voiceover", "giữ tiếng gốc" → dùng `mix_mode: "voiceover"`
Khi người dùng nói "lồng tiếng", "dubbing", "bỏ tiếng gốc", "chỉ giữ nhạc nền" → dùng `mix_mode: "dubbing"`

## Kết quả đầu ra
Trả về tin nhắn thông báo đã tiếp nhận thành công kèm Job ID và vị trí hàng chờ (nếu có).

**QUAN TRỌNG cho AI:**
- Khi trả kết quả, LUÔN báo cho người dùng rằng **Agent sẽ TỰ ĐỘNG thông báo** khi video xong qua Telegram.
- **KHÔNG CẦN** chủ động hỏi lại trạng thái. Chỉ gọi `check_job_status()` khi người dùng HỎI.
- Nếu có `queue_position` trong response, cho người dùng biết video đang xếp hàng ở vị trí nào.
- Có thể gửi **NHIỀU video liên tiếp** — tất cả đều được chấp nhận và tự xếp hàng.

## Tính năng OCR (Quét chữ trên màn hình)
Khi người dùng yêu cầu "dùng OCR", "quét chữ cứng", "bóc text tiếng Trung trên video", "quét màn hình thay vì nghe", bắt buộc phải truyền `use_ocr=True`. Giải thích cho người dùng là quét OCR sẽ cho thời gian chuẩn xác 100% nhưng tốc độ xử lý sẽ lâu hơn bình thường.

## Tính năng Clone Giọng (Voice Library)
Người dùng có thể gửi 1 đoạn audio/video chứa giọng họ thích, lưu vào "thư viện giọng" và đặt tên. Sau này chỉ cần gọi tên giọng đó để thuyết minh cho bất kỳ video nào — giọng clone giữ đúng chất, có nhấn nhá và cảm xúc, đồng nhất giữa các đoạn (không bị lệch tiếng).

### Công cụ (Python Code)
```python
import requests

AGENT = "http://127.0.0.1:8765"

def prep_clone_voice(source: str, use_uvr: bool = True) -> dict:
    """
    Bước 1: Chuẩn bị giọng mẫu từ 1 file local hoặc URL.
    Agent sẽ tách nhạc nền (UVR5) và tự chọn đoạn giọng BIỂU CẢM nhất (6-10s).
    LƯU Ý: Hàm này CHƯA lưu giọng — nó trả về 'temp_path'.
    Sau khi gọi xong, BẮT BUỘC hỏi người dùng muốn đặt TÊN gì cho giọng,
    rồi mới gọi save_clone_voice().

    Args:
        source: đường dẫn file trên máy hoặc URL (YouTube/link audio).
        use_uvr: True = tách nhạc nền cho giọng sạch (khuyến nghị).
    Returns:
        dict gồm temp_path, duration, ref_text (lời thoại của đoạn mẫu),
        pitch_std (độ ngữ điệu), energy_std (độ nhấn nhá).
    """
    r = requests.post(f"{AGENT}/voices/prep", json={"source": source, "use_uvr": use_uvr}, timeout=600)
    r.raise_for_status()
    return r.json()


def save_clone_voice(temp_path: str, name: str, ref_text: str = "", overwrite: bool = False) -> dict:
    """
    Bước 2: Lưu giọng đã chuẩn bị vào thư viện với tên người dùng đặt.

    Nếu trả về lỗi 409 (tên đã tồn tại): PHẢI hỏi người dùng có muốn ghi đè không.
    Nếu đồng ý, gọi lại với overwrite=True.

    Args:
        temp_path: lấy từ kết quả prep_clone_voice().
        name: tên giọng do người dùng đặt (giữ nguyên dấu tiếng Việt, vd "Anh Tuấn").
        ref_text: lấy nguyên giá trị 'ref_text' từ kết quả prep_clone_voice()
            (giúp giọng clone chuẩn và đồng nhất giữa các đoạn).
        overwrite: True để ghi đè giọng trùng tên.
    """
    r = requests.post(f"{AGENT}/voices/save",
                      json={"temp_path": temp_path, "name": name, "ref_text": ref_text, "overwrite": overwrite}, timeout=60)
    if r.status_code == 409:
        return {"conflict": True, "message": r.json().get("detail")}
    r.raise_for_status()
    return r.json()


def list_clone_voices() -> list:
    """Liệt kê các giọng đã lưu trong thư viện. Dùng để kiểm tra tên giọng có tồn tại không."""
    r = requests.get(f"{AGENT}/voices", timeout=30)
    r.raise_for_status()
    return r.json().get("voices", [])
```

### Quy trình LƯU giọng mới (BẮT BUỘC theo đúng thứ tự)
Khi người dùng gửi audio/video và nói "clone giọng này", "lưu giọng này vào thư viện", "thêm giọng này":
1. Gọi `prep_clone_voice(source)` với đường dẫn/URL người dùng cung cấp.
2. **DỪNG LẠI và HỎI người dùng muốn đặt TÊN gì cho giọng.** TUYỆT ĐỐI không tự đặt tên giùm.
3. Sau khi người dùng cho tên, gọi `save_clone_voice(temp_path, name, ref_text)` — truyền `ref_text` lấy từ kết quả bước 1.
4. Nếu gặp `conflict` (tên trùng): hỏi người dùng có ghi đè không → nếu đồng ý gọi lại `overwrite=True`.
5. Báo cho người dùng giọng đã được lưu thành công.

### Quy trình DÙNG giọng để dịch/thuyết minh
Khi người dùng nói "dịch video X bằng giọng Anh Tuấn", "dùng giọng Y thuyết minh cho video này":
1. (Khuyến nghị) Gọi `list_clone_voices()` để xác nhận tên giọng có trong thư viện.
   - Nếu không tìm thấy tên gần đúng, liệt kê các giọng đang có cho người dùng chọn.
2. Gọi `translate_and_dub_video(video_url, voice_gender=...)` NHƯNG truyền thêm `voice_name="<tên giọng>"`.
   - Khi `voice_name` trùng 1 giọng đã lưu, Agent TỰ ĐỘNG dùng file giọng clone đó và chuyển sang chế độ TTS clone (F5). Không cần truyền clone_ref_audio thủ công.

Lưu ý: ký hiệu nhấn nhá (dấu phẩy ngắt nhịp, dấu ba chấm nhấn trọng âm) trong `initial_prompt_vi` vẫn áp dụng bình thường — kết hợp với giọng clone biểu cảm sẽ cho thuyết minh có hồn, khớp khung hình video gốc.
