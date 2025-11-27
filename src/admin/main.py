from fastapi import Depends, Request
from pathlib import Path
from nicegui import ui, app, events
import logging
from datetime import datetime, timezone, timedelta
import time
import random
import os
import asyncio
from nicegui.events import UploadEventArguments
from authlib.jose import jwt
from user_service.models.avatar import (
    get_avatar_repository,
    AVATAR_DIR,
    AvatarRespository,
)
import httpx
from dotenv import load_dotenv
from user_service.models.user import (
    UserRepository,
    UserOut,
    get_user_repository,
    format_minutes,
)
from user_service.models.enums import SecurityQuestion, QUESTION
from user_service.models.token import get_token_repository, TokenRepository


    # glowing stuff for rank 1
    # in rank1 animtte it is where it does the pulsing, and colour
    # https://prismic.io/blog/css-text-animations   and got the neon glow #9
    # !important overrids other things
ui.add_head_html("""
<style>
    body, html, .nicegui-content, .nicegui-column, .page-container, .q-page {
    margin: 0 !important;
    padding: 0 !important;
    box-sizing: border-box !important;
    }
    @keyframes pulse-glow {
        0%   { text-shadow: 0 0 12px rgba(255,215,0,0.6), 0 0 20px rgba(255,215,0,0.9); }
        50%  { text-shadow: 0 0 28px rgba(255,215,0,1),   0 0 40px rgba(255,215,0,0.85); }
        100% { text-shadow: 0 0 12px rgba(255,215,0,0.6), 0 0 20px rgba(255,215,0,0.9); }
    }
    .rank1-animate {
        animation: pulse-glow 1.7s infinite ease-in-out;
        color: #FFD700 !important;
        font-weight: 900 !important;
    }
  
</style>
""")
custom_button_class = "border rounded-full"
custom_button_style = (
    "width: 235px;"
    "height: 54px;"
    "background-color: #28b498;"
    "border-radius: 30px;"
    "outline: 0;"
    "border: none;"
    "cursor: pointer;"
    "align-items: center;"
    "justify-content: center;"
    "color: #fff;"
    "font-family: 'GothamPro Medium', serif;"
    "font-size: .875rem;"
    "line-height: 16px;"
    "text-align: center;"
    "margin: 32px 0;"
)

card_outline = (
    "background-color: white;"
    "align-items: center;"
    "justify-content: center;"
  
    "border-radius: 15px; "
    "padding: 20px 20px; "
    "display: flex;"
    "max-width: 750px;"
)

welcome_heading = (
    "font-weight: bold;"
    "color: black;"
    "max-width: 100%;"
    
    "font-size: 3.5rem;"
    "font-family: 'GothamPro Medium', serif;"
    "letter-spacing: 0;"
    "line-height: 64px;"
    "margin: 0 0 16px;"
    "text-align: center;"
)

login_form_input = (
    "box-sizing: border-box;"
    "width: 100%;"
    "height: 48px;"
    "background: #eef5f3;"
    "outline: 0;"
    "border: none;"
    "font-family: 'GothamPro Medium', serif;"
    "font-size: .875rem;"
    "border-radius: 20px;"
    "color: #88908e;"
    "padding: 0 16px;"
)

right_panel = ( 
    "background: linear-gradient(135deg, #5ed5be 0%, #56a6e2 100%);"
    "min-height: 100vh;"
    "width: 35vw;"
    "position: fixed;"
    "top: 0;"
    "right: 0;"
    "display: flex;"
    "flex-direction: column;"
    "justify-content: center;"
    "align-items: center;"
    "box-shadow: -2px 0 24px rgba(0,0,0,0.07);"
    "z-index: 2;"
)

right_panel_h1 = ( 
    "color: white;"
    "font-size: 44px; font-weight: bold; margin-bottom: 16px;"
    "text-align: center;"
    "font-weight: 700;"
)

right_panel_p = (
    "color: white;"
    "font-size: 20px;"
    "text-align: center;"
    "margin-bottom: 32px;"
    "max-width: 80%;"
)

left_panel = (
    "margin-left: 10vw;"
    "margin-top: 1vw;"
    "justify-content: center;"
    "align-items: center;"
    "max-width: 65vw;"
    
)

left_panel_h2=(
    "font-family: GothamPro, serif;"
    "font-size: 1.2rem;"
)
#css for the home page ends here

#css for the sign up page starts here
signup_panel = (
    "background-color: white;"
    "border-radius: 15px;"
    "padding: 20px;"
    "box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);"
    "justify-content: center;"
    "align-items: center;"
    "max-width: 550px;"
    "margin-left:auto;margin-right:auto;"
    "margin-top: 75px;"
    
    
)
signup_h2=(
    "font-family: GothamPro, serif;"
    "font-size: 1.5rem;"
    "font-weight: bold;"
    "margin-bottom: 10px;"
)
signup_input_style = (
    "color: goldenrod !important;"
    "width: 100%;"
)

signup_card_style = (
    "background-color: white;"
    "align-items: center;"
    "justify-content: center;"
    "border: 1px solid goldenrod;"
    "border-radius: 15px; "
    "padding: 20px 20px; "
    "display: flex;"
    "max-width: 750px;"
)
signup_page_bg = (
    "background-image: url('https://img.freepik.com/free-vector/gradient-green-color-background-modern-abstract-designs-liquid_343694-2343.jpg');"
    "background-size: cover;"
    "background-position: center;"
    "background-repeat: no-repeat;"
    "min-height: 100vh;"
    "width: 100vw;"
    "margin: 0;"
    "padding: 0;"
)

#css for the main page once logged in
navbar_links_style = (
    "color: white;"
    "font-size: 1rem;"
    "font-family: 'GothamPro Medium', serif;"
    "text-decoration: none;"

)

card_main_page_style = (
    "background-color: white;"
    "padding: 20px;"
    "border-radius: 15px;"
    "box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);"
    "width: 20vw;"
    "height: 50vh;"
    "justify-content: center;"
    "align-items: flex-start;"
    "margin-top: 50px;"
)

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


def verify_authenticated_token(
    user_id: str,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    if (("auth_token" in app.storage.user) is False) or (
        ("user_id" in app.storage.user) is False
        or ("name" in app.storage.user) is False
        or ("email" in app.storage.user) is False
    ):
        ui.navigate.to("/")
        return
    token = app.storage.user["auth_token"]
    if app.storage.user["user_id"] != user_id is True:
        ui.notify("User not Found")
        ui.navigate.to("/")
        return
    is_token_valid = token_repo.use_token(token, request.client.host, True)
    if is_token_valid is not None:
        ui.notify("Unautrized user")
        ui.navigate.to("/")


async def notify_success():
    n = ui.notification(timeout=None)
    for i in range(10):
        n.message = f"Computing {i/10:.0%}"
        n.spinner = True
        await asyncio.sleep(0.2)
    n.message = "Completed Successfully!"
    n.spinner = False
    await asyncio.sleep(1)
    try:
        n.dismiss()
    except Exception:
        pass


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
                app.storage.user["name"] = user.name
                app.storage.user["email"] = user.email

                ui.notify("signed in")
                ui.navigate.to(f"/user_main/{str(user.id)}")
            else:
                ui.notify("Fail")

        except Exception as e:
            ui.notify(f"Login failed: {e}")

    with ui.element('div').style(left_panel):
        ui.label("Welcome to StudyQuest").style(welcome_heading)
        
        with ui.card().style(card_outline):
            ui.label("Login to your account").style(left_panel_h2)
            email = ui.input(label="Email").style(login_form_input)
            password = ui.input(label="Password", password=True).style(login_form_input)
            
            with ui.row().classes("q-gutter-md"):
                ui.button("Log in", on_click=log_in, color=None)\
                    .classes(custom_button_class).style(custom_button_style)
                ui.button("Forgot Password",
                        on_click=lambda: ui.navigate.to("/verify_email"))\
                    .classes(custom_button_class).style(custom_button_style)
                ui.image("https://img.freepik.com/free-vector/local-tourism-illustration_23-2148587064.jpg?semt=ais_hybrid&w=740&q=80").style("margin-top: 32px; width: 100%; max-width: 480px; border-radius: 18px;")
        #creating the panel on the far right
    with ui.element('div').style(right_panel):
        ui.label("First Time ?").style(right_panel_h1)
        ui.label("Sign up to stay focused on your next assignment!").style(right_panel_p)
        ui.button(
            "Sign Up",
            on_click=lambda: ui.navigate.to("/create_account"),
            icon=None
        ).classes(custom_button_class).style(custom_button_style)

messages = []


@ui.page("/admin/{user_id}")
async def index(
    user_id: str,
    # token: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):

    verify_authenticated_token(user_id, request, token_repo)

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
    token_repo: TokenRepository = Depends(get_token_repository),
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

        private_key = token_repo.get_private_key()

        utc_now = datetime.now(timezone.utc)
        expiry_date = utc_now + timedelta(hours=1)

        if user.id is not None:
            header = {"alg": "RS256"}
            payload = {
                "sub": str(user.id),
                "exp": int(expiry_date.timestamp()),
                "tier": int(user.tier),
            }
            token = jwt.encode(header, payload, private_key).decode("utf-8")
            # create a new token and deactivate the old one if a user already has one
            await token_repo.create(user.id, token)

        ui.notify("Account created")

        name.value = ""
        email.value = ""
        password.value = ""
        user_list.refresh()
        ui.navigate.to("/")
        
    with ui.column().classes("mx-auto"):
        vacation = QUESTION[SecurityQuestion.VACATION_PLACE]
        growup = QUESTION[SecurityQuestion.GROW_UP_CITY]
        friend = QUESTION[SecurityQuestion.BEST_FRIEND]
    with ui.element('div').style(signup_page_bg):
        with ui.element("div").style(signup_panel):
            with ui.card().style(signup_card_style):
                ui.label("Create Account").style(signup_h2)

                with ui.row().classes("w-full items-center px-4"):
                    name = ui.input(label="Name").style(signup_input_style)
                    email = ui.input(label="Email").style(signup_input_style)
                    password = ui.input(label="Password", password=True).style(signup_input_style)
        with ui.element('div').style(signup_panel + "margin-bottom: 30px;"):
            with ui.card().style(signup_card_style):
                ui.label("Additional Security Questions").style(signup_h2)
                with ui.row():
                    ui.label(f"1) {vacation}")
                    first_ans = ui.input("Answer 1", password=True).classes("w-full")

                    ui.label(f"2) {growup}")
                    second_ans = ui.input("Answer 2", password=True).classes("w-full")
                
                    ui.label(f"3) {friend}")
                    third_ans = ui.input("Answer 3", password=True).classes("w-full")

                    ui.button(on_click=create, text = "Submit", color=None).classes(custom_button_class).style(custom_button_style)
                    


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

        ui.button("Reset Password", on_click=verify_email, icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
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

            if resp.is_success is False:
                ui.notify("Fail")
                return
            await notify_success()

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
            icon="lock_reset", color=None
        ).classes(custom_button_class).style(custom_button_style)
        ui.link("Back to login", "/").classes("text-sm")


@ui.page("/user_main/{user_id}")
async def user_main_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    try:
        user = await user_repo.get_by_user_id(user_id)

        verify_authenticated_token(user_id, request, token_repo)
    except Exception as e:
        print(e)
        # ui.notify(e)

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

    async def log_out():
        token = app.storage.user["auth_token"]
        payload = {"jwt": token}
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.request(
                "DELETE",
                "/v2/authentications/",
                json=payload,
            )
        if resp.is_success is False:
            ui.notify("Fail")
            return
        app.storage.user.pop("auth_token")
        app.storage.user.pop("user_id")
        app.storage.user.pop("name")
        app.storage.user.pop("email")
        await notify_success()
        ui.navigate.to("/")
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
    with ui.row().classes("mx-auto").style("justify-content: center; align-items: center;").style(card_outline):
        with ui.card().classes("mx-auto ").style(card_main_page_style):
            ui.label("Timer").classes("text-xl font-bold")
            ui.button("Start Timer",on_click=lambda: start_timer(user),icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
            ui.button("End Timer",on_click=lambda: stop_timer(user),icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
            user_id = str(user.id)
        with ui.card().classes("mx-auto").style(card_main_page_style):
            ui.label("Join Room").classes("text-xl font-bold")
            room_code_input = ui.input(placeholder="Enter 4 digit room code").style(login_form_input)
            ui.button("Join Room", on_click=join_room, icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
            ui.label("Create Room").classes("text-xl font-bold")
            ui.button("Create Room", on_click=create_private_room, icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)

    with ui.header().style("background: linear-gradient(90deg,#5ed5be, #56a6e2); color:white;"):
        ui.label("Navbar").style("font-size:1.3rem; font-weight:bold; margin-right:40px; color:white;")

        ui.link("User Account", f"/user_account/{user_id}").style(navbar_links_style)
        ui.link("Log Out", "/logout").style(navbar_links_style)
        ui.link("Leaderboard", "/leaderboard").style(navbar_links_style)

        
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
        ui.html("<p>You are a participant in this room.</p>", sanitize=False)
        ui.label("Waiting for the host to start the timer...").classes("text-lg")
        ui.label("participants:").classes("text-lg font-bold")
    for participant in room_data["participants"].values():
        ui.label(f"- {participant}").classes("text-md")
        



@ui.page("/user_account/{user_id}")
async def manage_user_account_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    verify_authenticated_token(user_id, request, token_repo)

    user = await user_repo.get_by_user_id(user_id)
    token = await token_repo.get_token_by_user_id(user_id)
    user_name = user.name
    avatar = f"/users/{str(user_id)}/avatar"
    payload = {"jwt": token}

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

    with ui.card().classes("mx-auto mt-8"):
        ui.label("Update user").classes("text-xl font-bold")

        ui.label("Delete user").classes("text-xl font-bold")
        ui.image(avatar)
        ui.button(
            "Delete user",
            on_click=lambda: delete_user(),
            icon="lock_reset", color=None
        ).classes(custom_button_class).style(custom_button_style)
        ui.button(
            "Update User", on_click=lambda: ui.navigate.to(f"/user_update/{user_id}"), color=None
        ).classes(custom_button_class).style(custom_button_style)


@ui.page("/user_update/{user_id}")
async def user_update_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = await user_repo.get_by_user_id(user_id)
    token = await token_repo.get_token_by_user_id(user_id)

    verify_authenticated_token(user_id, request, token_repo)

    async def update_user():
        payload = {
            "token": {"jwt": token},
            "update_in": {
                "name": name.value,
                "email": email.value,
                "tier": user.tier,
                "password": user.password,
                "new_password": new_password.value,
            },
        }
        if new_password.value != confirm_new_password.value:
            ui.notify("New password and Confirm password do not match")
            return
        async with httpx.AsyncClient(base_url=BASE_URL) as client:
            resp = await client.put(f"/v2/users/{user_id}", json=payload)
        if resp.is_success:
            ui.notify("User updated")
        else:
            ui.notify("Fail")

    async def upload_avatar(e: events.UploadEventArguments):
        try:
            import mimetypes

            file_name = e.file.name
            content = await e.file.read()
            mime = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
            files = {"file": (file_name, content, mime)}

            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                resp = await client.post(f"/users/{str(user_id)}/avatar", files=files)
            if resp.is_success:
                ui.notify("Avatar updated")
            else:
                ui.notify(f"Avatar upload failed: {resp.status_code}")

        except Exception as ex:
            ui.notify(f"Upload error: {ex}")

    with ui.dialog().props("full-width") as dialog:
        with ui.card():
            markdown = ui.markdown()

    with ui.card().classes("mx-auto mt-8"):
        ui.label("Update user").classes("text-xl font-bold")
        name = ui.input(label="Name", value=user.name)
        email = ui.input(label="Email", value=user.email)
        new_password = ui.input(label="New Password", password=True)
        confirm_new_password = ui.input(label="Confirm New Password", password=True)
        ui.button(
            "Update user",
            on_click=lambda: update_user(),
            icon="lock_reset", color=None
        ).classes(custom_button_class).style(custom_button_style)
        ui.link("Back to login", "/")
    with ui.card().classes("mx-auto mt-8"):
        ui.label("Update avatar").classes("text-xl font-bold")
        ui.upload(on_upload=upload_avatar, max_file_size=1_000_000).props(
            "accept=.png,.jpg,.jpeg"
        ).classes("max-w-full")


@ui.page("/leaderboard")
async def leaderboard_page():
    """Making leaderboard page that we can connect to, and shows global page"""
    # need this like the start timerm since it has to grab the leaderboard
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        resp = await client.get("/v2/leaderboard")

    if not resp.is_success:
        ui.notify("Failed to load leaderboard")
        return
    # get the json that is the same that is outputted in our endpoint
    data = resp.json().get("leaderboard", [])


    # ===== Rank font scaling =====
    def rank_size(rank: int) -> str:
        if rank == 1:
            return "1.55rem"
        if rank == 2:
            return "1.32rem"
        if rank == 3:
            return "1.18rem"
        return "1.05rem"

    # I want the ranks to glow, but the rank 1 is going to have a special glow,
    # so only make a fucntion for 2 and 3
    def glow(rank: int):
        if rank == 2:
            return "0 0 12px rgba(192,192,192,0.8)"
        if rank == 3:
            return "0 0 12px rgba(205,127,50,0.8)"
        return "none"

    # title of leaderboard
    ui.label("🔥 Global Study Leaderboard").classes(
        "text-4xl font-extrabold text-blue-300 mt-8 mb-8 mx-auto block"
    )

    # big leaderboard box, emojis found online and copied and pasted
    with ui.card().classes(
        "mx-auto w-3/4 bg-[#111827] text-white shadow-2xl p-6 rounded-xl"
    ):
        for user in data:
            rank = user["rank"]
            name = user["name"]
            minutes = user["total_minutes"]
            color = user["color"]
            crown = " 👑" if rank == 1 else ""

            with ui.row().classes(
                "w-full py-4 border-b border-gray-700 grid grid-cols-3 place-items-center"
            ):
                # make a column on left side that is rank
                ui.label(f"#{rank}").classes("text-lg font-semibold text-gray-300")

                # make a column in the middle for the name
                name_label = ui.label(f"{name}{crown}").classes(
                    "font-semibold text-center"
                )
                name_label.style(
                    f"""
                    color: {color};
                    font-size: {rank_size(rank)};
                    text-shadow: {glow(rank)};
                    """
                )
                if rank == 1:
                    name_label.classes("rank1-animate")

                # this is the last colum on the right, gonna show the minutes
                ui.label(format_minutes(minutes)).classes(
                    "text-gray-200 text-lg font-semibold"
                )

    # this is gonna be the rankings to show the users, and what colour u get for the name
    # copied and pasted emoji from online
    ui.label("🏅 Rank Colours").classes(
        "text-black text-xl font-bold text-center mt-12 mx-auto block"
    )

    with ui.column().classes("mx-auto text-center text-black space-y-1 pb-16"):
        ui.label("🥇 Gold = Rank 1")
        ui.label("🥈 Silver = Rank 2")
        ui.label("🥉 Bronze = Rank 3")
        ui.label("⬜ White = Everyone else")

    ui.button("Back to Login", on_click=lambda: ui.navigate.to("/"))
