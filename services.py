import os
import json
import logging
import yfinance as yf
import requests
import pandas as pd
import re
from io import BytesIO
from extensions import db
from models import Asset, Config

logger = logging.getLogger("assets-manager")

def format_ticker(ticker, asset_type):
    """Formata o ticker para o padrão do Yahoo Finance."""
    t = ticker.upper().strip()
    if asset_type in ['Ações B3', 'FII'] and not t.endswith('.SA'):
        return f"{t}.SA"
    if asset_type == 'Cripto' and '-' not in t:
        return f"{t}-USD"
    return t

def get_current_price(ticker, asset_type):
    """Busca o preço atual do ativo no Yahoo Finance."""
    if asset_type == 'Renda Fixa':
        return 0
    formatted_ticker = format_ticker(ticker, asset_type)
    try:
        t = yf.Ticker(formatted_ticker)
        price = t.fast_info['last_price']
        if price is None or price <= 0:
            hist = t.history(period="1d")
            if not hist.empty:
                price = hist['Close'].iloc[-1]
        return price if price and price > 0 else 0
    except Exception as e:
        logger.error(f"Erro ao buscar preço para {formatted_ticker}: {e}")
        return 0

def calculate_rebalance(assets, aporte):
    """Executa o algoritmo de rebalanceamento de carteira."""
    if not assets:
        return None

    total_weight = sum(float(a.weight) for a in assets)
    total_current_value = 0
    
    processed_assets = []
    for a in assets:
        if a.type == 'Renda Fixa':
            current_price = 0
            current_value = float(a.value)
        else:
            current_price = get_current_price(a.name, a.type)
            current_value = float(a.quantity) * current_price
        
        total_current_value += current_value
        processed_assets.append({
            **a.to_dict(),
            'price': current_price,
            'current_value': current_value,
            'target_percent': float(a.weight) / total_weight if total_weight > 0 else 0
        })

    total_future_value = total_current_value + aporte
    
    for a in processed_assets:
        a['target_value'] = a['target_percent'] * total_future_value
        a['suggested_aporte'] = a['target_value'] - a['current_value']
        if a['suggested_aporte'] < 0:
            a['suggested_aporte'] = 0

    total_suggested = sum(a['suggested_aporte'] for a in processed_assets)
    if total_suggested > 0:
        ratio = aporte / total_suggested
        for a in processed_assets:
            a['suggested_aporte'] *= ratio
    elif aporte > 0:
        for a in processed_assets:
            a['suggested_aporte'] = aporte * a['target_percent']

    for a in processed_assets:
        a['new_total'] = a['current_value'] + a['suggested_aporte']
        a['new_percent'] = a['new_total'] / total_future_value if total_future_value > 0 else 0

    return {
        "assets": processed_assets,
        "resumo": {
            "total_atual": round(total_current_value, 2),
            "aporte": round(aporte, 2),
            "total_futuro": round(total_future_value, 2)
        }
    }

def migrate_from_json():
    """Migra dados legados (se existirem) para o banco de dados."""
    ASSETS_FILE = "assets.json"
    CONFIG_FILE = "config.txt"

    if Config.query.first() is None:
        aporte = 0
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    aporte = data.get('aporte', 0)
            except: pass
        new_config = Config(aporte=aporte)
        db.session.add(new_config)
        db.session.commit()

    if Asset.query.first() is None:
        if os.path.exists(ASSETS_FILE):
            try:
                with open(ASSETS_FILE, "r", encoding="utf-8") as f:
                    assets_data = json.load(f)
                    for a in assets_data:
                        new_asset = Asset(
                            id=a.get('id', os.urandom(4).hex()),
                            type=a.get('type'),
                            name=a.get('name'),
                            weight=float(a.get('weight', 1)),
                            quantity=float(a.get('quantity', 0)),
                            value=float(a.get('value', 0))
                        )
                        db.session.add(new_asset)
                db.session.commit()
            except Exception as e:
                logger.error(f"Erro na migração de ativos: {e}")

def process_excel(file_data):
    """
    Processa o arquivo Excel e atualiza a base de dados.
    """
    try:
        df_dict = pd.read_excel(BytesIO(file_data), sheet_name=None)
        
        for sheet_name, df in df_dict.items():
            s_name = sheet_name.lower()
            if 'fii' in s_name or 'imobili' in s_name:
                asset_type = 'FII'
            elif 'cripto' in s_name:
                asset_type = 'Cripto'
            elif 'exterior' in s_name or 'usa' in s_name or 'global' in s_name:
                asset_type = 'Ações USA'
            elif 'renda' in s_name or 'fixa' in s_name or 'tesouro' in s_name:
                asset_type = 'Renda Fixa'
            elif 'a' in s_name and 'c' in s_name and 'e' in s_name and 's' in s_name:
                asset_type = 'Ações B3'
            else:
                asset_type = 'Ações B3' # Default fallback
            
            cols = df.columns.astype(str)
            
            def find_col(patterns):
                for p in patterns:
                    for c in cols:
                        if re.search(p, c, re.IGNORECASE):
                            return c
                return None
            
            produto_col = find_col([r'produto', r'ativo', r'código', r'ticker'])
            qtd_col = find_col([r'quantidade', r'qtd'])
            valor_col = find_col([r'valor.*atualizado', r'saldo', r'valor.*l[íi]quido'])
            
            if not produto_col:
                continue
                
            for _, row in df.iterrows():
                produto = str(row[produto_col]).strip()
                if not produto or produto.lower() == 'nan':
                    continue
                
                # Trata nome do produto (ex: AAPL34 - APPLE... -> AAPL34)
                name = produto.split(' - ')[0].split(' ')[0].upper()
                
                qtd = 0
                val = 0
                
                if qtd_col:
                    try:
                        qtd_str = str(row[qtd_col]).replace('.', '').replace(',', '.')
                        qtd = float(qtd_str)
                    except: pass
                if valor_col:
                    try:
                        val_str = str(row[valor_col]).replace('R$', '').replace('.', '').replace(',', '.')
                        val = float(val_str)
                    except: pass
                
                if pd.isna(qtd): qtd = 0
                if pd.isna(val): val = 0
                
                existing = Asset.query.filter_by(name=name, type=asset_type).first()
                if existing:
                    if asset_type == 'Renda Fixa':
                        existing.value = val
                    else:
                        existing.quantity = qtd
                else:
                    new_asset = Asset(
                        id=os.urandom(4).hex(),
                        type=asset_type,
                        name=name,
                        weight=5.0, # default weight
                        quantity=qtd if asset_type != 'Renda Fixa' else 0,
                        value=val if asset_type == 'Renda Fixa' else 0
                    )
                    db.session.add(new_asset)
        db.session.commit()
        return True
    except Exception as e:
        logger.error(f"Erro ao processar Excel: {e}")
        return False
