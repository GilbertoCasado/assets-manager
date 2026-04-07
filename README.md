# 📊 ASSETS-MANAGER (v0.1)

O **ASSETS-MANAGER** é uma ferramenta de rebalanceamento de carteira de investimentos desenvolvida em Python e Flask. Ele ajuda investidores a calcularem como distribuir novos aportes entre seus ativos (Ações, FIIs, Cripto, Renda Fixa) com base em pesos definidos, mantendo a estratégia de alocação de forma simples e eficiente.

## 🚀 Funcionalidades Principais
- **Gestão de Ativos Diversificados:** Suporte para Ações (B3 e USA), FIIs, Criptomoedas e Renda Fixa.
- **Cadastro Manual Ativos Diversificados:** Cadastro de Ações (B3 e USA), FIIs, Criptomoedas e Renda Fixa.
- **Algoritmo de Rebalanceamento:** Cálculo automático de aportes baseado em pesos (objetivos) definidos pelo usuário.
- **Consolidação de Aporte:** Atualização automática das posições da carteira após a realização dos investimentos sugeridos.
- **Busca Integrada de Tickers:** Validação e busca de ativos em tempo real via Yahoo Finance API.
- **Banco de Dados SQLite:** Armazenamento local rápido, confiável e sem necessidade de configuração de servidores externos.
- **Interface Moderna:** Navegação fluida com formulários em gavetas laterais (flyouts) e gráficos interativos de distribuição.

## 🛠️ Tecnologias Utilizadas
- **Backend:** Python 3.10+, Flask, Flask-SQLAlchemy (SQLite)
- **Frontend:** HTML5, CSS3, JavaScript, Chart.js
- **Dados:** Yahoo Finance API (via `yfinance`)
- **Containerização:** Docker e Docker Compose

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
- `main.py`: Lógica do servidor, modelos do banco de dados e algoritmo de rebalanceamento.
- `assets.db`: Banco de dados SQLite.
- `templates/`: Interface frontend.
- `requirements.txt`: Dependências do projeto.
