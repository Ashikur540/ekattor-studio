"""
schemas.py — the SHAPE of the data our API sends back.

FastAPI uses these classes to:
  1. check the data,
  2. show it nicely in the automatic docs at /docs.
"""
from typing import Optional

from pydantic import BaseModel


class TemplateInfo(BaseModel):
    """One style the customer can pick."""
    id: str            # example: "gold_sparkle"
    name: str          # example: "Gold Sparkle"
    description: str   # one short line for the customer
    shots: int         # how many AI shots this style makes
    seconds: float     # video length


class JobInfo(BaseModel):
    """The status of one video job."""
    id: str                         # example: "a1b2c3d4"
    status: str                     # "waiting" | "working" | "done" | "failed"
    step: str                       # what is happening now, in simple words
    progress: int                   # 0 to 100
    video_url: Optional[str] = None # filled when status is "done"
    error: Optional[str] = None     # filled when status is "failed"
