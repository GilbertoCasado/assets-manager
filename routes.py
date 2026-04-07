import os
import requests
import logging
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import Asset, Config, User
from services import calculate_rebalance, get_current_price
from constants import AssetType

main_bp = Blueprint('main', __name__)
logger = logging.getLogger("assets-manager")

@main_bp.route('/')
@login_required
def index():
    assets = Asset.query.filter_by(user_id=current_user.id).all()
    config = Config.query.filter_by(user_id=current_user.id).first()
    result = calculate_rebalance(assets, config.aporte if config else 0)
    return render_template('index.html', assets=assets, config=config, result=result)

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('main.index'))
        else:
            flash('E-mail ou senha inválidos.', 'error')
            
    return render_template('login.html')

@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(email=email).first():
            flash('E-mail já cadastrado.', 'error')
        else:
            new_user = User(name=name, email=email)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            
            # Criar config inicial para o usuário
            config = Config(user_id=new_user.id, aporte=0)
            db.session.add(config)
            db.session.commit()
            
            flash('Cadastro realizado com sucesso! Faça login.', 'success')
            return redirect(url_for('main.login'))
            
    return render_template('register.html')

@main_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/search_ticker')
@login_required
def search_ticker():
    query = request.args.get('q', '').strip().upper()
    asset_type = request.args.get('type', '')
    if len(query) < 1:
        return jsonify([])

    headers = {'User-Agent': 'Mozilla/5.0'}
    results = []
    
    # Lista de queries para tentar
    search_queries = [query]
    
    # Se for ativo brasileiro, tenta forçar o sufixo .SA como uma segunda opção de busca
    if asset_type in [AssetType.ACOES_BR, AssetType.FIIS] and not query.endswith('.SA'):
        search_queries.append(f"{query}.SA")

    for q_term in search_queries:
        try:
            url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q_term}&quotesCount=10"
            response = requests.get(url, headers=headers, timeout=5)
            data = response.json()
            
            for quote in data.get('quotes', []):
                symbol = quote.get('symbol', '')
                name = quote.get('shortname', quote.get('longname', symbol))
                exchange = quote.get('exchange', '')
                quote_type = quote.get('quoteType', '')

                is_valid = False
                display_symbol = symbol

                if asset_type in [AssetType.ACOES_BR, AssetType.FIIS]:
                    # Aceita se terminar com .SA ou for da bolsa de SP (SAO/BSP)
                    if symbol.endswith('.SA') or exchange in ['SAO', 'BSP']:
                        is_valid = True
                        display_symbol = symbol.replace('.SA', '')
                elif asset_type == AssetType.ACOES_US:
                    if '.' not in symbol and quote_type in ['EQUITY', 'ETF']:
                        is_valid = True
                elif asset_type == AssetType.CRIPTO:
                    if quote_type == 'CRYPTOCURRENCY' or symbol.endswith('-USD'):
                        is_valid = True
                        display_symbol = symbol.replace('-USD', '')
                else:
                    is_valid = True

                if is_valid:
                    # Evita duplicados na lista de sugestões
                    if not any(r['symbol'] == display_symbol for r in results):
                        results.append({
                            "symbol": display_symbol,
                            "full_symbol": symbol,
                            "name": name,
                            "exchange": exchange
                        })
        except Exception as e:
            logger.error(f"Erro na busca de tickers para '{q_term}': {e}")

    # Ordenação simples para colocar o ticker exato no topo, se houver
    results.sort(key=lambda x: (x['symbol'] != query, len(x['symbol'])))
    
    return jsonify(results)

@main_bp.route('/add_asset', methods=['POST'])
@login_required
def add_asset():
    asset_type = request.form.get('type')
    name = request.form.get('name', '').strip().upper()
    weight = float(request.form.get('weight', 1))
    
    if not name:
        flash("O nome do ativo é obrigatório.", "error")
        return redirect(url_for('main.index'))

    if asset_type != AssetType.RENDA_FIXA:
        price = get_current_price(name, asset_type)
        if price <= 0:
            flash(f"Não foi possível validar o ticker '{name}' para {asset_type}.", "error")
            return redirect(url_for('main.index'))
    
    new_asset = Asset(
        id=os.urandom(4).hex(),
        type=asset_type,
        name=name,
        weight=weight,
        quantity=float(request.form.get('quantity', 0)) if asset_type != AssetType.RENDA_FIXA else 0,
        value=float(request.form.get('value', 0)) if asset_type == AssetType.RENDA_FIXA else 0,
        user_id=current_user.id
    )

    db.session.add(new_asset)
    db.session.commit()
    flash(f"Ativo {name} adicionado com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/update_asset/<asset_id>', methods=['POST'])
@login_required
def update_asset(asset_id):
    asset = Asset.query.filter_by(id=asset_id, user_id=current_user.id).first()
    if asset:
        if asset.type == AssetType.RENDA_FIXA:
            asset.value = float(request.form.get('value', 0))
        else:
            asset.quantity = float(request.form.get('quantity', 0))
        asset.weight = float(request.form.get('weight', asset.weight))
        db.session.commit()
        flash("Ativo atualizado com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/delete_asset/<asset_id>')
@login_required
def delete_asset(asset_id):
    asset = Asset.query.filter_by(id=asset_id, user_id=current_user.id).first()
    if asset:
        db.session.delete(asset)
        db.session.commit()
        flash("Ativo excluído com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/update_aporte', methods=['POST'])
@login_required
def update_aporte():
    aporte = float(request.form.get('aporte', 0))
    config = Config.query.filter_by(user_id=current_user.id).first()
    if not config:
        config = Config(aporte=aporte, user_id=current_user.id)
        db.session.add(config)
    else:
        config.aporte = aporte
    db.session.commit()
    return redirect(url_for('main.index'))

@main_bp.route('/consolidate_aporte', methods=['POST'])
@login_required
def consolidate_aporte():
    assets = Asset.query.filter_by(user_id=current_user.id).all()
    config = Config.query.filter_by(user_id=current_user.id).first()
    aporte = config.aporte if config else 0
    
    if aporte <= 0:
        flash("Nenhum aporte para consolidar.", "error")
        return redirect(url_for('main.index'))
    
    result = calculate_rebalance(assets, aporte)
    if not result:
        flash("Erro ao calcular rebalanceamento.", "error")
        return redirect(url_for('main.index'))
    
    for res_asset in result['assets']:
        asset = Asset.query.filter_by(id=res_asset['id'], user_id=current_user.id).first()
        if asset:
            suggested = res_asset.get('suggested_aporte', 0)
            if suggested > 0:
                if asset.type == AssetType.RENDA_FIXA:
                    asset.value += suggested
                else:
                    price = res_asset.get('price', 0)
                    if price > 0:
                        asset.quantity += (suggested / price)
    
    if config:
        config.aporte = 0
    db.session.commit()
    flash("Aporte consolidado com sucesso!", "success")
    return redirect(url_for('main.index'))
