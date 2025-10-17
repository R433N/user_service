from fastapi import Depends
from nicegui import ui
from pydantic import parse_obj_as
from contextlib import contextmanager
from pathlib import Path
from PIL import Image

import io, logging, os, requests
from dotenv import load_dotenv
from user_service.models.user import UserRepository, UserOut, get_user_repository
from user_service.avatar import save_avatar

logger = logging.getLogger("uvicorn.error")


@ui.refreshable
async def user_list(user_repo: UserRepository) -> None:
    user_models = await user_repo.get_all()
    users = []
    for model in user_models:
        #users.append(UserOut.from_db_model(model).model_dump())
        u = UserOut.from_db_model(model).model_dump()
        u["avatar"] = f"/users/{u['id']}/avatar"
        users.append(u)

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

    # Add id and email columns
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
        {
            "name": "avatar",
            "label": "Profile Picture",
            "field": "avatar",
            "align": "left",
        },
    ]
    table = ui.table(
        columns=columns, rows=users, row_key="id", on_select=toggle_delete_button
    )
    table.set_selection("multiple")

    table.add_slot('body-cell-avatar', '''
    <q-td :props="props">
        <img :src="props.row.avatar" class="w-16 h-16 rounded-full" />
    </q-td>
''')        
     

@ui.page("/")
async def index(user_repo: UserRepository = Depends(get_user_repository)):
    uploaded_file = {"content": None, "name": None, "type": None}

    async def create() -> None:
        new_user = await user_repo.create(
            name=name.value,
            email=email.value,
            password=password.value,
        )

        if uploaded_file["content"]:
             try:
                save_avatar(str(new_user.id), uploaded_file["content"])
                ui.notify("User and avatar created successfully!")    
                    
             except Exception as e:
                ui.notify(f"Avatar upload error: {str(e)}")
                logger.error(f"Avatar upload error: {str(e)}")

        else:
            ui.notify("User created without avatar")

        name.value = ""
        email.value = ""
        password.value = ""
        uploaded_file["content"] = None
        uploaded_file["name"] = None
        uploaded_file["type"] = None
        avatar_upload.reset()
        user_list.refresh()

    async def handle_upload(e):
        file = e.file
        
        uploaded_file["name"] = file.name
        uploaded_file["type"] = getattr(file, 'type', 'image/png')
        uploaded_file["content"] = await file.read()
        ui.notify(f"Selected file: {file.name}")
    

    with ui.column().classes("mx-auto"):
        # tailwind
        with ui.row().classes("w-full items-center px-4"):
            name = ui.input(label="Name")
            email = ui.input(label="Email")
            password = ui.input(label="Password", password=True)
            avatar_upload = ui.upload(on_upload=handle_upload, label="Upload Profile Picture", auto_upload=True).props('accept="image/*"')
            ui.button(on_click=create, icon="add")
        await user_list(user_repo)