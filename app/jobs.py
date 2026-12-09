"""
jobs.py — the waiting line (queue) for video jobs.

Why do we need a queue?
  Making a video takes minutes. The customer should not wait on a loading page.
  So the API answers at once with a job id, and the video is made in the background.

Why only ONE worker?
  The Mac GPU can make only one video at a time (memory is small).
  Jobs wait in line and run one by one.

Note: jobs are kept in memory. If the server restarts, the job list is empty
(the video files stay in storage/outputs). For production, Laravel keeps its own records.
"""
import queue
import threading
import traceback
import uuid
from dataclasses import dataclass, field


@dataclass
class Job:
    template_id: str
    photo_path: str
    product_type: str
    form: dict                  # {"name": ..., "price": ..., "offer": ...}
    seed: int                   # new seed = new variant
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    status: str = "waiting"     # waiting -> working -> done / failed
    step: str = "Waiting in line"
    progress: int = 0
    video_path: str = None
    error: str = None

    def update(self, step, progress):
        """Called by ReelMaker to show what is happening now."""
        self.step = step
        self.progress = progress
        print(f"[job {self.id}] {progress:3d}%  {step}", flush=True)


class JobQueue:
    def __init__(self, reel_maker):
        self.reel_maker = reel_maker
        self.jobs = {}              # job id -> Job
        self.line = queue.Queue()   # jobs waiting to run
        # A "daemon" thread stops by itself when the server stops.
        threading.Thread(target=self.worker, daemon=True).start()

    def add(self, job):
        self.jobs[job.id] = job
        self.line.put(job)
        return job

    def get(self, job_id):
        return self.jobs.get(job_id)

    def worker(self):
        """Runs forever in the background: take the next job, make the video."""
        while True:
            job = self.line.get()
            job.status = "working"
            try:
                job.video_path = str(self.reel_maker.make(job))
                job.status = "done"
                job.update("Your video is ready", 100)
            except Exception as error:
                job.status = "failed"
                job.error = f"{type(error).__name__}: {error}"
                job.update("Something went wrong", job.progress)
                traceback.print_exc()  # full error in the server window
