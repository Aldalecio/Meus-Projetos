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
COR_LARANJA_ALERTA = "#d35400"
COR_BRANCO = "#ffffff"

# ==========================================
# ESTADO GLOBAL DO SISTEMA
# ==========================================
estado_ind1 = {
    "oc_ponto": "0", "efetivo": "116", "oc_vestimenta": "0", "oc_comunicacao": "0", "oc_equipamentos": "0"
}
estado_ind2 = {
    "oc_postos": "0"
}
estado_ind3 = {
    "rnv": "0"
}

janela_ind1_aberta = None
janela_ind2_aberta = None
janela_ind3_aberta = None

# ==========================================
# FUNÇÕES DE FORMATAÇÃO AUTOMÁTICA
# ==========================================
def formatar_data(event):
    if event.keysym in ('BackSpace', 'Delete', 'Left', 'Right', 'Tab'): return
    entry = event.widget
    texto = ''.join(filter(str.isdigit, entry.get()))
    if len(texto) > 8: texto = texto[:8]
    if len(texto) >= 5: formatado = f"{texto[:2]}/{texto[2:4]}/{texto[4:]}"
    elif len(texto) >= 3: formatado = f"{texto[:2]}/{texto[2:]}"
    else: formatado = texto
    entry.delete(0, tk.END); entry.insert(0, formatado)

def formatar_moeda(event):
    if event.keysym in ('Left', 'Right', 'Up', 'Down', 'Home', 'End', 'Tab'): return
    texto = entry_valor.get()
    if not texto:
        entry_valor.insert(0, "0,00"); calcular_dados()
        return
    numeros = ''.join(filter(str.isdigit, texto))
    if not numeros: numeros = '0'
    valor_float = int(numeros) / 100
    valor_formatado = f"{valor_float:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    entry_valor.delete(0, tk.END); entry_valor.insert(0, valor_formatado); entry_valor.icursor(tk.END)
    calcular_dados()

def get_base64_image(path):
    try:
        with open(path, "rb") as img_file: return base64.b64encode(img_file.read()).decode('utf-8')
    except: return ""

def formatar_texto(txt_widget):
    txt_widget.tag_configure("titulo", font=("Segoe UI", 12, "bold"), foreground=COR_AZUL_HU, spacing1=10, spacing3=5)
    txt_widget.tag_configure("destaque", font=("Segoe UI", 11, "bold"), foreground="#333333")
    txt_widget.tag_configure("normal", font=("Segoe UI", 11), spacing2=4)

# ==========================================
# JANELAS DE METODOLOGIA E PARAMETRIZAÇÃO
# ==========================================
def abrir_janela_metodologia():
    janela = tk.Toplevel(app); janela.title("Metodologia do IMR"); janela.geometry("750x600"); janela.configure(bg=COR_BRANCO)
    ttk.Label(janela, text="Metodologia de Medição de Resultados", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground=COR_AZUL_HU).pack(pady=(20, 10))
    txt = tk.Text(janela, wrap="word", bg=COR_BRANCO, relief="flat", padx=30, pady=10); txt.pack(fill="both", expand=True); formatar_texto(txt)
    conteudo = (
        "O IMR é a ferramenta de gestão do contrato, avaliando a qualidade e gerando adequações no pagamento (glosa).\n\n"
        "▶ INDICADOR 01: DESEMPENHO DA EQUIPE (Teto 4%)\n"
        "Avalia a conduta da força de trabalho em 4 dimensões. A assiduidade usa o Índice de Pontualidade da Equipe (IPE).\n\n"
        "▶ INDICADOR 02: QUALIDADE DO SERVIÇO (Teto 3%)\n"
        "Foco na Continuidade Operacional. Avalia a garantia de cobertura ininterrupta. Não há tolerância para postos descobertos.\n\n"
        "▶ INDICADOR 03: SATISFAÇÃO DO USUÁRIO (Teto 3%)\n"
        "Avalia a qualidade percebida no atendimento, baseada exclusivamente em Reclamações Negativas Validadas (RNV).\n"
    )
    txt.insert("1.0", conteudo, "normal"); txt.config(state="disabled")

def abrir_janela_parametrizacao():
    janela = tk.Toplevel(app); janela.title("Parametrização"); janela.geometry("850x650"); janela.configure(bg=COR_BRANCO)
    ttk.Label(janela, text="Guia de Parametrização do IMR", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground="#d35400").pack(pady=(20, 5))
    txt = tk.Text(janela, wrap="word", bg=COR_BRANCO, relief="flat", padx=30, pady=10); txt.pack(fill="both", expand=True); formatar_texto(txt)
    tabela = (
        "▶ IND 1 - DESEMPENHO (TETO 4,00%)\n"
        "• Pontualidade (Máx: 1,20%): IPE >=95% (0%) | 90-94% (0,40%) | 85-89% (0,80%) | <85% (1,20%)\n"
        "• Vestimenta (Máx: 0,80%): <=5 (0%) | 6-10 (0,25%) | 11-15 (0,50%) | >15 (0,80%)\n"
        "• Comunicações (Máx: 0,80%): <=2 (0%) | 3-4 (0,25%) | 5-7 (0,50%) | >7 (0,80%)\n"
        "• Equipamentos (Máx: 1,20%): <=3 (0%) | 4-6 (0,40%) | 7-9 (0,80%) | >9 (1,20%)\n\n"
        "▶ IND 2 - CONTINUIDADE OPERACIONAL (TETO 3,00%)\n"
        "• Postos Descobertos: 0 (0%) | 1-3 (0,75%) | 4-6 (1,50%) | 7-9 (2,25%) | >=10 (3,00%)\n\n"
        "▶ IND 3 - SATISFAÇÃO DO USUÁRIO (TETO 3,00%)\n"
        "• RNVs: <=33 (0%) | 34-45 (1,00%) | 46-55 (1,50%) | 56-65 (2,00%) | >65 (3,00%)\n"
    )
    txt.insert(tk.END, tabela, "normal"); txt.config(state="disabled")

# ==========================================
# JANELAS DE PREENCHIMENTO (IND 1, 2 e 3)
# ==========================================
def copiar_prompt_ia():
    prompt = (
        "Atua como um auditor de fiscalização de contratos administrativos e analisa o espelho de ponto eletrónico em formato PDF que estou a enviar.\n\n"
        "Precisas de me fornecer EXATAMENTE duas informações, com base na metodologia do nosso IMR:\n"
        "1. O número total de colaboradores (efetivo listado no documento).\n"
        "2. O somatório de OCORRÊNCIAS DE IMPONTUALIDADE cometidas por toda a equipa.\n\n"
        "🚨 REGRAS OBRIGATÓRIAS PARA CONTAR OCORRÊNCIAS:\n"
        "- DESCONSIDERA os 10 minutos na entrada e os 10 minutos na saída. Só é uma ocorrência se ultrapassar este tempo.\n"
        "- Atraso na Entrada: Conta 1 ocorrência APENAS se o registo for SUPERIOR a 10 minutos do horário contratual de início do turno.\n"
        "- Saída Antecipada: Conta 1 ocorrência APENAS se o registo for SUPERIOR a 10 minutos de antecedência do horário contratual de fim do turno.\n"
        "- EXCLUSÕES (NÃO CONTA COMO OCORRÊNCIA): Faltas de dias inteiros, atestados médicos, licenças ou dias de folga/feriado.\n\n"
        "Devolve a resposta de forma curta e direta com os dois totais obtidos."
    )
    app.clipboard_clear()
    app.clipboard_append(prompt)
    app.update()
    messagebox.showinfo("Prompt Copiado", "O texto para a IA foi copiado!\n\nAbre a tua ferramenta (Gemini, ChatGPT), cola o texto e anexa o ficheiro PDF do ponto.")

def abrir_janela_ind1():
    global janela_ind1_aberta
    if janela_ind1_aberta is not None and janela_ind1_aberta.winfo_exists(): janela_ind1_aberta.lift(); return
    janela_ind1_aberta = tk.Toplevel(app); janela_ind1_aberta.title("Indicador 1: Desempenho"); janela_ind1_aberta.geometry("800x650"); janela_ind1_aberta.configure(bg=COR_AZUL_FUNDO)
    
    header = tk.Frame(janela_ind1_aberta, bg=COR_BRANCO, pady=15); header.pack(fill="x")
    tk.Label(header, text="Aferição: Desempenho e Postura da Equipa", font=("Segoe UI", 14, "bold"), fg=COR_AZUL_HU, bg=COR_BRANCO).pack()
    
    main_frame = tk.Frame(janela_ind1_aberta, bg=COR_AZUL_FUNDO); main_frame.pack(fill="both", expand=True, padx=20, pady=10)
    canvas_ind1 = tk.Canvas(main_frame, bg=COR_AZUL_FUNDO, highlightthickness=0)
    scr_ind1 = ttk.Scrollbar(main_frame, orient="vertical", command=canvas_ind1.yview)
    scroll_f = tk.Frame(canvas_ind1, bg=COR_AZUL_FUNDO)
    scroll_f.bind("<Configure>", lambda e: canvas_ind1.configure(scrollregion=canvas_ind1.bbox("all")))
    canvas_ind1.create_window((0, 0), window=scroll_f, anchor="nw", width=730)
    canvas_ind1.configure(yscrollcommand=scr_ind1.set); canvas_ind1.pack(side="left", fill="both", expand=True); scr_ind1.pack(side="right", fill="y")
    janela_ind1_aberta.bind("<MouseWheel>", lambda e: canvas_ind1.yview_scroll(int(-1*(e.delta/120)), "units"))

    def criar_entrada(parent, texto, chave_estado, largura=8):
        f = tk.Frame(parent, bg=COR_BRANCO); f.pack(fill="x", pady=5)
        tk.Label(f, text=texto, font=("Segoe UI", 10), bg=COR_BRANCO, anchor="w", width=55).pack(side="left", padx=10)
        e = ttk.Entry(f, width=largura, font=("Segoe UI", 11), justify="center"); e.insert(0, estado_ind1[chave_estado]); e.pack(side="right", padx=10)
        def atualizar(event):
            txt = e.get()
            if not txt.isdigit() and txt != "": e.delete(0, tk.END); e.insert(0, ''.join(filter(str.isdigit, txt)))
            estado_ind1[chave_estado] = e.get() if e.get() != "" else "0"; calcular_dados()
        e.bind("<KeyRelease>", atualizar)

    # FRAME DA VAR 1 (Pontualidade) - Com o Botão "Prompt"
    lf1 = ttk.LabelFrame(scroll_f, text=" Var 1: Pontualidade (Peso 30%) ")
    lf1.pack(fill="x", pady=10, ipadx=10, ipady=10)
    
    f_top_lf1 = tk.Frame(lf1, bg=COR_BRANCO)
    f_top_lf1.pack(fill="x", padx=10, pady=5)
    tk.Label(f_top_lf1, text="Cálculo pelo Índice de Pontualidade da Equipa (IPE). Meta >= 95%.", font=("Segoe UI", 9, "italic"), fg="#555", bg=COR_BRANCO).pack(side="left")
    btn_prompt = tk.Button(f_top_lf1, text="Prompt", font=("Segoe UI", 9, "bold"), bg=COR_AZUL_SECUNDARIO, fg="white", relief="flat", cursor="hand2", command=copiar_prompt_ia)
    btn_prompt.pack(side="right")

    criar_entrada(lf1, "Efetivo Total Ativo no Mês (Nº de Colaboradores):", "efetivo")
    criar_entrada(lf1, "Somatório de Ocorrências (Atrasos/Saídas antecipadas):", "oc_ponto")

    lf2 = ttk.LabelFrame(scroll_f, text=" Var 2: Uniformização (Peso 20%) "); lf2.pack(fill="x", pady=10, ipadx=10, ipady=10)
    criar_entrada(lf2, "Nº Flagrantes validados (Falta de Uniforme/Crachá):", "oc_vestimenta")

    lf3 = ttk.LabelFrame(scroll_f, text=" Var 3: Comunicações (Peso 20%) "); lf3.pack(fill="x", pady=10, ipadx=10, ipady=10)
    criar_entrada(lf3, "Nº E-mails/ofícios respondidos fora do prazo:", "oc_comunicacao")

    lf4 = ttk.LabelFrame(scroll_f, text=" Var 4: Equipamentos (Peso 30%) "); lf4.pack(fill="x", pady=10, ipadx=10, ipady=10)
    criar_entrada(lf4, "Nº Ocorrências (Equipamentos inoperantes/faltantes):", "oc_equipamentos")

    tk.Button(janela_ind1_aberta, text="SALVAR E FECHAR", font=("Segoe UI", 11, "bold"), bg=COR_VERDE_ACAO, fg=COR_BRANCO, relief="flat", command=janela_ind1_aberta.destroy, height=2).pack(fill="x", side="bottom")

def abrir_janela_ind2():
    global janela_ind2_aberta
    if janela_ind2_aberta is not None and janela_ind2_aberta.winfo_exists(): janela_ind2_aberta.lift(); return
    janela_ind2_aberta = tk.Toplevel(app); janela_ind2_aberta.title("Indicador 2: Qualidade do Serviço"); janela_ind2_aberta.geometry("700x450"); janela_ind2_aberta.configure(bg=COR_AZUL_FUNDO)
    
    tk.Label(janela_ind2_aberta, text="Aferição: Continuidade Operacional", font=("Segoe UI", 14, "bold"), fg=COR_AZUL_HU, bg=COR_BRANCO, pady=15).pack(fill="x")
    mf = ttk.Frame(janela_ind2_aberta, style="Card.TFrame"); mf.pack(fill="both", expand=True, padx=30, pady=20)
    tk.Label(mf, text="Insere o número total de postos de trabalho que permaneceram DESCOBERTOS (sem substituição/cobertura) no mês. Cada dia sem profissional num posto = 1 ocorrência.", font=("Segoe UI", 10), bg=COR_BRANCO, fg="#555", wraplength=600).pack(pady=20, padx=20)
    
    inf = tk.Frame(mf, bg=COR_BRANCO); inf.pack(pady=10)
    tk.Label(inf, text="Qtd. Postos Descobertos:", font=("Segoe UI", 12, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU).pack(side="left", padx=10)
    ent_ind2 = ttk.Entry(inf, width=8, font=("Segoe UI", 14, "bold"), justify="center"); ent_ind2.insert(0, estado_ind2["oc_postos"]); ent_ind2.pack(side="left")
    
    def att_ind2(e):
        txt = ent_ind2.get()
        if not txt.isdigit() and txt != "": ent_ind2.delete(0, tk.END); ent_ind2.insert(0, ''.join(filter(str.isdigit, txt)))
        estado_ind2["oc_postos"] = ent_ind2.get() if ent_ind2.get() != "" else "0"; calcular_dados()
    ent_ind2.bind("<KeyRelease>", att_ind2)
    tk.Button(janela_ind2_aberta, text="SALVAR E FECHAR", font=("Segoe UI", 11, "bold"), bg=COR_VERDE_ACAO, fg=COR_BRANCO, relief="flat", command=janela_ind2_aberta.destroy, height=2).pack(fill="x", side="bottom")

def abrir_janela_ind3():
    global janela_ind3_aberta
    if janela_ind3_aberta is not None and janela_ind3_aberta.winfo_exists(): janela_ind3_aberta.lift(); return
    janela_ind3_aberta = tk.Toplevel(app); janela_ind3_aberta.title("Indicador 3: Satisfação"); janela_ind3_aberta.geometry("700x450"); janela_ind3_aberta.configure(bg=COR_AZUL_FUNDO)
    
    tk.Label(janela_ind3_aberta, text="Aferição: Satisfação do Usuário", font=("Segoe UI", 14, "bold"), fg=COR_AZUL_HU, bg=COR_BRANCO, pady=15).pack(fill="x")
    mf = ttk.Frame(janela_ind3_aberta, style="Card.TFrame"); mf.pack(fill="both", expand=True, padx=30, pady=20)
    tk.Label(mf, text="Insere a quantidade de Reclamações Negativas Validadas (RNV).", font=("Segoe UI", 10), bg=COR_BRANCO, fg="#555").pack(pady=20, padx=20)
    
    inf = tk.Frame(mf, bg=COR_BRANCO); inf.pack(pady=10)
    tk.Label(inf, text="Qtd. RNVs apuradas:", font=("Segoe UI", 12, "bold"), bg=COR_BRANCO, fg=COR_AZUL_HU).pack(side="left", padx=10)
    ent_rnv = ttk.Entry(inf, width=8, font=("Segoe UI", 14, "bold"), justify="center"); ent_rnv.insert(0, estado_ind3["rnv"]); ent_rnv.pack(side="left")
    
    def att_rnv(e):
        txt = ent_rnv.get()
        if not txt.isdigit() and txt != "": ent_rnv.delete(0, tk.END); ent_rnv.insert(0, ''.join(filter(str.isdigit, txt)))
        estado_ind3["rnv"] = ent_rnv.get() if ent_rnv.get() != "" else "0"; calcular_dados()
    ent_rnv.bind("<KeyRelease>", att_rnv)
    tk.Button(janela_ind3_aberta, text="SALVAR E FECHAR", font=("Segoe UI", 11, "bold"), bg=COR_VERDE_ACAO, fg=COR_BRANCO, relief="flat", command=janela_ind3_aberta.destroy, height=2).pack(fill="x", side="bottom")


# ==========================================
# LÓGICA DE CÁLCULO E ATUALIZAÇÃO DO DASHBOARD
# ==========================================
def calcular_dados(*args):
    try: v_fatura = float(entry_valor.get().replace(".", "").replace(",", "."))
    except: v_fatura = 0.0

    # === IND 1 (DESEMPENHO EQUIPE - Max 4%) ===
    try: oc_ponto = int(estado_ind1["oc_ponto"])
    except: oc_ponto = 0
    try: efetivo = int(estado_ind1["efetivo"])
    except: efetivo = 116
    try: oc_vest = int(estado_ind1["oc_vestimenta"]); oc_com = int(estado_ind1["oc_comunicacao"]); oc_eq = int(estado_ind1["oc_equipamentos"])
    except: oc_vest = 0; oc_com = 0; oc_eq = 0

    ipe = 100 - ((oc_ponto / (44 * efetivo)) * 100) if efetivo > 0 else 100.0
    if ipe >= 95.00: glosa_v1 = 0.0
    elif ipe >= 90.00: glosa_v1 = 0.40
    elif ipe >= 85.00: glosa_v1 = 0.80
    else: glosa_v1 = 1.20

    if oc_vest <= 5: glosa_v2 = 0.0
    elif oc_vest <= 10: glosa_v2 = 0.25
    elif oc_vest <= 15: glosa_v2 = 0.50
    else: glosa_v2 = 0.80

    if oc_com <= 2: glosa_v3 = 0.0
    elif oc_com <= 4: glosa_v3 = 0.25
    elif oc_com <= 7: glosa_v3 = 0.50
    else: glosa_v3 = 0.80

    if oc_eq <= 3: glosa_v4 = 0.0
    elif oc_eq <= 6: glosa_v4 = 0.40
    elif oc_eq <= 9: glosa_v4 = 0.80
    else: glosa_v4 = 1.20

    perc_ind1 = min(glosa_v1 + glosa_v2 + glosa_v3 + glosa_v4, 4.00)
    st_i1 = "Excelência" if perc_ind1 == 0 else "Atenção" if perc_ind1 < 2.0 else "Crítico"
    cor_i1 = COR_VERDE_ACAO if perc_ind1 == 0 else COR_LARANJA_ALERTA if perc_ind1 < 2.0 else COR_VERMELHO_ALERTA
    lbl_status_ind1.config(text=f"IPE: {ipe:.1f}% | {st_i1} (Glosa: {perc_ind1:.2f}%)", fg=cor_i1)

    # === IND 2 (QUALIDADE/CONTINUIDADE - Max 3%) ===
    try: oc_postos = int(estado_ind2["oc_postos"])
    except: oc_postos = 0

    if oc_postos == 0: perc_ind2 = 0.0; st_i2 = "Excelência"; cor_i2 = COR_VERDE_ACAO
    elif oc_postos <= 3: perc_ind2 = 0.75; st_i2 = "Atenção"; cor_i2 = COR_LARANJA_ALERTA
    elif oc_postos <= 6: perc_ind2 = 1.50; st_i2 = "Insatisfatório"; cor_i2 = COR_VERMELHO_ALERTA
    elif oc_postos <= 9: perc_ind2 = 2.25; st_i2 = "Crítico"; cor_i2 = COR_VERMELHO_ALERTA
    else: perc_ind2 = 3.00; st_i2 = "Inaceitável (PAS)"; cor_i2 = COR_VERMELHO_ALERTA
    
    lbl_status_ind2.config(text=f"{oc_postos} Postos | {st_i2} (Glosa: {perc_ind2:.2f}%)", fg=cor_i2)

    # === IND 3 (SATISFAÇÃO - Max 3%) ===
    try: rnv = int(estado_ind3["rnv"])
    except: rnv = 0

    if rnv <= 33: perc_ind3 = 0.0; st_i3 = "Excelência"; cor_i3 = COR_VERDE_ACAO
    elif rnv <= 45: perc_ind3 = 1.0; st_i3 = "Atenção"; cor_i3 = COR_LARANJA_ALERTA
    elif rnv <= 55: perc_ind3 = 1.5; st_i3 = "Insatisfatório"; cor_i3 = COR_VERMELHO_ALERTA
    elif rnv <= 65: perc_ind3 = 2.0; st_i3 = "Crítico"; cor_i3 = COR_VERMELHO_ALERTA
    else: perc_ind3 = 3.0; st_i3 = "Inaceitável (PAS)"; cor_i3 = COR_VERMELHO_ALERTA
        
    lbl_status_ind3.config(text=f"{rnv} RNVs | {st_i3} (Glosa: {perc_ind3:.2f}%)", fg=cor_i3)

    # === CONSOLIDAÇÃO ===
    total_perc_global = perc_ind1 + perc_ind2 + perc_ind3 
    v_glosa_global = v_fatura * (total_perc_global / 100)
    
    lbl_perc_final.config(text=f"{total_perc_global:.2f}%".replace(".", ","))
    lbl_valor_glosa.config(text=f"R$ {v_glosa_global:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    
    cor_destaque = COR_VERMELHO_ALERTA if total_perc_global > 0 else COR_VERDE_ACAO
    frame_pontos.config(bg=cor_destaque); lbl_perc_final.config(bg=cor_destaque); lbl_valor_glosa.config(fg=cor_destaque)
    
    return {
        "v_bruto": v_fatura, "perc_global": total_perc_global, "v_g_global": v_glosa_global, "v_liq": v_fatura - v_glosa_global, 
        "perc_ind1": perc_ind1, "ipe": ipe, "glosa_v1": glosa_v1, "oc_vest": oc_vest, "glosa_v2": glosa_v2, "oc_com": oc_com, "glosa_v3": glosa_v3, "oc_eq": oc_eq, "glosa_v4": glosa_v4,
        "perc_ind2": perc_ind2, "oc_postos": oc_postos, "st_i2": st_i2,
        "perc_ind3": perc_ind3, "rnv": rnv, "st_i3": st_i3
    }

def gerar_relatorio():
    dados = calcular_dados()
    agora = datetime.now().strftime("%d/%m/%Y às %H:%M")
    hoje = datetime.now()
    meses = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
    data_extensa = f"Campina Grande - PB, {hoje.day} de {meses[hoje.month - 1]} de {hoje.year}"
    img_b64 = get_base64_image(resource_path("logo.png"))
    tag_img = f'<img src="data:image/png;base64,{img_b64}" style="max-height: 70px; display: block; margin: 0 auto 15px auto;">' if img_b64 else ''
    
    def f_moeda(v): return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    def f_perc(v): return f"{v:.2f}".replace(".", ",")
    
    html = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8"><style>
        body {{ font-family: 'Times New Roman', serif; color: #333; max-width: 800px; margin: 0 auto; padding: 40px; line-height: 1.6; }}
        .cabecalho {{ text-align: center; margin-bottom: 30px; }}
        .instituicao {{ font-family: Arial, sans-serif; font-size: 11pt; font-weight: bold; color: #555; }}
        .titulo {{ font-family: Arial, sans-serif; font-size: 16pt; font-weight: bold; color: #1a365d; margin: 10px 0; }}
        .info-bloco {{ margin-bottom: 15px; font-size: 11pt; }}
        .secao-titulo {{ font-family: Arial, sans-serif; font-size: 12pt; font-weight: bold; color: #1a365d; margin-top: 30px; border-bottom: 1px solid #1a365d; }}
        table {{ width: 100%; border-collapse: collapse; font-family: Arial, sans-serif; font-size: 10pt; margin: 15px 0; }}
        th, td {{ border: 1px solid #ccc; padding: 8px; text-align: center; }}
        th {{ background-color: #f0f4f8; color: #1a365d; }}
        .left {{ text-align: left; }} .right {{ text-align: right; }}
        .destaque td {{ background-color: #1a365d; color: #fff; font-weight: bold; }}
        .assinatura {{ margin-top: 60px; text-align: center; }}
        .linha-ass {{ border-top: 1px solid #000; width: 350px; margin: 0 auto 5px auto; }}
    </style></head><body>
    <div class="cabecalho">{tag_img}<div class="instituicao">HUAC - HU BRASIL</div><div class="titulo">RELATÓRIO DE IMR</div></div>
    <div class="info-bloco"><strong>Geração:</strong> {agora} | <strong>Período:</strong> {entry_ini.get()} a {entry_fim.get()}</div>
    
    <div class="secao-titulo">I – AFERIÇÃO DE DESEMPENHO (INDICADORES)</div>
    <table><tr><th class="left">Indicador</th><th>Ocorrências / Resultado</th><th>Glosa</th></tr>
    <tr><td class="left">Ind 1. Desempenho da Equipe</td><td>IPE: {f_perc(dados['ipe'])}% | Ocor: {dados['oc_vest']}+{dados['oc_com']}+{dados['oc_eq']}</td><td style="color:{'#c0392b' if dados['perc_ind1']>0 else '#27ae60'}"><b>{f_perc(dados['perc_ind1'])}%</b></td></tr>
    <tr><td class="left">Ind 2. Continuidade Operacional</td><td>{dados['oc_postos']} Posto(s) Descoberto(s)</td><td style="color:{'#c0392b' if dados['perc_ind2']>0 else '#27ae60'}"><b>{f_perc(dados['perc_ind2'])}%</b></td></tr>
    <tr><td class="left">Ind 3. Satisfação do Usuário</td><td>{dados['rnv']} RNV(s) registradas</td><td style="color:{'#c0392b' if dados['perc_ind3']>0 else '#27ae60'}"><b>{f_perc(dados['perc_ind3'])}%</b></td></tr>
    </table>

    <div class="secao-titulo">II – DEMONSTRATIVO FINANCEIRO</div>
    <table><tr><th class="left">Descrição</th><th class="right">Valores (R$)</th></tr>
    <tr><td class="left">1. Valor Bruto da Medição</td><td class="right">R$ {f_moeda(dados['v_bruto'])}</td></tr>
    <tr><td class="left">2. Fator de Desconto Global</td><td class="right" style="color:#c0392b">- {f_perc(dados['perc_global'])}%</td></tr>
    <tr><td class="left">3. Valor da Glosa Aplicada</td><td class="right" style="color:#c0392b">- R$ {f_moeda(dados['v_g_global'])}</td></tr>
    <tr class="destaque"><td class="left">4. VALOR LÍQUIDO A PAGAR</td><td class="right">R$ {f_moeda(dados['v_liq'])}</td></tr>
    </table>

    <div class="assinatura"><div style="margin-bottom:50px;">{data_extensa}</div><div class="linha-ass"></div>
    <strong>Fiscal do Contrato</strong><br>HUAC - HU Brasil</div></body></html>"""
    
    p = os.path.join(os.path.expanduser("~"), "Documents", "IMR_NovaContratacao")
    if not os.path.exists(p): os.makedirs(p)
    path = os.path.join(p, f"IMR_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
    with open(path, "w", encoding="utf-8") as f: f.write(html)
    webbrowser.open(f"file://{path}")

def limpar_tudo():
    entry_ini.delete(0, tk.END); entry_fim.delete(0, tk.END); entry_valor.delete(0, tk.END); entry_valor.insert(0, "0,00")
    estado_ind3["rnv"] = "0"; estado_ind2["oc_postos"] = "0"
    for k in estado_ind1: estado_ind1[k] = "116" if k == "efetivo" else "0"
    calcular_dados()

# ==========================================
# CONSTRUÇÃO DA TELA PRINCIPAL (DASHBOARD)
# ==========================================
try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('hu.imr.nova.1.0')
except: pass
app = tk.Tk(); app.title("IMR - HU BRASIL"); app.geometry("1000x900"); app.configure(bg=COR_AZUL_HU)
style = ttk.Style(); style.theme_use('clam'); style.configure("Card.TFrame", background=COR_BRANCO)
style.configure("TLabelframe", background=COR_BRANCO); style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"), foreground=COR_AZUL_HU, background=COR_BRANCO)

f = tk.Frame(app, bg=COR_AZUL_FUNDO); f.pack(fill="both", expand=True, padx=10, pady=10)
head = tk.Frame(f, bg=COR_BRANCO, pady=20); head.pack(fill="x", pady=(0,10))
tk.Label(head, text="ÍNDICE DE MEDIÇÃO DE RESULTADOS", font=("Segoe UI", 24, "bold"), fg=COR_AZUL_HU, bg=COR_BRANCO).pack(anchor="w", padx=30)

btn_top = tk.Frame(f, bg=COR_AZUL_FUNDO); btn_top.pack(fill="x", padx=30, pady=(0, 10))
tk.Button(btn_top, text="📙 Parametrização", font=("Segoe UI", 9, "bold"), bg="#e67e22", fg="white", relief="flat", command=abrir_janela_parametrizacao).pack(side="right", padx=5)
tk.Button(btn_top, text="📘 Metodologia", font=("Segoe UI", 9, "bold"), bg=COR_AZUL_SECUNDARIO, fg="white", relief="flat", command=abrir_janela_metodologia).pack(side="right", padx=5)

p_f = ttk.LabelFrame(f, text=" 1. Base de Cálculo da Fatura Mensal "); p_f.pack(fill="x", padx=30, pady=10, ipadx=10, ipady=10)
frame_p_in = ttk.Frame(p_f, style="Card.TFrame"); frame_p_in.pack(fill="x", padx=15, pady=10)
tk.Label(frame_p_in, text="Período: de", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left")
entry_ini = ttk.Entry(frame_p_in, width=12, font=("Segoe UI", 11)); entry_ini.pack(side="left", padx=5); entry_ini.bind("<KeyRelease>", formatar_data)
tk.Label(frame_p_in, text="até", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left")
entry_fim = ttk.Entry(frame_p_in, width=12, font=("Segoe UI", 11)); entry_fim.pack(side="left", padx=5); entry_fim.bind("<KeyRelease>", formatar_data)
tk.Label(frame_p_in, text="Valor Bruto (R$):", bg=COR_BRANCO, font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU).pack(side="left", padx=(30, 5))
entry_valor = ttk.Entry(frame_p_in, width=20, font=("Segoe UI", 12)); entry_valor.insert(0, "0,00"); entry_valor.pack(side="left"); entry_valor.bind("<KeyRelease>", formatar_moeda)

ind_f = ttk.LabelFrame(f, text=" 2. Painel de Indicadores Avaliados (Clique nos botões azuis) "); ind_f.pack(fill="x", padx=30, pady=10, ipadx=10, ipady=10)
def criar_linha(parent, num, tit, cmd, txt_ini):
    linha = tk.Frame(parent, bg=COR_BRANCO, pady=10); linha.pack(fill="x", padx=20, pady=5)
    tk.Button(linha, text=f"Ind {num}: {tit}", font=("Segoe UI", 11, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_HU, anchor="w", padx=15, pady=8, command=cmd, cursor="hand2", width=35).pack(side="left")
    lbl = tk.Label(linha, text=txt_ini, font=("Segoe UI", 11, "bold"), bg=COR_BRANCO, fg=COR_VERDE_ACAO); lbl.pack(side="right", padx=20)
    return lbl

lbl_status_ind1 = criar_linha(ind_f, "1", "Desempenho da Equipe", abrir_janela_ind1, "IPE: 100.0% | Excelência (Glosa: 0.0%)")
lbl_status_ind2 = criar_linha(ind_f, "2", "Qualidade / Continuidade", abrir_janela_ind2, "0 Postos | Excelência (Glosa: 0.0%)")
lbl_status_ind3 = criar_linha(ind_f, "3", "Satisfação do Usuário", abrir_janela_ind3, "0 RNVs | Excelência (Glosa: 0.0%)")

rodape = tk.Frame(f, bg=COR_BRANCO, highlightbackground="#ddd", highlightthickness=1); rodape.pack(fill="x", padx=30, pady=20, ipadx=20, ipady=20)
rt = tk.Frame(rodape, bg=COR_BRANCO); rt.pack(side="left", expand=True, fill="both")
tk.Label(rt, text="ADEQUAÇÃO FINAL NO PAGAMENTO", font=("Segoe UI", 12, "bold"), fg="#7f8c8d", bg=COR_BRANCO).pack(anchor="w")
lbl_valor_glosa = tk.Label(rt, text="R$ 0,00", font=("Segoe UI", 26, "bold"), fg=COR_VERDE_ACAO, bg=COR_BRANCO); lbl_valor_glosa.pack(anchor="w", pady=5)
frame_pontos = tk.Frame(rodape, bg=COR_VERDE_ACAO, padx=20, pady=10); frame_pontos.pack(side="right", padx=(20, 0))
tk.Label(frame_pontos, text="DESCONTO TOTAL", font=("Segoe UI", 10), fg="white", bg=COR_VERDE_ACAO).pack()
lbl_perc_final = tk.Label(frame_pontos, text="0,00%", font=("Segoe UI", 32, "bold"), fg="white", bg=COR_VERDE_ACAO); lbl_perc_final.pack()

fb = ttk.Frame(f, style="Card.TFrame"); fb.pack(fill="x", padx=30, pady=(0, 20))
tk.Button(fb, text="LIMPAR DADOS", font=("Segoe UI", 11, "bold"), bg="#95a5a6", fg="white", relief="flat", command=limpar_tudo, height=2, width=20).pack(side="left", padx=(0, 10))
tk.Button(fb, text="🖨️ GERAR RELATÓRIO DO IMR (PDF)", font=("Segoe UI", 12, "bold"), bg=COR_VERDE_ACAO, fg="white", relief="flat", command=gerar_relatorio, height=2).pack(side="left", expand=True, fill="x")

rodape_creditos = tk.Frame(f, bg=COR_AZUL_FUNDO); rodape_creditos.pack(side="bottom", pady=10)
tk.Label(rodape_creditos, text="© 2026 Aldalécio Vital | Desenvolvido para HU Brasil", font=("Segoe UI", 10, "bold"), fg=COR_AZUL_HU, bg=COR_AZUL_FUNDO).pack()

app.mainloop()