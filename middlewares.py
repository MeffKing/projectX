from aiogram import BaseMiddleware
from database import async_session, get_or_create_user

#мост между аю и базой
class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data): 
        tg_user = data.get("event_from_user")

        if tg_user is not None:
            async with async_session() as session:
                db_user = await get_or_create_user(session, user_id=tg_user.id, username=tg_user.username)
            data["db_user"] = db_user
        return await handler(event, data)