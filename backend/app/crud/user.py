from backend.app.models import User
from sqlalchemy.future import select


async def get_user_by_telegram_id(session, telegram_id):
    result = await session.execute(
        select(User).where(User.telegram_id == telegram_id)
    )
    return result.scalar_one_or_none()


async def create_or_update_user(session, telegram_id, api_key):
    existing_user = await get_user_by_telegram_id(session, telegram_id)
    if existing_user:
        existing_user.api_key = api_key
    else:
        user = User(
            telegram_id=telegram_id,
            api_key=api_key
        )
        session.add(user)
    await session.commit()