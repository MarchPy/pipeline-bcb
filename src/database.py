import os
import sqlite3
from src.fetch_data import FetchData

class Database:
    update_data = False
    
    def __init__(self, db_name: str = "bcb.db"):
        dir_db = ".data"
        if not os.path.exists(dir_db):
            os.makedirs(dir_db)

        self.database = sqlite3.connect(os.path.join(dir_db, db_name))
        self.cursor = self.database.cursor()
        self.create_tables_bcb()
        
        if self.update_data:
            self.fetcher = FetchData()
            self.update_database()
            self.database.commit()
        
    def update_database(self):
        print("Updating database with new data...")
        # Selic meta (Série 432)
        data = self.fetcher.sgs_api(432)
        if not data.empty:
            lines = list(data[["data", "valor"]].itertuples(index=False, name=None))
            self.cursor.executemany("INSERT OR IGNORE INTO selic_meta (data, valor) VALUES (?, ?)", lines)
            print(f"selic_meta: {self.cursor.rowcount} linhas novas")
            
        else:
            print("No new data for selic_meta.")

        # Olinda PTAX: dólar
        data = self.fetcher.olinda_ptax_api()
        if not data.empty:
            lines = list(data[["cotacaoCompra", "cotacaoVenda", "dataHoraCotacao"]].itertuples(index=False, name=None))
            self.cursor.executemany("INSERT OR IGNORE INTO dolar_ptax (cotacao_compra, cotacao_venda, data_hora_cotacao) VALUES (?, ?, ?)", lines)
            print(f"dolar_ptax: {self.cursor.rowcount} linhas novas")
        
        else:
            print("No new data for dolar_ptax.")

        # Olinda Focus: expectativa anual da Selic
        data = self.fetcher.olinda_focus_selic_api()
        if not data.empty:
            lines = list(data[["Data", "DataReferencia", "Mediana"]].itertuples(index=False, name=None))
            self.cursor.executemany("INSERT OR IGNORE INTO focus_selic (data, data_referencia, mediana) VALUES (?, ?, ?)", lines)
            print(f"focus_selic: {self.cursor.rowcount} linhas novas")
            
        else:
            print("No new data for focus_selic.")
        
    def create_tables_bcb(self):
        sql = """
        CREATE TABLE IF NOT EXISTS selic_meta (
            data DATE PRIMARY KEY,
            valor FLOAT NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS dolar_ptax (
            cotacao_compra FLOAT NOT NULL,
            cotacao_venda FLOAT NOT NULL,
            data_hora_cotacao DATETIME PRIMARY KEY
        );
        
        CREATE TABLE IF NOT EXISTS focus_selic (
            data DATE NOT NULL,
            data_referencia DATE NOT NULL,
            mediana FLOAT NOT NULL,
            PRIMARY KEY (data, data_referencia)
        );"""
        
        self.cursor.executescript(sql)
