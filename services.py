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
from constants import AssetType

logger = logging.getLogger("assets-manager")

def format_ticker(ticker, asset_type):
    """Formata o ticker para o padrão do Yahoo Finance."""
    t = ticker.upper().strip()
    if asset_type in [AssetType.ACOES_BR, AssetType.FIIS] and not t.endswith('.SA'):
        return f"{t}.SA"
    if asset_type == AssetType.CRIPTO and not t.endswith('-USD'):
        return f"{t}-USD"
    return t

def get_current_price(ticker, asset_type):
    """Busca o preço atual do ativo no Yahoo Finance."""
    if asset_type == AssetType.RENDA_FIXA:
        return 0
    formatted_ticker = format_ticker(ticker, asset_type)
    try:
        t = yf.Ticker(formatted_ticker)
        # Tenta pegar o preço rápido primeiro
        price = t.fast_info['last_price']
        if price is None or price <= 0:
            # Fallback para histórico se fast_info falhar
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
        if a.type == AssetType.RENDA_FIXA:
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
