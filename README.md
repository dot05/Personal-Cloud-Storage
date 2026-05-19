# Storage API

A simple file storage server built with FastAPI. It lets you upload, list, and download files through a browser. Access is protected by a login page.

---

## What it does

- Serves a web UI at `/` where you can see your uploaded files
- Lets you upload files from the browser
- Lets you download files by clicking them
- All routes are behind a login — unauthenticated requests are redirected to `/login`
- Files are stored on disk at `/cloud/files`
- The server refuses to start if `/cloud` is not mounted — this is intentional to prevent storing files in the wrong place

---

## How auth works

- Single hardcoded user: `admin`
- Password is stored as a PBKDF2-SHA256 hash in `main.py`
- On login, the password is verified against the hash using `passlib`
- A session cookie is set on success using Starlette's `SessionMiddleware`
- The cookie is signed with a secret key defined in `main.py`

Default credentials: `admin` / `password123`

---

## File handling

- Uploaded files are saved to `/cloud/files/`
- The filename is sanitized using `Path(filename).name` before saving — this strips any directory components to prevent path traversal (e.g. `../../etc/passwd` becomes `passwd`)
- Download serves the file directly using FastAPI's `FileResponse`

---

## Project files

```
storage_api/
├── main.py            # All app logic — routes, auth, file upload/download
├── Dockerfile         # Builds the container image, runs on port 80
├── deployment.yaml    # Kubernetes Deployment + NodePort Service
├── requirements.txt   # Python dependencies
├── static/            # CSS/JS served at /static
└── templates/         # HTML pages (login.html, index.html)
```

---

## Running locally

```bash
# Install dependencies
pip install -r requirements.txt

# Create the storage directory
sudo mkdir -p /cloud/files

# Run the server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Open http://localhost:8000 in your browser.

---

## Running with Docker

```bash
# Build the image
docker build -t cloud-storage:v1 .

# Run — /cloud must be mounted or the server will refuse to start
docker run -p 8080:80 -v $(pwd)/data:/cloud cloud-storage:v1
```

Open http://localhost:8080 in your browser.

---

## Kubernetes

The `deployment.yaml` defines:

- A `Deployment` running 1 pod with image `492851/cloud-storage:v1`
- A `hostPath` volume that mounts the node's `/cloud` directory into the container at `/cloud`
- A `NodePort` Service that exposes the app on port `30008` on every node

```bash
kubectl apply -f deployment.yaml
kubectl get pods -l app=cloud-storage
```

Access at `http://<node-ip>:30008`.

Note: `hostPath` binds storage to a single node. If the pod moves to another node, it won't see the same files.

---

## Routes

| Method | Path | Auth required | What it does |
|--------|------|:---:|---|
| GET | `/` | Yes | Lists uploaded files |
| GET | `/login` | No | Login page |
| POST | `/login` | No | Verifies credentials, sets session |
| GET | `/logout` | Yes | Clears session, redirects to login |
| POST | `/upload` | Yes | Saves uploaded file to `/cloud/files` |
| GET | `/download/{filename}` | Yes | Serves file for download |

---

## Changing the password

```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
print(pwd_context.hash("your-new-password"))
```

Paste the output into `HASHED_PASSWORD` in `main.py`.

---

## Dependencies

| Package | Version |
|---------|---------|
| fastapi | 0.128.0 |
| uvicorn | 0.40.0 |
| jinja2 | 3.1.6 |
| python-multipart | 0.0.22 |
| passlib | 1.7.4 |
| itsdangerous | 2.2.0 |
| starlette | 0.50.0 |
