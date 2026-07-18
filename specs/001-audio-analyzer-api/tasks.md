# Tarefas de Implementação: Audio Analyzer API

## Fundação

- [ ] Criar `pyproject.toml`, lockfile do uv, `.env.example` e estrutura de
  pacotes.
- [ ] Implementar settings, validação de ambiente e dependency Bearer.
- [ ] Criar aplicação FastAPI, handler de exceções e `/health`.

## Download e análise

- [ ] Implementar exceções de domínio e carregador HTTPX com streaming,
  content type, timeout, limite de tamanho e limpeza de temporários.
- [ ] Implementar análise de BPM, duração e tonalidade por chroma CQT/
  Krumhansl–Schmuckler.
- [ ] Criar schemas e `POST /analyze` com documentação OpenAPI.

## Transformação

- [ ] Implementar validação de semitons, transposição Pedalboard e escrita WAV.
- [ ] Criar schema e `POST /transpose` com resposta binária e limpeza segura.

## Qualidade e entrega

- [ ] Criar fixture WAV e testes de autenticação, validação, download, análise
  e transposição.
- [ ] Verificar o schema em `/openapi.json` e a renderização em `/docs`.
- [ ] Escrever README com setup uv, ambiente, execução e exemplos curl.
