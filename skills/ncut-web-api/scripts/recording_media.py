#!/usr/bin/env python3
"""Export slide candidates or timestamped speech from local SmartClass tracks."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def clock(seconds, milliseconds=False):
    hours, rest = divmod(int(seconds * 1000), 3600000)
    minutes, rest = divmod(rest, 60000)
    sec, ms = divmod(rest, 1000)
    return f'{hours:02}:{minutes:02}:{sec:02}' + (f',{ms:03}' if milliseconds else '')


def slides(source, output, interval, frames, indices):
    from PIL import Image, ImageDraw, ImageStat

    with tempfile.TemporaryDirectory() as tmp:
        if frames is None:
            frames = Path(tmp)
            subprocess.run([
                'ffmpeg', '-nostdin', '-v', 'error', '-i', str(source),
                '-vf', f'fps=1/{interval},scale=1600:-2', '-q:v', '3',
                str(frames / '%06d.jpg'),
            ], check=True)
        images = sorted(frames.glob('*.jpg'))
        selected = []
        previous = candidate = None
        for index, path in enumerate(images, 1):
            if indices is not None:
                if index in indices:
                    selected.append((index, path))
                continue
            with Image.open(path) as img:
                thumbnail = img.convert('L').resize((96, 54))
            if ImageStat.Stat(thumbnail).stddev[0] < 7:
                candidate = None
                continue
            if candidate is not None and difference(candidate, thumbnail) < 3:
                if previous is None or difference(previous, thumbnail) > 3:
                    selected.append((index, path))
                    previous = thumbnail
            candidate = thumbnail
        if not selected:
            raise SystemExit('未找到稳定的非空画面，尝试缩短采样间隔或指定帧编号。')
        pages = []
        manifest = []
        for index, path in selected:
            seconds = (index - 0.5) * interval
            with Image.open(path) as img:
                page = img.convert('RGB')
            canvas = Image.new('RGB', (page.width, page.height + 28), 'white')
            canvas.paste(page)
            ImageDraw.Draw(canvas).text((10, page.height + 7), clock(seconds), fill='black')
            pages.append(canvas)
            manifest.append({'page': len(pages), 'frame': index, 'seconds': seconds})
        pages[0].save(output, save_all=True, append_images=pages[1:], resolution=144)
        output.with_suffix('.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        print(f'{len(pages)} pages: {output}')


def difference(left, right):
    from PIL import ImageChops, ImageStat
    return ImageStat.Stat(ImageChops.difference(left, right)).mean[0]


def transcribe(source, output, model_name, language, device, offset):
    import numpy as np
    from faster_whisper import WhisperModel

    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / 'audio.f32'
        subprocess.run([
            'ffmpeg', '-nostdin', '-v', 'error', '-i', str(source),
            '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 'f32le', str(audio),
        ], check=True)
        model = WhisperModel(model_name, device=device, compute_type='int8',
                             cpu_threads=min(len(os.sched_getaffinity(0)), 8))
        segments, _ = model.transcribe(
            np.fromfile(audio, dtype='<f4'), language=language, beam_size=3,
            vad_filter=True, condition_on_previous_text=False,
        )
        partial = output.with_suffix('.srt.part')
        count = 0
        with partial.open('w', encoding='utf-8', buffering=1) as stream:
            for segment in segments:
                speech = segment.text.strip()
                if speech:
                    count += 1
                    start, end = (clock(t + offset, True) for t in (segment.start, segment.end))
                    stream.write(f'{count}\n{start} --> {end}\n{speech}\n\n')
        if not count:
            raise SystemExit('未识别到语音。请检查音轨是否有课堂收音。')
        partial.replace(output)
        print(f'{count} cues: {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    pdf = modes.add_parser('slides')
    pdf.add_argument('source', type=Path)
    pdf.add_argument('output', type=Path)
    pdf.add_argument('--interval', type=int, default=5)
    pdf.add_argument('--frames', type=Path, help='Reuse sequential JPEG frames sampled at --interval')
    pdf.add_argument('--indices', type=int, nargs='+', help='1-based frames for a curated export')
    asr = modes.add_parser('transcribe')
    asr.add_argument('source', type=Path)
    asr.add_argument('output', type=Path)
    local_model = Path.home() / '.local/share/ncut-asr/models/small'
    default_model = str(local_model) if (local_model / 'model.bin').is_file() else 'small'
    asr.add_argument('--model', default=default_model, help='Model size, repository ID, or directory')
    asr.add_argument('--language', default='zh')
    asr.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    asr.add_argument('--offset', type=float, default=0)
    args = parser.parse_args()
    if args.mode == 'slides':
        if args.interval <= 0 or args.output.suffix.lower() != '.pdf':
            parser.error('slides requires a positive interval and a .pdf output')
        slides(args.source, args.output, args.interval, args.frames, args.indices)
    else:
        if args.offset < 0 or args.output.suffix.lower() != '.srt':
            parser.error('transcribe requires a nonnegative offset and an .srt output')
        transcribe(args.source, args.output, args.model, args.language, args.device, args.offset)


if __name__ == '__main__':
    main()
