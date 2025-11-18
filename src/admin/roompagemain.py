# from fastapi import Depends, Request, logger
# from admin.main import BASE_URL
# from nicegui import ui, app
# import asyncio
# import time
# import httpx
# import random
# from user_service.models.user import (
#     UserRepository,
#     get_user_repository,
# )
# from user_service.models.token import get_token_repository, TokenRepository

# @ui.page("/user_main/{user_id}")
# async def user_main_index(
#     user_id: str,
#     request: Request,
#     user_repo: UserRepository = Depends(get_user_repository),
#     token_repo: TokenRepository = Depends(get_token_repository),
# ):
    
#     app.storage.app.setdefault("rooms", {})
#     async def create_room():
#         rooms = app.storage.app.get("rooms", {})
#         #Generate a unique room ID (4 digit code)
#         room_code = str(random.randint(1000, 9999))
#         while room_code in rooms:
#             room_code = str(random.randint(1000, 9999))

#         #create room and also give user host priviledges
#         rooms[room_code] = {
#             "host_id": user_id,
#             "participants": {user_id: user.name},
#             "timer_state" : "stopped",
#             "start_time": None,
#         }
#         app.storage.app["rooms"] = rooms
#         ui.notify(f"Room {room_code} created")
#         ui.navigate.to(f"/room/{room_code}/{user_id}")

#     #Join room function
#     async def join_room():
#         room_code = room_code_input.value
#         if not room_code or len(room_code)!= 4:
#             ui.notify("Please enter a valid 4 digit room code!")
#             return 
#         rooms = app.storage.app.get("rooms", {})
#         if room_code not in rooms:
#             ui.notify("Room not found!")
#             return
#         #add user to room participants
#         room_data = rooms[room_code]
#         room_data["participants"][user_id] = user_repo.name
#         app.storahe.app["rooms"] = rooms
        
#         ui.notify(f"Joined room {room_code}")
#         ui.navigate.to(f"/room/{room_code}/{user_id}")

#     #CREATING UI FOR THE NEW ROOM PAGE
#     with ui.card().classes("mx-auto"):
#         ui.label(f"Welcome {user_repo.name}").classes("text-xl font-bold")
#         ui.label("Create or Join a Room to start collaborating!")

# @ui.page("/room/{room_code}/{user_id}")
# async def room_page(
#     room_code: str,
#     user_id: str,
#     request: Request,
#     user_repo: UserRepository = Depends(get_user_repository),
#     token_repo: TokenRepository = Depends(get_token_repository),
# ):
  # Authentication Check
    # token = await token_repo.get_token_by_user_id(user_id)
    # is_token_valid = token_repo.use_token(token, request.client.host, True)
    # if is_token_valid is not None:
    #     ui.notify("Unauthorized user or session expired.")
    #     ui.navigate.to("/")
    #     return

    # # --- Initial Room Load ---
    # try:
    #     user = await user_repo.get_by_user_id(user_id)  # noqa: F841
    #     rooms = app.storage.app.get("rooms", {})
    #     if room_code not in rooms:
    #         ui.notify("Room not found or has been ended.")
    #         ui.navigate.to("/")
    #         return

    #     room_data = rooms[room_code]
    #     is_host = room_data["host_id"] == user_id  # noqa: F841

    # except Exception as e:
    #     logger.error(f"Error loading room page: {e}")
    #     ui.notify("An error occurred. Returning to login.")
    #     ui.navigate.to("/")
    #     return
#     # --- Host-Only Action: Start Timer for Everyone ---
#     async def start_session_timer():
#         rooms = app.storage.app.get("rooms", {})
#         room_data = rooms.get(room_code)
#         if not room_data or room_data["host_id"] != user_id:
#             return  # Safety check

#         # 1. Update shared state
#         room_data["timer_state"] = "running"
#         room_data["start_time"] = time.time()
#         app.storage.app["rooms"] = rooms  # Save update

#         # 2. Broadcast API call to all participants
#         all_participant_ids = room_data["participants"].keys()
#         async with httpx.AsyncClient(base_url=BASE_URL) as client:
#             tasks = [
#                 client.post(f"/v2/users/{pid}/start-timer")
#                 for pid in all_participant_ids
#             ]
#             results = await asyncio.gather(*tasks, return_exceptions=True)

#             for pid, res in zip(all_participant_ids, results):
#                 if isinstance(res, Exception):
#                     logger.error(f"Failed to start timer for {pid}: {res}")
        
#         ui.notify("Timer started for all users.")
#         lobby_display.refresh() # Manually refresh UI

#     # --- Host-Only Action: Stop Timer for Everyone ---
#     async def stop_session_timer():
#         rooms = app.storage.app.get("rooms", {})
#         room_data = rooms.get(room_code)
#         if not room_data or room_data["host_id"] != user_id:
#             return

#         # 1. Update shared state
#         room_data["timer_state"] = "stopped"
#         app.storage.app["rooms"] = rooms  # Save update

#         # 2. Broadcast API call
#         all_participant_ids = room_data["participants"].keys()
#         async with httpx.AsyncClient(base_url=BASE_URL) as client:
#             tasks = [
#                 client.post(f"/v2/users/{pid}/stop-timer")
#                 for pid in all_participant_ids
#             ]
#             results = await asyncio.gather(*tasks, return_exceptions=True)
        
#         # 3. Notify host with their specific results (from original code)
#         host_result = next(
#             (res for pid, res in zip(all_participant_ids, results) if pid == user_id),
#             None,
#         )
#         if host_result and isinstance(host_result, httpx.Response) and host_result.is_success:
#             data = host_result.json()
#             added = data.get("elapsed_minutes")
#             total = data.get("total_minutes")
#             ui.notify(f"Timer stopped. You added {added} minutes. Total: {total} minutes.")
#         else:
#              ui.notify("Timer stopped for all users.")
        
#         lobby_display.refresh() # Manually refresh UI

#     # --- Host-Only Action: End Session for Everyone ---
#     def end_session():
#         rooms = app.storage.app.get("rooms", {})
#         if room_code in rooms:
#             del rooms[room_code]
#             app.storage.app["rooms"] = rooms  # Save update

#         # Host gets navigated immediately
#         ui.notify("Session ended")
#         ui.navigate.to("/")

#     # --- UI Elements for the Room Page ---
#     with ui.card().classes("mx-auto min-w-[350px]"):
#         ui.label(f"Room Code: {room_code}").classes("text-2xl font-bold")
#         ui.label(
#             f"You are: {'The Host' if is_host else 'A Participant'}"
#         ).classes("text-lg")

#         # --- Host Controls ---
#         if is_host:
#             with ui.row().classes("w-full justify-around"):
#                 ui.button(
#                     "Start Timer", on_click=start_session_timer, icon="play_arrow"
#                 )
#                 ui.button("Stop Timer", on_click=stop_session_timer, icon="stop")
#             ui.button(
#                 "End Session", on_click=end_session, icon="logout", color="red"
#             ).classes("w-full mt-2")

#         ui.separator().classes("my-4")

#         # --- Refreshable Lobby Display ---
#         # This container will be updated by the timer
#         @ui.refreshable
#         def lobby_display():
#             rooms = app.storage.app.get("rooms", {})
#             current_room = rooms.get(room_code)

#             # This is the "kick" logic for participants
#             if not current_room:
#                 if not is_host:  # Host was navigated manually
#                     ui.notify("Host ended session")
#                     ui.navigate.to("/")
#                 return  # Stop rendering this component

#             # Display current status
#             ui.label(f"Timer Status: {current_room['timer_state'].title()}").classes(
#                 "text-xl"
#             )
#             ui.label("Participants:").classes("text-lg font-bold")
#             with ui.list().props("bordered separator"):
#                 for pid, name in current_room["participants"].items():
#                     ui.item(f"{name} ({'Host' if pid == current_room['host_id'] else 'Participant'})")

#         lobby_display()  # Show the lobby on initial load

#         # --- Periodic Refresh Timer ---
#         # This timer polls the shared state for changes
#         def refresh_lobby():
#             rooms = app.storage.app.get("rooms", {})
#             if room_code not in rooms:
#                 # Room was deleted by host
#                 if not is_host:
#                     ui.notify("Host ended session")
#                     ui.navigate.to("/")
#                 lobby_timer.deactivate()  # Stop the timer
#                 return
            
#             # If room exists, refresh the @ui.refreshable component
#             lobby_display.refresh()

#         lobby_timer = ui.timer(1.0, refresh_lobby, active=True)

#         # --- Cleanup on Disconnect ---
#         # Handles user closing tab or navigating away
#         async def on_disconnect():
#             lobby_timer.deactivate()  # Stop polling
#             rooms = app.storage.app.get("rooms", {})
#             current_room = rooms.get(room_code)
#             if not current_room:
#                 return  # Room already ended

#             # Remove user from participant list
#             if user_id in current_room["participants"]:
#                 del current_room["participants"][user_id]

#             # If the host disconnects, end the session for everyone
#             if is_host:
#                 logger.info(f"Host {user_id} disconnected. Ending room {room_code}.")
#                 if room_code in rooms:
#                     del rooms[room_code]
#             else:
#                 logger.info(f"Participant {user_id} left room {room_code}.")
#                 # Save the updated participant list
#                 rooms[room_code] = current_room

#             app.storage.app["rooms"] = rooms
#             # This change will be picked up by other users' lobby_timers

#         ui.on("disconnect", on_disconnect)