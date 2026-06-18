import sqlite3
import re
import csv
import tkinter as tk
from tkinter import filedialog, messagebox

def limpar_cnpj(texto):
    # Remove tudo o que não seja número e garante 14 dígitos
    return re.sub(r'\D', '', str(texto)).strip().zfill(14)

def atualizar_banco():
    root = tk.Tk()
    root.withdraw()
    
    csv_caminho = filedialog.askopenfilename(title="Selecione o ficheiro EMPRESAS.CSV", filetypes=[("CSV", "*.csv")])
    if not csv_caminho: return
    
    db_caminho = filedialog.askopenfilename(title="Selecione o ficheiro CONTRATOS_HUAC.DB", filetypes=[("DB", "*.db")])
    if not db_caminho: return

    # 1. LER E DIAGNOSTICAR O CSV
    dados_csv = {}
    try:
        with open(csv_caminho, mode='r', encoding='utf-8-sig', errors='ignore') as f:
            sample = f.read(2048); f.seek(0)
            sep = ';' if sample.count(';') > sample.count(',') else ','
            leitor = csv.DictReader(f, delimiter=sep)
            
            # Limpa cabeçalhos
            leitor.fieldnames = [c.strip().replace('\ufeff', '').upper() for c in leitor.fieldnames]
            print(f"Colunas detectadas no CSV: {leitor.fieldnames}")
            
            for linha in leitor:
                cnpj = limpar_cnpj(linha.get('CNPJ', ''))
                if len(cnpj) == 14:
                    dados_csv[cnpj] = linha
        
        print(f"Total de CNPJs únicos carregados do CSV: {len(dados_csv)}")
        
    except Exception as e:
        messagebox.showerror("Erro CSV", f"Erro: {e}")
        return

    # 2. DIAGNOSTICAR O BANCO E ATUALIZAR
    try:
        conn = sqlite3.connect(db_caminho)
        cursor = conn.cursor()
        
        # Cria colunas se não existirem
        for col in ['qualificacao_empresa', 'email_empresa', 'endereco_empresa']:
            try: cursor.execute(f"ALTER TABLE contratos ADD COLUMN {col} TEXT")
            except: pass
        
        cursor.execute("SELECT id, cnpj_empresa FROM contratos")
        contratos = cursor.fetchall()
        
        atualizados = 0
        amostra_nao_encontrada = []
        
        for cont_id, cnpj_banco in contratos:
            c_limpo = limpar_cnpj(cnpj_banco)
            if c_limpo in dados_csv:
                l = dados_csv[c_limpo]
                endereco = f"{l.get('LOGRADOURO', '')}, {l.get('NUMERO', '')} | {l.get('BAIRRO', '')} | {l.get('MUNICIPIO', '')}-{l.get('UF', '')}"
                cursor.execute("UPDATE contratos SET qualificacao_empresa=?, email_empresa=?, endereco_empresa=? WHERE id=?", 
                             (l.get('CNAE_PRINCIPAL', ''), l.get('EMAIL', ''), endereco, cont_id))
                atualizados += 1
            else:
                if len(amostra_nao_encontrada) < 5:
                    amostra_nao_encontrada.append(c_limpo)
        
        conn.commit()
        conn.close()
        
        # Relatório Final no Terminal
        print(f"\n--- RELATÓRIO DE AJUSTE ---")
        print(f"Contratos atualizados: {atualizados}")
        print(f"CNPJs no banco que NÃO foram achados no CSV: {amostra_nao_encontrada}")
        
        messagebox.showinfo("Fim da Execução", f"Atualizados: {atualizados} contratos.\nVerifique o terminal para detalhes.")
        
    except Exception as e:
        messagebox.showerror("Erro Banco", f"Erro: {e}")

if __name__ == '__main__':
    atualizar_banco()