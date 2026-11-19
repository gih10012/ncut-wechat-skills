---
id: smartclass-recording-media
service: smartclass
keywords: ["课堂录播", "VGA", "课件导出", "录播转PDF", "课堂语音转文字", "课堂转写"]
status: runtime_verified
transport: cli
note: "录播查询、轨道详情、VGA PDF 和全课音频转 SRT 已用真实录像验证。"
command: ["smartclass", "--account", "me", "--scope", "recordings", "--query", "<课程名>", "--date", "<日期>"]
---

`smartclass --account me --scope tracks --video-id NEWID` 查询轨道及偏移；追加 `--download VGA --output 目录` 或 `--download Video1 --output 目录` 保存文件。每个录像片段分别保存。

从本人可见的录播选择课程、日期、教室均匹配的一条。使用返回的 NewID 获取录像轨道，下载明确存在的 VGA 和课堂收音轨。找不到 VGA 时如实报告，摄像头画面不能替代电脑画面。
若网页登录正常而 CLI 返回 `AUTH_REQUIRED`，直接运行 `node scripts/smartclass-capture.mjs me` 同步已打开的智慧课堂窗口，再重试命令。

对下载后的媒体执行：

```bash
python3 scripts/recording_media.py slides VGA.mp4 课件.pdf --interval 5
~/.local/share/ncut-asr/bin/python scripts/recording_media.py transcribe Video1.mp4 字幕.srt
```

脚本路径相对于 skill 根目录。PDF 需要 FFmpeg 和 Pillow。检查候选页中的通知、视频片段与重复页，必要时复用按同一间隔抽取的顺序 JPEG 文件，传入 `--frames DIR --indices 1 2 ...` 定稿。旁边的 JSON 记录近似录像时间。短于采样间隔的页面可能遗漏。

转写需要 FFmpeg 和当前 Python 环境的 faster-whisper（可用 `python3 -m venv ~/.local/share/ncut-asr` 和 `~/.local/share/ncut-asr/bin/pip install faster-whisper` 安装）。优先复用 `~/.local/share/ncut-asr/models/small` 内已有的模型，首次会下载模型，也可用 `--model /本机模型路径`；中文默认 small、CPU int8，具备 NVIDIA 所需运行库可显式传 `--device cuda`。音频映射第一条音轨，缺失时换成有课堂收音的轨。SRT 为本地机器转写，专名和背景声音可能误识别。用已核对的媒体时间偏移配置 `--offset`。平台若已有可用字幕可优先直接使用。
