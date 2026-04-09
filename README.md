# 📊 ASSETS-MANAGER (v0.2)

O **ASSETS-MANAGER** é uma ferramenta de rebalanceamento de carteira de investimentos modular desenvolvida em Python e Flask. Ele permite que investidores gerenciem seus ativos (Ações B3/US, FIIs, Cripto, Renda Fixa) e calculem automaticamente a distribuição ideal de novos aportes para manter sua estratégia de alocação.

## 🚀 Funcionalidades Principais
- **Sistema de Autenticação:** Cadastro e login de múltiplos usuários com isolamento de carteiras.
- **Gestão de Ativos Diversificados:** Suporte para Ações (B3 e USA), FIIs, Criptomoedas e Renda Fixa.
- **Busca Integrada de Tickers:** Validação e busca de ativos em tempo real via Yahoo Finance API.
- **Conversão Automática de Moeda:** Busca a cotação USDBRL em tempo real para ativos internacionais (Ações US e Cripto).
- **Algoritmo de Rebalanceamento:** Cálculo automático de aportes baseado em pesos (objetivos) definidos pelo usuário.
- **Consolidação de Aporte:** Atualização automática das posições (quantidade/valor) após a realização dos investimentos sugeridos.
- **Banco de Dados SQLite:** Armazenamento local rápido com suporte a migrações via Flask-Migrate.
- **Interface Moderna:** Navegação fluida com formulários flyout e gráficos interativos de distribuição (Chart.js).

## 🛠️ Tecnologias Utilizadas
- **Backend:** Python 3.10+, Flask, Flask-SQLAlchemy, Flask-Login, Flask-Migrate.
- **Frontend:** HTML5, CSS3, JavaScript, Chart.js.
- **Dados:** Yahoo Finance API (via `yfinance`).
- **Containerização:** Docker e Docker Compose.

## 🐳 Como Executar com Docker (Recomendado)
```bash
docker compose up --build
```
Acesse: [http://localhost:5000](http://localhost:5000)

## 💻 Como Executar Localmente
1. **Prepare o ambiente:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # ou
   .\venv\Scripts\activate  # Windows
   ```
2. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Inicie o servidor:**
   ```bash
   python main.py
   ```

## 📂 Estrutura do Projeto
- `main.py`: Ponto de entrada que inicializa a aplicação Flask.
- `app.py`: Factory da aplicação, configurações e inicialização de extensões.
- `models.py`: Definição dos modelos SQLAlchemy (User, Asset, Config).
- `routes.py`: Blueprints com as rotas da UI, CRUD de ativos e autenticação.
- `services.py`: Lógica de negócio (rebalanceamento, busca de preços e câmbio).
- `extensions.py`: Instâncias compartilhadas das extensões (DB, Migrate, LoginManager).
- `constants.py`: Definições de tipos de ativos e constantes do sistema.
- `migrations/`: Histórico de alterações do banco de dados.
- `templates/`: Interface frontend (Jinja2).
