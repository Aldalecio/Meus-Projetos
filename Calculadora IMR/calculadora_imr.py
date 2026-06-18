import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
import webbrowser
import base64
from datetime import datetime
import ctypes

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==========================================
# CONFIGURAÇÕES E CORES
# ==========================================
COR_AZUL_FUNDO = "#f4f7f9"      
COR_AZUL_HU = "#1a365d"  
COR_AZUL_SECUNDARIO = "#2c4a75"
COR_VERDE_ACAO = "#27ae60"      
COR_VERMELHO_ALERTA = "#c0392b" 
COR_BRANCO = "#ffffff"

OPCOES_IMR = {
    "ID1": {"Até 24h (Meta 100%)": 0.0, "24h-36h (80%)": 0.20, "36h-48h (60%)": 0.40, "Acima 48h (0%)": 1.00},
    "ID2": {"Até 2h (Meta 100%)": 0.0, "2h-4h (80%)": 0.20, "4h-8h (60%)": 0.40, "Acima 8h (0%)": 1.00},
    "IQ1": {"95%-100% (Meta 100%)": 0.0, "85%-94.9% (80%)": 0.20, "Abaixo 85% (0%)": 1.00},
    "IQ2": {"100% (Meta 100%)": 0.0, "90%-99.9% (50%)": 0.50, "Abaixo 90% (0%)": 1.00},
    "ISU1": {"90%-100% (Meta 100%)": 0.0, "70%-89.9% (50%)": 0.50, "Abaixo 70% (0%)": 1.00}
}

CONTRATOS_DADOS = {
    "--- Selecione o Contrato ---": {"sei": "", "empresa": "", "portaria": ""},
    "Contrato nº 10/2026 - WHITE MARTINS": {
        "sei": "23769.004295/2026-54", 
        "empresa": "WHITE MARTINS GASES INDUSTRIAIS DO NORTE LTDA (CNPJ: 34.597.955/0013-23)",
        "portaria": "Portaria - SEI nº 202/2026, de 06 de abril de 2026"
    },
    "Contrato nº 11/2026 - IBG": {
        "sei": "23769.004300/2026-29", 
        "empresa": "IBG INDÚSTRIA BRASILEIRA DE GASES LTDA (CNPJ: 67.423.152/0001-78)",
        "portaria": "Portaria - SEI nº 203/2026, de 06 de abril de 2026"
    }
}

# ==========================================
# FUNÇÕES DE FORMATAÇÃO AUTOMÁTICA
# ==========================================
def formatar_data(event):
    if event.keysym in ('BackSpace', 'Delete', 'Left', 'Right', 'Tab'):
        return
    entry = event.widget
    texto = ''.join(filter(str.isdigit, entry.get()))
    if len(texto) > 8: texto = texto[:8]
    
    if len(texto) >= 5:
        formatado = f"{texto[:2]}/{texto[2:4]}/{texto[4:]}"
    elif len(texto) >= 3:
        formatado = f"{texto[:2]}/{texto[2:]}"
    else:
        formatado = texto
        
    entry.delete(0, tk.END)
    entry.insert(0, formatado)

def formatar_moeda(event):
    if event.keysym in ('Left', 'Right', 'Up', 'Down', 'Home', 'End', 'Tab'):
        return
    texto = entry_valor.get()
    if not texto:
        entry_valor.insert(0, "0,00")
        calcular_dados()
        return
        
    numeros = ''.join(filter(str.isdigit, texto))
    if not numeros:
        numeros = '0'
        
    valor_float = int(numeros) / 100
    valor_formatado = f"{valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    entry_valor.delete(0, tk.END)
    entry_valor.insert(0, valor_formatado)
    entry_valor.icursor(tk.END)
    calcular_dados()

def get_base64_image(path):
    try:
        with open(path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except:
        return ""

# ==========================================
# JANELAS DE METODOLOGIA E PARAMETRIZAÇÃO
# ==========================================
def formatar_texto(txt_widget):
    txt_widget.tag_configure("titulo", font=("Segoe UI", 12, "bold"), foreground=COR_AZUL_HU, spacing1=10, spacing3=5)
    txt_widget.tag_configure("destaque", font=("Segoe UI", 11, "bold"), foreground="#333333")
    txt_widget.tag_configure("alerta", font=("Segoe UI", 11, "bold"), foreground=COR_VERMELHO_ALERTA, spacing1=10)
    txt_widget.tag_configure("normal", font=("Segoe UI", 11), spacing2=4)

def abrir_janela_metodologia():
    janela = tk.Toplevel(app)
    janela.title("Metodologia de Aplicação do IMR")
    janela.geometry("700x550")
    janela.configure(bg=COR_BRANCO)
    
    ttk.Label(janela, text="Metodologia de Medição de Resultados", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground=COR_AZUL_HU).pack(pady=(20, 10))
    txt = tk.Text(janela, wrap="word", bg=COR_BRANCO, relief="flat", padx=30, pady=10)
    txt.pack(fill="both", expand=True)
    formatar_texto(txt)
    
    conteudo = (
        "O IMR é a ferramenta de gestão do contrato. O objetivo é avaliar a qualidade e a eficiência, resultando em adequações no pagamento (glosa) quando as metas não forem alcançadas.\n\n"
        "O ajuste financeiro mensal tem como finalidade primordial adequar o pagamento ao nível de serviço efetivamente prestado.\n\n"
        "O valor do desconto na fatura mensal será a soma das Glosas de cada indicador, sendo o limite máximo global fixado em 7,0%, distribuídos em:\n"
        "▶ I. Desempenho (ID): Máximo 3,0%\n"
        "▶ II. Qualidade (IQ): Máximo 3,0%\n"
        "▶ III. Satisfação do Usuário (ISU): Máximo 1,0%\n\n"
        "Fórmula: Glosa da Variável = (Fator Base de Desconto) X (Peso do Indicador) X (Limite do Bloco)."
    )
    txt.insert("1.0", conteudo, "normal")
    txt.config(state="disabled")

def abrir_janela_parametrizacao():
    janela = tk.Toplevel(app)
    janela.title("Indicadores e Parametrização")
    janela.geometry("750x700")
    janela.configure(bg=COR_BRANCO)
    
    ttk.Label(janela, text="Guia de Indicadores do IMR", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground="#d35400").pack(pady=(20, 5))
    ttk.Label(janela, text="Clique nas dimensões abaixo para expandir as metas e metodologias:", font=("Segoe UI", 10, "italic"), background=COR_BRANCO, foreground="#7f8c8d").pack(pady=(0, 15))
    
    frame_main = tk.Frame(janela, bg=COR_BRANCO)
    frame_main.pack(fill="both", expand=True, padx=20, pady=5)
    
    canvas_param = tk.Canvas(frame_main, bg=COR_BRANCO, highlightthickness=0)
    scroll_param = ttk.Scrollbar(frame_main, orient="vertical", command=canvas_param.yview)
    scrollable_param = tk.Frame(canvas_param, bg=COR_BRANCO)
    
    scrollable_param.bind("<Configure>", lambda e: canvas_param.configure(scrollregion=canvas_param.bbox("all")))
    canvas_param.create_window((0, 0), window=scrollable_param, anchor="nw")
    canvas_param.bind("<Configure>", lambda e: canvas_param.itemconfig(canvas_param.find_withtag("all")[0], width=e.width))
    canvas_param.pack(side="left", fill="both", expand=True); scroll_param.pack(side="right", fill="y"); canvas_param.configure(yscrollcommand=scroll_param.set)
    
    def _on_mousewheel_param(event): canvas_param.yview_scroll(int(-1*(event.delta/120)), "units")
    janela.bind("<MouseWheel>", _on_mousewheel_param)

    param_dados = [
        ("DIMENSÃO I: DESEMPENHO (Máx 3,0%)", [
            ("ID1 - Tempo de Atendimento para Fornecimento (OS)\n", "destaque"),
            ("Meta: 24h | Peso: 0.60\n", "normal"),
            ("Compara a data/hora da solicitação (SFH) e a efetiva entrega.\n\n", "normal"),
            ("ID2 - Tempo de Atendimento para Manutenção Corretiva\n", "destaque"),
            ("Meta: 2h | Peso: 0.40\n", "normal"),
            ("Compara a hora da comunicação e o início da intervenção técnica.", "normal")
        ], 8),
        ("DIMENSÃO II: QUALIDADE (Máx 3,0%)", [
            ("IQ1 - Integridade e Manutenção do Comodato\n", "destaque"),
            ("Meta: 95% | Peso: 0.70\n", "normal"),
            ("Mede conformidade do comodato: perfeito estado, teste hidrostático em dia.\n\n", "normal"),
            ("IQ2 - Conformidade com Normas de Segurança\n", "destaque"),
            ("Meta: 100% | Peso: 0.30\n", "normal"),
            ("Uso de EPIs, carga/descarga segura e proibição de transvase no local.", "normal")
        ], 8),
        ("DIMENSÃO III: SATISFAÇÃO DO USUÁRIO (Máx 1,0%)", [
            ("ISU1 - Prontidão e Disponibilidade dos Canais de Comunicação\n", "destaque"),
            ("Meta: 90% | Peso: 1.00\n", "normal"),
            ("Verifica se e-mail/telefone é respondido tempestivamente (em até 2h).", "normal")
        ], 5)
    ]

    def criar_acordeao(titulo, blocos_texto, altura_linhas):
        frame_item = tk.Frame(scrollable_param, bg=COR_BRANCO); frame_item.pack(fill="x", pady=4, padx=5)
        btn = tk.Button(frame_item, text=f"▶  {titulo}", font=("Segoe UI", 11, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU, relief="flat", anchor="w", padx=15, pady=10, cursor="hand2")
        btn.pack(fill="x")
        frame_conteudo = tk.Frame(frame_item, bg=COR_BRANCO, highlightbackground="#e1e8ed", highlightthickness=1)
        txt = tk.Text(frame_conteudo, wrap="word", bg=COR_BRANCO, relief="flat", height=altura_linhas, padx=15, pady=15)
        formatar_texto(txt)
        for texto_pedaco, tag in blocos_texto: txt.insert(tk.END, texto_pedaco, tag)
        txt.config(state="disabled"); txt.pack(fill="x")
        
        def toggle(b=btn, c=frame_conteudo):
            if c.winfo_ismapped():
                c.pack_forget(); b.config(text=b.cget("text").replace("▼", "▶"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU)
            else:
                c.pack(fill="x"); b.config(text=b.cget("text").replace("▶", "▼"), bg=COR_AZUL_HU, fg=COR_BRANCO)
        btn.config(command=toggle)

    for titulo, conteudo, linhas in param_dados: criar_acordeao(titulo, conteudo, linhas)

# ==========================================
# LÓGICA E INTERFACE
# ==========================================
def ao_selecionar_contrato(event):
    d = CONTRATOS_DADOS.get(var_contrato.get())
    if d:
        entry_sei.config(state="normal"); entry_sei.delete(0, tk.END)
        entry_sei.insert(0, d["sei"]); entry_sei.config(state="readonly")
        
        entry_empresa.config(state="normal"); entry_empresa.delete(0, tk.END)
        entry_empresa.insert(0, d["empresa"]); entry_empresa.config(state="readonly")

def calcular_dados(*args):
    try: v_fatura = float(entry_valor.get().replace(".", "").replace(",", "."))
    except: v_fatura = 0.0
    
    g_id = ((OPCOES_IMR["ID1"].get(cb_id1.get(), 0) * 0.6) + (OPCOES_IMR["ID2"].get(cb_id2.get(), 0) * 0.4)) * 3.0
    g_iq = ((OPCOES_IMR["IQ1"].get(cb_iq1.get(), 0) * 0.7) + (OPCOES_IMR["IQ2"].get(cb_iq2.get(), 0) * 0.3)) * 3.0
    g_isu = (OPCOES_IMR["ISU1"].get(cb_isu1.get(), 0) * 1.0) * 1.0
    
    total_perc = min(g_id + g_iq + g_isu, 7.0)
    v_glosa = v_fatura * (total_perc / 100)
    
    lbl_perc_final.config(text=f"{total_perc:.2f}%".replace(".", ","))
    lbl_valor_glosa.config(text=f"R$ {v_glosa:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    
    cor_destaque = COR_VERMELHO_ALERTA if total_perc > 0 else COR_VERDE_ACAO
    frame_pontos.config(bg=cor_destaque)
    lbl_perc_final.config(bg=cor_destaque)
    lbl_valor_glosa.config(fg=cor_destaque)
    
    return total_perc, v_glosa, v_fatura - v_glosa

def obter_pasta_relatorios():
    p = os.path.join(os.path.expanduser("~"), "Documents", "IMR_Gases_HU")
    if not os.path.exists(p): os.makedirs(p)
    return p

# ==========================================
# GERADOR DE PDF / HTML (ESTÉTICA OFICIAL - CORRIGIDO)
# ==========================================
def gerar_relatorio():
    perc, v_g, v_liq = calcular_dados()
    d = CONTRATOS_DADOS.get(var_contrato.get())
    
    if not d or not d["sei"]:
        messagebox.showwarning("Atenção", "Selecione um contrato antes de gerar o relatório.")
        return
        
    agora = datetime.now().strftime("%d/%m/%Y às %H:%M")
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    hoje = datetime.now()
    data_extensa = f"Campina Grande - PB, {hoje.day} de {meses[hoje.month - 1]} de {hoje.year}"
    
    img_b64 = get_base64_image(resource_path("logo.png"))
    tag_imagem = f'<img src="data:image/png;base64,{img_b64}" alt="Logo HU" style="max-height: 70px; display: block; margin: 0 auto 15px auto;">' if img_b64 else ''
    
    # Formatação blindada das variáveis numéricas para não quebrar o CSS
    v_bruto_str = entry_valor.get()
    perc_str = f"{perc:.2f}".replace(".", ",")
    v_g_str = f"{v_g:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    v_liq_str = f"{v_liq:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Times New Roman', Times, serif;
            color: #333333;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px;
            line-height: 1.6;
        }}
        
        /* CABEÇALHO */
        .cabecalho {{
            text-align: center;
            margin-bottom: 30px;
        }}
        .instituicao {{
            font-family: Arial, sans-serif;
            font-size: 11pt;
            font-weight: bold;
            color: #555555;
            letter-spacing: 1px;
            margin-bottom: 5px;
        }}
        .titulo {{
            font-family: Arial, sans-serif;
            font-size: 16pt;
            font-weight: bold;
            color: #1a365d;
            margin: 10px 0;
            text-transform: uppercase;
        }}

        /* BLOCOS DE INFORMAÇÃO */
        .info-bloco {{
            margin-bottom: 15px;
            font-size: 11pt;
            text-align: left;
        }}
        .info-bloco-justificado {{
            margin-bottom: 15px;
            font-size: 11pt;
            text-align: justify;
        }}
        .info-titulo {{
            font-family: Arial, sans-serif;
            font-weight: bold;
            color: #222222;
        }}
        
        /* TÍTULOS DE SEÇÃO */
        .secao-titulo {{
            font-family: Arial, sans-serif;
            font-size: 12pt;
            font-weight: bold;
            color: #1a365d;
            margin-top: 40px;
            margin-bottom: 15px;
            border-bottom: 1px solid #1a365d;
            padding-bottom: 5px;
        }}

        /* TABELAS */
        table {{
            width: 100%;
            border-collapse: collapse;
            font-family: Arial, sans-serif;
            font-size: 10pt;
            margin-bottom: 20px;
        }}
        th, td {{
            border: 1px solid #cccccc;
            padding: 10px;
            vertical-align: middle;
        }}
        th {{
            background-color: #f0f4f8;
            color: #1a365d;
            font-weight: bold;
            text-align: center;
        }}
        td.center {{ text-align: center; }}
        td.right {{ text-align: right; }}
        
        /* DEMONSTRATIVO FINANCEIRO */
        .finance-table th {{
            text-align: left;
        }}
        .linha-destaque td {{
            background-color: #1a365d;
            color: #ffffff;
            font-weight: bold;
            font-size: 11pt;
            border: 1px solid #1a365d;
        }}
        
        /* ASSINATURA */
        .assinatura-area {{
            margin-top: 80px;
            text-align: center;
            page-break-inside: avoid;
        }}
        .data-texto {{
            font-family: 'Times New Roman', Times, serif;
            font-size: 12pt;
            margin-bottom: 60px;
        }}
        .linha-assinatura {{
            border-top: 1px solid #000000;
            width: 350px;
            margin: 0 auto 5px auto;
        }}
        .assinatura-nome {{
            font-family: Arial, sans-serif;
            font-weight: bold;
            font-size: 11pt;
            margin-bottom: 2px;
        }}
        .assinatura-cargo {{
            font-family: Arial, sans-serif;
            font-size: 10pt;
            color: #444444;
        }}

    </style>
</head>
<body>

    <div class="cabecalho">
        {tag_imagem}
        <div class="instituicao">HOSPITAL UNIVERSITÁRIO ALCIDES CARNEIRO - HU BRASIL</div>
        <div class="titulo">RELATÓRIO DE MEDIÇÃO DE RESULTADOS – IMR</div>
    </div>

    <div class="info-bloco">
        <span class="info-titulo">Processo Administrativo SEI:</span> {d['sei']}
    </div>
    
    <div class="info-bloco">
        <span class="info-titulo">Data e Hora da Geração:</span> {agora}
    </div>

    <div class="info-bloco-justificado">
        <span class="info-titulo">Base Normativa:</span> Aferição realizada em estrita conformidade com a Orientação SEI nº 10/2025/GAD e especificações técnicas do Termo de Referência anexo. Este documento constitui instrumento de apuração objetiva para fins de adequação de pagamento.
    </div>

    <div class="info-bloco">
        <span class="info-titulo">Contratada:</span> {d['empresa']}
    </div>

    <div class="info-bloco">
        <span class="info-titulo">Objeto:</span> Gases medicinais e farmacêuticos com comodato de cilindros e tanques criogênicos para armazenamento.
    </div>

    <div class="info-bloco">
        <span class="info-titulo">Período de Medição:</span> {entry_ini.get()} a {entry_fim.get()}
    </div>

    <div class="secao-titulo">I – PARÂMETROS AVALIADOS</div>
    <table>
        <tr>
            <th width="8%">#</th>
            <th width="42%">Dimensão / Indicador</th>
            <th width="35%">Resultado do Mês (Enquadramento)</th>
            <th width="15%">Desconto (Glosa)</th>
        </tr>
        <tr>
            <td class="center">1</td>
            <td>ID1 - Tempo para Fornecimento (OS)</td>
            <td>{cb_id1.get()}</td>
            <td class="center" rowspan="2">Até 3%</td>
        </tr>
        <tr>
            <td class="center">2</td>
            <td>ID2 - Manutenção Corretiva</td>
            <td>{cb_id2.get()}</td>
        </tr>
        <tr>
            <td class="center">3</td>
            <td>IQ1 - Integridade do Comodato</td>
            <td>{cb_iq1.get()}</td>
            <td class="center" rowspan="2">Até 3%</td>
        </tr>
        <tr>
            <td class="center">4</td>
            <td>IQ2 - Normas de Segurança</td>
            <td>{cb_iq2.get()}</td>
        </tr>
        <tr>
            <td class="center">5</td>
            <td>ISU1 - Canais de Comunicação</td>
            <td>{cb_isu1.get()}</td>
            <td class="center">Até 1%</td>
        </tr>
    </table>

    <div class="secao-titulo">II – DEMONSTRATIVO FINANCEIRO DA MEDIÇÃO</div>
    <table class="finance-table">
        <tr>
            <th width="75%">Descrição do Lançamento</th>
            <th width="25%" class="right">Valores (R$)</th>
        </tr>
        <tr>
            <td>1. Valor Bruto da Fatura / Medição</td>
            <td class="right">R$ {v_bruto_str}</td>
        </tr>
        <tr>
            <td>2. Fator de Desconto Total (Glosa)</td>
            <td class="right" style="color: #c0392b;">- {perc_str}%</td>
        </tr>
        <tr>
            <td>3. Valor do Desconto Aplicado</td>
            <td class="right" style="color: #c0392b;">- R$ {v_g_str}</td>
        </tr>
        <tr class="linha-destaque">
            <td>4. VALOR LÍQUIDO A PAGAR</td>
            <td class="right">R$ {v_liq_str}</td>
        </tr>
    </table>

    <div class="assinatura-area">
        <div class="data-texto">{data_extensa}</div>
        <div class="linha-assinatura"></div>
        <div class="assinatura-nome">Tatiany Fernandes Quirino</div>
        <div class="assinatura-cargo">
            Gestora do Contrato - Mat. SIAPE 125****<br>
            {d['portaria']}
        </div>
    </div>

</body>
</html>"""

    # Salvamento do arquivo HTML
    path = os.path.join(obter_pasta_relatorios(), f"IMR_{d['sei'].replace('/','_').replace('.','_')}.html")
    
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
        
    webbrowser.open(f"file://{path}")

def limpar_tudo():
    var_contrato.set("--- Selecione o Contrato ---")
    entry_sei.config(state="normal"); entry_sei.delete(0, tk.END)
    entry_empresa.config(state="normal"); entry_empresa.delete(0, tk.END); entry_empresa.config(state="readonly")
    entry_ini.delete(0, tk.END); entry_fim.delete(0, tk.END)
    entry_valor.delete(0, tk.END); entry_valor.insert(0, "0,00")
    cb_id1.current(0); cb_id2.current(0); cb_iq1.current(0); cb_iq2.current(0); cb_isu1.current(0)
    calcular_dados()
    canvas.yview_moveto(0)

# ==========================================
# CONSTRUÇÃO DA TELA PRINCIPAL
# ==========================================
try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('hu.imr.gases.1.0')
except: pass

app = tk.Tk(); app.title("Sistema de Medição de Resultados (IMR) - HU BRASIL"); app.geometry("1000x900"); app.configure(bg=COR_AZUL_HU)
try:
    img_icone = tk.PhotoImage(file=resource_path("logo.png"))
    app.iconphoto(True, img_icone)
except: pass

style = ttk.Style()
style.theme_use('clam')
style.configure("Card.TFrame", background=COR_BRANCO)
style.configure("TLabelframe", background=COR_BRANCO, bordercolor="#cccccc")
style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"), foreground=COR_AZUL_HU, background=COR_BRANCO)

main = tk.Frame(app, bg=COR_AZUL_HU); main.pack(fill="both", expand=True, padx=10, pady=10)
canvas = tk.Canvas(main, bg=COR_AZUL_FUNDO, highlightthickness=0)
scr = ttk.Scrollbar(main, orient="vertical", command=canvas.yview); canvas.pack(side="left", fill="both", expand=True)
scr.pack(side="right", fill="y"); canvas.configure(yscrollcommand=scr.set)
f = tk.Frame(canvas, bg=COR_AZUL_FUNDO); canvas.create_window((0,0), window=f, anchor="nw")
f.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
app.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

# CABEÇALHO DA INTERFACE
head = tk.Frame(f, bg=COR_BRANCO, pady=20); head.pack(fill="x", pady=(0,20))
try: 
    img_logo = tk.PhotoImage(file=resource_path("logo.png")).subsample(2, 2)
    tk.Label(head, image=img_logo, bg=COR_BRANCO).pack(side="right", padx=30)
except: pass
tk.Label(head, text="ÍNDICE DE MEDIÇÃO DE RESULTADOS", font=("Segoe UI", 24, "bold"), fg=COR_AZUL_HU, bg=COR_BRANCO).pack(anchor="w", padx=30)
tk.Label(head, text="Ferramenta de Apoio Técnico para Aferição de IMR / Glosa", font=("Segoe UI", 11), fg="#7f8c8d", bg=COR_BRANCO).pack(anchor="w", padx=30)

# BLOCO: DADOS DO CONTRATO
id_f = tk.Frame(f, bg=COR_BRANCO, padx=20, pady=20, highlightbackground="#ddd", highlightthickness=1); id_f.pack(fill="x", padx=30)
tk.Label(id_f, text="Contrato:", font=("Segoe UI", 10, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU).grid(row=0, column=0, sticky="w", pady=5)
var_contrato = tk.StringVar(value="--- Selecione o Contrato ---")
cb_c = ttk.Combobox(id_f, textvariable=var_contrato, values=list(CONTRATOS_DADOS.keys()), state="readonly", width=50, font=("Segoe UI", 10))
cb_c.grid(row=0, column=1, sticky="w", padx=10); cb_c.bind("<<ComboboxSelected>>", ao_selecionar_contrato)

tk.Button(id_f, text="📘 Metodologia", font=("Segoe UI", 9, "bold"), bg=COR_AZUL_SECUNDARIO, fg="white", relief="flat", command=abrir_janela_metodologia).grid(row=0, column=2, padx=5)
tk.Button(id_f, text="📙 Parametrização", font=("Segoe UI", 9, "bold"), bg="#e67e22", fg="white", relief="flat", command=abrir_janela_parametrizacao).grid(row=0, column=3, padx=5)

tk.Label(id_f, text="SEI nº:", font=("Segoe UI", 10, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU).grid(row=1, column=0, sticky="w", pady=5)
entry_sei = ttk.Entry(id_f, width=25, font=("Segoe UI", 10)); entry_sei.grid(row=1, column=1, sticky="w", padx=10)

tk.Label(id_f, text="Empresa:", font=("Segoe UI", 10, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU).grid(row=2, column=0, sticky="w", pady=5)
entry_empresa = ttk.Entry(id_f, width=80, font=("Segoe UI", 10), state="readonly"); entry_empresa.grid(row=2, column=1, columnspan=3, sticky="w", padx=10)

# BLOCO: PERÍODO E VALOR
p_f = ttk.LabelFrame(f, text=" 1. Base de Cálculo da Fatura Mensal "); p_f.pack(fill="x", padx=30, pady=10, ipadx=10, ipady=10)
frame_p_in = ttk.Frame(p_f, style="Card.TFrame"); frame_p_in.pack(fill="x", padx=15, pady=10)

tk.Label(frame_p_in, text="Período Medição: de", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left")
entry_ini = ttk.Entry(frame_p_in, width=12, font=("Segoe UI", 11)); entry_ini.pack(side="left", padx=5); entry_ini.bind("<KeyRelease>", formatar_data)
tk.Label(frame_p_in, text="até", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left")
entry_fim = ttk.Entry(frame_p_in, width=12, font=("Segoe UI", 11)); entry_fim.pack(side="left", padx=5); entry_fim.bind("<KeyRelease>", formatar_data)

tk.Label(frame_p_in, text="Valor Bruto da Medição (R$):", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left", padx=(30, 5))
entry_valor = ttk.Entry(frame_p_in, width=20, font=("Segoe UI", 12)); entry_valor.insert(0, "0,00"); entry_valor.pack(side="left"); entry_valor.bind("<KeyRelease>", formatar_moeda)

# BLOCO: INDICADORES
ind_f = ttk.LabelFrame(f, text=" 2. Aferição dos Indicadores (Preenchimento do Gestor) "); ind_f.pack(fill="x", padx=30, pady=10, ipadx=10, ipady=10)
def add_ind(titulo, desc, opcoes):
    fr = ttk.Frame(ind_f, style="Card.TFrame"); fr.pack(fill="x", padx=15, pady=6)
    tk.Label(fr, text=titulo, font=("Segoe UI", 10, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU, width=6, anchor="w").pack(side="left")
    tk.Label(fr, text=desc, font=("Segoe UI", 10), bg=COR_BRANCO, width=45, anchor="w").pack(side="left")
    c = ttk.Combobox(fr, values=list(opcoes.keys()), state="readonly", width=55, font=("Segoe UI", 10))
    c.current(0); c.pack(side="left", padx=10); c.bind("<<ComboboxSelected>>", calcular_dados); return c

tk.Label(ind_f, text="I. DIMENSÃO DE DESEMPENHO (Máx. 3%)", font=("Segoe UI", 10, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU, anchor="w").pack(fill="x", padx=15, pady=(10,5))
cb_id1 = add_ind("ID1", "Tempo para Fornecimento (OS) - Meta: 24h", OPCOES_IMR["ID1"])
cb_id2 = add_ind("ID2", "Tempo para Manutenção Corretiva - Meta: 2h", OPCOES_IMR["ID2"])

tk.Label(ind_f, text="II. DIMENSÃO DE QUALIDADE (Máx. 3%)", font=("Segoe UI", 10, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU, anchor="w").pack(fill="x", padx=15, pady=(15,5))
cb_iq1 = add_ind("IQ1", "Integridade e Manutenção do Comodato - Meta: 95%", OPCOES_IMR["IQ1"])
cb_iq2 = add_ind("IQ2", "Conformidade com Normas de Segurança - Meta: 100%", OPCOES_IMR["IQ2"])

tk.Label(ind_f, text="III. SATISFAÇÃO DO USUÁRIO (Máx. 1%)", font=("Segoe UI", 10, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU, anchor="w").pack(fill="x", padx=15, pady=(15,5))
cb_isu1 = add_ind("ISU1", "Prontidão nos Canais de Comunicação - Meta: 90%", OPCOES_IMR["ISU1"])

# BLOCO: RODAPÉ
rodape = tk.Frame(f, bg=COR_BRANCO, highlightbackground="#ddd", highlightthickness=1); rodape.pack(fill="x", padx=30, pady=20, ipadx=20, ipady=20)
rt = tk.Frame(rodape, bg=COR_BRANCO); rt.pack(side="left", expand=True, fill="both")
tk.Label(rt, text="ADEQUAÇÃO NO PAGAMENTO (GLOSA)", font=("Segoe UI", 12, "bold"), fg="#7f8c8d", bg=COR_BRANCO).pack(anchor="w")
lbl_valor_glosa = tk.Label(rt, text="R$ 0,00", font=("Segoe UI", 26, "bold"), fg=COR_VERDE_ACAO, bg=COR_BRANCO); lbl_valor_glosa.pack(anchor="w", pady=5)

frame_pontos = tk.Frame(rodape, bg=COR_VERDE_ACAO, padx=20, pady=10); frame_pontos.pack(side="right", padx=(20, 0))
tk.Label(frame_pontos, text="DESCONTO TOTAL", font=("Segoe UI", 10), fg="white", bg=COR_VERDE_ACAO).pack()
lbl_perc_final = tk.Label(frame_pontos, text="0,00%", font=("Segoe UI", 32, "bold"), fg="white", bg=COR_VERDE_ACAO); lbl_perc_final.pack()

# BOTÕES DE AÇÃO
fb = ttk.Frame(f, style="Fundo.TFrame"); fb.pack(fill="x", padx=30, pady=(0, 20))
tk.Button(fb, text="LIMPAR DADOS", font=("Segoe UI", 11, "bold"), bg="#95a5a6", fg="white", relief="flat", command=limpar_tudo, height=2, width=20).pack(side="left", padx=(0, 10))
tk.Button(fb, text="🖨️ GERAR E ARQUIVAR RELATÓRIO DO IMR (PDF)", font=("Segoe UI", 12, "bold"), bg=COR_VERDE_ACAO, fg="white", relief="flat", command=gerar_relatorio, height=2).pack(side="left", expand=True, fill="x")

tk.Label(f, text="Sistema Eletrônico de Aferição de IMR | Corregedoria da HU Brasil", font=("Segoe UI", 9), fg="#999", bg=COR_AZUL_FUNDO).pack(side="bottom", pady=20)

app.mainloop()