# bili-subtitle-extractor

从 B站视频中提取硬烧录（硬字幕）的文字内容，输出为纯文本 `.txt` 文件。

## 原理

1. 通过 Bilibili Web API 下载视频流（无需 cookie / 登录）
2. 按固定间隔抽帧，裁剪画面中的字幕区域
3. 使用 [EasyOCR](https://github.com/JaidedAI/EasyOCR) 识别中文 + 英文
4. 对连续相同字幕去重，输出纯文本

## 安装

```bash
git clone https://github.com/oscarrr112/bili-subtitle-extractor.git
cd bili-subtitle-extractor
pip install -e .
```

或者直接安装依赖：

```bash
pip install requests opencv-python easyocr
```

## 使用

```bash
# 基本用法
bili-sub "https://www.bilibili.com/video/BV1k1QzB1EtA/"

# 也支持直接传 BV 号
bili-sub BV1k1QzB1EtA

# 指定输出文件
bili-sub BV1k1QzB1EtA -o output.txt

# 调整抽帧间隔（越小越精确，越慢）
bili-sub BV1k1QzB1EtA -i 0.5

# 手动指定字幕区域（画面高度比例 top bottom）
bili-sub BV1k1QzB1EtA --sub-region 0.83 0.98

# 保留下载的视频文件
bili-sub BV1k1QzB1EtA --keep-video
```

或者直接用 Python 运行：

```bash
python -m bili_sub.cli "https://www.bilibili.com/video/BV1k1QzB1EtA/"
```

## 参数

| 参数 | 说明 | 默认值 |
|---|---|---|
| `url` | B站视频链接或 BV 号 | 必填 |
| `-o, --output` | 输出 txt 文件路径 | `<BV号>.txt` |
| `-i, --interval` | 抽帧间隔（秒） | `1.0` |
| `--sub-region` | 字幕区域纵向比例 (top bottom) | 自动检测 |
| `--keep-video` | 保留下载的视频文件 | 否 |

## 字幕区域自动检测

- **横屏视频** (w >= h): 字幕区域默认 83%-98%
- **竖屏视频** (w < h): 字幕区域默认 73%-85%

如果字幕位置不在默认范围内，用 `--sub-region` 手动指定。

## 注意事项

- OCR 识别依赖 EasyOCR，首次运行会自动下载模型（约 100MB）
- CPU 模式下处理速度约 5-6 帧/秒，30 分钟视频约需 5 分钟
- 有 CUDA GPU 会显著加速
- OCR 不可避免会有少量错字，重要内容建议人工校对
