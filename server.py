"""Run with python server.py. This single-user tool only binds to loopback."""
import subprocess
import tempfile
from pathlib import Path
from threading import Lock

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from audio import enhance

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1'])
ROOT = Path(__file__).resolve().parent
MAX_BYTES = 64 * 1024 * 1024
worker = Lock()


@app.get('/')
def index():
    return FileResponse(ROOT / 'index.html')


@app.get('/{name}')
def asset(name: str):
    if name not in {'app.js', 'styles.css', 'icon.svg'}:
        raise HTTPException(404)
    return FileResponse(ROOT / name)


@app.post('/enhance')
async def process(request: Request, preset: str, output: str):
    from starlette.concurrency import run_in_threadpool

    if (request.headers.get('origin') != 'http://127.0.0.1:8050'
            or request.headers.get('content-type') != 'application/octet-stream'):
        raise HTTPException(403, 'Use the local ClearVox interface.')
    if not worker.acquire(blocking=False):
        raise HTTPException(409, 'Another clip is being processed.')
    try:
        with tempfile.TemporaryDirectory(prefix='clearvox-') as folder:
            source = Path(folder) / 'input'
            with source.open('wb') as target:
                async for block in request.stream():
                    if target.tell() + len(block) > MAX_BYTES:
                        raise HTTPException(413, 'Choose a file under 64 MiB.')
                    target.write(block)
            try:
                result = await run_in_threadpool(enhance, source, preset, output)
                mime = 'video/mp4' if output == 'video' else 'audio/mpeg'
                return Response(result.read_bytes(), media_type=mime, headers={'Cache-Control':'no-store'})
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
            except FileNotFoundError:
                raise HTTPException(503, 'Install FFmpeg and FFprobe, then restart.') from None
            except subprocess.TimeoutExpired:
                raise HTTPException(408, 'Processing timed out.') from None
            except subprocess.CalledProcessError:
                raise HTTPException(422, 'Unsupported media. Try an H.264 MP4 with audio or select Audio.') from None
    finally:
        worker.release()


if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8050)
