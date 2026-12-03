"""Endpoint pubblici della storia (contratto in CLAUDE.md). La logica sta in app/story/generate.py."""
from fastapi import APIRouter

from ..models import AskRequest, AskResponse, StoryFull, StoryStartRequest, StoryStartResponse
from ..story import generate

router = APIRouter(prefix="/story", tags=["story"])


@router.post("/start", response_model=StoryStartResponse)
async def start(req: StoryStartRequest):
    return await generate.start_story(req)


@router.post("/{story_id}/ask", response_model=AskResponse)
async def ask(story_id: str, req: AskRequest):
    return await generate.ask_story(story_id, req.question, req.mode)


@router.get("/{story_id}", response_model=StoryFull)
async def get_story(story_id: str):
    return await generate.get_story(story_id)
