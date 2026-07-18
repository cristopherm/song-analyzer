# Constituição do Projeto — Audio Analyzer API

## Princípios

1. **Python e API HTTP.** O sistema será implementado em Python 3.11 ou
   superior e toda interação será feita por uma API HTTP; não haverá CLI
   interativa ou interface web nesta fase.
2. **FastAPI e contrato documentado.** FastAPI é o framework obrigatório. A
   especificação OpenAPI e suas interfaces Swagger (`/docs`) e ReDoc
   (`/redoc`) devem permanecer disponíveis e descrever todas as rotas.
3. **Segurança uniforme.** Toda rota que não seja explicitamente pública deve
   exigir `Authorization: Bearer <API_TOKEN>`, com o segredo carregado do
   ambiente. A verificação será uma dependency reutilizável.
4. **Processamento de áudio explícito.** Librosa é usada para análise e
   Spotify Pedalboard para transformações. O processamento é stateless: a API
   recebe uma URL e devolve dados ou um arquivo, sem banco de dados.
5. **Limites antes do processamento.** Downloads devem ter timeout, limite de
   tamanho e validação de tipo de conteúdo antes de serem enviados às
   bibliotecas de áudio.
6. **Design modular e testável.** HTTP, configuração, download, análise,
   transformação e schemas devem ser separados. Regras de negócio devem poder
   ser testadas sem chamadas reais de rede.
7. **Falhas previsíveis.** Erros de entrada e processamento devem retornar
   JSON com `detail`, status HTTP coerente e sem vazar detalhes internos.

## Restrições iniciais

- Não haverá upload multipart, persistência, filas, front-end ou autenticação
  multiusuário.
- As URLs de áudio serão HTTP(S). Nesta versão não haverá bloqueio adicional
  de hosts internos/SSRF, uma decisão registrada e revisável antes de exposição
  pública.
