import random
from fastapi import Depends
from nicegui import ui
from pydantic import parse_obj_as
from contextlib import contextmanager
import logging
import copy


from pydantic import BaseModel, EmailStr

from user_service.models.user import UserRepository, UserOut, get_user_repository


logger = logging.getLogger("uvicorn.error")
admin_password = "1234"


@ui.refreshable
async def user_list(user_repo: UserRepository) -> None:

    user_models = await user_repo.get_all()
    users = []
    for model in user_models:
        users.append(UserOut.from_db_model(model).model_dump())

    ui.label("All Users")

    """selected = []"""

    async def show_admin_password_dialog():
        # test popup
        with ui.dialog() as dialog, ui.card():
            password = ui.input("Password: ")
            ui.button("Close", on_click=dialog.close)
        result = await dialog
        dialog.open
        ui.button("Open a dialog", on_click=dialog.open)

    async def delete():
        global selected
        await show_admin_password_dialog()
        # ui.run()

        for user in selected:
            result = await user_repo.delete(user["id"])
            if result.rowcount > 0:
                ui.notify(f"Deleted user '{user['id']}'")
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

    columns = [
        {
            "name": "id",
            "label": "Id",
            "field": "id",
            "required": True,
            "align": "left",
        },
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
    ]
    table = ui.table(
        columns=columns, rows=users, row_key="id", on_select=toggle_delete_button
    )
    table.set_selection("multiple")


@ui.page("/")
async def index(user_repo: UserRepository = Depends(get_user_repository)):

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
        await user_list(user_repo)
