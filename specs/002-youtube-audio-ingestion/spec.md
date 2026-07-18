# Especificação Funcional: Ingestão de Áudio do YouTube

**Feature branch sugerida**: `002-youtube-audio-ingestion`  
**Status**: implementada

## Objetivo

Permitir que os endpoints de análise e transposição recebam URLs de vídeos do
YouTube. Quando a URL for reconhecida como YouTube, a API deve obter somente o
áudio com a biblioteca `yt-dlp` e reutilizar o mesmo processamento já aplicado
a arquivos de áudio remotos. URLs diretas de áudio em outros sites continuam
compatíveis com o download HTTP existente.

## Requisitos funcionais

### Seleção da origem

- `POST /analyze` e `POST /transpose` mantêm o campo obrigatório
  `audio_url` e seus contratos de resposta atuais.
- A aplicação deve validar que `audio_url` é uma URL HTTP(S) com host válido
  antes de iniciar qualquer download.
- Devem ser reconhecidos como YouTube, sem diferenciação de maiúsculas e
  minúsculas, os hosts `youtube.com`, qualquer subdomínio de `youtube.com`,
  `youtu.be` e qualquer subdomínio de `youtu.be`.
- Para URLs reconhecidas como YouTube, a aplicação deve usar a API Python do
  `yt-dlp`; não deve tentar baixar a página de vídeo diretamente com HTTPX.
- Para URLs que não são do YouTube, a aplicação mantém o download HTTP atual e
  exige `Content-Type: audio/*`. Isso preserva o suporte existente a URLs
  diretas de áudio hospedadas em outros sites.
- Uma página de vídeo de um provedor diferente do YouTube não faz parte desta
  fase; se não expuser conteúdo `audio/*`, retorna o erro de URL/áudio inválido
  já definido pela API. O adaptador de `yt-dlp` deve permanecer isolado para
  permitir adicionar provedores compatíveis em fase futura.

### Download pelo YouTube

- O adaptador de `yt-dlp` deve solicitar o melhor stream de áudio disponível e
  converter ou extrair o resultado para um formato que os serviços de análise e
  transposição consigam decodificar.
- Cada URL representa um único vídeo. Playlists, mixes e resultados de busca
  não podem causar download de mais de um item.
- O arquivo baixado deve ser criado em diretório temporário, ter um nome não
  controlado pela URL e ser retornado como `Path` para o chamador.
- O tamanho final do arquivo deve respeitar `MAX_AUDIO_SIZE_BYTES`. Sempre que
  o provedor informar tamanho antecipadamente, o download deve ser recusado
  antes de começar se exceder o limite; o tamanho no disco deve ser conferido
  também após a conclusão.
- O timeout configurado por `AUDIO_DOWNLOAD_TIMEOUT_SECONDS` deve ser aplicado
  às conexões do `yt-dlp`. Falhas de rede, indisponibilidade do vídeo, conteúdo
  privado/restrito ou formato de áudio indisponível não expõem detalhes do
  provedor ao cliente.
- Não são persistidos vídeo, áudio, metadados ou cookies após o fim da
  requisição. Arquivos parciais e temporários devem ser removidos também em
  erro ou cancelamento.
- A funcionalidade não deve configurar cookies, credenciais, login ou bypass de
  restrições do provedor.

### `POST /analyze`

Recebe os mesmos dados:

```json
{"audio_url": "https://www.youtube.com/watch?v=example", "include_chords": true}
```

- Para URL do YouTube, obtém o áudio conforme esta especificação e calcula BPM,
  duração e tonalidade pelo fluxo existente. Segmentos de acordes só são
  calculados quando `include_chords` for `true`; o padrão é `false`.
- Em sucesso, retorna `200` com o mesmo schema:

```json
{
  "bpm": 128.0,
  "key": "A minor",
  "duration_seconds": 214.5,
  "chords": [
    {"chord": "A minor", "start_seconds": 0.0, "end_seconds": 2.3}
  ]
}
```

### `POST /transpose`

Recebe os mesmos dados:

```json
{"audio_url": "https://youtu.be/example", "semitones": 2}
```

- Para URL do YouTube, obtém o áudio conforme esta especificação, aplica a
  transposição existente e devolve MP3 com `Content-Type: audio/mpeg` e
  `Content-Disposition` para `transposed.mp3`.
- `semitones` continua sendo inteiro entre `-24` e `24`, inclusive.

## Respostas de erro

| Status | Situação |
| --- | --- |
| 400 | URL inválida, URL do YouTube que não pôde fornecer áudio, recurso não-YouTube sem `Content-Type` de áudio, áudio ilegível ou falha conhecida de processamento |
| 401 | Credencial Bearer ausente ou inválida |
| 413 | Arquivo de áudio direto ou obtido do YouTube acima do limite configurado |
| 422 | Corpo JSON ausente/inválido ou `semitones` fora do intervalo |
| 500 | Falha inesperada, sem detalhes internos no corpo |

Todos os erros usam JSON com a chave `detail`. As mensagens de erro do
`yt-dlp`, URLs assinadas e caminhos temporários não devem ser expostos.

## Requisitos não funcionais

- Adicionar `yt-dlp` como dependência de runtime e documentar a dependência de
  `ffmpeg` quando este for necessário para extração/conversão de áudio.
- A chamada bloqueante da biblioteca deve executar fora do event loop para não
  bloquear requisições concorrentes da API.
- A seleção de fonte e a obtenção via `yt-dlp` devem estar em serviços, não nas
  rotas. As rotas continuam responsáveis apenas por orquestrar o caso de uso e
  fazer a limpeza do arquivo retornado.
- Os limites e timeout existentes continuam sendo a fonte de configuração; esta
  fase não introduz novos headers nem altera autenticação.
- A documentação OpenAPI de ambas as rotas deve informar que `audio_url` aceita
  URL direta de áudio ou URL do YouTube, incluindo exemplos de ambos os tipos.

## Fora de escopo

- Suporte genérico a páginas de vídeo de provedores diferentes do YouTube via
  `yt-dlp`.
- Upload de arquivo, playlists, downloads de vídeo, cache, jobs assíncronos,
  cookies/autenticação em provedores e contorno de restrições.
- Alterar algoritmos de BPM, tonalidade ou transposição.

## Critérios de aceite

1. Uma URL válida de `youtube.com` ou `youtu.be` é encaminhada ao adaptador de
   `yt-dlp`, sem chamada ao cliente HTTP de download direto.
2. Uma URL direta de áudio fora do YouTube continua usando o downloader HTTP e
   mantém as validações de tipo, tamanho e timeout existentes.
3. `POST /analyze` com áudio obtido do YouTube retorna o schema atual em caso
   de sucesso e remove o arquivo temporário.
4. `POST /transpose` com áudio obtido do YouTube devolve MP3 válido e remove
   tanto a entrada temporária quanto a saída após o streaming.
5. URL de YouTube indisponível, privada, sem stream de áudio ou com falha de
   `yt-dlp` retorna `400` sem detalhes internos.
6. Um resultado do `yt-dlp` acima do limite retorna `413` e não deixa arquivos
   temporários.
7. Testes unitários cobrem detecção de hosts, opções críticas do adaptador,
   limite, limpeza e seleção dos dois fluxos; os testes HTTP dos endpoints
   verificam que o contrato público não mudou.
