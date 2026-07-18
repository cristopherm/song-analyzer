# Audio Analyzer API

API stateless em FastAPI para analisar BPM, tonalidade e duração de arquivos de
áudio remotos ou vídeos do YouTube e para transpor seu pitch.

## Requisitos

- Python 3.11 ou superior
- [uv](https://docs.astral.sh/uv/)
- `ffmpeg` disponível no sistema, para a conversão de áudio MP3

## Instalação e execução

```bash
./.tools/bin/uv sync --all-groups --python 3.12
cp .env.example .env
# Edite API_TOKEN no .env
./.tools/bin/uv run --python 3.12 uvicorn app.main:app --reload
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

curl -X POST http://127.0.0.1:8000/analyze \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"audio_url":"https://www.youtube.com/watch?v=VIDEO_ID","include_chords":true}'

curl -X POST http://127.0.0.1:8000/transpose \
  -H 'Authorization: Bearer SEU_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"audio_url":"https://example.com/song.mp3","semitones":2}' \
  --output transposed.mp3
```

`/analyze` retorna BPM, tonalidade estimada e duração. Para incluir acordes
estimados com seus intervalos temporais, envie `"include_chords": true`; essa
análise adicional fica desativada por padrão e, caso contrário, `chords` vem
como lista vazia. `/transpose` retorna um MP3 diretamente. `audio_url` aceita
uma URL direta de áudio ou uma URL do YouTube; URLs diretas continuam sendo
validadas pelo `Content-Type`. As rotas
protegidas usam `Authorization: Bearer <API_TOKEN>`.

Para URLs do YouTube, o áudio temporário é convertido para MP3 a 192 kbps antes
da análise ou transposição. A resposta de `/transpose` também é MP3 a 192 kbps.

## Limites

Por padrão, downloads têm limite de 20 MB e timeout de 15 segundos. Altere
`MAX_AUDIO_SIZE_BYTES` e `AUDIO_DOWNLOAD_TIMEOUT_SECONDS` no `.env` se
necessário. A versão inicial aceita qualquer URL HTTP(S) alcançável pelo
servidor; ela não aplica filtros de rede/SSRF.

## Testes

```bash
./.tools/bin/uv run --python 3.12 pytest
```
