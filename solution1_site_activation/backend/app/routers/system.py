from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/llm-mode")
async def get_llm_mode():
    """Get current LLM mode."""
    from app.config import settings
    return {"mode": settings.llm_mode.value}


@router.post("/llm-mode")
async def set_llm_mode(body: dict):
    """Switch the LLM mode at runtime. Only affects subsequent activations."""
    from app.config import settings, LLMMode

    mode_str = body.get("mode", "")
    try:
        new_mode = LLMMode(mode_str.lower())
    except ValueError:
        raise HTTPException(400, f"Invalid mode '{mode_str}'. Use mock, fake, cached, or live.")

    settings.llm_mode = new_mode

    return {
        "mode": new_mode.value,
        "message": f"LLM mode switched to {new_mode.value}. Takes effect on next activation.",
    }
