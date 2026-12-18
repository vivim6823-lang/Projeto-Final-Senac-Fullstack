# Backend Python do CineMax

API REST em Python usando Flask e Flask-CORS. Os dados são temporários e ficam
na memória do processo; ao reiniciar a API, contas, reservas e pedidos de teste
são descartados. Não há integração com banco de dados.

## Instalação e execução (Windows)

Na raiz do repositório, crie o ambiente virtual se ainda não existir e instale
as dependências:

```powershell
py -3 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Inicie o servidor usando o comando solicitado:

```powershell
backend\.venv\Scripts\python.exe backend\app.py
```

Por padrão, a API fica em `http://127.0.0.1:5000`. O CORS permite as origens
locais usuais do Vite (`localhost` e `127.0.0.1`, porta `5173` ou `4173`).

## Endpoints

| Método | Endpoint | Acesso |
| --- | --- | --- |
| GET | `/api/health` | Público |
| GET | `/api/movies.json`, `/api/movies`, `/api/filmes` | Público; aceita `?q=termo` |
| GET | `/api/movies/<id>`, `/api/filmes/<id>` | Público |
| POST | `/api/auth/register` | Cadastro |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Bearer token |
| GET | `/api/me` | Bearer token |
| GET | `/api/cinemas` | Público |
| GET | `/api/sessions` ou `/api/sessoes` | Público; filtros `movie_id`, `cinema_id` e `date` |
| GET | `/api/sessions/<id>` ou `/api/sessoes/<id>` | Público |
| GET | `/api/sessions/<id>/seats` ou `/api/sessoes/<id>/assentos` | Público |
| POST | `/api/reservas` | Bearer token |
| GET | `/api/snacks` ou `/api/produtos` | Público |
| POST | `/api/orders` ou `/api/pedidos` | Bearer token |
| GET | `/api/orders/<id>` ou `/api/pedidos/<id>` | Bearer token |
| GET | `/api/me/orders`, `/api/meus-pedidos` ou `/api/pedidos` | Bearer token |
| POST | `/api/pagamentos` | Bearer token |

O token retornado no cadastro/login deve ser enviado no cabeçalho
`Authorization: Bearer <access_token>`. O pedido envia `session_id`, contagens
em `tickets`, lista `seats`, quantidades em `snacks` e `payment_method`
(`pix`, `card` ou `cash`). A API calcula os valores; o frontend não deve enviar
totais como fonte de verdade.

O pagamento é sempre simulado. Para testar aprovação/recusa em `/api/pagamentos`,
envie `method`, `amount_cents` e `simulation` (`approved` ou `refused`). Não
envie dados bancários. Um pedido pode usar `payment_simulation: "refused"` para
testar uma recusa sem criar o pedido nem reservar seus assentos.

Os dados do catálogo de filmes mantêm o formato JSON consumido pelo serviço
React existente em `GET /api/movies.json`. A interface atual ainda não consome
os outros endpoints; a integração desses fluxos exigirá alterações futuras no
frontend, que não fazem parte deste backend.

## Testes

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os dados temporários vivem em `services/store.py`. Quando o banco, desenvolvido
por outro integrante, estiver disponível, essa camada e a gravação atômica de
reservas/pedidos em `services/reservas.py` serão os pontos de integração. As
rotas e seus formatos JSON podem permanecer.
