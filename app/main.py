"""
main.py — the web API. Laravel (or the guide page) talks to these addresses.

    GET  /                  -> the interactive guide page
    GET  /templates         -> list of styles
    GET  /templates/{id}/prompts -> see the prompts a style makes (no video)
    POST /videos            -> start a new video (send photo + form)
    GET  /videos/{job_id}   -> check progress / get the video link
    GET  /files/...         -> download a finished video
    GET  /docs              -> automatic API docs (made by FastAPI)

Start the server:  ./run.sh   then open http://127.0.0.1:8000
"""
import random
import shutil
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import config
from app.jobs import Job, JobQueue
from app.schemas import JobInfo, TemplateInfo
from app.services.prompt_builder import PRODUCT_WORDS, PromptBuilder
from app.services.reel_maker import ReelMaker
from app.services.template_store import TemplateStore

# ---------------------------------------------------------------
# Create the app and its helpers (once, when the server starts)
# ---------------------------------------------------------------
app = FastAPI(title="AI Studio Video API", description="Product photo in, marketing video out.")

templates = TemplateStore()
jobs = JobQueue(ReelMaker(templates))

config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Finished videos can be downloaded from /files/<job id>/video.mp4
app.mount("/files", StaticFiles(directory=config.OUTPUT_DIR), name="files")
app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")


# ---------------------------------------------------------------
# Routes
# ---------------------------------------------------------------
@app.get("/", include_in_schema=False)
def guide_page():
    """The interactive guide (static/guide.html)."""
    return FileResponse(config.STATIC_DIR / "guide.html")


@app.get("/info")
def info():
    """Which engine is running, and which product types exist."""
    return {"engine": config.VIDEO_ENGINE, "product_types": list(PRODUCT_WORDS)}


@app.get("/templates", response_model=list[TemplateInfo])
def list_templates():
    """All styles the customer can pick."""
    return [
        TemplateInfo(id=t["id"], name=t["name"], description=t["description"], shots=len(t["shots"]),
                     seconds=sum(s["seconds"] for s in t["shots"]) - config.FADE_SECONDS * (len(t["shots"]) - 1))
        for t in templates.list()
    ]


@app.get("/templates/{template_id}/prompts")
def preview_prompts(template_id: str, product_type: str = "perfume", seed: int = 1):
    """See the finished prompts for a template, WITHOUT making a video. Good for learning."""
    template = templates.get(template_id)
    if template is None:
        raise HTTPException(404, f"No template called '{template_id}'")
    builder = PromptBuilder(seed)
    return {
        "template_prompts": [s["prompt"] for s in template["shots"]],
        "finished_prompts": builder.shot_prompts(template, product_type),
    }


@app.post("/videos", response_model=JobInfo)
def create_video(
    photo: UploadFile = File(..., description="Product photo, best with a white background"),
    template_id: str = Form("gold_sparkle"),
    product_type: str = Form("perfume", description="perfume, watch, jewelry, cosmetics, clothing, other"),
    name: str = Form("", description="Product name, shown on the video"),
    price: str = Form("", description="Example: ৳1200"),
    offer: str = Form("", description="Example: 20% OFF"),
    seed: int = Form(0, description="0 = random. Same seed = same video. New seed = new variant."),
):
    """Start a new video. Answers at once with a job id. The video is made in the background."""
    if templates.get(template_id) is None:
        raise HTTPException(404, f"No template called '{template_id}'")

    # Save the uploaded photo with a unique name.
    suffix = (photo.filename or "photo.png").rsplit(".", 1)[-1].lower()
    photo_path = config.UPLOAD_DIR / f"{uuid.uuid4().hex[:8]}.{suffix}"
    with photo_path.open("wb") as f:
        shutil.copyfileobj(photo.file, f)

    job = jobs.add(Job(
        template_id=template_id,
        photo_path=str(photo_path),
        product_type=product_type,
        form={"name": name, "price": price, "offer": offer},
        seed=seed or random.randint(1, 999_999),
    ))
    return job_info(job)


@app.get("/videos/{job_id}", response_model=JobInfo)
def video_status(job_id: str):
    """Check how far a video is. When status is "done", video_url is the link."""
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Job not found (the server may have restarted)")
    return job_info(job)


def job_info(job):
    """Turn a Job into the answer we send back."""
    return JobInfo(
        id=job.id, status=job.status, step=job.step, progress=job.progress, error=job.error,
        video_url=f"/files/{job.id}/video.mp4" if job.status == "done" else None,
    )
