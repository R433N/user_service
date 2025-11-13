import uuid
from fastapi import Depends, Request

# import requests
from nicegui import ui
import logging
import random
import os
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
    async def show_admin_password_dialog():
        with ui.dialog() as dialog, ui.card():
            # put a value into the variable
            password = ui.input(
                label="Password", password=True, placeholder="password: "
            )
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
                user_list.refresh()
            else:
                ui.notify(f"Unable to delete user `{user['id']}'")
            # have to refresh to see updates???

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


@ui.page("/admin")
async def index(
    user_repo: UserRepository = Depends(get_user_repository),
    token_repo: TokenRepository = Depends(get_token_repository),
):
    async def create() -> None:
        await user_repo.create(
            name=name.value,
            email=email.value,
            password=password.value,
        )
        name.value = ""
        email.value = ""
        password.value = ""
        user_list.refresh()

    with ui.column().classes("mx-auto"):
        # tailwind
        with ui.row().classes("w-full items-center px-4"):
            name = ui.input(label="Name")
            email = ui.input(label="Email")
            password = ui.input(label="Password", password=True)
            ui.button(on_click=create, icon="add")
        await user_list(user_repo, token_repo)


@ui.page("/")
async def log_in_default(
    user_repo: UserRepository = Depends(get_user_repository),
):
    async def log_in() -> None:
        try:
            if not email.value or not password.value:
                ui.notify("Empty email or password")
                return
            result = await user_repo.log_in(email=email.value, password=password.value)
            if result == False:
                ui.notify("Invalid password")
                return
            ui.notify("signed in")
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


@ui.page("/create_account")
async def create_user_index(
    user_repo: UserRepository = Depends(get_user_repository),
):
    async def create() -> None:
        user = await user_repo.create(
            name=name.value,
            email=email.value,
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
):
    user = await user_repo.get_by_user_id(user_id)

    async def reset_password(user):
        try:
            # is_answer_valide = await user_repo.verify_security_answer(
            #     user.id, security_answer.value
            # )

            if str(user.id) != user_id or user.security_answer != security_answer.value:
                ui.notify("Wrong security answer")
                return
            ui.notify("Success")
            return
            # payload = {
            #     "token": {"jwt": ""},
            #     "update_in": {
            #         "name": verified_user.name,
            #         "email": verified_user.email,
            #         "tier": verified_user.tier,
            #         "password": "",
            #         "new_password": new_password.value,
            #     },
            # }
            # async with httpx.AsyncClient(base_url=BASE_URL) as client:
            #     resp = await client.put(f"/v2/users/{verified_user.id}", json=payload)

            # if resp.is_success:
            #     ui.notify("Success")
            # else:
            #     ui.notify("Fail")

        except Exception as e:
            ui.notify(f"Error: {e}")
            return  # {f"Error: {e}"}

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
