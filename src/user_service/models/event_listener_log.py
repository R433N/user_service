from user_service.models.events import dispatcher
import logging

logger = logging.getLogger("uvicorn.error")


def on_timer_started(user_id: str):
    logger.info(f"[EVENT] Timer started for user {user_id}")


def on_timer_stopped(user_id: str, added_minutes: int, total_minutes: int):
    logger.info(
        f"[EVENT] Timer stopped for user {user_id}: +{added_minutes} min, total={total_minutes}"
    )


def log_room_join(room_code: int, user_id: str, user_name: str):
    logger.info(f"[EVENT] User {user_name} ({user_id}) joined room {room_code}")


dispatcher.add_listener("timer_started", on_timer_started)
dispatcher.add_listener("timer_stopped", on_timer_stopped)
dispatcher.add_listener("room_joined", log_room_join)
