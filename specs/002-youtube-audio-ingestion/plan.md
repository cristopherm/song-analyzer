# Plano Técnico: Ingestão de Áudio do YouTube

## Decisões

- Adicionar `yt-dlp` como dependência Python de produção; usar sua API Python,
  e não montar comandos de shell.
- Tratar apenas os domínios canônicos do YouTube nesta fase. A regra explícita
  evita enviar URLs diretas de áudio de outros hosts para um extrator de páginas
  e preserva o comportamento da versão 1.
- Manter uma única interface de carregamento que retorna um `Path` temporário.
  Os endpoints não precisam conhecer a origem do áudio.
- Executar o trabalho síncrono de `yt-dlp` em thread worker. O download HTTP
  atual permanece assíncrono.
- Usar opções equivalentes a: melhor áudio, um único item (`noplaylist`),
  diretório/template temporários, timeout de socket, limite de tamanho quando
  disponível e modo silencioso sem logs para stdout/stderr da API.
- Converter o áudio obtido em MP3 a 192 kbps por `ffmpeg`; isso preserva uma
  entrada decodificável pelo pipeline e evita o crescimento de tamanho de WAV.
  O ambiente de execução deve disponibilizar `ffmpeg`.

## Organização proposta

```text
app/
  services/
    audio_loader.py       # valida URL e seleciona a estratégia
    youtube_downloader.py # adaptador yt-dlp, síncrono e testável
  core/
    exceptions.py         # mapeamento de falhas conhecidas do provedor
tests/
  test_audio_loader.py
  test_youtube_downloader.py
  test_analyze.py
  test_transpose.py
```

## Fluxo

1. A rota recebe o schema e valida o token como hoje.
2. `download_audio()` valida o esquema e host da URL.
3. Se o host for YouTube, ele delega ao adaptador `yt-dlp` em thread worker;
   caso contrário mantém o streaming HTTPX com validação de `Content-Type`.
4. O adaptador confere que houve um único arquivo de áudio, valida o tamanho
   final e devolve o caminho temporário.
5. A rota chama `analyze_audio()` ou `transpose_audio()` sem distinção de
   origem e garante a limpeza de entrada; a saída de transposição continua
   sendo removida no término do streaming.
6. Exceções previstas do adaptador são normalizadas para as exceções de domínio
   existentes (`InvalidAudioURLError` e `DownloadTooLargeError`).

## Configuração

| Variável | Uso nesta fase |
| --- | --- |
| `API_TOKEN` | Sem alteração |
| `MAX_AUDIO_SIZE_BYTES` | Limite para download HTTP e arquivo final do `yt-dlp` |
| `AUDIO_DOWNLOAD_TIMEOUT_SECONDS` | Timeout HTTP e timeout de socket do `yt-dlp` |

Não há configuração de cookies, proxy ou credenciais de provedores.

## Estratégia de teste

- Testar puramente a função de classificação com URLs `youtube.com`,
  subdomínios, `youtu.be`, capitalização, hosts parecidos e URLs inválidas.
- Mockar a API do `yt-dlp` para testar opções, arquivo retornado, conversão de
  erros, arquivo vazio/acima do limite e limpeza de parciais sem rede.
- Mockar o seletor de downloader nas rotas para garantir que ambos endpoints
  continuam chamando o mesmo serviço e preservam os schemas e headers.
- Manter testes de regressão do downloader HTTP para URL direta de áudio.
- Não usar YouTube real nos testes automatizados: disponibilidade, restrições e
  formatos externos tornariam a suíte instável.

## Riscos e tratamento

| Risco | Tratamento |
| --- | --- |
| `yt-dlp` é bloqueante | Executar fora do event loop |
| Provedor muda formatos ou restringe vídeo | Mapear para erro 400 sem vazar diagnóstico interno |
| Tamanho informado diverge do arquivo final | Conferir limite antes quando possível e sempre após download |
| Arquivos parciais permanecem no disco | Usar diretório temporário por operação e limpeza em `finally` |
| Regressão em URLs diretas | Manter estratégia HTTPX e testes existentes |
