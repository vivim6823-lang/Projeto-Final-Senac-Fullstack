# CineMax — Projeto Final Senac Fullstack

O CineMax é um projeto de plataforma de cinema. O repositório reúne a interface
web existente em React e uma API de backend desenvolvida em Python.

## Organização do projeto

- [`movies/`](./movies/) — frontend React com Vite e estrutura Android já existente.
- [`backend/`](./backend/) — API REST em Flask e Flask-CORS.

O trabalho desta etapa concentrou-se no backend. Os arquivos React, Android,
Gradle e Capacitor não foram alterados.

## O que o backend oferece

A API fornece dados de filmes, cinemas, sessões e produtos; permite cadastro,
login e logout; consulta disponibilidade e reserva assentos; registra pedidos
e histórico por usuário; calcula os valores no servidor e simula pagamentos
por Pix, cartão ou dinheiro. A senha é armazenada como hash e os endpoints
protegidos recebem um token Bearer.

Os dados são mantidos temporariamente em listas e dicionários Python. **Não há
banco de dados nesta etapa.** Usuários, reservas, pedidos e assentos comprados
são reiniciados quando o processo da API termina. A integração futura com o
banco ficará a cargo do integrante responsável por essa parte.

## Executar o backend no Windows

Na raiz do repositório, crie o ambiente virtual se ainda não existir e instale
as dependências:

```powershell
py -3 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

Inicie a API:

```powershell
backend\.venv\Scripts\python.exe backend\app.py
```

O endereço local padrão é `http://127.0.0.1:5000`. O Flask-CORS permite as
origens locais usadas normalmente pelo Vite.

## Principais endpoints

| Método | Endpoint | Descrição |
| --- | --- | --- |
| GET | `/api/health` | Verifica se a API está disponível |
| GET | `/api/movies.json` ou `/api/filmes` | Lista filmes; aceita `?q=termo` |
| GET | `/api/filmes/<id>` | Consulta detalhes de um filme |
| POST | `/api/auth/register` | Cadastra usuário |
| POST | `/api/auth/login` | Autentica e retorna token |
| POST | `/api/auth/logout` | Encerra o token atual |
| GET | `/api/me` | Consulta a conta autenticada |
| GET | `/api/sessoes` | Lista sessões; permite filtrar por filme, cinema e data |
| GET | `/api/sessoes/<id>/assentos` | Consulta assentos livres, reservados e ocupados |
| POST | `/api/reservas` | Reserva temporariamente assentos |
| GET | `/api/produtos` | Lista produtos da bomboniere |
| POST | `/api/pedidos` | Calcula e registra um pedido |
| GET | `/api/pedidos/<id>` | Consulta detalhes de um pedido próprio |
| GET | `/api/meus-pedidos` | Consulta histórico do usuário |
| POST | `/api/pagamentos` | Simula aprovação ou recusa sem cobrança |

As operações de conta, reserva, pedido, pagamento e histórico requerem o
cabeçalho `Authorization: Bearer <access_token>`. Os detalhes de payloads,
respostas e rotas equivalentes em inglês estão em
[`backend/README.md`](./backend/README.md).

## Integração com o React

O endpoint `GET /api/movies.json` retorna os campos de filme utilizados pelo
serviço de catálogo atual do React. Para apontar essa consulta à API, o Vite
deve usar `VITE_API_URL=http://127.0.0.1:5000/api`.

No momento, a interface React consulta o catálogo; os fluxos de autenticação,
sessões, assentos e pedidos ainda precisam ser conectados aos endpoints
correspondentes. Essa integração exige alterações no frontend e não fez parte
do trabalho de backend.

## Testes

Com a VENV criada, execute os testes automatizados:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes cobrem cadastro e login, catálogo, sessões, assentos, reservas,
produtos, cálculo de pedidos, simulação de pagamento e histórico.
