# Especificação Funcional: Audio Analyzer API

**Feature branch sugerida**: `001-audio-analyzer-api`  
**Status**: pronta para implementação

## Objetivo

Disponibilizar uma API REST stateless para analisar uma faixa musical a partir
de uma URL e para gerar uma versão transposta dessa faixa.

## Requisitos funcionais

### Autenticação

- `GET /health`, `/docs`, `/redoc` e `/openapi.json` são públicos.
- Todas as demais rotas exigem o header `Authorization: Bearer <API_TOKEN>`.
- Token ausente, esquema diferente de Bearer ou token incorreto retorna `401`
  e corpo `{"detail": "..."}`.

### `GET /health`

- Retorna `200` com `{"status": "ok"}`.
- Não inicia download nem processamento de áudio.

### `POST /analyze`

Recebe:

```json
{"audio_url": "https://example.com/song.mp3"}
```

- Baixa o recurso, verifica que o `Content-Type` é `audio/*` e que o conteúdo
  não ultrapassa o limite configurado.
- Carrega o áudio, calcula BPM, duração em segundos e uma estimativa de
  tonalidade maior/menor.
- Retorna `200`:

```json
{"bpm": 128.0, "key": "A minor", "duration_seconds": 214.5}
```

- `bpm` e `duration_seconds` são números finitos positivos; `key` usa uma nota
  cromática seguida de `major` ou `minor`.
- A tonalidade é uma estimativa algorítmica, não uma garantia de classificação
  perfeita para qualquer gravação.

### `POST /transpose`

Recebe:

```json
{"audio_url": "https://example.com/song.mp3", "semitones": 2}
```

- Executa as mesmas verificações de download do endpoint de análise.
- `semitones` é inteiro inclusivo entre `-24` e `24`.
- Mantém a taxa de amostragem original durante o processamento e aplica o
  deslocamento de pitch solicitado.
- Retorna `200` como binário MP3, com `Content-Type: audio/mpeg` e
  `Content-Disposition` sugerindo `transposed.mp3` como nome de arquivo.

## Requisitos não funcionais

- A URL precisa ter esquema HTTP ou HTTPS e host válido.
- O limite padrão de download é 20 MB e o timeout padrão é 15 segundos; ambos
  podem ser configurados pelo ambiente.
- Arquivos temporários usados na conversão devem ser removidos ao fim da
  resposta, inclusive em falhas.
- Nenhum arquivo de entrada, resultado ou metadado é persistido após a
  requisição.

## Respostas de erro

| Status | Situação |
| --- | --- |
| 400 | URL inválida, resposta remota não é áudio, áudio ilegível ou falha de processamento conhecida |
| 401 | Credencial Bearer ausente ou inválida |
| 413 | Download acima do limite configurado |
| 422 | Corpo JSON ausente/inválido ou `semitones` fora do intervalo |
| 500 | Falha inesperada, sem detalhes internos no corpo |

Todos os erros usam JSON com a chave `detail`.

## Documentação da API

- As duas rotas devem incluir `summary`, `description`, schemas Pydantic com
  descrições de campos, exemplos de request/response e os códigos de erro
  documentados no OpenAPI.
- O esquema deve declarar a autenticação HTTP Bearer para as operações
  protegidas.

## Fora de escopo

- Upload de arquivos, banco de dados, resultados temporários por URL, filas ou
  jobs assíncronos.
- Separação de stems, time-stretch, normalização, análise estrutural e cache.
- OAuth, JWT por usuário ou múltiplas API keys.

## Critérios de aceite

1. A aplicação inicia com `uvicorn app.main:app` e expõe `/docs`.
2. Requisições protegidas sem token recebem `401`.
3. Um áudio de fixture conhecido produz BPM, tonalidade e duração esperados em
   uma tolerância documentada pelos testes.
4. A transposição devolve MP3 válido com duração aproximada à entrada e
   frequência dominante alterada pelos semitons solicitados.
5. Os fluxos de sucesso e erro são cobertos por `pytest`.
