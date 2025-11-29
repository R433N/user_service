import uuid
from fastapi import Depends, Request
from nicegui import ui, app, events
import logging
from datetime import datetime, timezone, timedelta
import random
import os
import asyncio
from authlib.jose import jwt
from user_service.models.events import dispatcher
import plotly.graph_objects as go  # type: ignore

import httpx
from dotenv import load_dotenv
from user_service.models.user import (
    UserRepository,
    UserOut,
    get_user_repository,
    format_seconds,
)
from user_service.models.room import RoomRepository, get_room_repository
from user_service.models.study_session import (
    StudySessionRepository,
    get_study_session_repository,
)
from user_service.models.enums import SecurityQuestion, QUESTION
from user_service.models.token import get_token_repository, TokenRepository
from src.event_service.weekly_stats_repository import (
    WeeklyStatsRepository,
    get_weekly_stats_repository,
)


# glowing stuff for rank 1
# in rank1 animtte it is where it does the pulsing, and colour
# https://prismic.io/blog/css-text-animations   and got the neon glow #9
# !important overrids other things
ui.add_head_html(
    """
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
"""
)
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

left_panel_h2 = "font-family: GothamPro, serif;" "font-size: 1.2rem;"
# css for the home page ends here

# css for the sign up page starts here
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
signup_h2 = (
    "font-family: GothamPro, serif;"
    "font-size: 1.5rem;"
    "font-weight: bold;"
    "margin-bottom: 10px;"
)
signup_input_style = "color: goldenrod !important;" "width: 100%;"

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
    "height: 150vh;"
    "max-width: 100%;"
    "margin: 0;"
    "padding: 0;"
    "position: absolute;"
    "top: 0; right: 0; bottom: 0; left: 0;"
)

# css for the main page once logged in
navbar_links_style = (
    "color: white;"
    "font-size: 1rem;"
    "font-family: 'GothamPro Medium', serif;"
    "text-decoration: none;"
    "background: none;"
    "border: none;"
    "cursor: pointer;"
    "padding: 0 16px;"
    "outline: none;"
    "display: inline;"
)

card_main_page_style = (
    "background-color: white;"
    "padding: 20px;"
    "border-radius: 15px;"
    "box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);"
    "width: 20vw;"
    "height: 60vh;"
    "justify-content: center;"
    "align-items: flex-start;"
    "margin-top: 50px;"
)

# css for the room pages
room_card_style = (
    "background-color: white;"
    "padding: 20px;"
    "border-radius: 15px;"
    "box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);"
    "width: 20vw;"
    "min-height: 250px;"
    "justify-content: center;"
    "align-items: flex-start;"
    "margin-top: 50px;"
)
exit_button = "width: 14wh;" "background-color: #8d021f;"
# testing if i can do only font style
gotham_font_style = "font-family: GothamPro, serif !important;"

# updating page buttons copiued and pasted, since i wanted htem closer together so margin is smaller
UpdatePage_custom_button_style = (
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
)
room_button_start = (
    "width: 8vw;" "border-radius: 30px;" "font-family: 'GothamPro Medium', serif;"
)
room_button_stop = (
    "width: 8vw;"
    "background-color: #c21807;"
    "border-radius: 30px;"
    "font-family: 'GothamPro Medium', serif;"
)
participant_list_style = (
    "color: blue;"
    "font-family: 'GothamPro Medium', serif;"
    "font-size: 1.2rem;"
    "font-weight: 500;"
)
refresh_button = (
    "width: 16vw;"
    "background-color: #28b498;"
    "border-radius: 30px;"
    "font-family: 'GothamPro Medium', serif;"
)
logger = logging.getLogger("uvicorn.error")
load_dotenv()
BASE_URL = os.getenv("BASE_URL")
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


# def verify_authenticated_token(
#     user_id: str,
#     request: Request,
#     token_repo: TokenRepository = Depends(get_token_repository),
# ):
#     try:
#         if (("auth_token" in app.storage.user) is False) or (
#             ("user_id" in app.storage.user) is False
#             or ("name" in app.storage.user) is False
#             or ("email" in app.storage.user) is False
#         ):
#             ui.navigate.to("/")
#             return
#         token = app.storage.user["auth_token"]
#         if app.storage.user["user_id"] != user_id:
#             ui.notify("User not Found")
#             ui.navigate.to("/")
#             return
#         is_token_valid = token_repo.use_token(token, request.client.host, True)
#         if is_token_valid is not None:
#             ui.notify("Unautrized user")
#             ui.navigate.to("/")
#     except Exception as e:
#         print(e)


def verify_authenticated_token(
    user_id: str,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    try:
        if (("auth_token" in app.storage.user) is False) or (
            ("user_id" in app.storage.user) is False
            or ("name" in app.storage.user) is False
            or ("email" in app.storage.user) is False
        ):
            return False

        if app.storage.user["user_id"] != user_id:
            return False

        token = app.storage.user["auth_token"]
        is_token_valid = token_repo.use_token(token, request.client.host, True)
        if is_token_valid is not None:
            return False
        return True
    except Exception as e:
        print(e)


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


def format_time(dt):
    if not dt:
        return "-"
    return dt.strftime("%Y-%m-%d %H:%M:%S")


@ui.refreshable
async def user_sessions_list(
    user_id: str,
    study_session_repo: StudySessionRepository,
    user_repo: UserRepository,
) -> None:
    pairs = await study_session_repo.list_with_room_by_user(user_id)
    rows = []

    for session, room in pairs:
        status_map = {
            0: "Not started",
            1: "In progress",
            2: "Completed",
        }
        status_val = getattr(session, "status", 0)
        status_text = status_map.get(status_val, "Unknown")
        start_dt = getattr(session, "start_time", None)
        end_dt = getattr(session, "end_time", None)

        if start_dt and end_dt:
            delta = end_dt - start_dt
            total_seconds = int(delta.total_seconds())

            total_time_display = format_seconds(total_seconds)

        else:
            total_seconds = None

        rows.append(
            {
                "id": str(session.id),
                "status": status_text,
                "start_time": format_time(getattr(session, "start_time", None)),
                "end_time": format_time(getattr(session, "end_time", None)),
                "study_time": total_time_display,
                "room_code": getattr(
                    room, "session_code", getattr(room, "code", "N/A")
                ),
                "room_name": getattr(room, "project_name", "N/A"),
            }
        )

    columns = [
        {
            "name": "id",
            "label": "Session ID",
            "field": "id",
            "required": True,
            "align": "left",
        },
        {
            "name": "status",
            "label": "Status",
            "field": "status",
            "required": True,
            "align": "left",
        },
        {
            "name": "start_time",
            "label": "Start Time",
            "field": "start_time",
            "required": True,
            "align": "left",
        },
        {
            "name": "end_time",
            "label": "End Time",
            "field": "end_time",
            "required": True,
            "align": "left",
        },
        {
            "name": "study_time",
            "label": "Study Time",
            "field": "study_time",
            "required": True,
            "align": "left",
        },
        {
            "name": "room_code",
            "label": "Room Code",
            "field": "room_code",
            "required": True,
            "align": "left",
        },
        {
            "name": "room_name",
            "label": "Room Name",
            "field": "room_name",
            "required": True,
            "align": "left",
        },
    ]
    ui.table(columns=columns, rows=rows, row_key="id").classes(
        "rounded-xl shadow-md bg-white"
    ).props(
        """
        flat
        bordered
        square
        separator-horizontal
        dense
        wrap-cells
        """
    )


@ui.page("/")
async def normal_index(
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
):

    async def log_in() -> None:
        try:
            user = await user_repo.get_by_email(email.value)
            if user is None:
                ui.notify("User does not exisits. Please try again!")
                return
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

                ui.notify(f"Signed in. Welcome {user.name}!")
                await asyncio.sleep(1.5)
                ui.navigate.to(f"/user_main/{str(user.id)}")
            else:
                ui.notify("Fail")

        except Exception as e:
            ui.notify(f"Login failed: {e}")

    with ui.element("div").style(left_panel):
        ui.label("Welcome to StudyQuest").style(welcome_heading)

        with ui.card().style(card_outline):
            ui.label("Login to your account").style(left_panel_h2)
            email = ui.input(label="Email").style(login_form_input)
            password = ui.input(label="Password", password=True).style(login_form_input)

            with ui.row().classes("q-gutter-md"):
                ui.button("Log in", on_click=log_in, color=None).classes(
                    custom_button_class
                ).style(custom_button_style)
                ui.button(
                    "Forgot Password", on_click=lambda: ui.navigate.to("/verify_email")
                ).classes(custom_button_class).style(custom_button_style)
                ui.image(
                    "https://img.freepik.com/free-vector/local-tourism-illustration_23-2148587064.jpg?semt=ais_hybrid&w=740&q=80"
                ).style(
                    "margin-top: 32px; width: 100%; max-width: 480px; border-radius: 18px;"
                )
        # creating the panel on the far right
    with ui.element("div").style(right_panel):
        ui.label("First Time ?").style(right_panel_h1)
        ui.label("Sign up to stay focused on your next assignment!").style(
            right_panel_p
        )
        ui.button(
            "Sign Up", on_click=lambda: ui.navigate.to("/create_account"), icon=None
        ).classes(custom_button_class).style(custom_button_style)


@ui.page("/admin/{user_id}")
async def index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

    user = await user_repo.get_by_user_id(user_id)
    if not user:
        ui.navigate.to("/")
        return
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
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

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
    with ui.element("div").style(signup_page_bg):
        with ui.element("div").style(signup_panel):
            with ui.card().style(signup_card_style):
                ui.label("Create Account").style(signup_h2)

                with ui.row().classes("w-full items-center px-4"):
                    name = ui.input(label="Name").style(signup_input_style)
                    email = ui.input(label="Email").style(signup_input_style)
                    password = ui.input(label="Password", password=True).style(
                        signup_input_style
                    )
        with ui.element("div").style(signup_panel + "margin-bottom: 30px;"):
            with ui.card().style(signup_card_style):
                ui.label("Additional Security Questions").style(signup_h2)
                with ui.row():
                    ui.label(f"1) {vacation}")
                    first_ans = ui.input("Answer 1", password=True).classes("w-full")

                    ui.label(f"2) {growup}")
                    second_ans = ui.input("Answer 2", password=True).classes("w-full")

                    ui.label(f"3) {friend}")
                    third_ans = ui.input("Answer 3", password=True).classes("w-full")

                    ui.button(on_click=create, text="Submit", color=None).classes(
                        custom_button_class
                    ).style(custom_button_style)


@ui.page("/verify_email")
async def verify_email_index(
    user_repo: UserRepository = Depends(get_user_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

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

        ui.button(
            "Reset Password", on_click=verify_email, icon="lock_reset", color=None
        ).classes(custom_button_class).style(custom_button_style)
        ui.link("Back to login", "/").classes("text-sm")


@ui.page("/forget_password/{user_id}")
async def forget_password_index(
    user_id: str,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    user = await user_repo.get_by_user_id(user_id)
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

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
            icon="lock_reset",
            color=None,
        ).classes(custom_button_class).style(custom_button_style)
        ui.link("Back to login", "/").classes("text-sm")


@ui.page("/report/{user_id}")
async def report_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    study_session_repo: StudySessionRepository = Depends(get_study_session_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):

    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)
    user = await user_repo.get_by_user_id(user_id)
    if not user:
        ui.notify("User not found")
        ui.navigate.to("/")
        return

    ui.label(f"{user.name}'s Study Sessions").classes(
        "text-4xl font-extrabold text-black-300 mt-8 mb-8 mx-auto block"
    ).style(gotham_font_style)

    # Wrap table in a centered card
    with ui.card().classes("mx-auto p-6 rounded-2xl shadow-md bg-white max-w-6xl"):
        await user_sessions_list(user_id, study_session_repo, user_repo)

    # Back button centered below
    with ui.column().classes("w-full items-center mt-8 mb-10"):
        returnpage_design = "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
        with ui.column().classes("gap-2 items-center"):
            ui.button(
                "Back to Main Page",
                on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
                color=None,
            ).classes(returnpage_design)


@ui.page("/user_main/{user_id}")
async def user_main_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
    room_repo: RoomRepository = Depends(get_room_repository),
    study_session_repo: StudySessionRepository = Depends(get_study_session_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    user = await user_repo.get_by_user_id(user_id)

    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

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

    async def create_private_room():
        try:
            project_name = project_name_input.value
            print("DEBUG: create_private_room called")
            if "rooms" not in app.storage.general:
                app.storage.general["rooms"] = {}
            rooms = app.storage.general["rooms"]
            # Generate a unique room ID (4 digit code)
            room_code = str(random.randint(1000, 9999))
            print("DEBUG: Initial room_code generated:", room_code)
            while room_code in rooms:
                room_code = str(random.randint(1000, 9999))

            # create rooms and give host priorities
            total_time = 60 * study_session_repo.get_next_session_duration(user_id)
            room_id = room_repo.create_room(user_id, room_code, project_name)
            rooms[room_code] = {
                "room_id": room_id,
                "host_id": user_id,
                "participants": {user_id: user.name},
                "status": {user_id: 0},
                "timer_state": "stopped",
                "start_time": None,
                "total_time": total_time,
                "study_session_status": 0,
                "remaining_seconds": total_time,
            }
            app.storage.general["rooms"] = rooms

            study_session_repo.create(
                user_id,
                room_id,
            )

            ui.notify(f"Room {room_code} created")
            ui.navigate.to(f"/room/{room_code}/{user_id}")
        except Exception as e:
            print(e)

        # function for joining a created room

    async def join_room():
        room_code = room_code_input.value
        if not room_code or len(room_code) != 4:
            ui.notify("Please enter a valid 4 digit room code!")
            return
        rooms = app.storage.general.get("rooms", {})

        if room_code not in rooms:
            ui.notify("Room not found!")
            return
        # add user to room participants
        room_data = rooms[room_code]
        room_id = room_repo.get_room_id_by_code(room_code)
        study_session_repo.create(
            user_id,
            room_id,
        )
        room_data["participants"][user_id] = user.name
        room_data["status"][user_id] = 0
        app.storage.general["rooms"] = rooms
        dispatcher.dispatch(
            "room_joined",
            room_code,
            user_id,
            user_name=user.name,
        )

        ui.notify(f"Joined room {room_code}")
        ui.navigate.to(f"/room/{room_code}/{user_id}")

    # creating a new card and labels + buttons
    # with ui.row().classes("mx-auto").style("justify-content: center; align-items: center;").style(card_outline):
    #     with ui.card().classes("mx-auto ").style(card_main_page_style):
    #         ui.label("Timer").classes("text-xl font-bold")
    #         ui.button("Start Timer",on_click=lambda: start_timer(user),icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
    #         ui.button("End Timer",on_click=lambda: stop_timer(user),icon="lock_reset", color=None).classes(custom_button_class).style(custom_button_style)
    user_id = str(user.id)
    with ui.card().classes("mx-auto").style(card_main_page_style):
        ui.label("Join Room").classes("text-xl font-bold")
        room_code_input = ui.input(placeholder="Enter 4 digit room code").style(
            login_form_input
        )
        ui.button("Join Room", on_click=join_room, color=None).classes(
            custom_button_class
        ).style(custom_button_style)
        ui.label("Create Room").classes("text-xl font-bold")
        project_name_input = ui.input(placeholder="What is your room name?").style(
            login_form_input
        )
        ui.button("Create Room", on_click=create_private_room, color=None).classes(
            custom_button_class
        ).style(custom_button_style)

    with ui.header().style(
        "background: linear-gradient(90deg,#5ed5be, #56a6e2); color:white;"
    ):
        ui.label("Navbar").style(
            "font-size:1.3rem; font-weight:bold; margin-right:40px; color:white;"
        )

        ui.link("User Account", f"/user_account/{user_id}").style(navbar_links_style)
        ui.link("Leaderboard", f"/leaderboard/{user_id}").style(navbar_links_style)
        ui.link("Friends", f"/friends_page/{user_id}").style(navbar_links_style)
        # ui.link("Reports", f"/report/{user_id}").style(navbar_links_style)
        ui.link("Weekly Stats", f"/weekly_stats/{user_id}").style(navbar_links_style)
        # ui.button("Log Out", on_click=log_out, color=None).style(navbar_links_style).classes("absolute top-0 right-0 m-4")
        ui.link("Reports", f"/report/{user_id}").style(navbar_links_style)
        ui.button("Log Out", on_click=log_out, color=None).style(
            navbar_links_style
        ).classes("absolute top-0 right-0 m-4")


# creating the new page for the private room
@ui.page("/room/{room_code}/{user_id}")
async def room_page_index(
    room_code: str,
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
    study_session_repo: StudySessionRepository = Depends(get_study_session_repository),
    room_repo: RoomRepository = Depends(get_room_repository),
    weekly_repo: WeeklyStatsRepository = Depends(get_weekly_stats_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)
    rooms = app.storage.general.get("rooms", {})
    timer = None

    def tick():
        nonlocal timer
        try:
            rooms = app.storage.general.get("rooms", {})
            if room_code not in rooms:
                if timer:
                    timer.active = False
                return

            remaining_seconds = rooms[room_code]["remaining_seconds"]
            status = rooms[room_code]["study_session_status"]
            if status == 0:
                return
            if status == 1:
                if remaining_seconds <= 0:
                    if timer:
                        timer.active = False
                    try:
                        ui.notify("Time is up!")
                    except RuntimeError:
                        pass
                    return

                room = rooms[room_code]
                is_host_now = room["host_id"] == str(user.id)
                if not is_host_now:
                    try:
                        show_ui.refresh()
                    except RuntimeError:
                        pass
                    return
                remaining_seconds -= 1
                rooms[room_code]["remaining_seconds"] = remaining_seconds
                try:
                    show_ui.refresh()
                except RuntimeError:
                    pass
        except RuntimeError:
            if timer:
                timer.active = False
        except Exception:
            pass
        return

    state_timer = None

    def state_time():
        try:
            rooms = app.storage.general.get("rooms", {})
            if room_code not in rooms:
                try:
                    ui.notify("Room not found or has been ended.")
                    ui.navigate.to("/")
                except RuntimeError:
                    pass
                return

            host_status = rooms[room_code]["study_session_status"]
            user_status = rooms[room_code]["status"][user_id]
            if host_status == 1 and user_status == 1:
                tick()
        except RuntimeError:
            pass
        except Exception:
            pass

    state_timer = ui.timer(1, state_time, active=True)

    async def start_timer(user):
        try:
            if uuid.UUID(user_id) != user.id:
                ui.notify("You are not the host")
                return

            rooms = app.storage.general.get("rooms", {})
            if room_code not in rooms:
                ui.notify("Room not found or has been ended.")
                ui.navigate.to("/")
                return

            rooms[room_code]["study_session_status"] = 1
            participants = rooms[room_code]["participants"]
            room_id = rooms[room_code]["room_id"]
            for participant_id in participants:
                study_session_repo.update_status(participant_id, room_id, 1)

                rooms[room_code]["status"][participant_id] = 1
            room_repo.update_start_time(user_id, room_id, 1)
            dispatcher.dispatch("timer_started", user_id)
            weekly_repo.increment_session_count(uuid.UUID(user_id), completed=False)
            ui.notify("Start Timer")

        except Exception as e:
            ui.notify(e)

    async def stop_timer(user):
        try:
            rooms = app.storage.general.get("rooms", {})

            if room_code not in rooms:
                ui.notify("Room not found or has been ended.")
                ui.navigate.to("/")
                return

            room = rooms[room_code]
            timer.active = False
            is_host_now = room["host_id"] == str(user.id)
            rooms[room_code]["status"][user_id] = 2
            room_id = rooms[room_code]["room_id"]
            study_session_repo.complete_session(user_id, room_id)

            if is_host_now:
                room["study_session_status"] = 0
                ui.notify("Stopped Timer!")
                if timer is not None:
                    timer.active = False
            else:
                if timer is not None:
                    timer.active = False
                    ui.notify("Stopped Timer!")
                    study_session_repo.complete_session(user_id, room_id)

            remaining_seconds = rooms[room_code]["remaining_seconds"]
            total_seconds = rooms[room_code]["total_time"]
            # In seconds
            study_time = total_seconds - remaining_seconds
            user_repo.increment_minutes(user_id, study_time)

            participants = rooms[room_code]["participants"]  # dict of {user_id: name}

            for participant_id in participants.keys():
                study_session_repo.complete_session(participant_id, room_id)

                # Calculate minutes
                study_minutes = int(study_time / 60)

                # Add minutes to Weekly Stats
                weekly_repo.add_minutes_to_week(
                    uuid.UUID(participant_id), study_minutes
                )

                # Mark completed session
                if remaining_seconds == 0:
                    weekly_repo.mark_session_completed(
                        uuid.UUID(participant_id), completed=True
                    )

        except Exception as e:
            ui.notify(e)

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

        def format_time(seconds: int) -> str:
            m, s = divmod(seconds, 60)
            return f"{m:02d}:{s:02d}"

        timer = ui.timer(1.0, tick, active=False)

        if rooms[room_code]["study_session_status"] == 1:
            timer.active = True  # noqa: F821

    except Exception as e:
        logger.error(f"Error loading room page: {e}")
        ui.notify("An error occurred. Returning to login.")
        ui.navigate.to("/")
        return

    @ui.refreshable
    def show_ui():
        # ui for host primarily
        with ui.card().classes("mx-auto").style(room_card_style):
            ui.label("Study Timer").classes("text-xl font-bold text-center w-full")
            rooms = app.storage.general.get("rooms", {})
            remaining_seconds = rooms[room_code]["remaining_seconds"]
            time_label = ui.label(format_time(remaining_seconds)).classes(
                "text-4xl font-mono text-center my-4 text-center w-full"
            )
            time_label.text = format_time(remaining_seconds)
            with ui.row().classes("items-center justify-center"):
                ui.button("Stop", on_click=lambda: stop_timer(user)).style(
                    room_button_stop
                )
                if is_host:
                    ui.button("Start", on_click=lambda: start_timer(user)).style(
                        room_button_start
                    )
                    ui.label(f"Room Code: {room_code} (Host)").classes(
                        "text-xl font-bold"
                    )
                    ui.label("Study Group:").classes("text-lg font-bold")
            if not is_host:
                ui.label(f"Room Code: {room_code}").classes("text-xl font-bold")
                ui.html("<p>You are a participant in this room.</p>", sanitize=False)
                ui.label("Waiting for the host to start the timer...").classes(
                    "text-lg"
                )
                ui.label("Study Group:").classes("text-lg font-bold")
            for participant in room_data["participants"].values():
                ui.label(f"- {participant}").style(participant_list_style)
            returnpage_design = "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
            with ui.column().classes("gap-2 items-center"):
                ui.button(
                    "Refresh User List", on_click=lambda: show_ui.refresh()
                ).style(refresh_button)
                ui.button(
                    "Exit Room",
                    on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
                    color=None,
                ).classes(returnpage_design).style(exit_button)

    show_ui()


@ui.page("/user_account/{user_id}")
async def manage_user_account_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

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

    with ui.card().classes(
        "mx-auto mt-16 p-8 rounded-2xl shadow-md max-w-md items-center text-center"
    ):
        ui.label(f"{user_name}'s Account Page").classes(
            "text-3xl font-bold mb-6"
        ).style(gotham_font_style)

        ui.image(avatar).classes("w-32 h-32 rounded-full mx-auto mb-6 shadow-sm")

        ui.label("Manage Account").classes("text-2xl font-semibold mb-1").style(
            gotham_font_style
        )
        ui.label("Click a Link Below to Edit Your Account!").classes(
            "text-sm mb-1"
        ).style(gotham_font_style)
        ui.separator().classes("my-1")

        ui.button(
            "Update User",
            on_click=lambda: ui.navigate.to(f"/user_update/{user_id}"),
            color=None,
        ).classes(custom_button_class).style(UpdatePage_custom_button_style)
        ui.button("Delete User", on_click=lambda: delete_user(), color=None).classes(
            custom_button_class
        ).style(UpdatePage_custom_button_style)

        returnpage_design = "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
        with ui.column().classes("gap-2 items-center"):
            ui.button(
                "Back to Main Page",
                on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
                color=None,
            ).classes(returnpage_design).style(gotham_font_style)


@ui.page("/user_update/{user_id}")
async def user_update_index(
    user_id: str,
    request: Request,
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    user = await user_repo.get_by_user_id(user_id)
    token = await token_repo.get_token_by_user_id(user_id)

    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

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

    with ui.card().classes("mx-auto mt-8"):
        with ui.column().classes("items-center text-center"):

            ui.label("Update user").classes("text-xl font-bold").style(
                gotham_font_style
            )
            name = ui.input(label="Name", value=user.name).style(gotham_font_style)
            email = ui.input(label="Email", value=user.email).style(gotham_font_style)
            new_password = ui.input(label="New Password", password=True).style(
                gotham_font_style
            )
            confirm_new_password = ui.input(
                label="Confirm New Password", password=True
            ).style(gotham_font_style)
            ui.button(
                "Update user", on_click=lambda: update_user(), icon=None, color=None
            ).classes(custom_button_class).style(custom_button_style)

    with ui.card().classes("mx-auto mt-8 px-6 py-4 max-w-md"):
        with ui.column().classes("items-center text-center"):
            ui.label("Update avatar").classes("text-xl font-bold").style(
                gotham_font_style
            )
            # i just grabbed emoji from google so people can see exactly what to click
            ui.label(
                "Click the Cloud ☁️ to Upload, and Update User to Confirm!"
            ).classes("text-sm").style(gotham_font_style)

            ui.upload(on_upload=upload_avatar, max_file_size=1_000_000).props(
                "accept=.png,.jpg,.jpeg"
            ).classes("max-w-full")

    returnpage_design = "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
    with ui.column().classes("gap-2 items-center"):
        ui.button(
            "Back to User Account Page",
            on_click=lambda: ui.navigate.to(f"/user_account/{user_id}"),
            color=None,
        ).classes(returnpage_design).style(gotham_font_style)


@ui.page("/leaderboard/{user_id}")
async def leaderboard_page(
    user_id: str,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    """Making leaderboard page that we can connect to, and shows global page"""
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")
    # need this like the start timerm since it has to grab the leaderboard

    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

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
        "text-4xl font-extrabold text-black-300 mt-8 mb-8 mx-auto block"
    ).style(gotham_font_style)

    # big leaderboard box, emojis found online and copied and pasted
    with ui.card().classes(
        "mx-auto w-3/4 bg-[#111827] text-white shadow-2xl p-6 rounded-xl"
    ):
        for user in data:
            rank = user["rank"]
            name = user["name"]
            total_seconds = user["total_seconds"]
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
                ui.label(format_seconds(total_seconds)).classes(
                    "text-gray-200 text-lg font-semibold"
                )

    with ui.card().classes(
        "mx-auto mt-12 p-8 shadow-lg rounded-2xl bg-white max-w-lg overflow-visible"
    ):
        ui.label("🏅 Rank Colours").classes(
            "text-black text-2xl font-bold text-center mb-4"
        ).style(gotham_font_style)

        # line underneath
        ui.separator().classes("my-2")

        # items ranking
        with ui.column().classes("space-y-4 text-center mt-4"):
            ui.label("🥇 Gold = Rank 1").classes("text-black text-xl").style(
                gotham_font_style
            )
            ui.label("🥈 Silver = Rank 2").classes("text-black text-xl").style(
                gotham_font_style
            )
            ui.label("🥉 Bronze = Rank 3").classes("text-black text-xl").style(
                gotham_font_style
            )
            ui.label("⬜ White = Everyone else").classes("text-black text-xl").style(
                gotham_font_style
            )

    returnpage_design = "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
    with ui.column().classes("gap-2 items-center"):
        ui.button(
            "Back to Main Page",
            on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
            color=None,
        ).classes(returnpage_design).style(gotham_font_style)


# --------------------------------------------------------------------------------------------
#  WORK ON ALL OF THIS
@ui.page("/friends_page/{user_id}")
async def friends_page(
    user_id: str,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

    ui.label("Friendship Page").classes(
        "text-4xl font-bold text-black-300 tracking-wide mx-auto mb-8"
    ).style(gotham_font_style)

    try:
        if not verify_authenticated_token(user_id, request, token_repo):
            ui.navigate.to("/")
            return
    except Exception as e:
        print(e)

    with ui.row().classes("w-full justify-center gap-10"):
        # main container for left side
        with ui.column().classes(
            "w-2/5 bg-white shadow-xl rounded-2xl p-8 gap-10 items-center"
        ):

            # with ui.column().classes(
            # "w-1/2 mx-auto bg-white shadow-xl rounded-2xl p-10 gap-10 items-center"
            # ):

            # ADDING FRIENDS BY NAME
            with ui.column().classes("gap-2 items-center"):
                ui.label("Add a Friend (By Name)").classes("text-xl font-bold").style(
                    gotham_font_style
                )
                name_input = ui.input(label="Search user by name").style(
                    gotham_font_style
                )
                name_input.classes("bg-gray-100 rounded-xl px-4 py-2 w-64")

                async def add_friend():
                    search_name = name_input.value.strip()
                    if not search_name:
                        ui.notify("Enter a name")
                        return

                    async with httpx.AsyncClient(base_url=BASE_URL) as client:
                        resp = await client.get(f"/v2/users/by-name/{search_name}")

                    if not resp.is_success:
                        ui.notify("User not found")
                        return

                    data = resp.json()
                    if "user" not in data:
                        ui.notify("User does not exist")
                        return

                    friend_id = data["user"]["id"]

                    token = app.storage.user.get("auth_token")
                    if not token:
                        ui.notify("Missing auth token")
                        return

                    payload = {"token": {"jwt": token}, "request": {"to": friend_id}}

                    async with httpx.AsyncClient(base_url=BASE_URL) as client:
                        req = await client.post(
                            f"/v2/users/{user_id}/friend-requests/", json=payload
                        )
                    if req.is_success:
                        ui.notify("Friend request sent!")
                    else:
                        ui.notify("Failed to send request")

                ui.button("SEARCH", on_click=add_friend).classes("mt-2").style(
                    gotham_font_style
                )

            # DELEETING FRIENDS BY NAME
            with ui.column().classes("gap-2 items-center"):
                ui.label("Delete a Friend (By Name)").classes(
                    "text-xl font-bold"
                ).style(gotham_font_style)
                delete_input = (
                    ui.input("Enter friend's name")
                    .classes("w-64")
                    .style(gotham_font_style)
                )
                delete_input.classes("bg-gray-100 rounded-xl px-4 py-2 w-64")

                async def delete_friend_by_name():
                    friend_name = delete_input.value.strip()
                    if not friend_name:
                        ui.notify("Enter a name first")
                        return

                    token = app.storage.user.get("auth_token")
                    if not token:
                        ui.notify("Missing auth token")
                        return

                    payload = {"jwt": token}

                    async with httpx.AsyncClient(base_url=BASE_URL) as client:
                        resp = await client.request(
                            "DELETE",
                            f"/v2/users/{user_id}/friends/by-name/{friend_name}",
                            json=payload,
                        )

                    if resp.is_success:
                        ui.notify(f"Removed {friend_name} from your friends.")
                        delete_input.value = ""  # Clear input
                        await load_friends()
                    else:
                        ui.notify(f"Could not delete {friend_name}.")

                ui.button("DELETE FRIEND", on_click=delete_friend_by_name).classes(
                    "mt-2"
                ).style(gotham_font_style)

                ui.label("All Done?").classes("text-xl font-bold mt-10").style(
                    gotham_font_style
                )
                returnpage_design = (
                    "bg-teal-500 hover:bg-teal-600 text-white rounded-full"
                )
                with ui.column().classes("gap-2 items-center"):
                    ui.button(
                        "Back to Main Page",
                        on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
                        color=None,
                    ).classes(returnpage_design)

        with ui.column().classes("w-2/5 gap-10"):
            with ui.column().classes(
                "w-full bg-white shadow-xl rounded-2xl p-8 gap-4 items-center"
            ):
                # ACCEPT OR DECLINE FRIENDS
                with ui.column().classes("gap-2 items-center"):
                    ui.label("Friend Requests (Accept/Decline)").classes(
                        "text-xl font-bold"
                    ).style(gotham_font_style)
                    requests_area = ui.column().classes("mt-2")

                    async def load_friend_requests():
                        requests_area.clear()

                        token = app.storage.user.get("auth_token")
                        if not token:
                            ui.notify("Missing auth token")
                            return

                        async with httpx.AsyncClient(base_url=BASE_URL) as client:
                            resp = await client.get(
                                f"/v2/users/{user_id}/friend-requests/",
                                params={"q": "incoming"},
                            )

                        # No requests
                        if resp.status_code == 404:
                            with requests_area:
                                ui.label("No pending requests").classes(
                                    "text-gray-500"
                                ).style(gotham_font_style)
                            return

                        if not resp.is_success:
                            ui.notify("Failed to load friend requests").classes(
                                "text-red-500"
                            )
                            return

                        requests = resp.json().get("friend_requests", [])

                        for req in requests:
                            request_id = req["id"]
                            sender_id = req["from"]
                            # reciever_id = req["to"]

                            # lets return who sent a friend request, since its ids, we need to grab the real name
                            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                                u = await client.get(f"/v2/users/{sender_id}")
                            sender_name = (
                                u.json().get("user", {}).get("name", "Unknown")
                            )

                            with requests_area:
                                with ui.row().classes("items-center gap-4"):
                                    ui.label(f"{sender_name} sent you a request")

                                    async def accept(
                                        id=request_id, sid=sender_id, sname=sender_name
                                    ):
                                        payload = {
                                            "token": {"jwt": token},
                                            "body": {"action": "accept"},
                                        }
                                        async with httpx.AsyncClient(
                                            base_url=BASE_URL
                                        ) as client:
                                            r = await client.put(
                                                f"/v2/users/{user_id}/friend-requests/{sid}",
                                                json=payload,
                                            )
                                        if r.is_success:
                                            ui.notify(f"Accepted {sname}")
                                            await load_friend_requests()
                                            await load_friends()
                                        else:
                                            ui.notify("Error accepting")

                                    async def decline(
                                        rid=request_id, sid=sender_id, sname=sender_name
                                    ):
                                        payload = {
                                            "token": {"jwt": token},
                                            "body": {"action": "reject"},
                                        }
                                        async with httpx.AsyncClient(
                                            base_url=BASE_URL
                                        ) as client:
                                            r = await client.put(
                                                f"/v2/users/{user_id}/friend-requests/{sid}",
                                                json=payload,
                                            )
                                        if r.is_success:
                                            ui.notify(f"Declined {sname}")
                                            await load_friend_requests()
                                            await load_friends()
                                        else:
                                            ui.notify("Error declining")

                                    ui.button(
                                        "Accept", on_click=accept, color=None
                                    ).classes(
                                        "bg-green-500 hover:bg-green-600 text-white"
                                    ).style(
                                        gotham_font_style
                                    )
                                    ui.button(
                                        "Decline", on_click=decline, color=None
                                    ).classes(
                                        "bg-red-500 hover:bg-red-600 text-white"
                                    ).style(
                                        gotham_font_style
                                    )

                    await load_friend_requests()

            with ui.column().classes(
                "w-full bg-white shadow-xl rounded-2xl p-8 items-center gap-4"
            ):
                # RETUBRING THE LIST OF FRIENDS
                # with ui.column().classes("gap-2 items-center"):
                ui.label("Friends List").classes("text-xl font-bold").style(
                    gotham_font_style
                )
                ui.separator().classes("w-full opacity-40")
                friends_area = ui.column().classes("w-2/3 items-center gap-2")

                async def load_friends():
                    friends_area.clear()

                    async with httpx.AsyncClient(base_url=BASE_URL) as client:
                        resp = await client.get(f"/v2/users/{user_id}/friends/")

                    if not resp.is_success:
                        with friends_area:
                            ui.label("Failed to load friends").classes(
                                "text-red-500"
                            ).style(gotham_font_style)
                        return

                    data = resp.json()
                    friends = data.get("friends", [])

                    if not friends:
                        with friends_area:
                            ui.label(
                                "You have no friends yet. Search a name to add a new friend!"
                            ).classes("text-gray-500").style(gotham_font_style)
                        return

                    # List each friend
                    for friend in friends:
                        name = friend.get("name", "Unknown")
                        with friends_area:
                            with ui.row().classes(
                                "bg-teal-50 px-4 py-2 rounded-xl shadow-sm w-2/3 justify-center"
                            ):
                                ui.label(name).classes(
                                    "text-lg text-gray-700 font-medium"
                                ).style(gotham_font_style)

                await load_friends()


@ui.page("/weekly_stats/{user_id}")
async def weekly_stats_page(
    user_id: str,
    request: Request,
    token_repo: TokenRepository = Depends(get_token_repository),
):
    ui.element("div").classes("absolute inset-0 bg-[#e6f7ff] -z-10")

    # Authenticate
    token = await token_repo.get_token_by_user_id(user_id)
    is_token_valid = token_repo.use_token(token, request.client.host, True)
    if is_token_valid is not None:
        ui.notify("Unauthorized user.")
        ui.navigate.to("/")
        return

    with ui.column().classes("w-full items-center justify-center"):
        ui.label("📊 Weekly Study Report").classes("text-3xl font-bold mb-8")

        # where the stats will be shown
        # stats_card = ui.card().classes("p-4")
        # stats_container = ui.column().classes("w-full max-w-4xl")
        main_container = ui.column().classes("w-full max-w-7xl gap-8")

    def time_format(total_minutes: int) -> str:
        hours = total_minutes // 60
        minutes = total_minutes % 60
        return f"{hours}h {minutes}m"

    async def load_weekly_stats():
        try:
            async with httpx.AsyncClient(base_url=BASE_URL) as client:
                # Get Weekly history
                history_resp = await client.get(
                    f"/v2/users/{user_id}/weekly-history?limit=8"
                )

                # Get current week for detailed repo
                report_resp = await client.get(f"/v2/users/{user_id}/weekly-report")

            if history_resp.is_success and report_resp.is_success:
                weeks_data = history_resp.json()["weeks"]
                report_data = report_resp.json()

                # stats_container.clear()
                main_container.clear()

                with main_container:
                    with ui.row().classes("w-full gap-8 items-stretch"):
                        # with ui.card().classes("p-6 mb-4 bg-white shadow-lg"):
                        with ui.card().classes(
                            "p-6 bg-white shadow-lg flex-1 border-l-4 border-blue-500"
                        ):
                            ui.label("📅 Current Week Summary").classes(
                                "text-2xl font-bold mb-4 text-center w-full"
                            )
                            current = report_data["current_week"]

                            # Stats grid
                            with ui.grid(columns=3).classes("gap-6 w-full col-span-2"):
                                # Total Hours
                                with ui.card().classes(
                                    "p-5 bg-gradient-to-br from-blue-50 to-blue-100 rounded-lg text-center"
                                ):
                                    ui.label("⏱️ Total Time").classes(
                                        "text-lg test-gray-600 mb-2"
                                    )
                                    ui.label(
                                        f"{time_format(current['total_minutes'])}"
                                    ).classes("text-3xl font-bold text-blue-600")

                                # Rank
                                with ui.card().classes(
                                    "p-5 bg-gradient-to-br from-green-50 to-green-100 rounded-lg text-center"
                                ):
                                    ui.label("🏆 Rank").classes(
                                        "text-lg test-gray-600 mb-2"
                                    )
                                    ui.label(f"#{current['rank']}").classes(
                                        "text-3xl font-bold text-green-600"
                                    )

                                # Completion Rate
                                with ui.card().classes(
                                    "p-5 bg-gradient-to-br from-purple-50 to-purple-100 rounded-lg "
                                ):
                                    ui.label("Completion Rate").classes(
                                        "text-lg test-gray-600 mb-2"
                                    )
                                    # ui.label("✅ Completion").classes("text-lg text-gray-600 mb-1")
                                    # ui.label("Rate").classes("text-lg text-gray-600 mb-3")
                                    ui.label(f"#{current['completion_rate']}%").classes(
                                        "text-3xl font-bold text-purple-600"
                                    )

                            # Sessions Info
                            ui.label(
                                f"Completed {current['completed_sessions']} of {current['total_sessions']} sessions"
                            ).classes("text-center text-gray-600 mt-4")

                            # Comparison with Previous Week
                            # if report_data["previous_week"]["total_minutes"] > 0:
                        with ui.card().classes(
                            "p-6 bg-white shadow-lg flex-1 flex flex-col"
                        ):
                            ui.label("📈 Week-over-Week Comparison").classes(
                                "text-2xl font-bold mb-4 text-center w-full"
                            )

                            comparison = report_data["comparison"]
                            previous = report_data["previous_week"]

                            # with ui.row().classes("gap-8 mb-4"):
                            #    ui.label(f"Previous Week: {previous['total_hours']}h").classes("text-grey-600")
                            #    ui.label(f"Current Week: {report_data['current_week']['total_hours']}h").classes("text-grey-600")
                            with ui.column().classes(
                                "flex-1 flex items-center justify-center w-full"
                            ):
                                with ui.row().classes(
                                    "gap-6 p-6 bg-gray-50 rounded-lg items-center justify-center w-full"
                                ):
                                    with ui.column().classes("items-center"):
                                        ui.label("Previous Week").classes(
                                            "text-sm text-gray-500 mb-2"
                                        )
                                        ui.label(
                                            f"{time_format(previous['total_minutes'])}"
                                        ).classes("text-5xl font-bold text-gray-600")

                                    ui.label("→").classes(
                                        "text-5xl text-gray-400 self-center"
                                    )

                                    with ui.column().classes("items-center"):
                                        ui.label("Current Week").classes(
                                            "text-sm text-gray-500 mb-2"
                                        )
                                        ui.label(
                                            f"{time_format(current['total_minutes'])}"
                                        ).classes("text-5xl font-bold text-blue-600")

                            if previous["total_minutes"] > 0:
                                # Improvement indicator
                                if comparison["is_improving"]:
                                    icon = "⬆️"
                                    color = "text-green-600"
                                    message = "Great job! You're improving!"
                                else:
                                    icon = "⬇️"
                                    color = "text-red-600"
                                    message = "Keep pushing! You can do better!"

                                ui.label(f"{icon} {message}").classes(
                                    f"text-lg {color} font-semibold"
                                )

                                # with ui.row().classes("gap-8 mt-4"):
                                #    ui.label(
                                #        f"Minutes: {comparison['minutes-difference']:+d} ({comparison['percent_change']:+.1f}%)"
                                #    ).classes("text-gray-700")

                                #    if comparison['rank_change'] is not None:
                                #        rank_text = "improved" if comparison['rank_improved'] else "declined"
                                #        ui.label(f"Rank: {rank_text}").classes("text-gray-700")
                            else:
                                ui.label(
                                    "No previous week data yet. Keep studying to see your progress!"
                                ).classes("text-gray-500 italic")

                    with ui.row().classes("w-full gap-8"):

                        with ui.card().classes("p-6 bg-white shadow-lg flex-1"):
                            ui.label("📈 Study Progress Over Time").classes(
                                "text-xl font-bold mb-4 text-center w-full"
                            )

                            if len(weeks_data) > 1:
                                # Create plot data
                                dates = [
                                    w["week_start"][:10] for w in reversed(weeks_data)
                                ]
                                hours = [w["total_hours"] for w in reversed(weeks_data)]

                                # Create plot
                                fig = go.Figure()
                                fig.add_trace(
                                    go.Bar(
                                        x=dates,
                                        y=hours,
                                        name="Study Hours",
                                        marker=dict(color="#3b82f6", opacity=0.8),
                                        text=hours,
                                        textposition="outside",
                                    )
                                )

                                fig.update_layout(
                                    # title="Study Progress Over Time",
                                    xaxis_title="Weeks",
                                    yaxis_title="Hours Studied",
                                    height=400,
                                    margin=dict(l=50, r=50, t=30, b=50),
                                    hovermode="x unified",
                                    showlegend=False,
                                    plot_bgcolor="rgba(0,0,0,0)",
                                    paper_bgcolor="rgba(0,0,0,0)",
                                )
                                fig.update_xaxes(showgrid=False)
                                fig.update_yaxes(
                                    showgrid=True, gridwidth=1, gridcolor="lightgray"
                                )
                                ui.plotly(fig).classes("w-full")
                            else:
                                ui.label(
                                    "Need more weeks of data to display chart"
                                ).classes("text-center text-gray-500 py-16")

                        # Weekly History Table
                        with ui.card().classes("p-8 bg-white shadow-lg flex-1"):
                            ui.label("📊 Weekly History").classes(
                                "text-2xl font-bold mb-4"
                            )

                            if weeks_data:
                                # Table headers
                                columns = [
                                    {
                                        "name": "week",
                                        "label": "Week",
                                        "field": "week",
                                        "align": "left",
                                    },
                                    {
                                        "name": "hours",
                                        "label": "Time",
                                        "field": "hours",
                                        "align": "center",
                                    },
                                    {
                                        "name": "sessions",
                                        "label": "Sessions",
                                        "field": "sessions",
                                        "align": "center",
                                    },
                                    {
                                        "name": "completion",
                                        "label": "Completion",
                                        "field": "completion",
                                        "align": "center",
                                    },
                                    {
                                        "name": "rank",
                                        "label": "Rank",
                                        "field": "rank",
                                        "align": "center",
                                    },
                                ]

                                # Format data for table
                                rows = []
                                for week in weeks_data:
                                    rows.append(
                                        {
                                            "week": f"{week['week_start'][:10]} to {week['week_end'][:10]}",
                                            "hours": f"{time_format(week['total_minutes'])}",
                                            "sessions": f"{week['completed_sessions']}/{week['total_sessions']}",
                                            "completion": f"{week['completion_rate']}%",
                                            "rank": (
                                                f"#{week['rank']}"
                                                if week["rank"]
                                                else "N/A"
                                            ),
                                        }
                                    )

                                ui.table(columns=columns, rows=rows).classes("w-full")
                            else:
                                ui.label("No weekly data available yet.").classes(
                                    "text-gray-500"
                                )
            else:
                ui.notify("Failed to load weekly stats", type="negative")
        except Exception as e:
            ui.notify(f"Error: {str(e)}", type="negative")

    with ui.row().classes("gap-4 mt-8 items-center"):
        ui.button("🔄 Refresh Stats", on_click=load_weekly_stats).classes("bg-blue-500")
        ui.button(
            "⬅️ Back to Dashboard",
            on_click=lambda: ui.navigate.to(f"/user_main/{user_id}"),
        ).classes("bg-grey-500")

    await load_weekly_stats()
