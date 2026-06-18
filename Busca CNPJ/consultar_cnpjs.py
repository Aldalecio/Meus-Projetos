import requests
import pandas as pd
import time
from datetime import datetime

# Lista dos CNPJs que você enviou (apenas números)
cnpjs = [
    "06217117000108", "35517035000187", "04601397000128", "15422901000149",
    "20217208000174", "26583095000107", "13370698000189", "00799421000124",
    "24863968000100", "23143477000121", "11503856000104", "40786519000161",
    "02604394000112", "10328834002985", "07575881000118", "05399623000100",
    "01438073000122", "58295213002111", "08924875000191", "27343319000176",
    "13583677000141", "05743288000108", "24719300000193", "18905384000157",
    "29203027000163", "59233783000449", "28997632000190", "01449930000190",
    "58295213002383", "14012086000187", "14599034000159", "43894609000750",
    "54589427000104", "01628251000188", "04762861000168", "02198534000108",
    "07387503000100", "10339944000141", "67423152000178", "34597955001323",
    "04292445000143", "26415117000120", "50429810000136", "94316916000522",
    "58752460000156", "16861009000127", "13777004000122", "09123654000187",
    "09095183000140"
]

def consultar_cnpj(cnpj):
    """Consulta um CNPJ na BrasilAPI e retorna os dados"""
    url = f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}"
    
    try:
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            dados = response.json()
            
            # Extrair informações (adaptado para a estrutura da BrasilAPI)
            return {
                "CNPJ": cnpj,
                "Razao_Social": dados.get("razao_social", ""),
                "Nome_Fantasia": dados.get("nome_fantasia", ""),
                "Logradouro": dados.get("logradouro", ""),
                "Numero": dados.get("numero", ""),
                "Complemento": dados.get("complemento", ""),
                "Bairro": dados.get("bairro", ""),
                "Municipio": dados.get("municipio", ""),
                "UF": dados.get("uf", ""),
                "CEP": dados.get("cep", ""),
                "Telefone": dados.get("ddd_telefone_1", ""),  # Pode vir vazio
                "Telefone_2": dados.get("ddd_telefone_2", ""),
                "Email": "",  # Infelizmente a BrasilAPI não retorna e-mail
                "Situacao_Cadastral": dados.get("descricao_situacao_cadastral", ""),
                "Data_Abertura": dados.get("data_inicio_atividade", ""),
                "CNAE_Principal": dados.get("cnae_fiscal_descricao", ""),
            }
        else:
            return {"CNPJ": cnpj, "Erro": f"HTTP {response.status_code}"}
            
    except Exception as e:
        return {"CNPJ": cnpj, "Erro": str(e)}

# Consultar todos os CNPJs
print(f"Iniciando consulta de {len(cnpjs)} CNPJs...")
print("-" * 50)

resultados = []
for i, cnpj in enumerate(cnpjs, 1):
    print(f"Consultando {i}/{len(cnpjs)}: {cnpj}")
    
    resultado = consultar_cnpj(cnpj)
    resultados.append(resultado)
    
    # Aguardar 1 segundo entre consultas para não sobrecarregar a API
    time.sleep(1)

# Converter para DataFrame do pandas
df = pd.DataFrame(resultados)

# Salvar em Excel
arquivo_excel = f"consulta_cnpjs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
df.to_excel(arquivo_excel, index=False)

print("-" * 50)
print(f"✅ Consulta concluída! Arquivo salvo como: {arquivo_excel}")
print(f"📊 Total de registros: {len(df)}")

# Mostrar primeiros resultados
print("\n📋 Primeiros 5 resultados:")
print(df.head(5).to_string())