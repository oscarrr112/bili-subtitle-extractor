"""从视频帧中 OCR 提取硬烧录字幕"""

import time
import cv2
import easyocr


def detect_subtitle_region(video_path: str) -> tuple[float, float]:
    """
    自动检测字幕区域。
    横屏视频字幕偏下(83%-98%)，竖屏视频字幕偏中下(73%-85%)。
    返回 (top_ratio, bottom_ratio)。
    """
    cap = cv2.VideoCapture(video_path)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    if w >= h:
        # 横屏
        return 0.83, 0.98
    else:
        # 竖屏
        return 0.73, 0.85


def extract_frames(video_path: str, interval: float, sub_top: float, sub_bottom: float):
    """按固定时间间隔抽帧，裁剪字幕区域。"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"[抽帧] {width}x{height}, {fps:.0f}fps, {duration:.0f}s, 间隔{interval}s")

    y_start = int(height * sub_top)
    y_end = int(height * sub_bottom)
    x_start = int(width * 0.05)
    x_end = int(width * 0.95)

    frames = []
    frame_interval = int(fps * interval)
    frame_idx = 0

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret:
            break
        timestamp = frame_idx / fps
        cropped = frame[y_start:y_end, x_start:x_end]
        frames.append((timestamp, cropped))
        frame_idx += frame_interval

    cap.release()
    print(f"[抽帧] 共 {len(frames)} 帧")
    return frames


def ocr_frames(frames: list) -> list[tuple[float, str]]:
    """对每帧用 EasyOCR 识别文字。"""
    print(f"[OCR] 正在识别 {len(frames)} 帧...")
    reader = easyocr.Reader(["ch_sim", "en"], gpu=False, verbose=False)

    results = []
    t0 = time.time()
    for i, (timestamp, img) in enumerate(frames):
        if (i + 1) % 100 == 0 or i == 0:
            elapsed = time.time() - t0
            eta = (elapsed / max(i, 1)) * (len(frames) - i)
            print(f"[OCR] {i+1}/{len(frames)} (剩余 ~{eta:.0f}s)")

        ocr_result = reader.readtext(img)
        parts = []
        for _, text, conf in ocr_result:
            if conf > 0.3 and len(text.strip()) > 1:
                parts.append(text.strip())

        results.append((timestamp, "".join(parts)))

    elapsed = time.time() - t0
    print(f"[OCR] 完成 ({elapsed:.0f}s)")
    return results


def deduplicate(results: list[tuple[float, str]], interval: float) -> list[str]:
    """去重连续相同字幕，返回纯文本行列表。"""

    def similar(a: str, b: str) -> bool:
        if not a and not b:
            return True
        if not a or not b:
            return False
        longer = max(len(a), len(b))
        matches = sum(1 for ca, cb in zip(a, b) if ca == cb)
        return (matches / longer) > 0.6

    lines = []
    current = ""

    for _, text in results:
        if not text:
            if current:
                lines.append(current)
                current = ""
            continue

        if not current:
            current = text
        elif similar(current, text):
            if len(text) >= len(current):
                current = text
        else:
            lines.append(current)
            current = text

    if current:
        lines.append(current)

    return lines


def extract_subtitles(video_path: str, interval: float = 1.0,
                      sub_region: tuple[float, float] | None = None) -> list[str]:
    """
    完整字幕提取流程。
    返回去重后的纯文本字幕列表。
    """
    if sub_region is None:
        sub_region = detect_subtitle_region(video_path)
        print(f"[提取] 自动检测字幕区域: {sub_region[0]:.0%}-{sub_region[1]:.0%}")

    frames = extract_frames(video_path, interval, sub_region[0], sub_region[1])
    if not frames:
        raise RuntimeError("没有抽取到任何帧")

    ocr_results = ocr_frames(frames)
    return deduplicate(ocr_results, interval)
