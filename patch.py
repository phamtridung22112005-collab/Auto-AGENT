import os

file_path = "c:/Users/Dung/1 LAM TOOL/Tool Voice/pyvideotrans-main/videotrans/task/_rate.py"
with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

target = """            # 1. KIỂM TRA GAP (Đảm bảo bắt đầu đúng target_start)
            # Nếu chiều dài audio hiện tại đang hụt so với target_start, ta phải bù im lặng (silence)
            # để câu tiếp theo khớp TUYỆT ĐỐI vào đúng mili-giây đó.
            if physical_audio_length < target_start:
                gap_diff = target_start - physical_audio_length
                audio_list.append(self._create_silen_file(f"gap_{i}", gap_diff))
                physical_audio_length += gap_diff
                logger.debug(f"[Audio-Sync] Line={it['line']} | Bù khoảng trống giữa 2 câu: {gap_diff}ms")
            elif physical_audio_length > target_start:
                logger.warning(f"[Audio-Sync] Line={it['line']} | Audio trước lẹm vào câu này: {physical_audio_length - target_start}ms")

            current_slot_audio_len = 0
            
            # 2. 配音文件
            audio_file = it['filename']
            if Path(audio_file).exists():
                try:
                    seg = AudioSegment.from_file(audio_file)
                    if seg.channels != self.AUDIO_CHANNELS:
                        seg = seg.set_channels(self.AUDIO_CHANNELS)
                        seg.export(audio_file, format='wav')
                    
                    current_slot_audio_len += len(seg)
                except Exception as e:
                    logger.error(f"[Audio-Sync] 读取配音失败 {audio_file}: {e}")
            
            # 3. 长度对其
            log_flag = ""
                        
            if current_slot_audio_len > slot_duration:
                # 音频溢出！优先加速而非截断，防止语音被切掉
                overflow_ratio = current_slot_audio_len / slot_duration
                log_flag = f"音频溢出 {current_slot_audio_len}->{slot_duration} ({overflow_ratio:.2f}x), 尝试加速"
                
                try:
                    # 尝试用 atempo 压缩到 slot_duration
                    speedup_path = Path(self.cache_folder, f"final_slot_speedup_{i}.wav").as_posix()
                    
                    # 构建 atempo 滤镜链 (atempo 单次限制 0.5~2.0)
                    speed_factor = overflow_ratio
                    atempo_parts = []
                    temp_factor = speed_factor
                    while temp_factor > 2.0:
                        atempo_parts.append("atempo=2.0")
                        temp_factor /= 2.0
                    atempo_parts.append(f"atempo={temp_factor:.6f}")
                    filter_str = ",".join(atempo_parts)
                    
                    cmd = [
                        '-y', '-i', audio_file,
                        '-filter:a', filter_str,
                        '-t', f"{slot_duration / 1000.0:.6f}",
                        '-ar', str(self.AUDIO_SAMPLE_RATE),
                        '-ac', str(self.AUDIO_CHANNELS),
                        '-c:a', 'pcm_s16le',
                        speedup_path
                    ]
                    tools.runffmpeg(cmd)
                    
                    if Path(speedup_path).exists() and Path(speedup_path).stat().st_size > 100:
                        audio_list.append(speedup_path)
                        physical_audio_length += slot_duration
                        log_flag += " -> 加速成功"
                    else:
                        raise Exception("加速输出文件无效")
                except Exception as e:
                    logger.warning(f"[Audio-Sync] 加速失败({e})，回退截断")
                    log_flag += f" -> 加速失败, 回退截断"
                    try:
                        cut_seg = AudioSegment.from_file(audio_file)[:slot_duration]
                        final_slot_path = Path(self.cache_folder, f"final_slot_cut_{i}.wav").as_posix()
                        cut_seg.export(final_slot_path, format='wav')
                        audio_list.append(final_slot_path)
                        physical_audio_length += slot_duration
                    except Exception as e2:
                        logger.error(f"截断也失败: {e2}")
                        audio_list.append(audio_file)
                        physical_audio_length += current_slot_audio_len
                        
            elif current_slot_audio_len < slot_duration:
                # 补尾部静音
                diff = slot_duration - current_slot_audio_len
                log_flag = f"音频末尾补静音 {diff}ms"
                audio_list.append(audio_file)
                audio_list.append(self._create_silen_file(f"tail_{i}", diff))
                physical_audio_length += slot_duration
            else:
                log_flag = "匹配"
                audio_list.append(audio_file)
                physical_audio_length += slot_duration

            logger.debug(f"[Audio-Sync] Line={it['line']} | {log_flag} | [{current_slot_audio_len=} {slot_duration=}] | absolute_timeline={physical_audio_length}")

            it['start_time'] = target_start
            it['end_time'] = target_start + slot_duration"""

replacement = """            # 1. KIỂM TRA GAP (Đảm bảo bắt đầu đúng target_start)
            if physical_audio_length < target_start:
                gap_diff = target_start - physical_audio_length
                audio_list.append(self._create_silen_file(f"gap_{i}", gap_diff))
                physical_audio_length += gap_diff
                logger.debug(f"[Audio-Sync] Line={it['line']} | Bù khoảng trống: {gap_diff}ms")
            elif physical_audio_length > target_start:
                overflow_ms = physical_audio_length - target_start
                logger.warning(f"[Audio-Sync] Line={it['line']} | Chống Domino: Lệch {overflow_ms}ms, ép ngắn lại để gánh lỗi!")
                slot_duration = max(100, slot_duration - overflow_ms)
                target_start = physical_audio_length

            current_slot_audio_len = 0
            
            # 2. 配音文件
            audio_file = it['filename']
            if Path(audio_file).exists():
                try:
                    seg = AudioSegment.from_file(audio_file)
                    if seg.channels != self.AUDIO_CHANNELS:
                        seg = seg.set_channels(self.AUDIO_CHANNELS)
                        seg.export(audio_file, format='wav')
                    
                    current_slot_audio_len += len(seg)
                except Exception as e:
                    logger.error(f"[Audio-Sync] 读取配音失败 {audio_file}: {e}")
            
            # 3. 长度对其
            log_flag = ""
            appended_len = 0
                        
            if current_slot_audio_len > slot_duration:
                overflow_ratio = current_slot_audio_len / slot_duration
                log_flag = f"音频溢出 {current_slot_audio_len}->{slot_duration} ({overflow_ratio:.2f}x), 尝试加速"
                
                try:
                    speedup_path = Path(self.cache_folder, f"final_slot_speedup_{i}.wav").as_posix()
                    speed_factor = overflow_ratio
                    atempo_parts = []
                    temp_factor = speed_factor
                    while temp_factor > 2.0:
                        atempo_parts.append("atempo=2.0")
                        temp_factor /= 2.0
                    atempo_parts.append(f"atempo={temp_factor:.6f}")
                    filter_str = ",".join(atempo_parts)
                    
                    cmd = [
                        '-y', '-i', audio_file,
                        '-filter:a', filter_str,
                        '-t', f"{slot_duration / 1000.0:.6f}",
                        '-ar', str(self.AUDIO_SAMPLE_RATE),
                        '-ac', str(self.AUDIO_CHANNELS),
                        '-c:a', 'pcm_s16le',
                        speedup_path
                    ]
                    tools.runffmpeg(cmd)
                    
                    if Path(speedup_path).exists() and Path(speedup_path).stat().st_size > 100:
                        actual_seg = AudioSegment.from_file(speedup_path)
                        actual_len = len(actual_seg)
                        
                        if actual_len > slot_duration:
                            actual_seg = actual_seg[:slot_duration]
                            actual_seg.export(speedup_path, format="wav")
                            actual_len = len(actual_seg)
                        elif actual_len < slot_duration:
                            silence = AudioSegment.silent(duration=slot_duration - actual_len, frame_rate=self.AUDIO_SAMPLE_RATE).set_channels(self.AUDIO_CHANNELS)
                            actual_seg = actual_seg + silence
                            actual_seg.export(speedup_path, format="wav")
                            actual_len = len(actual_seg)
                            
                        audio_list.append(speedup_path)
                        appended_len = actual_len
                        log_flag += " -> 加速成功"
                    else:
                        raise Exception("加速输出文件无效")
                except Exception as e:
                    logger.warning(f"[Audio-Sync] 加速失败({e})，回退截断")
                    log_flag += f" -> 加速失败, 回退截断"
                    try:
                        cut_seg = AudioSegment.from_file(audio_file)[:slot_duration]
                        final_slot_path = Path(self.cache_folder, f"final_slot_cut_{i}.wav").as_posix()
                        cut_seg.export(final_slot_path, format='wav')
                        audio_list.append(final_slot_path)
                        appended_len = len(cut_seg)
                    except Exception as e2:
                        logger.error(f"截断也失败: {e2}")
                        audio_list.append(audio_file)
                        appended_len = current_slot_audio_len
                        
            elif current_slot_audio_len < slot_duration:
                diff = slot_duration - current_slot_audio_len
                log_flag = f"音频末尾补静音 {diff}ms"
                audio_list.append(audio_file)
                audio_list.append(self._create_silen_file(f"tail_{i}", diff))
                appended_len = current_slot_audio_len + diff
            else:
                log_flag = "匹配"
                audio_list.append(audio_file)
                appended_len = current_slot_audio_len

            physical_audio_length += appended_len
            logger.debug(f"[Audio-Sync] Line={it['line']} | {log_flag} | appended_len={appended_len} | absolute_timeline={physical_audio_length}")

            it['start_time'] = target_start
            it['end_time'] = target_start + appended_len"""

if target in content:
    content = content.replace(target, replacement)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print("REPLACED SUCCESSFULLY")
else:
    print("TARGET NOT FOUND IN FILE")
