class AssetType:
    ACOES_BR = "Ações BR"
    ACOES_US = "Ações US"
    FIIS = "Fiis"
    CRIPTO = "Cripto"
    RENDA_FIXA = "Renda Fixa"

    @classmethod
    def list_all(cls):
        return [cls.ACOES_BR, cls.ACOES_US, cls.FIIS, cls.CRIPTO, cls.RENDA_FIXA]

    @classmethod
    def is_variable_income(cls, asset_type):
        """Retorna True se o ativo for de renda variável (precisa de preço do Yahoo)."""
        return asset_type != cls.RENDA_FIXA

    @classmethod
    def is_usd_priced(cls, asset_type):
        """Retorna True se o ativo for cotado em Dólar (US)."""
        return asset_type in [cls.ACOES_US, cls.CRIPTO]
