"""
video_engine.py — the part that makes the moving shots.

Every engine has the SAME method:

    engine.make_shots(shots, report)

    shots  = a list of Shot (prompt + start image + where to save + length)
    report = a function we call to say how far we are, like report("shot 1 of 2", 40)

Because every engine looks the same from outside, the rest of the code
does not care which engine is used. To add a cloud engine later
(fal.ai, Replicate), write one new class with make_shots() and add it to get_engine().

Engines in this file:
  DemoEngine     -> no AI, fast (FFmpeg slow zoom). For learning and testing.
  LocalLTXEngine -> real AI video on this Mac (LTX-Video 2B).
"""
import gc
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app import config


@dataclass
class Shot:
    prompt: str        # what should happen in the shot
    start_image: Path  # first frame (the product on a background)
    out_path: Path     # where to save the .mp4
    seconds: float     # length
    seed: int          # random number for the AI (new seed = new result)


def get_engine(name):
    """Return the engine for a name from config.VIDEO_ENGINE."""
    if name == "demo":
        return DemoEngine()
    if name == "local":
        return LocalLTXEngine()
    raise ValueError(f"Unknown VIDEO_ENGINE: {name}. Use 'demo' or 'local'.")


# ===============================================================
# Engine 1: Demo (no AI)
# ===============================================================
class DemoEngine:
    """Makes a slow zoom from the start image. Takes a few seconds.
    The prompt is ignored. Use it to test the full flow quickly."""

    def make_shots(self, shots, report):
        for i, shot in enumerate(shots):
            report(f"Demo shot {i + 1} of {len(shots)}", int(100 * i / len(shots)))
            frames = int(shot.seconds * config.FPS)
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-loop", "1", "-i", str(shot.start_image),
                "-vf", f"zoompan=z='1+0.08*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                       f":d={frames}:s={config.VIDEO_WIDTH}x{config.VIDEO_HEIGHT}:fps={config.FPS}",
                "-frames:v", str(frames), "-pix_fmt", "yuv420p", str(shot.out_path),
            ], check=True)


# ===============================================================
# Engine 2: LTX-Video 2B on this Mac
# ===============================================================
class LocalLTXEngine:
    """Real AI video on the Mac GPU. About 2 minutes per 4-second shot.

    Memory plan (the Mac has only 16 GB):
      1. Load the text encoder (~9 GB), read ALL prompts, then remove it.
      2. Load the video model (~4 GB), make all shots, then remove it.
    """

    # The distilled model needs only these 8 steps (from Lightricks).
    TIMESTEPS = [1000, 993, 987, 981, 975, 909, 725, 0.03]

    def make_shots(self, shots, report):
        # We import torch here (not at the top), so the "demo" engine
        # works even on a computer without torch.
        import torch

        self.torch = torch
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.dtype = torch.bfloat16

        report("Reading the prompts (about 3 minutes)", 5)
        embeds, tokenizer = self.read_prompts([s.prompt for s in shots])

        report("Loading the video model", 25)
        pipe = self.load_video_model(tokenizer)

        for i, shot in enumerate(shots):
            report(f"AI shot {i + 1} of {len(shots)} (about 2 minutes)", 30 + int(60 * i / len(shots)))
            self.render(pipe, embeds[i], shot)

        del pipe
        self.free_memory()

    def read_prompts(self, prompts):
        """Turn text prompts into numbers (embeddings) the video model understands."""
        from diffusers import LTXConditionPipeline
        from transformers import T5EncoderModel, T5Tokenizer

        tokenizer = T5Tokenizer.from_pretrained(config.LTX_BASE_DIR, subfolder="tokenizer")
        encoder = T5EncoderModel.from_pretrained(
            config.LTX_BASE_DIR, subfolder="text_encoder", torch_dtype=self.dtype
        ).to(self.device)
        helper = LTXConditionPipeline(scheduler=None, vae=None, text_encoder=encoder, tokenizer=tokenizer, transformer=None)

        embeds = []
        with self.torch.no_grad():
            for prompt in prompts:
                emb, mask, _, _ = helper.encode_prompt(
                    prompt=prompt, do_classifier_free_guidance=False, device=self.device, max_sequence_length=256
                )
                embeds.append((emb, mask))

        del helper, encoder  # free ~9 GB before loading the video model
        self.free_memory()
        return embeds, tokenizer

    def load_video_model(self, tokenizer):
        from diffusers import (
            AutoencoderKLLTXVideo,
            FlowMatchEulerDiscreteScheduler,
            LTXConditionPipeline,
            LTXVideoTransformer3DModel,
        )

        transformer = LTXVideoTransformer3DModel.from_single_file(str(config.LTX_MODEL_FILE), torch_dtype=self.dtype)
        vae = AutoencoderKLLTXVideo.from_single_file(str(config.LTX_MODEL_FILE), torch_dtype=self.dtype)
        scheduler = FlowMatchEulerDiscreteScheduler.from_pretrained(config.LTX_BASE_DIR, subfolder="scheduler")
        pipe = LTXConditionPipeline(
            scheduler=scheduler, vae=vae, text_encoder=None, tokenizer=tokenizer, transformer=transformer
        ).to(self.device)
        pipe.vae.enable_tiling()  # decode the video in pieces = less memory
        return pipe

    def render(self, pipe, embeds, shot):
        from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
        from diffusers.utils import export_to_video, load_image

        emb, mask = embeds
        frames = int(round(shot.seconds * config.FPS / 8)) * 8 + 1  # LTX needs 8*k + 1 frames
        video = pipe(
            conditions=[LTXVideoCondition(image=load_image(str(shot.start_image)), frame_index=0)],
            prompt_embeds=emb,
            prompt_attention_mask=mask,
            width=config.VIDEO_WIDTH,
            height=config.VIDEO_HEIGHT,
            num_frames=frames,
            frame_rate=config.FPS,
            timesteps=self.TIMESTEPS,
            guidance_scale=1.0,
            decode_timestep=0.05,
            decode_noise_scale=0.025,
            generator=self.torch.Generator().manual_seed(shot.seed),
        ).frames[0]
        export_to_video(video, str(shot.out_path), fps=config.FPS)
        self.free_memory()

    def free_memory(self):
        gc.collect()
        if self.torch.backends.mps.is_available():
            self.torch.mps.empty_cache()
