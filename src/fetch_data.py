import requests
import pandas as pd




class FetchData:
    # 1) SGS: Selic meta (série 432)
    @staticmethod
    def sgs_api(codigo, inicio, fim):
        url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
        
        try:
            r = requests.get(url, params={"formato": "json",
                                        "dataInicial": inicio,
                                        "dataFinal": fim}, timeout=30)
            r.raise_for_status()        
            df = pd.DataFrame(r.json())
            df["data"] = pd.to_datetime(df["data"], dayfirst=True)
            df["valor"] = df["valor"].astype(float)
            df["data"] = df["data"].dt.strftime("%Y-%m-%d")
            return df
        
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occurred: {e}")
            return pd.DataFrame()

    # 2) Olinda PTAX: dólar
    @staticmethod
    def olinda_ptax_api():
        url = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
            "CotacaoDolarPeriodo(dataInicial=@di,dataFinalCotacao=@df)")
        
        try:
            r = requests.get(url, params={"@di": "'01-01-2026'",
                                        "@df": "'12-10-2026'",
                                        "$format": "json"}, timeout=30)
        
            r.raise_for_status()
            dolar = pd.DataFrame(r.json()["value"])
            return dolar
        
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occurred: {e}")
            return pd.DataFrame()

    # 3) Olinda Focus: expectativa anual da Selic
    @staticmethod
    def olinda_focus_selic_api():
        url = ("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/"
            "odata/ExpectativasMercadoAnuais"
            "?$filter=Indicador%20eq%20'Selic'"
            "&$orderby=Data%20desc&$top=10&$format=json")
        
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            focus = pd.DataFrame(r.json()["value"])
            return focus
        
        except requests.exceptions.HTTPError as e:
            print(f"HTTP error occurred: {e}")
            return pd.DataFrame()  
        