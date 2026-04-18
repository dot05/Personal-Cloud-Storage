import os
import shutil
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Request, Form, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from passlib.context import CryptContext

# ---------------- APP SETUP ----------------

app = FastAPI()

app.add_middleware(
    SessionMiddleware,
    secret_key="change-this-secret-key"
)

BASE_DIR = "/cloud/files"

# Fail fast if /cloud is not mounted
if not os.path.ismount("/cloud"):
    raise RuntimeError("/cloud is not mounted. Refusing to start.")

os.makedirs(BASE_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---------------- AUTH SETUP ----------------

pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)

USERNAME = "admin"

# Pre-generated hash for password: password123
HASHED_PASSWORD = (
    '$pbkdf2-sha256$29000$D8FYy7n3njOmdI4RojTmnA$ORBxXnRwc0oaooNHSMMO1kSaHqTIg3yiHp/7e912Txw'

)

def is_logged_in(request: Request) -> bool:
    return bool(request.session.get("user"))

# ---------------- AUTH ROUTES ----------------

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        "login.html",
        {"request": request}
    )

@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    if username == USERNAME and pwd_context.verify(password, HASHED_PASSWORD):
        request.session["user"] = username
        return RedirectResponse(
            "/",
            status_code=status.HTTP_302_FOUND
        )

    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": "Invalid credentials"},
        status_code=status.HTTP_401_UNAUTHORIZED
    )

@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(
        "/login",
        status_code=status.HTTP_302_FOUND
    )

# ---------------- PROTECTED ROUTES ----------------

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if not is_logged_in(request):
        return RedirectResponse(
            "/login",
            status_code=status.HTTP_302_FOUND
        )

    files = sorted(os.listdir(BASE_DIR))
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "files": files}
    )

@app.post("/upload")
def upload_file(
    request: Request,
    file: UploadFile = File(...)
):
    if not is_logged_in(request):
        return RedirectResponse(
            "/login",
            status_code=status.HTTP_302_FOUND
        )

    safe_name = Path(file.filename).name
    save_path = os.path.join(BASE_DIR, safe_name)

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return RedirectResponse(
        "/",
        status_code=status.HTTP_303_SEE_OTHER
    )

@app.get("/download/{filename}")
def download_file(
    request: Request,
    filename: str
):
    if not is_logged_in(request):
        return RedirectResponse(
            "/login",
            status_code=status.HTTP_302_FOUND
        )

    safe_name = Path(filename).name
    file_path = os.path.join(BASE_DIR, safe_name)

    if not os.path.exists(file_path):
        return {"error": "File not found"}

    return FileResponse(
        file_path,
        filename=safe_name
    )
