import os
import requests
import logging
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, flash
from extensions import db
from models import Asset, Config
from services import calculate_rebalance, get_current_price, process_excel

main_bp = Blueprint('main', __name__)
logger = logging.getLogger("assets-manager")

@main_bp.route('/')
def index():
    assets = Asset.query.all()
    config = Config.query.first()
    result = calculate_rebalance(assets, config.aporte if config else 0)
    return render_template('index.html', assets=assets, config=config, result=result)

@main_bp.route('/search_ticker')
def search_ticker():
    query = request.args.get('q', '').strip()
    asset_type = request.args.get('type', '')
    if len(query) < 1:
        return jsonify([])

    search_query = query
    if asset_type in ['Ações BR', 'Fiis'] and not query.endswith('.SA'):
        search_query = f"{query}.SA"



    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={search_query}&quotesCount=10"
    headers = {'User-Agent': 'Mozilla/5.0'}
    
    try:
        response = requests.get(url, headers=headers)
        data = response.json()
        results = []
        
        if not data.get('quotes') and search_query != query:
            url_retry = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}&quotesCount=10"
            response = requests.get(url_retry, headers=headers)
            data = response.json()

        for quote in data.get('quotes', []):
            symbol = quote.get('symbol', '')
            name = quote.get('shortname', quote.get('longname', symbol))
            exchange = quote.get('exchange', '')
            quote_type = quote.get('quoteType', '')

            is_valid = False
            display_symbol = symbol

            if asset_type == 'Ações BR' or asset_type == 'Fiis':
                if symbol.endswith('.SA') or exchange == 'SAO':
                    is_valid = True
                    display_symbol = symbol.replace('.SA', '')
            elif asset_type == 'Ações US':
                if '.' not in symbol and quote_type in ['EQUITY', 'ETF']:
                    is_valid = True
            elif asset_type == 'cripto':
                if quote_type == 'CRYPTOCURRENCY' or '-USD' in symbol:
                    is_valid = True
                    display_symbol = symbol.replace('-USD', '')
            else:
                is_valid = True

            if is_valid:
                results.append({
                    "symbol": display_symbol,
                    "full_symbol": symbol,
                    "name": name,
                    "exchange": exchange
                })
        return jsonify(results)
    except Exception as e:
        logger.error(f"Erro na busca de tickers: {e}")
        return jsonify([])

@main_bp.route('/add_asset', methods=['POST'])
def add_asset():
    asset_type = request.form.get('type')
    name = request.form.get('name', '').strip().upper()
    weight = float(request.form.get('weight', 1))
    
    if not name:
        flash("O nome do ativo é obrigatório.", "error")
        return redirect(url_for('main.index'))

    if asset_type != 'Renda Fixa':
        price = get_current_price(name, asset_type)
        if price <= 0:
            flash(f"Não foi possível validar o ticker '{name}' para {asset_type}.", "error")
            return redirect(url_for('main.index'))
    
    new_asset = Asset(
        id=os.urandom(4).hex(),
        type=asset_type,
        name=name,
        weight=weight,
        quantity=float(request.form.get('quantity', 0)) if asset_type != 'Renda Fixa' else 0,
        value=float(request.form.get('value', 0)) if asset_type == 'Renda Fixa' else 0
    )

    db.session.add(new_asset)
    db.session.commit()
    flash(f"Ativo {name} adicionado com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/update_asset/<asset_id>', methods=['POST'])
def update_asset(asset_id):
    asset = Asset.query.get(asset_id)
    if asset:
        if asset.type == 'Renda Fixa':
            asset.value = float(request.form.get('value', 0))
        else:
            asset.quantity = float(request.form.get('quantity', 0))
        asset.weight = float(request.form.get('weight', asset.weight))
        db.session.commit()
        flash("Ativo atualizado com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/delete_asset/<asset_id>')
def delete_asset(asset_id):
    asset = Asset.query.get(asset_id)
    if asset:
        db.session.delete(asset)
        db.session.commit()
        flash("Ativo excluído com sucesso!", "success")
    return redirect(url_for('main.index'))

@main_bp.route('/update_aporte', methods=['POST'])
def update_aporte():
    aporte = float(request.form.get('aporte', 0))
    config = Config.query.first()
    if not config:
        config = Config(aporte=aporte)
        db.session.add(config)
    else:
        config.aporte = aporte
    db.session.commit()
    return redirect(url_for('main.index'))

@main_bp.route('/consolidate_aporte', methods=['POST'])
def consolidate_aporte():
    assets = Asset.query.all()
    config = Config.query.first()
    aporte = config.aporte if config else 0
    
    if aporte <= 0:
        flash("Nenhum aporte para consolidar.", "error")
        return redirect(url_for('main.index'))
    
    result = calculate_rebalance(assets, aporte)
    if not result:
        flash("Erro ao calcular rebalanceamento.", "error")
        return redirect(url_for('main.index'))
    
    for res_asset in result['assets']:
        asset = Asset.query.get(res_asset['id'])
        if asset:
            suggested = res_asset.get('suggested_aporte', 0)
            if suggested > 0:
                if asset.type == 'Renda Fixa':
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

@main_bp.route('/upload_excel', methods=['POST'])
def upload_excel():
    if 'file' not in request.files:
        flash("Nenhum arquivo enviado.", "error")
        return redirect(url_for('main.index'))
    
    file = request.files['file']
    if file.filename == '':
        flash("Nenhum arquivo selecionado.", "error")
        return redirect(url_for('main.index'))
        
    if file and (file.filename.endswith('.xls') or file.filename.endswith('.xlsx')):
        file_data = file.read()
        if process_excel(file_data):
            flash("Arquivo Excel importado com sucesso! Posições atualizadas.", "success")
        else:
            flash("Erro ao processar arquivo Excel. Verifique o formato.", "error")
    else:
        flash("Formato de arquivo inválido. Envie .xls ou .xlsx.", "error")
        
    return redirect(url_for('main.index'))
