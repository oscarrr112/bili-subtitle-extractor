"""通过 Bilibili Web API 下载视频（绕过 yt-dlp 412 反爬）"""

import os
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com",
}


def get_video_info(bv_id: str) -> dict:
    """获取视频基本信息（标题、cid、时长等）"""
    url = f"https://api.bilibili.com/x/web-interface/view?bvid={bv_id}"
    resp = requests.get(url, headers=HEADERS)
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取视频信息失败: {data}")
    return data["data"]


def get_video_stream_url(bv_id: str, cid: int) -> str:
    """获取视频流 DASH 地址"""
    url = (
        f"https://api.bilibili.com/x/player/playurl"
        f"?bvid={bv_id}&cid={cid}&qn=80&fnval=16&fourk=1"
    )
    resp = requests.get(url, headers=HEADERS)
    data = resp.json()
    if data.get("code") != 0:
        raise RuntimeError(f"获取播放地址失败: {data}")

    play = data["data"]
    if "dash" in play:
        return play["dash"]["video"][0]["baseUrl"]
    elif "durl" in play:
        return play["durl"][0]["url"]
    else:
        raise RuntimeError("无法解析视频流地址")


def download_stream(url: str, output_path: str) -> str:
    """下载视频流到本地文件"""
    resp = requests.get(url, headers=HEADERS, stream=True)
    resp.raise_for_status()
    total = int(resp.headers.get("content-length", 0))
    downloaded = 0

    with open(output_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1024 * 1024):
            f.write(chunk)
            downloaded += len(chunk)
            if total:
                pct = downloaded / total * 100
                print(f"\r  下载进度: {downloaded/1024/1024:.1f}/{total/1024/1024:.1f} MB ({pct:.0f}%)", end="", flush=True)
    print()
    return output_path


def extract_bv_id(url: str) -> str:
    """从 B站链接中提取 BV 号"""
    import re
    m = re.search(r"(BV[\w]+)", url)
    if not m:
        raise ValueError(f"无法从链接中提取 BV 号: {url}")
    return m.group(1)


def download_video(url: str, output_dir: str) -> tuple[str, str]:
    """
    完整下载流程：解析链接 -> 获取信息 -> 下载视频流。
    返回 (本地视频路径, 视频标题)
    """
    bv_id = extract_bv_id(url)
    print(f"[下载] BV号: {bv_id}")

    info = get_video_info(bv_id)
    title = info["title"]
    cid = info["cid"]
    duration = info["duration"]
    print(f"[下载] 标题: {title}")
    print(f"[下载] 时长: {duration}s")

    stream_url = get_video_stream_url(bv_id, cid)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{bv_id}.m4s")

    print(f"[下载] 正在下载视频流...")
    download_stream(stream_url, output_path)
    return output_path, title
