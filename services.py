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

def get_usd_brl_rate():
    """Busca a cotação atual do Dólar para Real (USDBRL=X)."""
    try:
        t = yf.Ticker("USDBRL=X")
        price = t.fast_info['last_price']
        if price is None or price <= 0:
            hist = t.history(period="1d")
            if not hist.empty:
                price = hist['Close'].iloc[-1]
        return price if price and price > 0 else 5.0 # Fallback conservador
    except Exception as e:
        logger.error(f"Erro ao buscar cotação do Dólar: {e}")
        return 5.0

def get_current_price(ticker, asset_type):
    """Busca o preço atual do ativo no Yahoo Finance."""
    if asset_type == AssetType.RENDA_FIXA:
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
    """Executa o algoritmo de rebalanceamento de carteira com conversão de moeda."""
    if not assets:
        return None

    usd_rate = get_usd_brl_rate()
    total_weight = sum(float(a.weight) for a in assets)
    total_current_value_brl = 0
    
    processed_assets = []
    for a in assets:
        if a.type == AssetType.RENDA_FIXA:
            current_price_orig = 0
            current_value_brl = float(a.value)
        else:
            current_price_orig = get_current_price(a.name, a.type)
            
            # Converte para BRL se o ativo for em USD
            if AssetType.is_usd_priced(a.type):
                current_price_brl = current_price_orig * usd_rate
            else:
                current_price_brl = current_price_orig
                
            current_value_brl = float(a.quantity) * current_price_brl
        
        total_current_value_brl += current_value_brl
        processed_assets.append({
            **a.to_dict(),
            'price_orig': current_price_orig,
            'price_brl': current_price_brl if a.type != AssetType.RENDA_FIXA else 0,
            'current_value': current_value_brl,
            'target_percent': float(a.weight) / total_weight if total_weight > 0 else 0,
            'is_usd': AssetType.is_usd_priced(a.type)
        })

    total_future_value_brl = total_current_value_brl + aporte
    
    for a in processed_assets:
        a['target_value'] = a['target_percent'] * total_future_value_brl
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
        a['new_percent'] = a['new_total'] / total_future_value_brl if total_future_value_brl > 0 else 0

    return {
        "assets": processed_assets,
        "resumo": {
            "total_atual": round(total_current_value_brl, 2),
            "aporte": round(aporte, 2),
            "total_futuro": round(total_future_value_brl, 2),
            "usd_rate": round(usd_rate, 4)
        }
    }
