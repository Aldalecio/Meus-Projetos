import pandas as pd
import sqlite3
import re
import os
from datetime import datetime

DB_NAME = 'contratos_huac.db'
CSV_NAME = 'contratos.csv'

def verificar_se_ativo(row):
    # Pega o valor da coluna Vig. Fim
    vig_fim_str = str(row.get('Vig. Fim', '')).strip()

    # Se o campo estiver vazio ou com traço, mantemos por precaução para não perder dados
    if not vig_fim_str or vig_fim_str.lower() in ['nan', 'nat', '-', 'n/a', 'none', '']:
        return True 

    try:
        # Converte o texto (DD/MM/AAAA) em uma data real no Python
        data_fim = datetime.strptime(vig_fim_str, '%d/%m/%Y')
        
        # Pega a data de hoje (zerando as horas para comparar apenas os dias)
        hoje = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # Se a data de término for maior ou igual a hoje, o contrato está ATIVO
        if data_fim >= hoje:
            return True
        else:
            return False # Se for menor que hoje, já venceu e será descartado
            
    except Exception:
        # Se a data estiver em um formato inválido,
        # o script mantém o contrato na importação para você rever manualmente depois.
        return True

def importar_dados():
    if not os.path.exists(CSV_NAME):
        print(f"ERRO: O arquivo '{CSV_NAME}' não foi encontrado na pasta.")
        return

    print("Iniciando importação dos contratos vigentes...")
    
    try:
        df = pd.read_csv(CSV_NAME, encoding='utf-8', sep=',')
    except Exception as e:
        print(f"Erro ao ler o CSV: {e}")
        return

    cadastrados = 0

    # Conecta ao banco para limpar os antigos e inserir apenas os vigentes
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        # 🚨 LIMPEZA CORRETA: Apaga as tabelas dependentes primeiro
        cursor.execute('DELETE FROM historico')
        cursor.execute('DELETE FROM anotacoes')
        # Agora sim apaga os contratos
        cursor.execute('DELETE FROM contratos')
        conn.commit()

        for index, row in df.iterrows():
            # Passa a linha pela regra da Vigência Fim
            if not verificar_se_ativo(row):
                continue

            # Extração dos dados do fornecedor e CNPJ (Erro de sintaxe corrigido aqui)
            fornecedor = row.get('Fornecedor', '')
            match = re.search(r'\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}', str(fornecedor))
            cnpj = match.group(0) if match else "CNPJ N/I"
            
            nome = str(fornecedor).split(' - ', 1)[1] if ' - ' in str(fornecedor) else str(fornecedor)

            numero_contrato = str(row.get('Número do instrumento', 'S/N'))
            val_global = str(row.get('Valor Global', 'R$ 0,00'))
            vig_ini = str(row.get('Vig. Início', 'N/I'))
            vig_fim = str(row.get('Vig. Fim', 'N/I'))
            
            objeto = f"Valor Global: {val_global} | Vigência: {vig_ini} a {vig_fim}"
            processo_sei = "Aguardando SEI"

            # Insere no banco apenas os que passaram na validação
            cursor.execute('''
                INSERT INTO contratos (processo_sei, numero_contrato, nome_empresa, cnpj_empresa, objeto)
                VALUES (?, ?, ?, ?, ?)
            ''', (processo_sei, numero_contrato, nome, cnpj, objeto))
            
            cadastrados += 1

        conn.commit()
        print(f"\n✅ SUCESSO! O banco foi limpo (Histórico, Anotações e Contratos) e {cadastrados} contratos DENTRO DA VIGÊNCIA foram inseridos.")

if __name__ == '__main__':
    importar_dados()