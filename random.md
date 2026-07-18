./.tools/bin/uv sync --all-groups --python 3.12

./.tools/bin/uv run --python 3.12 uvicorn app.main:app --reload