import requests
import pandas as pd
from time import sleep
from datetime import datetime, timedelta


class FetchData:
    attempt_limit = 10
    time_sleep = 5  # segundos

    _end = datetime.now()
    _start = _end - timedelta(days=365*5)

    start_date = _start.strftime("%d/%m/%Y")
    end_date = _end.strftime("%d/%m/%Y")
    start_date_ptax = _start.strftime("%m-%d-%Y")
    end_date_ptax = _end.strftime("%m-%d-%Y")
    start_date_focus = _start.strftime("%Y-%m-%d")

    # 1) SGS: Selic meta (série 432)
    def sgs_api(self, codigo):
        url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
        
        
        attempt = 0
        while attempt < FetchData.attempt_limit:
            try:
                r = requests.get(url, params={"formato": "json",
                                            "dataInicial": self.start_date,
                                            "dataFinal": self.end_date}, timeout=30)
                r.raise_for_status()        
                df = pd.DataFrame(r.json())
                df["data"] = pd.to_datetime(df["data"], dayfirst=True)
                df["valor"] = df["valor"].astype(float)
                df["data"] = df["data"].dt.strftime("%Y-%m-%d")
                return df

            except requests.exceptions.RequestException as e:
                status = getattr(e.response, "status_code", None)
                if status is not None and status < 500 and status != 429:
                    print(f"HTTP error occurred: {e}. Status code: {status}. Not retrying.")
                    break
                
                
                attempt += 1
                print(f"HTTP error occurred: {e}. Attempt {attempt} of {FetchData.attempt_limit}. Retrying...")
                sleep(FetchData.time_sleep)
                
        return pd.DataFrame(columns=["data", "valor"])
                
    # 2) Olinda PTAX: dólar
    def olinda_ptax_api(self):
        url = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
            "CotacaoDolarPeriodo(dataInicial=@di,dataFinalCotacao=@df)")
        
        attempt = 0
        while attempt < FetchData.attempt_limit:
            try:
                r = requests.get(url, params={"@di": f"'{self.start_date_ptax}'",
                              "@df": f"'{self.end_date_ptax}'",
                              "$format": "json"}, timeout=30)
                
                r.raise_for_status()
                dolar = pd.DataFrame(r.json()["value"])
                return dolar
            
            except requests.exceptions.RequestException as e:
                status = getattr(e.response, "status_code", None)
                if status is not None and status < 500 and status != 429:
                    print(f"HTTP error occurred: {e}. Status code: {status}. Not retrying.")
                    break
                
                attempt += 1
                print(f"HTTP error occurred: {e}. Attempt {attempt} of {FetchData.attempt_limit}. Retrying...")
                sleep(FetchData.time_sleep)
                
        return pd.DataFrame(columns=["cotacaoCompra", "cotacaoVenda", "dataHoraCotacao"])

    # 3) Olinda Focus: expectativa anual da Selic
    @staticmethod
    def olinda_focus_selic_api():
        url = ("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/"
       "odata/ExpectativasMercadoAnuais"
       "?$filter=Indicador%20eq%20'Selic'"
       "%20and%20baseCalculo%20eq%200"
       f"%20and%20Data%20ge%20'{FetchData.start_date_focus}'"
       "&$select=Data,DataReferencia,Mediana"
       "&$orderby=Data%20desc&$top=10000&$format=json")
        
        attempt = 0
        while attempt < FetchData.attempt_limit:
            try:
                r = requests.get(url, timeout=60)
                r.raise_for_status()
                focus = pd.DataFrame(r.json()["value"])
                return focus
            
            except requests.exceptions.RequestException as e:
                status = getattr(e.response, "status_code", None)
                if status is not None and status < 500 and status != 429:
                    print(f"HTTP error occurred: {e}. Status code: {status}. Not retrying.")
                    break
                
                attempt += 1
                print(f"HTTP error occurred: {e}. Attempt {attempt} of {FetchData.attempt_limit}. Retrying...")
                sleep(FetchData.time_sleep)
                
        return pd.DataFrame(columns=["Data", "DataReferencia", "Mediana"])
