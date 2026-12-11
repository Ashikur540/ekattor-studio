# Generation API — Design

Date: 9 December 2026
Status: approved (v2). Update 2026-12-10: the database is **PostgreSQL**, not SQLite (owner's decision; they will need it for user data later).

This document describes the new backend for **making content**: a product photo goes in, and a finished image, image ad, video, or video ad comes out. It is written in simple English on purpose. The owner of this project is learning Python, FastAPI and PyTorch through it.

---

## 1. Why we are building this

The current code ([app/](../../../app/)) uses fixed style templates. The customer picks a template and gets a video. The new plan uses an **AI director**. The director looks at the product, asks smart questions, and plans the ad like a real ad director. The customer never writes an AI prompt.

The customer checks the work before we make the costly result. They always see the **plan** in plain words first. For videos, they also check a **check image** ("Is this still my real product?").

So we spend less money on results the customer does not want.

Users: Facebook sellers and small online shops in Bangladesh. Most have little software or AI skill. See `~/Documents/ai-studio/PRODUCT.md`.

---

## 2. The customer flow

### 2.1 Step 1 is the same for everything

The customer uploads 1 product photo, writes 30–40 words about the product, and picks **one** option. Every option shows its **credit estimate** (see section 10):

```
 What do you want?
 ( ) Image                  ~ N credits
 ( ) Image ad               ~ N credits
 ( ) Video, Standard        ~ N credits   (AI pictures + FFmpeg effects)
 ( ) Video, Pro             ~ N credits   (AI motion)
 ( ) Video ad, Standard     ~ N credits
 ( ) Video ad, Pro          ~ N credits
```

### 2.2 Image and image ad

| Step | What happens | Who |
|---|---|---|
| 1 | Upload, pick option, see estimate | Customer |
| 2 | Director asks 5–8 questions it picks itself. It may ask for more photos. | Director AI + Customer |
| 3 | Director shows the **plan** in plain words. Customer clicks Confirm, or **types what exactly to change**. Changes → director rewrites the plan and shows it again. | Director AI + Customer |
| 4 | Image AI makes the **final image** once. For an image ad, our code draws the text on it. | Image AI |
| Edit | Customer **types what exactly to change** → a new version is made | Customer + Director AI |

There is **no check image** for images. If the product looks wrong in the final image, the customer fixes it with an edit.

### 2.3 Video and video ad

| Step | What happens | Who |
|---|---|---|
| 1 | Upload, pick option (Standard or Pro), see estimate | Customer |
| 2 | Director asks 5–8 questions. It may ask for more photos (for example the back of the bottle). | Director AI + Customer |
| 3 | Image AI makes a **check image**. Customer answers "Is this my real product?" Yes → step 4. No → customer **types what exactly to change**, and we make the check image again. | Director AI + Image AI + Customer |
| 4 | Director shows the **plan** in plain words. Confirm, or **type what exactly to change**. | Director AI + Customer |
| 5 | Make the video (see 2.4) | Image AI + FFmpeg (+ Video AI for Pro) |
| Edit | Customer **types what exactly to change** → a new version is made | Customer + Director AI |

### 2.4 Standard and Pro video

| | Standard | Pro |
|---|---|---|
| Pictures | Image AI makes 2–3 scene pictures, using the approved check image as reference | Image AI makes 1 start picture per shot, using the approved check image as reference |
| Motion | **FFmpeg only**: zoom, pan, light sweep, fades | **Video AI** turns each start picture into a moving shot (ComfyUI now, fal.ai later) |
| Join, text, music | FFmpeg | FFmpeg |
| Cost | Low | Higher |
| Time | About 1 minute | Several minutes |

### 2.5 The 4 output types

| Output | What it is |
|---|---|
| `image` | Product picture only. No text. |
| `image_ad` | Product picture + text drawn on it (name, price, offer, "Order now"). |
| `video` | Moving product video + music. No text. |
| `video_ad` | Moving product video + music + text drawn on it. |

### 2.6 Rules from the project owner

- One option per order.
- Every "change" (check image, plan, edit) is **typed text**: the customer writes what exactly they want changed.
- Text on images and videos (name, price, offer, especially Bangla) is **drawn by our code**, never by the AI. AI often writes Bangla letters wrong.
- Edits remake **only what changed** (see section 7.4).

---

## 3. Goals, non-goals, anti-goals

**Goals**
- A FastAPI backend that a React app (built later by a partner) can call for the whole flow above.
- No API call waits for slow AI work. Every slow step runs in the background.
- Simple, readable code. A beginner should be able to read one file and understand it.
- The AI providers can be changed by changing a setting, not the routes.
- A credit estimate for every option, based on real model prices.
- Everything can be tried for **$0** with fake engines (no OpenRouter, no GPU).

**Non-goals (planned later, not now)**
- Login, user accounts, payments (bKash), plans.
- **Taking** credits from a balance. Now we only **show** the estimate and **save** the real cost.
- A library of the customer's past images ("image store").
- Captions, brand kits, many shops.
- The fal.ai video engine (we only leave a clear place for it).
- Live updates by WebSocket. React asks for updates every 2 seconds instead.
- Putting the server on the internet (deployment).

**Anti-goals (failure, even if it works)**
- The customer has to write or read an AI prompt.
- The product in the result looks different from the real product (shape, cap, logo, color).
- We make a costly result before the customer confirmed the plan.
- An API request hangs for minutes or times out.
- The code is so clever that the owner cannot follow it.

---

## 4. Constraints

- Mac: Apple M4, **16 GB** memory. Only **one** AI video shot can be made at a time.
- Director AI and image AI: **OpenRouter** (`https://openrouter.ai/api/v1`). There is working example code in `~/Documents/ai-studio/model-lab/lab.py`.
- Video AI now: **ComfyUI** on this Mac, running LTX-Video. Later: **fal.ai**.
- Frontend: **React**, separate app, calls this API. Needs CORS (permission for the React address to call the API).
- FFmpeg is installed at `/opt/homebrew/bin/ffmpeg`.
- Database: **PostgreSQL 17** on this Mac (Homebrew service). Databases `ekattor` (development) and `ekattor_test` (tests only; emptied before every test).
- Installed (10 Dec 2026): Redis 8.12, PostgreSQL 17.12, Celery 5.7, psycopg 3.3. Not installed yet: **ComfyUI**.
- Python libraries are installed with **uv** (`uv pip install -r requirements.txt --python .venv/bin/python`); the `.venv` has no pip.

---

## 5. Approaches we compared

### 5.1 Running slow work

| Option | Trade-off |
|---|---|
| A. Background threads + SQLite (like today's `jobs.py`) | Simplest, but only one server process. |
| **B. Celery + Redis — CHOSEN by the owner** | Two more programs to learn and run. A real, widely used tool. Work keeps running even if the API restarts. Can grow to many machines later. |
| C. FastAPI `BackgroundTasks` | No waiting line. Three videos would start at once and fill the memory. Rejected. |

### 5.2 Making AI video on the Mac

| Option | Trade-off |
|---|---|
| A. Direct PyTorch (today's `LocalLTXEngine`) | Already works. Teaches PyTorch. Changing models means changing code. |
| **B. ComfyUI — CHOSEN by the owner** | Must be installed. Models and steps can be changed in a visual editor and saved as a JSON "workflow". Our Python only sends that JSON to ComfyUI. |

The old direct-PyTorch engine stays in the code as a learning example, but the new flow does not use it.

### 5.3 Standard video

| Option | Trade-off |
|---|---|
| A. Our code only (cut-out product on a drawn background + FFmpeg effects) | $0, but looks cheap next to Pro. |
| **B. Image AI scene pictures + FFmpeg effects — CHOSEN by the owner** | Small cost, looks much better. Tested before in model-lab. |

---

## 6. The big picture

Six programs run on the Mac:

```
 React app ──HTTP──▶ ① FastAPI (uvicorn, port 8000)
                         │  saves orders in ② PostgreSQL (database "ekattor")
                         │  puts work in ③ Redis (port 6379, the waiting lines)
                         ▼
                     ④ Celery workers  ── take work from Redis
                         ├─ "ai" line   : 4 at once  → OpenRouter (director, images), FFmpeg
                         └─ "video" line: 1 at a time → ⑤ ComfyUI (port 8188) → LTX-Video

 ② PostgreSQL (port 5432) and ③ Redis run as background services (brew services).
 ⑥ The React app runs separately (built later by the frontend partner).
```

- **FastAPI** only checks input, saves it, puts work in a line, and answers at once.
- **Celery workers** do all slow work and write progress into PostgreSQL.
- React asks `GET /api/orders/{id}` every 2 seconds and shows what it gets.

Why two lines? OpenRouter calls are slow only because of the network, so several can run at the same time. AI video uses the Mac GPU, so only one can run. Only Pro video shots go to the `video` line.

---

## 7. Data

We use **SQLModel** (a small library by the FastAPI author; one class is both a database table and a data shape) on **PostgreSQL**, through the **psycopg** driver.

- Table names: `orders`, `files`, `version_files`.
- JSON fields (`questions`, `answers`, `plan`) use PostgreSQL's **JSONB** type. A JSON field must be given a **new** value to be saved; changing it in place is lost.
- `create_tables()` only makes missing tables. Changing an existing table needs a migration (for example **Alembic**). Until there is real customer data, the development database can simply be dropped and made again.

### 7.1 Table `orders`

| Field | Type | Meaning |
|---|---|---|
| `id` | text | Short random id, for example `a1b2c3d4` |
| `owner_id` | text, empty for now | For login later |
| `output_type` | text | `image`, `image_ad`, `video`, `video_ad` |
| `quality` | text, empty for images | `standard` or `pro` |
| `description` | text | The customer's 30–40 words |
| `status` | text | Where the order is now (see 7.3) |
| `busy` | true/false | True while a worker is working on it |
| `step_text` | text | Simple words for the customer, like "Making your image" |
| `progress` | number 0–100 | For the progress bar |
| `error` | text, empty | Simple error message if the last work failed |
| `questions` | JSON | The director's questions |
| `answers` | JSON | The customer's answers |
| `plan` | JSON | The plan: plain-words text for the customer + details for the machine |
| `current_version` | number | The latest result version (0 = none yet) |
| `estimated_credits` | number | The estimate shown in step 1 |
| `real_cost_usd` | number | Sum of real costs OpenRouter (and later fal.ai) reported |
| `created_at`, `updated_at` | time | |

### 7.2 Table `files`

Every photo and result is one row. Files are saved in `storage/orders/<order id>/`.

| Field | Meaning |
|---|---|
| `id`, `order_id` | |
| `kind` | `photo` (from customer), `check_image`, `scene_image`, `start_image`, `shot`, `result` |
| `path` | for example `storage/orders/a1b2c3d4/result_v2.mp4` |
| `approved` | true for the check image the customer said "Yes" to |
| `note` | for example the change text that made this file |
| `fingerprint` | short code made from how the file was made (prompt, seconds, seed, reference image). Same fingerprint = reuse the file |
| `cost_usd` | real cost to make this file |

A small link table `version_files` (`order_id`, `version`, `file_id`) says which files each result version uses. One shot file can belong to many versions.

### 7.3 Order status (the "state machine")

A state machine means: an order is always in **one** status, and only some moves are allowed.

**Image and image ad:**

```
asking ─▶ waiting_answers ─▶ writing_plan ─▶ waiting_plan_ok ─▶ making_result ─▶ done
                                  ▲                │ change              ▲          │ edit
                                  └────────────────┘                     └──────────┘
```

**Video and video ad:**

```
asking ─▶ waiting_answers ─▶ making_check_image ─▶ waiting_image_ok
                                   ▲                    │ change
                                   └────────────────────┘
                                                        │ yes
                                                        ▼
               writing_plan ─▶ waiting_plan_ok ─▶ making_result ─▶ done
                    ▲                │ change            ▲           │ edit
                    └────────────────┘                   └───────────┘
```

- While a worker runs, `busy` is true.
- If the work fails, `status` stays the same, `busy` becomes false, and `error` is filled. The customer can press "Try again" (`POST /api/orders/{id}/retry`). It continues from the part that failed (if shot 2 failed, shot 1 is not made again).
- A route that does not match the status answers **409 Conflict**. Example: confirming a plan while the order is in `waiting_answers`, or sending a check-image answer for an image order.

### 7.4 Edits: remake only what changed

1. The director turns the customer's change text into a **new plan**.
2. For every file the new plan needs, we make its fingerprint.
3. If a file with the same fingerprint exists, we reuse it. If not, we make it.
4. Then we draw text, join and add music again, and save a new version.

Example: "make the price bigger" → same shots, new text → only text and joining run → a few seconds, almost no cost.

---

## 8. API routes

All routes are under `/api`. Slow work answers **202 Accepted** at once with the order.

| # | Method and path | Body | What it does | Allowed when status is |
|---|---|---|---|---|
| 1 | `GET /api/estimates` | — | Credit estimate for all 6 options (for the step 1 screen) | — |
| 2 | `POST /api/orders` | form: `photo` (file), `description`, `output_type`, `quality` | Save the order and its estimate, start the director's questions | — |
| 3 | `GET /api/orders/{id}` | — | Everything React needs to show the current screen | any |
| 4 | `POST /api/orders/{id}/photos` | form: `photo` (file), `question_id` | Upload an extra photo the director asked for | `waiting_answers` |
| 5 | `POST /api/orders/{id}/answers` | JSON: `{"answers": {"q1": "Eid promo", ...}}` | Save answers. Video: start the check image. Image: start the plan. | `waiting_answers` |
| 6 | `POST /api/orders/{id}/check-image` | JSON: `{"ok": true}` or `{"ok": false, "changes": "the cap should be gold, not silver"}` | Yes → director writes the plan. Change → make the check image again. **Video only.** | `waiting_image_ok` |
| 7 | `POST /api/orders/{id}/plan` | JSON: `{"ok": true}` or `{"ok": false, "changes": "add rose petals"}` | Confirm → make the result. Change → director rewrites the plan | `waiting_plan_ok` |
| 8 | `POST /api/orders/{id}/edits` | JSON: `{"changes": "make the price bigger"}` | Director changes the plan, then a new version is made | `done` |
| 9 | `POST /api/orders/{id}/retry` | — | Run the failed part again | any, when `error` is set |
| 10 | `GET /api/health` | — | Are Redis, ComfyUI and the OpenRouter key OK? | — |
| — | `GET /files/...` | — | Download photos and results | — |

### 8.1 Example answer from `GET /api/orders/{id}`

```json
{
  "id": "a1b2c3d4",
  "output_type": "video_ad",
  "quality": "standard",
  "status": "waiting_plan_ok",
  "busy": false,
  "step_text": "Please check the plan",
  "progress": 100,
  "error": null,
  "estimated_credits": 60,
  "questions": [
    {"id": "q1", "text": "What is this ad for?", "type": "choice", "options": ["Eid promo", "Discount", "New product"]},
    {"id": "q6", "text": "Please upload a photo of the back of the bottle.", "type": "photo"}
  ],
  "answers": {"q1": "Eid promo", "q6": "photo_2.png"},
  "check_image_url": "/files/a1b2c3d4/check_2.png",
  "plan_text": "An 8-second tall video for Facebook Reels. Shot 1 ...",
  "results": [{"version": 1, "url": "/files/a1b2c3d4/result_v1.mp4", "changes": null}]
}
```

### 8.2 Question types

The director returns questions in this shape, so React can draw the right input:

| `type` | React shows |
|---|---|
| `choice` | buttons from `options` |
| `text` | a text box |
| `photo` | an upload button (uses route 4) |

---

## 9. The parts inside (services)

Each part is one small file with one job.

| File | Job |
|---|---|
| `app/main.py` | Make the FastAPI app, add CORS, add the routes |
| `app/config.py` | All settings, read from a `.env` file |
| `app/db.py` | Connect to PostgreSQL |
| `app/models.py` | The `Order`, `File` and `VersionFile` tables |
| `app/schemas.py` | The shapes of API requests and answers |
| `app/routes/orders.py` | The routes in section 8. Short functions: check, save, send work to Celery, answer |
| `app/worker.py` | The Celery app and the tasks. Each task is short and calls a service |
| `app/services/openrouter.py` | The only file that talks to OpenRouter (text, JSON and image calls). Returns the real cost of each call |
| `app/services/director.py` | The director's jobs: `ask_questions`, `write_image_prompt`, `write_plan`, `apply_changes` |
| `app/services/image_maker.py` | Make check, scene, start and final images (via OpenRouter) |
| `app/services/text_drawer.py` | Draw name, price and offer text on images (Pillow; moved from today's `video_editor.py`) |
| `app/services/video_engines/` | `base.py` (the shared shape), `demo.py` (FFmpeg zoom, no AI), `comfyui.py`, later `fal.py` |
| `app/services/standard_video.py` | Standard video: animate scene pictures with FFmpeg effects |
| `app/services/video_editor.py` | Join shots, add text and music (FFmpeg; already exists) |
| `app/services/estimator.py` | Credit estimates (section 10) |
| `app/services/order_flow.py` | The state machine: which status may go to which next status, for images and for videos |
| `prompts/*.txt` | The director's instructions as plain text files, so they can be changed without touching Python |
| `workflows/ltx_image_to_video.json` | The ComfyUI workflow, exported from the ComfyUI editor |

### 9.1 The director

- Uses one OpenRouter model that can read images (a "vision" model).
- Always answers in **JSON** with a fixed shape (OpenRouter supports `response_format` with a JSON schema). Our code checks the shape with Pydantic.
- Never guesses text that will be drawn (name, price, offer). If it is not clearly in the description, it asks. All drawn text is shown in the plan.
- Its four jobs:
  1. `ask_questions(photo, description, output_type, quality)` → 5–8 questions
  2. `write_image_prompt(...)` → prompt for the check image (with the customer's change text, if any)
  3. `write_plan(...)` → `plan_text` for the customer + machine details: pictures and shots, each with prompts, seconds, effects (Standard) and texts to draw
  4. `apply_changes(plan, changes_text)` → a new plan (used for plan changes and edits)

### 9.2 Reference images

After the customer approves the check image (videos), every later picture uses the **approved check image as the main reference**, plus the original photos. For images (no check image), the final image uses the original photos.

### 9.3 Video engines (Pro)

Every engine has the same method:

```python
make_shot(start_image, prompt, seconds, seed, out_path, report)
```

- `demo` — FFmpeg slow zoom. No AI, seconds per shot. For learning and tests.
- `comfyui` — uploads the start image to ComfyUI, fills the workflow JSON (prompt, image, seed, length), sends it to `POST /prompt`, waits by asking `GET /history/{prompt_id}`, then downloads the video.
- `fal` — later. Same method.

The setting `VIDEO_ENGINE` picks one.

### 9.4 Fake mode for $0 learning

Settings `DIRECTOR_ENGINE=fake` and `IMAGE_ENGINE=fake` return fixed example questions, a copy of the photo as the image, and a fixed plan. With `VIDEO_ENGINE=demo`, the whole flow runs with no cost and no GPU. Tests use this too.

---

## 10. Credit estimate

### 10.1 The formula

```
credits = round up( estimated cost in $ × CREDIT_MARGIN ÷ CREDIT_VALUE_USD )
```

### 10.2 Estimated cost for each option

| Option | AI calls counted |
|---|---|
| Image | director calls + 1 final image |
| Image ad | same as Image (text is drawn by our code, $0) |
| Video, Standard | director calls + 1 check image + scene pictures |
| Video, Pro | director calls + 1 check image + start pictures + video seconds × video price |
| Video ad | same as the matching Video option |

- **Director calls:** a fixed number of calls (setting) × average tokens (setting) × the model's price per token.
- **Image price:** the image model's price per image.
- Prices come from OpenRouter's public list (`GET https://openrouter.ai/api/v1/models`). We download it at most once a day and keep a copy. `lab.py` in model-lab already does this.
- **Video price:** ComfyUI on the Mac has no API price, so `LOCAL_VIDEO_COST_PER_SECOND` is a setting. With fal.ai later, we use fal's price per second.
- The number of scene pictures and shots for the estimate is the default (section 15). The estimate is the **minimum**. Edits are free and not included.

### 10.3 Real cost

OpenRouter reports the real cost of each call (`usage.cost`). We save it on each file (`cost_usd`) and add it to the order (`real_cost_usd`). Later, the owner can compare estimate and real cost and change the margin.

### 10.4 Example

Video, Standard: director $0.004 + check image $0.039 + 3 scene pictures $0.117 = **$0.16**.
With `CREDIT_MARGIN = 3` and `CREDIT_VALUE_USD = 0.008`: 0.16 × 3 ÷ 0.008 = **60 credits**.
(Example prices only.)

---

## 11. Settings (`.env` file)

| Setting | Example | Meaning |
|---|---|---|
| `OPENROUTER_API_KEY` | `sk-or-v1-...` | Secret key. Never put it in code or git. |
| `DIRECTOR_MODEL` | picked from model-lab results | Vision + JSON model |
| `IMAGE_MODEL` | picked from model-lab results | Image edit model |
| `DIRECTOR_ENGINE` | `openrouter` or `fake` | |
| `IMAGE_ENGINE` | `openrouter` or `fake` | |
| `VIDEO_ENGINE` | `comfyui`, `demo`, later `fal` | Pro video only |
| `COMFYUI_URL` | `http://127.0.0.1:8188` | |
| `REDIS_URL` | `redis://localhost:6379/0` | |
| `DATABASE_URL` | `postgresql+psycopg://localhost/ekattor` | The development database |
| `TEST_DATABASE_URL` | `postgresql+psycopg://localhost/ekattor_test` | Tests empty it. Its name must end in `_test`. |
| `FRONTEND_ORIGINS` | `http://localhost:5173` | Allowed React addresses (CORS) |
| `CREDIT_VALUE_USD` | `0.008` | What 1 credit is worth in $ (300 credits ≈ ৳299) |
| `CREDIT_MARGIN` | `3` | We charge this many times the cost |
| `LOCAL_VIDEO_COST_PER_SECOND` | `0.01` | Cost we count for 1 second of Mac AI video |
| `DIRECTOR_CALLS`, `DIRECTOR_AVG_TOKENS` | `4`, `3000` | For the director part of the estimate |

---

## 12. Errors and slow work

- No route waits for AI. Slow work always goes to Celery.
- OpenRouter network errors: the task tries again 2 more times (Celery `autoretry_for`), with a short wait.
- If the director's JSON has the wrong shape: ask once more, then fail with a simple message.
- ComfyUI: if it is not running, the task fails at once with "Video maker is not running". If a shot takes longer than 15 minutes, it fails.
- A failed task never leaves `busy` true.
- Errors for the customer are simple words. Full details go to the worker's terminal log.

---

## 13. What happens to today's code

> **Update 2026-12-10:** all old code was deleted **before** the build started, so the owner can watch the new code grow. It is in git commit `9ae1f56`. The table below now says where each old piece is reused.

| Today | New plan |
|---|---|
| `app/jobs.py` (thread queue) | Replaced by Celery in `app/worker.py` |
| `app/services/template_store.py`, `templates/*.json`, `prompt_builder.py` | Replaced by the director. Removed when the new flow works. |
| `app/services/reel_maker.py` | Replaced by tasks in `worker.py` |
| `app/services/product_photo.py` | Kept for fake mode (background cut-out) |
| `app/services/video_engine.py` | `DemoEngine` moves to `video_engines/demo.py`. `LocalLTXEngine` kept as a learning example only. |
| `app/services/video_editor.py` | Kept; the text drawing part moves to `text_drawer.py` |
| `static/guide.html` and routes `/templates`, `/videos` | Removed when the new flow works. React replaces the page. |

---

## 14. How to start everything (for development)

```
Always on:   PostgreSQL and Redis (brew services start postgresql@17 / redis)
Terminal 1:  (only if Redis is not a service) redis-server
Terminal 2:  ComfyUI (python main.py --listen 127.0.0.1 --port 8188)   ← only for Pro video
Terminal 3:  celery -A app.worker worker -Q ai    --concurrency 4
Terminal 4:  celery -A app.worker worker -Q video --concurrency 1
Terminal 5:  uvicorn app.main:app --reload --port 8000
```

A single script that starts all of them is a builder's choice.

---

## 15. Decided by the project owner

- FastAPI is the only backend. No Laravel.
- Plan only the generation part now. No login, payments or image store yet.
- Celery + Redis for background work.
- **PostgreSQL** for data (decided 2026-12-10; user data comes later).
- Old code deleted before the build, so the new code grows from zero.
- After each task, a learning note in `docs/learning/task-NN-*.md` explains what was done and how to read the code.
- ComfyUI for AI video on the Mac now; fal.ai later.
- Director AI and image AI from OpenRouter.
- Output types: image, image ad, video, video ad (meanings in 2.5). One per order.
- Images: questions → plan → final image → edits. **No check image.**
- Videos: questions → check image → plan → video → edits.
- Every change is typed by the customer: what exactly to change.
- Video quality: **Standard** (image AI pictures + FFmpeg effects) or **Pro** (video AI + FFmpeg). Picked in **step 1**.
- Step 1 shows a credit estimate for every option, based on model prices. Credits are only shown now, not taken.
- Edits remake only what changed.

## 16. Calls I made (please check)

- PostgreSQL + SQLModel to save orders (changed from SQLite on 2026-12-10 by the owner).
- React asks for updates every 2 seconds (no WebSocket).
- Two Celery lines: `ai` (4 at once) and `video` (1 at a time, Pro shots only).
- Fake engines so everything can be tried for $0.
- All routes start with `/api`.
- Later pictures use the approved check image as the main reference.
- The director never guesses the name, price or offer.
- "Try again" continues from the part that failed.
- Old template code is removed only after the new flow works.
- Default video: 9:16 tall (for Reels). Standard = 3 scene pictures, about 10 seconds. Pro = 2 shots of 4 seconds. The plan may change this.
- Credit settings (`CREDIT_VALUE_USD`, `CREDIT_MARGIN`, `LOCAL_VIDEO_COST_PER_SECOND`) start with the example values in section 11.

## 17. Left to the builder

- Which OpenRouter models to use (start from the model-lab results).
- The exact wording in `prompts/*.txt`.
- The ComfyUI workflow details and which LTX model file it loads.
- The exact FFmpeg effects for Standard video.
- How the programs are started together.
