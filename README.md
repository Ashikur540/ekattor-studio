# Ekattor Studio

Product photo in, marketing video out. The customer never writes a prompt.

## Start

```bash
cd ~/Projects/ekattor-studio
./run.sh                      # demo engine: fast, no AI (good for learning)
VIDEO_ENGINE=local ./run.sh   # real AI on this Mac (about 2 minutes per shot)
```

Open **http://127.0.0.1:8000**. The interactive guide is there.
API docs: http://127.0.0.1:8000/docs

## Files: read them in this order

| # | File | What it does |
|---|---|---|
| 1 | `app/main.py` | The web addresses (API routes) |
| 2 | `app/jobs.py` | The waiting line. Makes videos one by one in the background |
| 3 | `app/services/reel_maker.py` | **The manager.** Runs all steps in order. Start here |
| 4 | `app/services/product_photo.py` | Removes the white background and makes start frames |
| 5 | `app/services/prompt_builder.py` | Fills the `{slots}` in the prompts |
| 6 | `app/services/video_engine.py` | Makes the moving shots (`demo` or `local` AI) |
| 7 | `app/services/video_editor.py` | Joins shots, adds text and music (FFmpeg) |
| – | `app/config.py` | All settings in one place |
| – | `templates/*.json` | The styles. Add a new style = add a new .json file |

## Where things are saved

`storage/outputs/<job id>/` has `video.mp4`, the start frames, and `prompts.txt`.

## Notes

- The AI model files are read from `~/Documents/ai-studio/model-lab/models` (about 28 GB, already downloaded).
- Jobs are kept in memory. If the server restarts, old job ids are gone (the files stay).
- The music is a simple placeholder made by FFmpeg. Use a royalty-free track for real videos.
