"""
reel_maker.py — the "manager". It runs all the steps in order.

    1. Prepare the photo      (ProductPhoto)
    2. Build the prompts      (PromptBuilder)
    3. Make the AI shots      (VideoEngine)
    4. Edit: join, text, music (VideoEditor)

If you want to understand the project, start reading HERE.
"""
import random

from app import config
from app.services.product_photo import ProductPhoto
from app.services.prompt_builder import PromptBuilder
from app.services.video_editor import VideoEditor
from app.services.video_engine import Shot, get_engine


class ReelMaker:
    def __init__(self, template_store):
        self.templates = template_store

    def make(self, job):
        """Make the video for one job. job.update() shows progress to the customer."""
        template = self.templates.get(job.template_id)
        work_dir = config.OUTPUT_DIR / job.id  # all files of this job go here
        work_dir.mkdir(parents=True, exist_ok=True)
        rng = random.Random(job.seed)

        # --- Step 1: photo -> start frames --------------------------
        job.update("Preparing your photo", 2)
        photo = ProductPhoto(job.photo_path)
        theme = rng.choice(template["themes"])  # random color theme = variety

        # --- Step 2: prompts ----------------------------------------
        builder = PromptBuilder(job.seed)
        prompts = builder.shot_prompts(template, job.product_type)
        texts = builder.screen_texts(template, job.form)

        shots = []
        for i, (shot_recipe, prompt) in enumerate(zip(template["shots"], prompts)):
            start = photo.start_frame(shot_recipe["start"], theme, work_dir / f"start{i + 1}.png")
            shots.append(Shot(prompt=prompt, start_image=start, out_path=work_dir / f"shot{i + 1}.mp4",
                              seconds=shot_recipe["seconds"], seed=job.seed + i))

        # Save the prompts, so you can see what the AI was asked to do.
        (work_dir / "prompts.txt").write_text("\n\n".join(prompts), encoding="utf-8")

        # --- Step 3: AI shots ---------------------------------------
        engine = get_engine(config.VIDEO_ENGINE)
        engine.make_shots(shots, lambda step, progress: job.update(step, 5 + int(progress * 0.85)))

        # --- Step 4: editing ----------------------------------------
        job.update("Adding text and music", 92)
        editor = VideoEditor(work_dir)
        seconds = [s.seconds for s in shots]
        total = editor.join([s.out_path for s in shots], seconds, texts, work_dir / "joined.mp4")
        final = editor.add_music(work_dir / "joined.mp4", total, work_dir / "video.mp4")

        # Remove big temporary files, keep the final video + start frames + prompts.
        (work_dir / "joined.mp4").unlink(missing_ok=True)
        return final
