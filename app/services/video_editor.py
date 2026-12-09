"""
video_editor.py — the "editing room". No AI here, only FFmpeg and Pillow.

It does 3 things:
  1. text_image() : draws a text line on a see-through PNG.
  2. join()       : joins the shots with soft fades and puts the text on top.
  3. add_music()  : makes simple background music and adds it.

FFmpeg = a free command-line tool that cuts, joins and changes videos.
"""
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app import config

W, H = config.VIDEO_WIDTH, config.VIDEO_HEIGHT


def run_ffmpeg(args):
    """Run FFmpeg. If it fails, Python raises an error with the message."""
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)


def is_bangla(text):
    return any("ঀ" <= ch <= "৿" for ch in text)


class VideoEditor:
    def __init__(self, work_dir):
        self.work_dir = work_dir  # folder for this job's files

    # -----------------------------------------------------------
    # 1. Text
    # -----------------------------------------------------------
    def text_image(self, text, place, size, out_path):
        """Draw one line of text (gold color with a soft shadow) on a see-through image."""
        img = Image.new("RGBA", (W, H))
        if is_bangla(text):
            font = ImageFont.truetype(config.FONT_BANGLA, size)
            spacing = 0  # Bangla letters must touch, so no extra space
        else:
            font = ImageFont.truetype(config.FONT_ENGLISH, size)
            text = text.upper()
            spacing = size * 0.15  # wide letters look more premium

        # Measure the full width so we can center it.
        measure = ImageDraw.Draw(img)
        widths = [measure.textlength(ch, font=font) for ch in text] if spacing else [measure.textlength(text, font=font)]
        total = sum(widths) + spacing * (len(widths) - 1)
        x = (W - total) / 2
        y = {"top": H * 0.08, "center": (H - size) / 2}.get(place, H * 0.80)

        def draw_text(draw, offset_y, color):
            if not spacing:
                draw.text((x, y + offset_y), text, font=font, fill=color)
                return
            cx = x
            for ch, w in zip(text, widths):
                draw.text((cx, y + offset_y), ch, font=font, fill=color)
                cx += w + spacing

        # A soft dark band behind the text, so it is easy to read on any background.
        band = Image.new("RGBA", (W, H))
        band_top, band_bottom = y - size * 0.6, y + size * 1.7
        ImageDraw.Draw(band).rectangle([0, band_top, W, band_bottom], fill=(0, 0, 0, 150))
        img = Image.alpha_composite(img, band.filter(ImageFilter.GaussianBlur(size * 0.5)))

        shadow = Image.new("RGBA", (W, H))
        draw_text(ImageDraw.Draw(shadow), 2, (0, 0, 0, 220))
        img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(4)))
        draw_text(ImageDraw.Draw(img), 0, (246, 226, 180, 255))
        img.save(out_path)
        return out_path

    # -----------------------------------------------------------
    # 2. Join shots + put text on them
    # -----------------------------------------------------------
    def join(self, shot_paths, shot_seconds, texts, out_path):
        """shot_paths   : list of .mp4 files, in order
        shot_seconds : length of each shot
        texts        : list of {"shot": 0, "text": "...", "place": "bottom", "size": 30}
        """
        inputs = []
        for path in shot_paths:
            inputs += ["-i", str(path)]

        # Make one PNG for each text, and add it as an input.
        text_inputs = []  # (input number, shot number)
        for k, item in enumerate(texts):
            png = self.text_image(item["text"], item.get("place", "bottom"), item.get("size", 30),
                                  self.work_dir / f"text{k}.png")
            seconds = shot_seconds[item["shot"]]
            inputs += ["-loop", "1", "-t", str(seconds), "-i", str(png)]
            text_inputs.append((len(shot_paths) + k, item["shot"]))

        # FFmpeg "filter" steps. [name] are labels for the video streams.
        steps = []
        for i, seconds in enumerate(shot_seconds):  # same size, same speed, same start time
            steps.append(f"[{i}:v]scale={W}:{H},setsar=1,fps={config.FPS},format=yuv420p,"
                         f"trim=0:{seconds},setpts=PTS-STARTPTS[s{i}_0]")
        layers = {i: 0 for i in range(len(shot_paths))}  # how many texts each shot has
        for input_no, shot in text_inputs:  # text fades in and out on its shot
            seconds = shot_seconds[shot]
            n = layers[shot]
            steps.append(f"[{input_no}:v]format=rgba,fade=t=in:st=0.5:d=0.5:alpha=1,"
                         f"fade=t=out:st={seconds - 0.9}:d=0.5:alpha=1[t{input_no}]")
            steps.append(f"[s{shot}_{n}][t{input_no}]overlay=0:0:shortest=1[s{shot}_{n + 1}]")
            layers[shot] = n + 1

        # Cross-fade shot 1 -> shot 2 -> shot 3 ...
        fade = config.FADE_SECONDS
        current, offset = f"[s0_{layers[0]}]", 0.0
        for i in range(1, len(shot_paths)):
            offset += shot_seconds[i - 1] - fade
            steps.append(f"{current}[s{i}_{layers[i]}]xfade=transition=fade:duration={fade}:offset={offset}[x{i}]")
            current = f"[x{i}]"
        total = sum(shot_seconds) - fade * (len(shot_paths) - 1)
        steps.append(f"{current}fade=t=in:st=0:d=0.4,fade=t=out:st={total - 0.6}:d=0.6[final]")

        run_ffmpeg(inputs + ["-filter_complex", ";".join(steps), "-map", "[final]",
                             "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out_path)])
        return total

    # -----------------------------------------------------------
    # 3. Music
    # -----------------------------------------------------------
    def add_music(self, video_path, seconds, out_path):
        """Simple placeholder music made from sine waves (soft pad + low hit at the start).
        For real use, put a royalty-free .mp3 here instead."""
        music = self.work_dir / "music.m4a"
        sound = ("0.04*sin(2*PI*110*t)+0.03*sin(2*PI*164.81*t)*(0.6+0.4*sin(2*PI*0.2*t))"
                 "+0.3*sin(2*PI*55*t)*exp(-6*t)")
        run_ffmpeg(["-f", "lavfi", "-i", f"aevalsrc='{sound}':s=44100:d={seconds}",
                    "-af", f"aecho=0.6:0.5:220:0.3,afade=t=in:d=0.3,afade=t=out:st={seconds - 1}:d=1",
                    "-c:a", "aac", str(music)])
        run_ffmpeg(["-i", str(video_path), "-i", str(music), "-map", "0:v", "-map", "1:a",
                    "-c", "copy", "-shortest", "-movflags", "+faststart", str(out_path)])
        return out_path
