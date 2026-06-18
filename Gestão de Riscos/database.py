import sqlite3
from datetime import datetime

def criar_conexao():
    """Cria conexão com o banco de dados SQLite"""
    conn = sqlite3.connect('contratos_publicos.db')
    conn.row_factory = sqlite3.Row  # Permite acessar colunas por nome
    return conn

def criar_tabelas():
    """Cria todas as tabelas necessárias"""
    conn = criar_conexao()
    cursor = conn.cursor()
    
    # Tabela de contratos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contratos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero TEXT UNIQUE NOT NULL,
            objeto TEXT NOT NULL,
            contratada TEXT NOT NULL,
            cnpj TEXT NOT NULL,
            valor_total REAL NOT NULL,
            data_assinatura DATE NOT NULL,
            data_inicio DATE NOT NULL,
            data_fim DATE NOT NULL,
            fiscal TEXT,
            gestor TEXT,
            status TEXT DEFAULT 'ATIVO',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabela de aditivos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS aditivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contrato_id INTEGER NOT NULL,
            numero TEXT NOT NULL,
            tipo TEXT NOT NULL,
            data_assinatura DATE NOT NULL,
            novo_valor REAL,
            nova_data_fim DATE,
            justificativa TEXT,
            FOREIGN KEY (contrato_id) REFERENCES contratos (id)
        )
    ''')
    
    # Tabela de fiscalizações
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fiscalizacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contrato_id INTEGER NOT NULL,
            data DATE NOT NULL,
            responsavel TEXT NOT NULL,
            relatorio TEXT,
            conformidade TEXT,
            FOREIGN KEY (contrato_id) REFERENCES contratos (id)
        )
    ''')
    
    # Tabela de garantias
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS garantias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contrato_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            valor REAL NOT NULL,
            data_vencimento DATE NOT NULL,
            documento TEXT,
            status TEXT DEFAULT 'VIGENTE',
            FOREIGN KEY (contrato_id) REFERENCES contratos (id)
        )
    ''')
    
    conn.commit()
    conn.close()