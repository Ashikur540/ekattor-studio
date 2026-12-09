# Ekattor Studio — Learning Guide

> **Note (9 Dec 2026):** this guide explains the **old version** of the code. That code was deleted so the new version can grow from zero. To read it, check out commit `9ae1f56` (`git checkout 9ae1f56`, then `git checkout main` to come back). Card #31 updates this guide for the new version.

This guide explains the whole project in simple words.
Use it to learn **Python**, **FastAPI**, **PyTorch**, and the other tools in this project.

**The project in one sentence:** a shop owner uploads a product photo, and the program makes a short marketing video from it.

---

## Contents

1. [What the project does (user view)](#1-what-the-project-does-user-view)
2. [Words you need to know](#2-words-you-need-to-know)
3. [The folders and files](#3-the-folders-and-files)
4. [Start the project on your Mac](#4-start-the-project-on-your-mac)
5. [The big picture (code view)](#5-the-big-picture-code-view)
6. [Follow one video, step by step](#6-follow-one-video-step-by-step)
7. [Each file, and what it teaches you](#7-each-file-and-what-it-teaches-you)
8. [FastAPI lessons from this project](#8-fastapi-lessons-from-this-project)
9. [PyTorch lessons from this project](#9-pytorch-lessons-from-this-project)
10. [A learning plan with small exercises](#10-a-learning-plan-with-small-exercises)
11. [Known limits](#11-known-limits)

---

## 1. What the project does (user view)

### The customer's steps

| Step | What the customer does | What they see |
|---|---|---|
| 1 | Opens `http://127.0.0.1:8000` | The guide page with 5 tabs |
| 2 | Uploads a product photo (best with a white background) | A small preview of the photo |
| 3 | Picks a style: **Gold Sparkle**, **Light Sweep**, or **Price Offer** | The style is marked |
| 4 | Picks a product type, for example `perfume` or `watch` | — |
| 5 | Types a name, price and offer, for example `Royal Attar`, `৳1200`, `20% OFF` | — |
| 6 | Clicks **Make video** | A progress bar: "Preparing your photo", "Demo shot 1 of 2", ... |
| 7 | Waits | In demo mode about 10 seconds. With real AI about 5–8 minutes |
| 8 | Watches and downloads the video | A 7.5-second video with text and music |

The customer **never writes an AI prompt**. A prompt is the text instruction we give to the AI. The program writes it for them.

**New variant** button: makes the same style again with new random choices (new camera move, new background color).

### The 5 tabs on the guide page

The page is [static/guide.html](../static/guide.html).

| Tab | What it is for |
|---|---|
| 1 · Try it | Make a real video |
| 2 · How it works | An animation of the steps |
| 3 · Prompt lab | See the prompt the AI gets, without making a video |
| 4 · Common tasks | Short how-to notes |
| 5 · Words | A small word list |

---

## 2. Words you need to know

| Word | Simple meaning |
|---|---|
| **API** | A set of web addresses that a program can call to ask for data or start work. |
| **Route / endpoint** | One address in the API, for example `POST /videos`. |
| **GET / POST** | Two kinds of web requests. GET = "give me data". POST = "here is data, do something". |
| **JSON** | A text format for data. Looks like a Python dict: `{"id": "a1b2", "progress": 40}`. |
| **FastAPI** | A Python library to build APIs quickly. |
| **Uvicorn** | The program that runs the FastAPI app and listens for web requests. |
| **Pydantic** | A library that checks the shape of data. FastAPI uses it. |
| **Job** | One video order. It has an id, a status and a progress number. |
| **Queue** | A waiting line. The first job in is the first job out. |
| **Thread** | A second line of work inside the same program. It runs at the same time as the main part. |
| **Template** | A style recipe in a `.json` file. It says which shots to make and what text to show. |
| **Shot** | One short video clip (4 seconds). A video has 2 shots. |
| **Start frame** | The first picture of a shot. It is the product on a dark background. |
| **Seed** | A number that controls random choices. Same seed = same result. |
| **Engine** | The part that makes the moving shots. `demo` (no AI) or `local` (real AI). |
| **PyTorch** (`torch`) | A Python library to run AI models, on the CPU or GPU. |
| **GPU / MPS** | The graphics chip. It runs AI much faster. On a Mac, PyTorch calls it `mps`. |
| **Model** | A big file of numbers that an AI learned. Here: **LTX-Video**, about 28 GB of files. |
| **Diffusers / Transformers** | Libraries from Hugging Face that load and run AI models. |
| **Embedding** | A prompt turned into a list of numbers, so the AI can read it. |
| **Pillow** (`PIL`) | A Python library to open, draw and save images. |
| **FFmpeg** | A free command-line program that cuts, joins and changes videos. |
| **Alpha** | The "see-through" part of an image. 0 = fully see-through, 255 = solid. |

---

## 3. The folders and files

```
ekattor-studio/
├── run.sh                  ← starts the server
├── requirements.txt        ← the Python libraries the project needs
├── README.md               ← short notes
├── app/                    ← ALL the Python code
│   ├── main.py             ← the web addresses (API routes)
│   ├── jobs.py             ← the waiting line (queue) for videos
│   ├── schemas.py          ← the shape of the data we send back
│   ├── config.py           ← all settings in one place
│   └── services/           ← the real work
│       ├── reel_maker.py       ← the "manager": runs all steps in order
│       ├── template_store.py   ← reads the style files
│       ├── product_photo.py    ← removes the white background, makes start frames
│       ├── prompt_builder.py   ← writes the AI prompts
│       ├── video_engine.py     ← makes the moving shots (demo or real AI)
│       └── video_editor.py     ← joins shots, adds text and music
├── templates/              ← style recipes (.json). New style = new file
├── static/                 ← the guide web page + a sample photo
└── storage/
    ├── uploads/            ← customer photos are saved here
    └── outputs/<job id>/   ← each finished video and its helper files
```

The code is small: about **860 lines of Python** in 10 files. You can read all of it.

---

## 4. Start the project on your Mac

### Start the server

```bash
cd ~/Projects/ekattor-studio
./run.sh                       # demo engine: fast, no AI
VIDEO_ENGINE=local ./run.sh    # real AI on this Mac (slow)
```

Then open:

| Address | What you see |
|---|---|
| http://127.0.0.1:8000 | The guide page |
| http://127.0.0.1:8000/docs | Automatic API docs. FastAPI makes this page for you. You can test every route here. |

To stop the server, press `Ctrl + C` in the terminal.

### What `run.sh` does

It runs this one line ([run.sh:6](../run.sh#L6)):

```bash
.venv/bin/uvicorn app.main:app --port 8000
```

- `.venv` = the project's own Python and libraries (a "virtual environment").
- `app.main:app` = "open the file `app/main.py` and use the variable called `app`".

### Try the API from the terminal

You can call the API with `curl` (a command-line tool for web requests). I ran these commands on 9 Dec 2026, and they worked.

```bash
# 1. Which engine is running?
curl http://127.0.0.1:8000/info
# {"engine":"demo","product_types":["perfume","watch","jewelry","cosmetics","clothing","other"]}

# 2. Start a video
curl -X POST http://127.0.0.1:8000/videos \
  -F photo=@static/sample-attar.png \
  -F template_id=price_offer -F name="Royal Attar" -F price="৳1200" -F offer="20% OFF" -F seed=42
# {"id":"48c556f8","status":"waiting","step":"Waiting in line","progress":0,...}

# 3. Ask how far it is (use your own id)
curl http://127.0.0.1:8000/videos/48c556f8
# {"id":"48c556f8","status":"done","progress":100,"video_url":"/files/48c556f8/video.mp4",...}
```

In the server terminal you will see the progress:

```
[job 48c556f8]   2%  Preparing your photo
[job 48c556f8]   5%  Demo shot 1 of 2
[job 48c556f8]  47%  Demo shot 2 of 2
[job 48c556f8]  92%  Adding text and music
[job 48c556f8] 100%  Your video is ready
```

I tested only the **demo** engine. I did **not** test the **local** AI engine.

---

## 5. The big picture (code view)

There are **two parts** that work at the same time:

1. **The web part** answers requests at once. It never waits for a video.
2. **The worker** (a background thread) makes the videos one by one.

```
 Browser (guide.html)                  The Python server
 ────────────────────                  ─────────────────────────────────────────────

  "Make video" click
        │
        │  POST /videos  (photo + form)
        ├────────────────────────────▶  main.py  create_video()
        │                                  │ 1. save photo to storage/uploads/
        │                                  │ 2. make a Job, put it in the queue
        │  ◀──── answer at once ───────────┘    (jobs.py)
        │   {"id": "48c556f8", "status": "waiting"}
        │
        │                                ┌──────────────────────────────────────┐
        │                                │ Worker thread (jobs.py worker())     │
        │                                │   takes the next job from the queue  │
        │                                │   calls ReelMaker.make(job)          │
        │                                │      1. ProductPhoto   → start frames│
        │                                │      2. PromptBuilder  → prompts     │
        │                                │      3. VideoEngine    → shots       │
        │                                │      4. VideoEditor    → final video │
        │                                └──────────────────────────────────────┘
        │
        │  every 1 second: GET /videos/48c556f8
        ├────────────────────────────▶  main.py  video_status()
        │  ◀──── {"progress": 47, "step": "Demo shot 2 of 2"}
        │
        │  ... when "status" is "done":
        │  GET /files/48c556f8/video.mp4
        └────────────────────────────▶  the video file
```

**Why this design?** Making a real AI video takes minutes. A web request should not wait that long. So the API gives a **job id** at once. The browser then asks again and again: "Is it ready?" This is called **polling**.

**Why only one worker?** The Mac GPU has little memory. It can make only one AI video at a time. Other jobs wait in the queue.

---

## 6. Follow one video, step by step

Read the code in this order. Each step has a link to the exact line.

### Step 1 — The server starts

File: [app/main.py:32-42](../app/main.py#L32-L42)

When Uvicorn starts, Python runs `main.py` from top to bottom **once**:

1. `app = FastAPI(...)` makes the web app.
2. `templates = TemplateStore()` reads all `.json` files in `templates/`.
3. `jobs = JobQueue(ReelMaker(templates))` makes the queue. This also **starts the worker thread**.
4. `app.mount("/files", ...)` lets the browser download files from `storage/outputs/`.

### Step 2 — The browser sends the photo

File: [static/guide.html:311-326](../static/guide.html#L311-L326)

JavaScript puts the photo and form into a `FormData` and sends `POST /videos`.

### Step 3 — FastAPI receives it

File: [app/main.py:83-110](../app/main.py#L83-L110) — function `create_video()`

1. Checks that the template exists. If not, it answers with error **404** (not found).
2. Saves the photo with a random name, for example `storage/uploads/98547caa.png`.
3. Makes a `Job` and adds it to the queue.
4. If `seed` is 0, it picks a random seed.
5. Answers at once with the job info.

### Step 4 — The worker takes the job

File: [app/jobs.py:59-72](../app/jobs.py#L59-L72) — function `worker()`

```python
while True:
    job = self.line.get()          # waits here until a job comes
    job.status = "working"
    try:
        job.video_path = str(self.reel_maker.make(job))
        job.status = "done"
    except Exception as error:     # if anything breaks, mark the job "failed"
        job.status = "failed"
```

### Step 5 — The manager runs 4 steps

File: [app/services/reel_maker.py:24-63](../app/services/reel_maker.py#L24-L63) — function `make()`

**This is the most important function. Read it first.**

| # | What happens | Class used | Files made in `storage/outputs/<job id>/` |
|---|---|---|---|
| 1 | Cut out the product, put it on a dark background | `ProductPhoto` | `start1.png`, `start2.png` |
| 2 | Fill the template prompt with words | `PromptBuilder` | `prompts.txt` |
| 3 | Make each moving shot | `DemoEngine` or `LocalLTXEngine` | `shot1.mp4`, `shot2.mp4` |
| 4 | Join shots, add text and music | `VideoEditor` | `text0.png`..., `music.m4a`, **`video.mp4`** |

### Step 5.1 — Prepare the photo

File: [app/services/product_photo.py](../app/services/product_photo.py)

- `cut_out()` ([line 32](../app/services/product_photo.py#L32)): starts at the 4 corners and paints the white background pink (magenta) with "flood fill". Then every pink pixel becomes see-through.
- `start_frame()` ([line 67](../app/services/product_photo.py#L67)): puts the product in the middle of a dark background. `hero` = full product. `closeup` = bigger product.
- `background()` ([line 87](../app/services/product_photo.py#L87)): draws a color gradient, a soft glow, and 140 small gold dots.

### Step 5.2 — Write the prompts

File: [app/services/prompt_builder.py](../app/services/prompt_builder.py)

A template prompt has empty **slots** in `{curly brackets}`:

```
Close-up of {product} made of {material}. ... {camera}.
```

`shot_prompts()` ([line 49](../app/services/prompt_builder.py#L49)) fills them. For product type `watch` and seed `3`:

```
Close-up of a luxury wristwatch made of polished metal. ... The camera slowly pulls back.
```

- `{product}`, `{material}`, `{extra}` come from the `PRODUCT_WORDS` dict ([line 19](../app/services/prompt_builder.py#L19)).
- `{camera}` is a random choice from `CAMERA_MOVES`. The seed controls this choice.
- `screen_texts()` ([line 58](../app/services/prompt_builder.py#L58)) fills `{name}`, `{price}`, `{offer}` for the text on the video. Empty texts are skipped.

### Step 5.3 — Make the shots

File: [app/services/video_engine.py](../app/services/video_engine.py)

`get_engine()` ([line 36](../app/services/video_engine.py#L36)) picks the engine from `config.VIDEO_ENGINE`.

| Engine | How it works | Time per shot |
|---|---|---|
| `DemoEngine` ([line 48](../app/services/video_engine.py#L48)) | No AI. FFmpeg makes a slow zoom on the start frame. The prompt is not used. | about 2 seconds |
| `LocalLTXEngine` ([line 68](../app/services/video_engine.py#L68)) | Real AI. The LTX-Video model starts from the start frame and adds movement that matches the prompt. | about 2 minutes |

Both classes have the **same method**: `make_shots(shots, report)`. So `reel_maker.py` does not care which one it uses. See [section 9](#9-pytorch-lessons-from-this-project) for the AI part.

### Step 5.4 — Edit the video

File: [app/services/video_editor.py](../app/services/video_editor.py)

- `text_image()` ([line 36](../app/services/video_editor.py#L36)): Pillow draws gold text on a see-through PNG. It uses a Bangla font if the text has Bangla letters.
- `join()` ([line 79](../app/services/video_editor.py#L79)): builds one long FFmpeg command. It makes all shots the same size, puts the text PNGs on top, and adds a 0.5-second fade between shots.
- `add_music()` ([line 128](../app/services/video_editor.py#L128)): FFmpeg makes simple music from sine waves (pure tones) and adds it to the video.

**Video length:** 2 shots × 4 seconds − 0.5 seconds fade = **7.5 seconds**.

### Step 6 — The browser shows the video

File: [static/guide.html:328-345](../static/guide.html#L328-L345) — function `watch()`

Every second it calls `GET /videos/<id>` and moves the progress bar. When `status` is `"done"`, it shows the video from `video_url`.

---

## 7. Each file, and what it teaches you

| File | Lines | What it does | What you can learn from it |
|---|---|---|---|
| [app/config.py](../app/config.py) | 50 | All settings | `pathlib.Path`, `os.getenv()` (read settings from the terminal), constants |
| [app/schemas.py](../app/schemas.py) | 29 | Shape of API answers | Pydantic `BaseModel`, type hints, `Optional` |
| [app/services/template_store.py](../app/services/template_store.py) | 34 | Reads style files | Classes, `json`, `glob()` to find files, dicts |
| [app/services/prompt_builder.py](../app/services/prompt_builder.py) | 68 | Writes prompts | `str.format(**dict)`, `random.Random(seed)`, list building |
| [app/jobs.py](../app/jobs.py) | 72 | The queue | `@dataclass`, `queue.Queue`, `threading.Thread`, `try/except` |
| [app/main.py](../app/main.py) | 127 | The web addresses | FastAPI routes, file upload, `HTTPException`, static files |
| [app/services/reel_maker.py](../app/services/reel_maker.py) | 63 | Runs all steps | How to split a big task into small classes, `enumerate`, `zip`, `lambda` |
| [app/services/product_photo.py](../app/services/product_photo.py) | 109 | Image work | Pillow: open, draw, blur, paste, save. Pixels and RGBA colors |
| [app/services/video_editor.py](../app/services/video_editor.py) | 139 | Video editing | `subprocess.run()` to call other programs, f-strings, FFmpeg |
| [app/services/video_engine.py](../app/services/video_engine.py) | 167 | Makes shots | PyTorch, Diffusers, GPU memory, "same method, many classes" design |

### Python ideas you will meet, with a real example from the code

| Idea | Where | Example |
|---|---|---|
| **f-string** | [jobs.py:40](../app/jobs.py#L40) | `f"[job {self.id}] {progress:3d}%  {step}"` |
| **dataclass** (a class that only holds data) | [jobs.py:22](../app/jobs.py#L22) | `@dataclass class Job:` — Python writes `__init__` for you |
| **default_factory** | [jobs.py:29](../app/jobs.py#L29) | Makes a **new** random id for every job |
| **dict unpacking** `**` | [prompt_builder.py:55](../app/services/prompt_builder.py#L55) | `shot["prompt"].format(**slots)` |
| **list comprehension** | [main.py:63-67](../app/main.py#L63-L67) | `[TemplateInfo(...) for t in templates.list()]` |
| **lambda** (a small function with no name) | [reel_maker.py:52](../app/services/reel_maker.py#L52) | `lambda step, progress: job.update(step, ...)` |
| **context manager** `with` | [main.py:100](../app/main.py#L100) | `with photo_path.open("wb") as f:` — closes the file for you |
| **Path `/` operator** | [config.py:16](../app/config.py#L16) | `PROJECT_DIR / "templates"` joins folder names |
| **import inside a function** | [video_engine.py:82](../app/services/video_engine.py#L82) | `import torch` only when the AI engine runs |
| **seeded random** | [prompt_builder.py:47](../app/services/prompt_builder.py#L47) | `random.Random(seed)` — same seed, same choices |

---

## 8. FastAPI lessons from this project

All FastAPI code is in [app/main.py](../app/main.py).

### 8.1 A route is a normal function with a decorator

A **decorator** is the `@...` line above a function. It adds extra behavior.

```python
@app.get("/info")
def info():
    return {"engine": config.VIDEO_ENGINE, ...}
```

FastAPI turns the returned dict into JSON for you.

### 8.2 Three ways to get input

| Kind | Example in the code | URL example |
|---|---|---|
| **Path parameter** (part of the address) | `@app.get("/videos/{job_id}")` then `def video_status(job_id: str)` | `/videos/48c556f8` |
| **Query parameter** (after `?`) | `def preview_prompts(template_id: str, product_type: str = "perfume", seed: int = 1)` | `/templates/gold_sparkle/prompts?product_type=watch&seed=3` |
| **Form + file** (sent in the body) | `photo: UploadFile = File(...)`, `name: str = Form("")` | `POST /videos` |

FastAPI reads the **type hint** (`str`, `int`) and converts and checks the value. If you send `seed=abc`, FastAPI answers with error **422** by itself. You did not write that check.

`File(...)` — the `...` means "this is required".

### 8.3 `response_model` checks the answer

```python
@app.post("/videos", response_model=JobInfo)
```

`JobInfo` is in [app/schemas.py](../app/schemas.py). FastAPI checks that the answer has these fields. It also shows them on the `/docs` page.

### 8.4 Errors

```python
raise HTTPException(404, f"No template called '{template_id}'")
```

This stops the function and sends a 404 answer.

### 8.5 Static files

```python
app.mount("/files", StaticFiles(directory=config.OUTPUT_DIR), name="files")
```

Any file in `storage/outputs/` can be downloaded at `/files/...`.

### 8.6 The `/docs` page

Open http://127.0.0.1:8000/docs. Click a route, then **Try it out**. This is the fastest way to learn what each route does.

### 8.7 Note: this project uses `def`, not `async def`

FastAPI allows both. With `def`, FastAPI runs the function in a separate thread, so a slow function does not block other requests. This is a good, simple choice for beginners.

---

## 9. PyTorch lessons from this project

**Important:** this project does **not train** an AI. It only **uses** a model that is already trained. This is called **inference**. All PyTorch code is in `LocalLTXEngine` in [app/services/video_engine.py:68-167](../app/services/video_engine.py#L68-L167).

### 9.1 The AI steps

```
 prompt text ──▶ T5 text encoder ──▶ embedding (numbers)
                  (~9 GB, then removed from memory)
                                          │
 start1.png ─────────────────────────────┐│
                                         ▼▼
                         LTX-Video model (~4 GB)
                         8 small steps: noise ──▶ clear video
                                          │
                                          ▼
                         VAE decoder: numbers ──▶ video frames
                                          │
                                          ▼
                                     shot1.mp4
```

| Part | Simple meaning |
|---|---|
| **Tokenizer** | Cuts the prompt into small pieces (tokens). |
| **Text encoder (T5)** | Turns the tokens into numbers (an embedding). |
| **Transformer** | The main model. It starts with random noise and makes it look like a video, step by step. |
| **Scheduler** | Decides how big each step is. |
| **VAE** | Turns the model's small compressed numbers into real images. |
| **Pipeline** | A Diffusers object that connects all these parts. |

### 9.2 PyTorch ideas in the code

| Idea | Line | What it means |
|---|---|---|
| `torch.backends.mps.is_available()` | [85](../app/services/video_engine.py#L85) | Is the Mac GPU there? If not, use the CPU. |
| `torch.bfloat16` | [86](../app/services/video_engine.py#L86) | Use smaller numbers (16-bit). It uses half the memory of 32-bit. |
| `.to(self.device)` | [109](../app/services/video_engine.py#L109) | Move the model to the GPU. |
| `with torch.no_grad():` | [113](../app/services/video_engine.py#L113) | "We are not training." PyTorch does not keep extra data, so it uses less memory. |
| `torch.Generator().manual_seed(shot.seed)` | [159](../app/services/video_engine.py#L159) | Same seed = same video. |
| `del pipe` + `gc.collect()` + `torch.mps.empty_cache()` | [98-99](../app/services/video_engine.py#L98-L99), [164-167](../app/services/video_engine.py#L164-L167) | Remove the model and give the GPU memory back. |

### 9.3 The memory plan

The Mac has 16 GB of memory. The text encoder (~9 GB) and the video model (~4 GB) together are too big. So the code:

1. Loads the text encoder, reads **all** prompts, then deletes it.
2. Then loads the video model and makes **all** shots.

This is a real trick that AI engineers use on small machines.

### 9.4 Where the model files are

[app/config.py:23-25](../app/config.py#L23-L25) points to `~/Documents/ai-studio/model-lab/models`. The files are not in this project folder.

### 9.5 What this project does NOT teach about PyTorch

To learn these, you need other small projects:

- Tensors (PyTorch arrays) and math with them
- Building your own model with `nn.Module`
- Training: loss, optimizer, `loss.backward()`

A good next step: the official "Learn the Basics" tutorial at https://pytorch.org/tutorials/beginner/basics/intro.html

---

## 10. A learning plan with small exercises

Do these in order. Use the **demo** engine. It is fast and needs no AI.

### Week 1 — Python and the project flow

| # | Task | File to change | How to check |
|---|---|---|---|
| 1 | Read `reel_maker.py` and write the 4 steps on paper | — | — |
| 2 | Add a new product type `"shoes"` | [prompt_builder.py:19](../app/services/prompt_builder.py#L19) | Restart. Open the Prompt lab tab. Pick `shoes`. |
| 3 | Add a new camera move, for example `"The camera slowly moves up"` | [prompt_builder.py:29](../app/services/prompt_builder.py#L29) | Try different seeds in the Prompt lab |
| 4 | Make a new style: copy `gold_sparkle.json` to `my_style.json`, change `id` and `name` | [templates/](../templates/) | Restart. The new style shows on the page. No Python change needed. |
| 5 | Add a new background theme `"green"` | [product_photo.py:18](../app/services/product_photo.py#L18) | Use it in your template's `"themes"` list |

### Week 2 — FastAPI

| # | Task | Hint |
|---|---|---|
| 6 | Add `GET /hello` that returns `{"message": "hi"}` | Copy the `info()` route |
| 7 | Add `GET /videos` that lists all jobs | Loop over `jobs.jobs.values()` and use `job_info()` |
| 8 | Add `DELETE /videos/{job_id}` that deletes the job's output folder | `shutil.rmtree()`. Return 404 if the job is not found |
| 9 | Make `POST /videos` refuse files that are not images | Check `photo.content_type`. Raise `HTTPException(400, ...)` |
| 10 | Add a Pydantic model for the `/info` answer | Add a class in `schemas.py`, use `response_model=` |

After each change, open `/docs` and test it there.

### Week 3 — Images, video and AI

| # | Task | Hint |
|---|---|---|
| 11 | Change the text color from gold to white | [video_editor.py:72](../app/services/video_editor.py#L72): `(246, 226, 180, 255)` |
| 12 | Make a 3-shot template | Add a third item in `"shots"`. Video length becomes 11 seconds |
| 13 | Make the demo zoom stronger | [video_engine.py:59](../app/services/video_engine.py#L59): change `0.08` to `0.2` |
| 14 | Run one video with `VIDEO_ENGINE=local ./run.sh` | Watch the terminal. Compare the result with demo mode |
| 15 | In Python, load PyTorch and check the GPU | `.venv/bin/python -c "import torch; print(torch.backends.mps.is_available())"` |

### Tips while learning

- **Restart the server** after you change Python or template files. Or start it with `--reload` so it restarts by itself: `.venv/bin/uvicorn app.main:app --port 8000 --reload`
- **Look at the terminal** where the server runs. Errors show there with the full details.
- **Look at `storage/outputs/<job id>/`**. You can open `start1.png`, `prompts.txt`, and `shot1.mp4` to see each step's result.
- **Add `print()`** lines to see values while the code runs.

---

## 11. Known limits

These are true for the code today (9 Dec 2026).

| Limit | Why it matters |
|---|---|
| Jobs are kept in memory only | If the server restarts, `GET /videos/<id>` gives 404. The files in `storage/outputs/` stay. |
| Uploaded photos are never deleted | `storage/uploads/` grows over time. |
| Background removal works only for white or see-through backgrounds | A photo with a busy background will not cut out well. |
| The music is a simple placeholder | Use a royalty-free music file for real videos. |
| Fonts are macOS paths | [config.py:49-50](../app/config.py#L49-L50). On Linux or Windows, the text step will fail. |
| FFmpeg must be installed | On this Mac it is at `/opt/homebrew/bin/ffmpeg`. |
| No tests | There is no `tests/` folder. Writing tests with `pytest` is a good next exercise. |
| Old `prompts.txt` files may look different | Some old output folders were made with older templates. For example `storage/outputs/8388bc6e/prompts.txt` has "The a golden perfume bottle". The current templates do not have this mistake. |
