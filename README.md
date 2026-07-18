# Audio Analyzer API

API stateless em FastAPI para analisar BPM, tonalidade e duração de arquivos de
áudio remotos e para transpor seu pitch.

## Requisitos

- Python 3.11 ou superior
- [uv](https://docs.astral.sh/uv/)

## Instalação e execução

```bash
uv python install 3.12
uv sync --all-groups --python 3.12
cp .env.example .env
# Edite API_TOKEN no .env
uv run --python 3.12 uvicorn app.main:app --reload
```

O Swagger está em `http://127.0.0.1:8000/docs` e o ReDoc em
`http://127.0.0.1:8000/redoc`.

## Uso

```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/analyze \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"audio_url":"https://example.com/song.mp3"}'

curl -X POST http://127.0.0.1:8000/transpose \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"audio_url":"https://example.com/song.mp3","semitones":2}' \
  --output transposed.wav
```

`/analyze` retorna BPM, tonalidade estimada e duração. `/transpose` retorna um
WAV diretamente. As rotas protegidas usam `Authorization: Bearer <API_TOKEN>`.

## Limites

Por padrão, downloads têm limite de 20 MB e timeout de 15 segundos. Altere
`MAX_AUDIO_SIZE_BYTES` e `AUDIO_DOWNLOAD_TIMEOUT_SECONDS` no `.env` se
necessário. A versão inicial aceita qualquer URL HTTP(S) alcançável pelo
servidor; ela não aplica filtros de rede/SSRF.

## Testes

```bash
uv run --python 3.12 pytest
```
