from fastapi import Depends, Request
from nicegui import ui, app
import logging
from datetime import datetime, timezone, timedelta
import random
import os
import asyncio
from authlib.jose import jwt
import httpx
from dotenv import load_dotenv
from user_service.models.user import (
    UserRepository,
    UserOut,
    get_user_repository,
)
from user_service.models.enums import SecurityQuestion, QUESTION
from user_service.models.token import get_token_repository, TokenRepository

logger = logging.getLogger("uvicorn.error")
BASE_URL = "http://127.0.0.1:8000"
verified_user = None
private_key = None


async def show_admin_password_dialog():
    with ui.dialog() as dialog, ui.card():
        # put a value into the variable
        ui.label("Admin login").classes("text-lg font-bold")
        password = ui.input(label="Password", password=True, placeholder="password: ")
        # use "with" to provide a dialog
        with ui.row():
            ui.button("Confirm", on_click=lambda: dialog.submit(password.value))
            ui.button("Cancel", on_click=lambda: dialog.submit(None))
    dialog.open()
    # assign the password to result
    result = await dialog
    # enable the system to connect to .env file
    load_dotenv()
    # compares the password an admin inserted with the admin_password from .env file
    if result is None:
        ui.notify("Cancel")
        return False
    elif result == os.getenv("admin_password"):
        return True
    elif result != os.getenv("admin_password"):
        ui.notify("Your password is incorrect")
        return False


@ui.refreshable
async def user_list(user_repo: UserRepository, token_repo: TokenRepository) -> None:
    user_models = await user_repo.get_all()
    users = []
    for model in user_models:
        users.append(UserOut.from_db_model(model).model_dump())

    ui.label("All Users")

    """selected = []"""

    # Learned ui code from https://nicegui.io/documentation/dialog
    # This function pops up a UI, which asking an admin_password to confirm

    # This function does not delete the user if an admin insert an incorrect admin_password
    async def delete():
        global selected
        password_validation = await show_admin_password_dialog()
        if not password_validation:
            return

        for user in selected:
            await token_repo.delete(user["id"])
            result = await user_repo.delete(user["id"])
            if result.rowcount > 0:
                ui.notify(f"Deleted user '{user['id']}'")
            else:
                ui.notify(f"Unable to delete user `{user['id']}'")
            # have to refresh to see updates???
        user_list.refresh()

    button = ui.button(on_click=delete, icon="delete")
    button.disable()

    def toggle_delete_button(e):
        global selected
        selected = e.selection
        if len(e.selection) > 0:
            button.enable()
        else:
            button.disable()

    # Add id and email columns
    columns = [
        {"name": "id", "label": "Id", "field": "id", "required": True, "align": "left"},
        {
            "name": "name",
            "label": "Name",
            "field": "name",
            "required": True,
            "align": "left",
        },
        {
            "name": "email",
            "label": "Email",
            "field": "email",
            "required": True,
            "align": "left",
        },
        {
            "name": "tier",
            "label": "Tier",
            "field": "tier",
            "required": True,
            "align": "left",
        },
    ]
    table = ui.table(
        columns=columns, rows=users, row_key="id", on_select=toggle_delete_button
    )
    table.set_selection("multiple")


@ui.page("/")
async def normal_index(
    user_repo: UserRepository = Depends(get_user_repository),
):
    async def log_in() -> None:
        try:
            user = await user_repo.get_by_email(email.value)
            if not user.email or not user.password:
                ui.notify("Empty email or password")
                return
            result = await user_repo.log_in(email=email.value, password=password.value)
            if not result:
                ui.notify("Invalid password")
                return
            utc_now = datetime.now(timezone.utc)
            expiry_date = utc_now + timedelta(hours=1)
            payload = {
                "name": user.name,
                "password": user.password,
                "expiry": expiry_date.strftime("%Y-%m-%d %H:%M:%S"),
            }

            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                resp = await client.post("/v2/authentications/", json=payload)
            if resp.is_success:
                data = resp.json()
                token = data["result"]["token"][0]
                app.storage.user["auth_token"] = token
                app.storage.user["user_id"] = str(user.id)
                app.storage.user["tier"] = user.tier

                ui.notify("signed in")
                ui.navigate.to(f"/user_main/{str(user.id)}")
            else:
                ui.notify("Fail")

        except Exception as e:
            ui.notify(f"Login failed: {e}")

    with ui.column().classes("mx-auto"):
        email = ui.input(label="Email")
        password = ui.input(label="Password", password=True)
        ui.button("Log in", on_click=log_in, icon="login")
        ui.button(
            "Create Account",
            on_click=lambda: ui.navigate.to("/create_account"),
            icon="create",
        )
        ui.button(
            "Forget Password",
            on_click=lambda: ui.navigate.to("/verify_email"),
            icon="lock_reset",
        )


@ui.page("/admin/{user_id}")
async def index(
    user_id: str,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = await user_repo.get_by_user_id(user_id)
    is_admin = user.tier == 5

    if not is_admin:
        ui.notify("Unautherized user")
        ui.navigate.to("/")

    with ui.column().classes("mx-auto"):
        # tailwind
        with ui.row().classes("w-full items-center px-4"):
            ui.input(label="Name")
            ui.input(label="Email")
            ui.input(label="Password", password=True)
        await user_list(user_repo, token_repo)


@ui.page("/create_account")
async def create_user_index(
    user_repo: UserRepository = Depends(get_user_repository),
):
    async def create() -> None:
        user = await user_repo.create(
            name=name.value.lower(),
            email=email.value.lower(),
            password=password.value,
        )

        if not first_ans.value or not second_ans.value or not third_ans.value:
            ui.notify("Answer all three questions.")
            return

        linked_question = [first_ans.value, second_ans.value, third_ans.value]

        chosen_question = random.randint(0, 2)

        is_question_saved = await user_repo.save_security_qeustion(
            user.id, chosen_question, linked_question[chosen_question]
        )
        if not is_question_saved:
            ui.notify("Failed to save security question.")
            return

        ui.notify("Account created")

        name.value = ""
        email.value = ""
        password.value = ""
        user_list.refresh()

    with ui.column().classes("mx-auto"):
        vacation = QUESTION[SecurityQuestion.VACATION_PLACE]
        growup = QUESTION[SecurityQuestion.GROW_UP_CITY]
        friend = QUESTION[SecurityQuestion.BEST_FRIEND]
        ui.label("Create Account")

        with ui.row().classes("w-full items-center px-4"):
            name = ui.input(label="Name")
            email = ui.input(label="Email")
            password = ui.input(label="Password", password=True)
            ui.label("Answer security questions").classes("w-full")

        with ui.row():
            ui.label(f"1) {vacation}")
            first_ans = ui.input("Answer 1", password=True).classes("w-full")
        with ui.row():
            ui.label(f"2) {growup}")
            second_ans = ui.input("Answer 2", password=True).classes("w-full")
        with ui.row():
            ui.label(f"3) {friend}")
            third_ans = ui.input("Answer 3", password=True).classes("w-full")

            ui.button(on_click=create, icon="add")
            ui.link("Back to login", "/")


@ui.page("/verify_email")
async def verify_email_index(
    user_repo: UserRepository = Depends(get_user_repository),
):
    async def verify_email():
        try:
            if not email.value:
                ui.notify("Empty email")
                return
            verified_user = await user_repo.get_by_email(email.value)
            if not verified_user:
                ui.notify("User not found")
                return
            ui.navigate.to("/forget_password/" + str(verified_user.id))

        except Exception as e:
            ui.notify(e)
            return

    with ui.card().classes("mx-auto"):
        ui.label("Reset Password").classes("text-xl font-bold")

        email = ui.input(label="Email")

        ui.button("Reset Password", on_click=verify_email, icon="lock_reset")
        ui.link("Back to login", "/").classes("text-sm")


@ui.page("/forget_password/{user_id}")
async def forget_password_index(
    user_id: str,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = await user_repo.get_by_user_id(user_id)

    async def reset_password(user):
        try:
            if str(user.id) != user_id or user.security_answer != security_answer.value:
                ui.notify("Wrong security answer")
                return
            private_key = token_repo.get_private_key()

            utc_now = datetime.now(timezone.utc)
            expiry_date = utc_now + timedelta(hours=1)

            if user_id is not None:
                header = {"alg": "RS256"}
                payload = {
                    "sub": str(user_id),
                    "exp": int(expiry_date.timestamp()),
                    "tier": int(user.tier),
                }
                token = jwt.encode(header, payload, private_key).decode("utf-8")
                # create a new token and deactivate the old one if a user already has one
                await token_repo.create(user_id, token)
            if new_password.value != confirm_password.value:
                ui.notify("new password and confirm password do not match")
                return

            data = {
                "token": {"jwt": token},
                "update_in": {
                    "name": user.name,
                    "email": user.email,
                    "tier": user.tier,
                    "password": user.password,
                    "new_password": new_password.value,
                },
            }
            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                resp = await client.put(f"/v2/users/{str(user.id)}", json=data)

            if resp.is_success:
                ui.notify("Success")
            else:
                ui.notify("Fail")

        except Exception as e:
            ui.notify(f"Error: {e}")
            return

    with ui.card().classes("mx-auto"):
        ui.label("Reset Password").classes("text-xl font-bold")
        ui.label(QUESTION[SecurityQuestion(user.security_question)])
        security_answer = ui.input("Security Answer")
        new_password = ui.input("New Password", password=True)
        confirm_password = ui.input("Confirm New Password", password=True)

        ui.button(
            "Reset Password",
            on_click=lambda: reset_password(user),
            icon="lock_reset",
        )
        ui.link("Back to login", "/").classes("text-sm")


@ui.page("/user_main/{user_id}")
async def user_main_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):

    user = await user_repo.get_by_user_id(user_id)
    token = await token_repo.get_token_by_user_id(user_id)
    is_token_valid = token_repo.use_token(token, request.client.host, True)
    if is_token_valid is not None:
        ui.notify("Unautrized user")
        ui.navigate.to("/")

    async def start_timer(user):
        try:
            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                resp = await client.post(f"/v2/users/{str(user.id)}/start-timer")
            if resp.is_success:
                ui.notify("Start started")
            else:
                ui.notify("Fail")
        except Exception as e:
            ui.notify(e)

    async def stop_timer(user):
        try:
            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                resp = await client.post(f"/v2/users/{str(user.id)}/stop-timer")
            if resp.is_success:
                ui.notify("timer stoped")
                data = resp.json()
                added = data.get("elapsed_minutes")
                total = data.get("total_minutes")
                msg = f"Timer stopped. Added {added} minutes. Total: {total} minutes."
                ui.notify(msg)
            else:
                ui.notify("Fail")
        except Exception as e:
            ui.notify(e)

    with ui.card().classes("mx-auto"):
        ui.label("Timer").classes("text-xl font-bold")
        ui.button(
            "Start Timer",
            on_click=lambda: start_timer(user),
            icon="lock_reset",
        )
        ui.button(
            "End Timer",
            on_click=lambda: stop_timer(user),
        )
        user_id = str(user.id)
        ui.button(
            "User Account",
            on_click=lambda: ui.navigate.to(f"/user_account/{user_id}"),
        )
        ui.button("Log Out", on_click=lambda: ui.navigate.to("/log_out"))

        #writing for issue (privroom)
    async def create_private_room():
        print("DEBUG: create_private_room called")
        if 'rooms' not in app.storage.general:
            app.storage.general["rooms"] = {}
        rooms = app.storage.general["rooms"]
        #Generate a unique room ID (4 digit code)
        room_code = str(random.randint(1000, 9999))
        print("DEBUG: Initial room_code generated:", room_code)
        while room_code in rooms:
            room_code = str(random.randint(1000, 9999))
        
        #create rooms and give host priorities
        rooms[room_code] = {
            "host_id": user_id,
            "participants": {user_id: user.name},
            "timer_state": "stopped",
            "start_time": None,
        }
        app.storage.general["rooms"] = rooms
        ui.notify(f"Room {room_code} created")
        ui.navigate.to(f"/room/{room_code}/{user_id}")

        #function for joining a created room
    async def join_room():
        room_code = room_code_input.value
        if not room_code or len(room_code)!= 4:
            ui.notify("Please enter a valid 4 digit room code!")
            return
        rooms = app.storage.general.get("rooms", {})

        if room_code not in rooms:
            ui.notify("Room not found!")
            return
        #add user to room participants
        room_data = rooms[room_code]
        room_data["participants"][user_id] = user.name
        app.storage.general["rooms"] = rooms

        ui.notify(f"Joined room {room_code}")
        ui.navigate.to(f"/room/{room_code}/{user_id}")

    #creating a new card and labels + buttons
    with ui.card().classes("mx-auto"):
        ui.label("Join Room").classes("text-xl font-bold")
        room_code_input = ui.input(placeholder="Enter 4 digit room code")
        ui.button("Join Room", on_click=join_room, icon="lock_reset")
        ui.label("Create Room").classes("text-xl font-bold")
        ui.button("Create Room", on_click=create_private_room, icon="lock_reset")

#creating the new page for the private room
@ui.page("/room/{room_code}/{user_id}")
async def room_page(
    room_code: str,
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    # Authentication Check
    token = await token_repo.get_token_by_user_id(user_id)
    is_token_valid = token_repo.use_token(token, request.client.host, True)
    if is_token_valid is not None:
        ui.notify("Unauthorized user or session expired.")
        ui.navigate.to("/")
        return

    # --- Initial Room Load ---
    try:
        user = await user_repo.get_by_user_id(user_id)  # noqa: F841
        rooms = app.storage.general.get("rooms", {})
        if room_code not in rooms:
            ui.notify("Room not found or has been ended.")
            ui.navigate.to("/")
            return

        room_data = rooms[room_code]
        is_host = room_data["host_id"] == user_id  # noqa: F841

    except Exception as e:
        logger.error(f"Error loading room page: {e}")
        ui.notify("An error occurred. Returning to login.")
        ui.navigate.to("/")
        return


    #ui for host primarily
    if is_host:
        ui.label(f"Room Code: {room_code} (Host)").classes("text-xl font-bold")
    if not is_host:
        ui.label(f"Room Code: {room_code}").classes("text-xl font-bold")
        ui.html("<p>Waiting for host to start the timer...</p>")
        


@ui.page("/user_account/{user_id}")
async def manage_user_account_index(
    user_id: str,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = await user_repo.get_by_user_id(user_id)
    token = await token_repo.get_token_by_user_id(user_id)
    payload = {"jwt": token}
    user_name = user.name
    avatar = f"/users/{str(user_id)}/avatar"

    async def delete_user():
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.request(
                "DELETE",
                f"/v2/users/{user_id}",
                json=payload,
            )

        if resp.is_success:
            ui.notify(f"User {user_name} is successfully deleted")
            await asyncio.sleep(3)
            ui.navigate.to("/")
        else:
            ui.notify("Fail")

    with ui.card().classes("mx-auto"):
        ui.label("Delete user").classes("text-xl font-bold")
        ui.image(avatar)
        ui.button(
            "Delete user",
            on_click=lambda: delete_user(),
            icon="lock_reset",
        )


@ui.page("/log_out")
async def log_out_index():

    with ui.card().classes("mx-auto"):
        ui.label("Log Out").classes("text-xl font-bold")
        ui.button(
            "Log Out",
            on_click=lambda: ui.navigate.to("/"),
        )
