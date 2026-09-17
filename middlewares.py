from aiogram import BaseMiddleware

class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        tg_user = data.get("event_from_user")
        if tg_user is not None:
            data["user_id"] = tg_user.id
            data["username"] = tg_user.username
        return await handler(event, data)