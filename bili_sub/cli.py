"""命令行入口"""

import argparse
import os
import sys
import tempfile

from bili_sub.downloader import download_video
from bili_sub.extractor import extract_subtitles


def main():
    parser = argparse.ArgumentParser(
        description="从 B站视频硬烧录字幕中提取纯文本",
        epilog="示例: bili-sub https://www.bilibili.com/video/BV1k1QzB1EtA/",
    )
    parser.add_argument("url", help="B站视频链接（支持 BV 号或完整 URL）")
    parser.add_argument("-o", "--output", default=None, help="输出 txt 文件路径（默认: <BV号>.txt）")
    parser.add_argument("-i", "--interval", type=float, default=1.0, help="抽帧间隔秒数（默认: 1.0）")
    parser.add_argument(
        "--sub-region", nargs=2, type=float, default=None,
        metavar=("TOP", "BOTTOM"),
        help="字幕区域纵向比例，如 0.83 0.98（默认自动检测）",
    )
    parser.add_argument("--keep-video", action="store_true", help="保留下载的视频文件")

    args = parser.parse_args()

    # 补全裸 BV 号为完整 URL
    url = args.url
    if url.startswith("BV"):
        url = f"https://www.bilibili.com/video/{url}/"

    # 下载
    tmp_dir = os.path.join(tempfile.gettempdir(), "bili_sub")
    video_path, title = download_video(url, tmp_dir)

    # 确定输出路径
    if args.output:
        output_path = args.output
    else:
        from bili_sub.downloader import extract_bv_id
        bv_id = extract_bv_id(url)
        output_path = f"{bv_id}.txt"

    try:
        # 提取
        sub_region = tuple(args.sub_region) if args.sub_region else None
        lines = extract_subtitles(video_path, args.interval, sub_region)

        # 写入
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"\n完成! {len(lines)} 行字幕 -> {output_path}")

    finally:
        if not args.keep_video:
            try:
                os.remove(video_path)
            except OSError:
                pass


if __name__ == "__main__":
    main()
