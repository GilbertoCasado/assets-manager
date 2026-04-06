import pandas as pd
import re

def infer_category(sheet_name):
    s = sheet_name.lower()
    if 'fii' in s or 'imobili' in s:
        return 'FII'
    elif 'cripto' in s:
        return 'Cripto'
    elif 'exterior' in s or 'usa' in s or 'global' in s:
        return 'Ações USA'
    elif 'renda' in s or 'fixa' in s or 'tesouro' in s:
        return 'Renda Fixa'
    elif 'a' in s and 'c' in s and 'e' in s and 's' in s: # acoes
        return 'Ações B3'
    return 'Outros'

def find_col(columns, regex_patterns):
    for col in columns:
        for pattern in regex_patterns:
            if re.search(pattern, str(col), re.IGNORECASE):
                return col
    return None

print(infer_category("Minhas Acoes"))
