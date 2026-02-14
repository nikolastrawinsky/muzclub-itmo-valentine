from fastapi import APIRouter, HTTPException

from admin_api.db import clear_messages, clear_users, delete_user_by_tag

router = APIRouter(prefix="/admin", tags=["admin"])


@router.delete("/messages", summary="Clear all messages")
async def api_clear_messages() -> dict:
    try:
        await clear_messages()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"status": "ok", "detail": "Messages table cleared"}


@router.delete("/users", summary="Clear all users (and messages)")
async def api_clear_users() -> dict:
    try:
        await clear_users()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"status": "ok", "detail": "Users and messages tables cleared"}


@router.delete("/users/{tag}", summary="Delete user by Telegram tag")
async def api_delete_user(tag: str) -> dict:
    try:
        deleted = await delete_user_by_tag(tag)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "ok", "detail": f"User @{tag} deleted"}
