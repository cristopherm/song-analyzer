# Plano Técnico: Audio Analyzer API

## Decisões

- Python 3.11+; gerenciamento de dependências por `uv` e `pyproject.toml`.
- FastAPI, Uvicorn, Pydantic v2/Pydantic Settings, HTTPX, Librosa,
  Pedalboard e SoundFile.
- O resultado de transposição será devolvido diretamente como MP3, não como
  URL temporária.
- A tonalidade será calculada a partir de chroma CQT e perfis
  Krumhansl–Schmuckler, escolhendo entre as 24 combinações maior/menor.
- A progressão de acordes será estimada a partir do sinal harmônico, chroma CQT
  ou CENS e templates de tríades maiores/menores, com decodificação Viterbi para
  reduzir transições espúrias. O rótulo `N` representa ausência de acorde.
- URLs HTTP(S) serão aceitas sem filtros de rede/SSRF extras no v1.

## Organização proposta

```text
app/
  main.py
  core/{config.py,security.py,exceptions.py}
  api/{health.py,analyze.py,transpose.py}
  schemas/{analyze.py,transpose.py}
  services/{audio_loader.py,analysis.py,transform.py}
tests/
  fixtures/
```

## Fluxo de processamento

1. A dependency de segurança compara o token Bearer com `API_TOKEN`.
2. O carregador valida a URL, baixa em streaming por HTTPX, impõe timeout e
   tamanho máximo, confere `Content-Type` e cria arquivo temporário.
3. `/analyze` carrega com Librosa e devolve BPM, key e duração; calcula os
   segmentos de acordes somente quando `include_chords` for `true`.
4. `/transpose` carrega com taxa de amostragem original, aplica `PitchShift`
   do Pedalboard, gera WAV temporário e o codifica como MP3 para a resposta.
5. Exceções de domínio são convertidas em respostas JSON padronizadas.

## Configuração de ambiente

| Variável | Obrigatória | Padrão |
| --- | --- | --- |
| `API_TOKEN` | sim | — |
| `MAX_AUDIO_SIZE_BYTES` | não | `20971520` |
| `AUDIO_DOWNLOAD_TIMEOUT_SECONDS` | não | `15` |

## Estratégia de teste

- Usar mocks de HTTPX e dos serviços para testar contratos HTTP e erros sem
  acesso de rede.
- Versionar uma fixture WAV curta e sintética para testes reais de análise e
  transposição; evitar dependência de fontes externas.
- Para acordes, usar fixture com progressão conhecida e validar rótulos e
  fronteiras temporais dentro de uma tolerância; cobrir consolidação de
  segmentos adjacentes e o caso sem acorde.
- Para pitch shift, medir a frequência dominante dentro de tolerância em vez de
  comparar bytes de áudio.
