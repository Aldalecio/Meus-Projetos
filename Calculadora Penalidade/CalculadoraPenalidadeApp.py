import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
import webbrowser
from datetime import datetime
import ctypes

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==========================================
# PALETA DE CORES INSTITUCIONAL
# ==========================================
COR_AZUL_FUNDO = "#eef2f5"      
COR_AZUL_PRINCIPAL = "#004b82"  
COR_AZUL_SECUNDARIO = "#005c9e" 
COR_VERDE_ACAO = "#27ae60"      
COR_VERMELHO_ALERTA = "#c0392b" 
COR_BRANCO = "#ffffff"

# ==========================================
# BASE DE DADOS DAS INFRAÇÕES E VARIÁVEIS
# ==========================================
INFRACOES_FORNECEDORES = {
    "--- Selecione a tipificação da conduta ---": ("", 0),
    "[LEVE] Apresentar proposta inexequível ou em desacordo": ("Leve", 3),
    "[LEVE] Estar ausente em sessão pública sem justificativa": ("Leve", 3),
    "[LEVE] Deixar de entregar a documentação exigida": ("Leve", 3),
    "[LEVE] Não manter a proposta sem justificativa": ("Leve", 3),
    "[LEVE] Não enviar/postar amostra no prazo": ("Leve", 3),
    "[LEVE] Enviar amostra em desacordo com o exigido": ("Leve", 3),
    
    "[MÉDIA] Ensejar o retardamento da execução da licitação": ("Média", 6),
    "[MÉDIA] Não aceitar empenho/celebrar contrato no prazo": ("Média", 6),
    
    "[GRAVE] Usar meios para identificar propostas antes da hora": ("Grave", 12),
    "[GRAVE] Prestar informações falsas (inclusive ME/EPP)": ("Grave", 12),
    "[GRAVE] Induzir deliberadamente a erro no julgamento": ("Grave", 12),
    
    "[GRAVÍSSIMA] Agir em conluio ou desconformidade com a lei": ("Gravíssima", 18),
    "[GRAVÍSSIMA] Frustrar ou fraudar caráter competitivo": ("Gravíssima", 18),
    "[GRAVÍSSIMA] Apresentar documentação falsa": ("Gravíssima", 18)
}

COLABORADORES = [
    "Sara Mayana Honório de Brito",
    "Gilenilda Pereira de Freitas",
    "Fernanda Temoteo de Aquino Cartaxo",
    "Thales Williams Lima Souza",
    "Paulo Fabricio de Souto"
]

infracoes_selecionadas = []

# ==========================================
# JANELAS DE METODOLOGIA E PARAMETRIZAÇÃO
# ==========================================
def formatar_texto(txt_widget):
    txt_widget.tag_configure("titulo", font=("Segoe UI", 12, "bold"), foreground=COR_AZUL_PRINCIPAL, spacing1=10, spacing3=5)
    txt_widget.tag_configure("destaque", font=("Segoe UI", 11, "bold"), foreground="#333333")
    txt_widget.tag_configure("alerta", font=("Segoe UI", 11, "bold"), foreground=COR_VERMELHO_ALERTA, spacing1=10)
    txt_widget.tag_configure("normal", font=("Segoe UI", 11), spacing2=4)

def abrir_janela_metodologia():
    janela = tk.Toplevel(app)
    janela.title("Metodologia de Dosimetria - Fornecedores")
    janela.geometry("650x550")
    janela.configure(bg=COR_BRANCO)
    
    ttk.Label(janela, text="Metodologia da Calculadora", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground=COR_AZUL_PRINCIPAL).pack(pady=(20, 10))
    
    txt = tk.Text(janela, wrap="word", bg=COR_BRANCO, relief="flat", padx=30, pady=10)
    txt.pack(fill="both", expand=True)
    formatar_texto(txt)
    
    conteudo = (
        "Esta calculadora foi desenvolvida com base na Norma Operacional SEI nº 7/2023/DAI-EBSERH, que regulamenta a apuração de irregularidades e aplicação de sanções a licitantes e contratadas.\n\n"
        "O sistema funciona em três etapas objetivas:\n\n"
        "1. Identificação da(s) Infração(ões): O usuário seleciona todas as condutas irregulares cometidas. Conforme o Art. 36 da norma, se a ação ensejar enquadramento em tipos distintos, PREVALECERÁ a sanção mais grave (maior pena base).\n\n"
        "2. Aplicação de Agravantes (Art. 34): Para cada agravante comprovada, soma-se 50% do valor da pena-base. O limite máximo da penalidade não pode ultrapassar 24 meses.\n\n"
        "3. Aplicação de Atenuantes (Art. 35): Caso a empresa comprove atenuante (falha escusável, erro de envio, vício não aparente) e, cumulativamente, NÃO TENHA HAVIDO DANO à Ebserh, a pena calculada após os agravantes é reduzida pela metade (apenas uma vez).\n\n"
        "O objetivo desta ferramenta é parametrizar a dosimetria de forma impessoal e objetiva, gerando a Memória de Cálculo em conformidade com a legislação aplicável."
    )
    txt.insert("1.0", conteudo, "normal")
    txt.config(state="disabled")

def abrir_janela_parametrizacao():
    janela = tk.Toplevel(app)
    janela.title("Guia de Parametrização - Fornecedores")
    janela.geometry("700x650")
    janela.configure(bg=COR_BRANCO)
    
    ttk.Label(janela, text="Guia de Parametrização (Norma SEI 7/2023)", font=("Segoe UI", 16, "bold"), background=COR_BRANCO, foreground="#d35400").pack(pady=(20, 5))
    ttk.Label(janela, text="Clique nos parâmetros abaixo para expandir as explicações:", font=("Segoe UI", 10, "italic"), background=COR_BRANCO, foreground="#7f8c8d").pack(pady=(0, 15))
    
    frame_main = tk.Frame(janela, bg=COR_BRANCO)
    frame_main.pack(fill="both", expand=True, padx=20, pady=5)
    
    canvas_param = tk.Canvas(frame_main, bg=COR_BRANCO, highlightthickness=0)
    scroll_param = ttk.Scrollbar(frame_main, orient="vertical", command=canvas_param.yview)
    scrollable_param = tk.Frame(canvas_param, bg=COR_BRANCO)
    
    scrollable_param.bind("<Configure>", lambda e: canvas_param.configure(scrollregion=canvas_param.bbox("all")))
    canvas_param.create_window((0, 0), window=scrollable_param, anchor="nw")
    canvas_param.bind("<Configure>", lambda e: canvas_param.itemconfig(canvas_param.find_withtag("all")[0], width=e.width))
    
    canvas_param.pack(side="left", fill="both", expand=True)
    scroll_param.pack(side="right", fill="y")
    canvas_param.configure(yscrollcommand=scroll_param.set)
    
    def _on_mousewheel_param(event):
        canvas_param.yview_scroll(int(-1*(event.delta/120)), "units")
    janela.bind("<MouseWheel>", _on_mousewheel_param)

    param_dados = [
        ("INFRAÇÕES LEVES E MÉDIAS (3 a 6 meses)", [
            ("Referem-se a falhas processuais ou que prejudicam o andamento célere:\n\n", "normal"),
            ("• ", "destaque"), ("Inexequível, ausência, não entrega de documentos, não envio de amostra (3 meses).\n", "normal"),
            ("• ", "destaque"), ("Retardar a licitação, não aceitar empenho ou assinar contrato no prazo (6 meses).\n", "normal")
        ], 5),
        ("INFRAÇÕES GRAVES E GRAVÍSSIMAS (12 a 18 meses)", [
            ("Atos dolosos, de má-fé ou que atentam contra a moralidade:\n\n", "normal"),
            ("• 12 meses: ", "destaque"), ("Identificar proposta antes da fase de lances; informações falsas (ex: ME/EPP); induzir a erro.\n", "normal"),
            ("• 18 meses: ", "destaque"), ("Agir em conluio; frustrar o caráter competitivo; documentação forjada/falsa.", "normal")
        ], 5),
        ("AGRAVANTES (+50% da Pena Base) - Art. 34", [
            ("Cada condição soma 50% do valor da pena-base. (Máx 24 meses):\n\n", "normal"),
            ("1. ", "destaque"), ("Reincidência (1 na Ebserh ou 3+ no SICAF nos últimos 24 meses).\n", "normal"),
            ("2. ", "destaque"), ("Desclassificação por impossibilidade notória de atendimento.\n", "normal"),
            ("3. ", "destaque"), ("Deliberadamente não responder a diligências na apuração.\n", "normal"),
            ("4. ", "destaque"), ("Declaração falsa de beneficiário (ME/EPP).", "normal")
        ], 6),
        ("ATENUANTES (Reduz metade) - Art. 35", [
            ("⚠️ REQUISITO OBRIGATÓRIO: ", "alerta"), ("Comprovar que NÃO HOUVE DANO à Ebserh.\n\n", "normal"),
            ("Condições (aplicada 1 vez, mesmo após agravantes):\n", "normal"),
            ("1. ", "destaque"), ("Falha escusável comprovada.\n", "normal"),
            ("2. ", "destaque"), ("Vício documental de difícil identificação (sem dolo da empresa).\n", "normal"),
            ("3. ", "destaque"), ("Equívoco no encaminhamento sem dolo.", "normal")
        ], 6),
        ("CONCURSO DE INFRAÇÕES - Art. 36", [
            ("Se houver mais de uma infração listada no processo de apuração, a calculadora adotará automaticamente a infração que possuir a sanção mais grave (maior pena-base) como norte para aplicação dos agravantes e atenuantes.", "normal")
        ], 3)
    ]

    def criar_acordeao(titulo, blocos_texto, altura_linhas):
        frame_item = tk.Frame(scrollable_param, bg=COR_BRANCO)
        frame_item.pack(fill="x", pady=4, padx=5)
        
        btn = tk.Button(frame_item, text=f"▶  {titulo}", font=("Segoe UI", 11, "bold"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_PRINCIPAL, relief="flat", anchor="w", padx=15, pady=10, cursor="hand2")
        btn.pack(fill="x")
        
        frame_conteudo = tk.Frame(frame_item, bg=COR_BRANCO, highlightbackground="#e1e8ed", highlightthickness=1)
        
        txt = tk.Text(frame_conteudo, wrap="word", bg=COR_BRANCO, relief="flat", height=altura_linhas, padx=15, pady=15)
        formatar_texto(txt)
        
        for texto_pedaco, tag in blocos_texto:
            txt.insert(tk.END, texto_pedaco, tag)
        txt.config(state="disabled")
        txt.pack(fill="x")
        
        def toggle(b=btn, c=frame_conteudo):
            if c.winfo_ismapped():
                c.pack_forget()
                b.config(text=b.cget("text").replace("▼", "▶"), bg=COR_AZUL_FUNDO, fg=COR_AZUL_PRINCIPAL)
            else:
                c.pack(fill="x")
                b.config(text=b.cget("text").replace("▶", "▼"), bg=COR_AZUL_PRINCIPAL, fg=COR_BRANCO)
                
        btn.config(command=toggle)

    for titulo, conteudo, linhas in param_dados:
        criar_acordeao(titulo, conteudo, linhas)

# ==========================================
# MOTOR DE CÁLCULO E REGRAS
# ==========================================
def avaliar_infracao_principal():
    if not infracoes_selecionadas:
        return None, "", 0
    max_pena = -1
    infracao_principal = ""
    natureza_principal = ""
    for inf in infracoes_selecionadas:
        nat, pena = INFRACOES_FORNECEDORES[inf]
        if pena > max_pena:
            max_pena = pena
            infracao_principal = inf
            natureza_principal = nat
    return infracao_principal, natureza_principal, max_pena

def adicionar_infracao():
    selecao = var_infracao.get()
    if selecao in INFRACOES_FORNECEDORES and selecao not in infracoes_selecionadas and selecao != "--- Selecione a tipificação da conduta ---":
        infracoes_selecionadas.append(selecao)
        listbox_infracoes.insert(tk.END, f"• {selecao}")
        atualizar_interface_pos_alteracao()

def remover_infracao():
    selecionados = listbox_infracoes.curselection()
    if selecionados:
        index = selecionados[0]
        item = listbox_infracoes.get(index).replace("• ", "")
        infracoes_selecionadas.remove(item)
        listbox_infracoes.delete(index)
        atualizar_interface_pos_alteracao()

def calcular_dados(*args):
    infracao_principal, natureza, pena_base = avaliar_infracao_principal()
    
    if not infracao_principal:
        lbl_soma.config(text="0")
        lbl_resultado_final.config(text="--")
        lbl_infracao_principal.config(text="Infração Principal Base: --")
        return None

    # Atualiza o rótulo mostrando qual infração está dominando o cálculo
    lbl_infracao_principal.config(text=f"Infração Principal Base: {infracao_principal} ({pena_base} meses)")

    pena_calculada = pena_base
    agravantes_aplicados = 0

    if var_agr_reincidencia.get(): agravantes_aplicados += 1
    if var_agr_desclassificacao.get(): agravantes_aplicados += 1
    if var_agr_diligencia.get(): agravantes_aplicados += 1
    if var_agr_falsa.get(): agravantes_aplicados += 1

    pena_calculada += (pena_base * 0.5) * agravantes_aplicados

    if pena_calculada > 24:
        pena_calculada = 24

    teve_atenuante = var_ate_escusavel.get() or var_ate_vicio.get() or var_ate_equivoco.get()
    
    if teve_atenuante and var_sem_dano.get():
        pena_calculada = pena_calculada / 2

    pena_final_int = int(pena_calculada)

    lbl_soma.config(text=f"{pena_final_int}")
    lbl_resultado_final.config(text=f"SUSPENSÃO DE {pena_final_int} MESES")
    
    aviso = "Impede de licitar e contratar com a Ebserh"
    if pena_final_int >= 12:
        lbl_tac.config(text=aviso + f" (Baseado em Infração {natureza})", foreground=COR_VERMELHO_ALERTA)
    else:
        lbl_tac.config(text=aviso, foreground="#e67e22")

    return {
        "infracoes_lista": infracoes_selecionadas.copy(),
        "infracao_principal": infracao_principal,
        "natureza": natureza,
        "pena_base": pena_base,
        "agravantes_qtd": agravantes_aplicados,
        "teve_atenuante": teve_atenuante,
        "sem_dano": var_sem_dano.get(),
        "pena_final": pena_final_int,
        "nr_sei": entry_sei.get(),
        "empresa": entry_empresa.get(),
        "cnpj": entry_cnpj.get(),
        "colaborador": combo_colab.get()
    }

def atualizar_interface_pos_alteracao(*args):
    if infracoes_selecionadas:
        frame_passo2.pack(fill="both", expand=True, pady=15, padx=30)
        frame_rodape.pack(fill="x", pady=20, padx=30)
        calcular_dados()
    else:
        frame_passo2.pack_forget()
        frame_rodape.pack_forget()
        lbl_infracao_principal.config(text="Infração Principal Base: --")

def limpar_tudo():
    entry_sei.delete(0, tk.END); entry_sei.insert(0, "00000.000000/2026-00")
    entry_empresa.delete(0, tk.END)
    entry_cnpj.delete(0, tk.END)
    combo_colab.set("")
    var_infracao.set("--- Selecione a tipificação da conduta ---")
    listbox_infracoes.delete(0, tk.END)
    infracoes_selecionadas.clear()
    
    var_agr_reincidencia.set(False); var_agr_desclassificacao.set(False)
    var_agr_diligencia.set(False); var_agr_falsa.set(False)
    var_ate_escusavel.set(False); var_ate_vicio.set(False)
    var_ate_equivoco.set(False); var_sem_dano.set(False)
    
    atualizar_interface_pos_alteracao(); canvas.yview_moveto(0)

# ==========================================
# GERADOR DE RELATÓRIO HTML
# ==========================================
def obter_pasta_relatorios():
    pasta = os.path.join(os.path.expanduser("~"), "Documents", "Relatorios_Licita_HU")
    if not os.path.exists(pasta): os.makedirs(pasta)
    return pasta

def gerar_relatorio_html():
    dados = calcular_dados()
    if not dados: return messagebox.showwarning("Atenção", "Adicione pelo menos uma infração no Passo 2.")
    
    if not all([dados['empresa'], dados['cnpj'], dados['colaborador']]):
        messagebox.showwarning("Atenção", "Preencha os dados da Empresa e do Colaborador no Passo 1.")
        return

    agora = datetime.now().strftime("%d/%m/%Y, %H:%M")
    lista_html = "".join([f"<li>{inf}</li>" for inf in dados['infracoes_lista']])
    
    html = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8"><style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #333; max-width: 850px; margin: auto; padding: 40px; }}
        .header {{ text-align: center; border-bottom: 4px solid {COR_AZUL_PRINCIPAL}; padding-bottom: 20px; margin-bottom: 30px; }}
        .header h1 {{ color: {COR_AZUL_PRINCIPAL}; margin: 10px 0; font-size: 28px; }} 
        .box {{ background-color: #f4f7f6; border-left: 5px solid {COR_AZUL_SECUNDARIO}; padding: 20px; margin-bottom: 30px; }}
        h3 {{ color: {COR_AZUL_PRINCIPAL}; margin-top: 40px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 14px; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }} th {{ background-color: {COR_AZUL_PRINCIPAL}; color: white; }}
        .summary-container {{ display: flex; gap: 20px; margin: 30px 0; }}
        .summary-box {{ flex: 1; border: 1px solid #ddd; text-align: center; padding: 20px; background: #fff; }}
        .summary-box .value {{ font-size: 32px; font-weight: bold; margin: 0; color: {COR_AZUL_PRINCIPAL}; }}
        .highlight {{ background-color: {COR_AZUL_PRINCIPAL}; color: white; border: none; }} .highlight .value {{ color: white; }}
        .final-result {{ border: 2px solid {COR_AZUL_PRINCIPAL}; padding: 30px; text-align: center; background-color: #fafbfc; }}
        .signatures {{ display: flex; justify-content: space-between; margin-top: 100px; }}
        .sig-line {{ width: 45%; border-top: 1px solid #333; text-align: center; padding-top: 10px; font-size: 13px; }}
        </style></head><body>
        
        <div class="header">
            <h4>HU BRASIL - HOSPITAIS UNIVERSITÁRIOS FEDERAIS</h4>
            <h1>MEMÓRIA DE CÁLCULO – SANÇÕES A LICITANTES</h1>
            <p>Processo SEI: <strong>{dados['nr_sei']}</strong> | Data: {agora}</p>
        </div>
        
        <div class="box">
            <strong>Qualificação:</strong><br>
            Empresa: {dados['empresa']} (CNPJ: {dados['cnpj']})<br>
            Colaborador(a) Designado(a): {dados['colaborador']}<br><br>
            <strong>Infrações Analisadas (Art. 11):</strong><ul>{lista_html}</ul>
            <strong>Infração Base (Mais Grave adotada para o cálculo - Art. 36):</strong><br>{dados['infracao_principal']}
        </div>
        
        <h3>I – DOSIMETRIA (Norma Operacional SEI nº 7/2023)</h3>
        <table>
            <tr><th>Critério</th><th>Impacto</th></tr>
            <tr><td>Pena Base (Meses)</td><td>{dados['pena_base']}</td></tr>
            <tr><td>Agravantes Aplicados (+50% cada)</td><td>{dados['agravantes_qtd']}</td></tr>
            <tr><td>Atenuante Aplicada (Reduz metade)</td><td>{"Sim" if (dados['teve_atenuante'] and dados['sem_dano']) else "Não"}</td></tr>
        </table>
        
        <h3>II – TOTALIZAÇÃO</h3>
        <div class="summary-container">
            <div class="summary-box highlight">
                <h5>Suspensão Final Sugerida</h5>
                <p class="value">{dados['pena_final']} MESES</p>
            </div>
        </div>
        
        <div class="signatures">
            <div class="sig-line">Responsável pela Apuração<br>{dados['colaborador']}</div>
            <div class="sig-line">Autoridade Julgadora</div>
        </div>
        
        <p style="text-align: center; font-size: 11px; margin-top: 50px; color: #888;">
            Desenvolvido por Aldalécio Vital | © HU Brasil.
        </p></body></html>"""
    
    sei_sanitizado = dados['nr_sei'].replace("/", "_").replace(".", "_").replace("-", "_")
    file_path = os.path.join(obter_pasta_relatorios(), f"Dosimetria_Licitante_{sei_sanitizado}.html")
    
    try:
        with open(file_path, "w", encoding="utf-8") as f: f.write(html)
        webbrowser.open(f"file://{file_path}")
    except Exception as e:
        messagebox.showerror("Erro", f"Não foi possível salvar o arquivo. Erro: {str(e)}")

# ==========================================
# INTERFACE GRÁFICA PRINCIPAL
# ==========================================
try:
    myappid = 'hubrasil.fornecedores.app.1.0'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except: pass

app = tk.Tk()
app.title("Sistema de Dosimetria Licitantes - HU BRASIL")
app.geometry("1000x900")
app.configure(bg=COR_AZUL_PRINCIPAL)

style = ttk.Style()
style.theme_use('clam')
style.configure("Fundo.TFrame", background=COR_AZUL_FUNDO)
style.configure("Card.TFrame", background=COR_BRANCO)
style.configure("TLabelframe", background=COR_BRANCO, bordercolor="#cccccc")
style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"), foreground=COR_AZUL_PRINCIPAL, background=COR_BRANCO)

main_container = tk.Frame(app, bg=COR_AZUL_PRINCIPAL)
main_container.pack(fill="both", expand=True, padx=10, pady=10)

canvas = tk.Canvas(main_container, borderwidth=0, highlightthickness=0, bg=COR_AZUL_FUNDO)
scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
scrollable_frame = ttk.Frame(canvas, style="Fundo.TFrame")

def _on_mousewheel(event):
    canvas.yview_scroll(int(-1*(event.delta/120)), "units")
app.bind_all("<MouseWheel>", _on_mousewheel)

scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas.find_withtag("all")[0], width=e.width))
canvas.pack(side="left", fill="both", expand=True); scrollbar.pack(side="right", fill="y"); canvas.configure(yscrollcommand=scrollbar.set)

# ================= HEADER COM LOGO =================
frame_topo = tk.Frame(scrollable_frame, bg=COR_BRANCO, pady=20)
frame_topo.pack(fill="x")

try:
    img_logo = tk.PhotoImage(file=resource_path("logo.png"))
    img_logo = img_logo.subsample(3, 3) 
    lbl_logo = tk.Label(frame_topo, image=img_logo, bg=COR_BRANCO)
    lbl_logo.image = img_logo
    lbl_logo.pack(side="right", padx=30)
except Exception as e:
    tk.Label(frame_topo, text="[ LOGO HU BRASIL ]", font=("Segoe UI", 16, "bold"), fg=COR_AZUL_PRINCIPAL, bg=COR_BRANCO).pack(side="right", padx=30)

tk.Label(frame_topo, text="DOSIMETRIA DE SANÇÕES - FORNECEDORES", font=("Segoe UI", 22, "bold"), fg=COR_AZUL_PRINCIPAL, bg=COR_BRANCO).pack(anchor="w", padx=30)
tk.Label(frame_topo, text="Norma Operacional SEI nº 7/2023", font=("Segoe UI", 11), fg="#7f8c8d", bg=COR_BRANCO).pack(anchor="w", padx=30)

# ================= BOTÕES METODOLOGIA E PARAMETRIZAÇÃO =================
frame_header_botoes = tk.Frame(scrollable_frame, bg=COR_AZUL_FUNDO)
frame_header_botoes.pack(fill="x", padx=30, pady=(15, 5))

tk.Button(frame_header_botoes, text="📘 Metodologia", font=("Segoe UI", 10, "bold"), bg=COR_AZUL_SECUNDARIO, fg="white", relief="flat", command=abrir_janela_metodologia, padx=10, pady=5).pack(side="left", padx=(0, 5))
tk.Button(frame_header_botoes, text="📙 Parametrização", font=("Segoe UI", 10, "bold"), bg="#e67e22", fg="white", relief="flat", command=abrir_janela_parametrizacao, padx=10, pady=5).pack(side="left")

# ================= PASSO 1: QUALIFICAÇÃO =================
frame_passo1_qual = ttk.LabelFrame(scrollable_frame, text=" Passo 1: Dados do Processo e Contratada "); 
frame_passo1_qual.pack(fill="x", pady=10, ipadx=10, ipady=10, padx=30)
frame_q_interno = ttk.Frame(frame_passo1_qual, style="Card.TFrame")
frame_q_interno.pack(fill="x", padx=15, pady=5)

ttk.Label(frame_q_interno, text="Processo SEI:", background=COR_BRANCO).grid(row=0, column=0, sticky="w", pady=5)
entry_sei = ttk.Entry(frame_q_interno, width=35); entry_sei.insert(0, "00000.000000/2026-00")
entry_sei.grid(row=0, column=1, sticky="w", pady=5, padx=10)

ttk.Label(frame_q_interno, text="Colaborador(a) Designado(a):", background=COR_BRANCO).grid(row=0, column=2, sticky="w", pady=5, padx=(20,0))
combo_colab = ttk.Combobox(frame_q_interno, values=COLABORADORES, width=35, state="readonly")
combo_colab.grid(row=0, column=3, sticky="w", pady=5, padx=10)

ttk.Label(frame_q_interno, text="Nome da Empresa:", background=COR_BRANCO).grid(row=1, column=0, sticky="w", pady=5)
entry_empresa = ttk.Entry(frame_q_interno, width=35) 
entry_empresa.grid(row=1, column=1, sticky="w", pady=5, padx=10)

ttk.Label(frame_q_interno, text="CNPJ:", background=COR_BRANCO).grid(row=1, column=2, sticky="w", pady=5, padx=(20,0))
entry_cnpj = ttk.Entry(frame_q_interno, width=37)
entry_cnpj.grid(row=1, column=3, sticky="w", pady=5, padx=10)

# ================= PASSO 2: INFRAÇÃO =================
frame_passo1 = ttk.LabelFrame(scrollable_frame, text=" Passo 2: Enquadramento da(s) Infração(ões) "); 
frame_passo1.pack(fill="x", pady=10, ipadx=10, ipady=10, padx=30)

frame_selecao = ttk.Frame(frame_passo1, style="Card.TFrame"); frame_selecao.pack(fill="x", padx=15, pady=5)
ttk.Label(frame_selecao, text="Tipificação da conduta (Art. 11):", font=("Segoe UI", 10, "bold"), background=COR_BRANCO).pack(side="left")
var_infracao = tk.StringVar(value="--- Selecione a tipificação da conduta ---")
combo_inf = ttk.Combobox(frame_selecao, textvariable=var_infracao, values=list(INFRACOES_FORNECEDORES.keys()), state="readonly", width=70)
combo_inf.pack(side="left", padx=10)
tk.Button(frame_selecao, text="+ Adicionar Infração", bg=COR_AZUL_PRINCIPAL, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", command=adicionar_infracao, padx=10).pack(side="left")

frame_lista = ttk.Frame(frame_passo1, style="Card.TFrame"); frame_lista.pack(fill="x", padx=15, pady=10)
listbox_scroll = ttk.Scrollbar(frame_lista); listbox_scroll.pack(side="right", fill="y")
listbox_infracoes = tk.Listbox(frame_lista, width=100, height=4, yscrollcommand=listbox_scroll.set, font=("Segoe UI", 10), relief="flat", highlightbackground="#ddd", highlightthickness=1)
listbox_infracoes.pack(side="left", fill="x", expand=True)
listbox_scroll.config(command=listbox_infracoes.yview)

tk.Button(frame_passo1, text="- Remover Selecionado", bg=COR_VERMELHO_ALERTA, fg="white", relief="flat", command=remover_infracao, padx=10).pack(anchor="w", padx=15, pady=(0, 10))

lbl_infracao_principal = ttk.Label(frame_passo1, text="Infração Principal Base: --", font=("Segoe UI", 10, "bold"), foreground=COR_VERMELHO_ALERTA, background=COR_BRANCO)
lbl_infracao_principal.pack(anchor="w", padx=15)

# ================= PASSO 3: MODIFICADORES =================
frame_passo2 = ttk.LabelFrame(scrollable_frame, text=" Passo 3: Modificadores (Dosimetria) "); 
frame_colunas = ttk.Frame(frame_passo2, style="Card.TFrame"); frame_colunas.pack(fill="x", pady=10, padx=10)

# Agravantes
frame_esq = ttk.LabelFrame(frame_colunas, text=" Agravantes (+50% cada | Máx 24m) - Art. 34 "); 
frame_esq.pack(side="left", fill="both", expand=True, padx=5)
var_agr_reincidencia = tk.BooleanVar(); ttk.Checkbutton(frame_esq, text="Reincidência (1 no HU ou 3+ no SICAF em 24 meses)", variable=var_agr_reincidencia, command=calcular_dados).pack(anchor="w", padx=10, pady=5)
var_agr_desclassificacao = tk.BooleanVar(); ttk.Checkbutton(frame_esq, text="Desclassificação por impossibilidade notória de atendimento", variable=var_agr_desclassificacao, command=calcular_dados).pack(anchor="w", padx=10, pady=5)
var_agr_diligencia = tk.BooleanVar(); ttk.Checkbutton(frame_esq, text="Não respondeu a diligências destinadas a esclarecer o processo", variable=var_agr_diligencia, command=calcular_dados).pack(anchor="w", padx=10, pady=5)
var_agr_falsa = tk.BooleanVar(); ttk.Checkbutton(frame_esq, text="Prestou declaração falsa de beneficiário (ME/EPP)", variable=var_agr_falsa, command=calcular_dados).pack(anchor="w", padx=10, pady=5)

# Atenuantes
frame_dir = ttk.LabelFrame(frame_colunas, text=" Atenuantes (Reduz 50%) - Art. 35 "); 
frame_dir.pack(side="right", fill="both", expand=True, padx=5)
var_sem_dano = tk.BooleanVar()
tk.Checkbutton(frame_dir, text="⚠️ CONFIRMO QUE NÃO HOUVE DANO À EBSERH", variable=var_sem_dano, bg=COR_BRANCO, fg=COR_VERMELHO_ALERTA, font=("Segoe UI", 9, "bold"), command=calcular_dados).pack(anchor="w", padx=10, pady=(10, 5))
ttk.Separator(frame_dir, orient="horizontal").pack(fill="x", padx=10, pady=5)
var_ate_escusavel = tk.BooleanVar(); ttk.Checkbutton(frame_dir, text="Conduta decorrente de falha escusável", variable=var_ate_escusavel, command=calcular_dados).pack(anchor="w", padx=10, pady=2)
var_ate_vicio = tk.BooleanVar(); ttk.Checkbutton(frame_dir, text="Documentação com vícios/omissões de difícil identificação", variable=var_ate_vicio, command=calcular_dados).pack(anchor="w", padx=10, pady=2)
var_ate_equivoco = tk.BooleanVar(); ttk.Checkbutton(frame_dir, text="Equívoco no encaminhamento sem dolo", variable=var_ate_equivoco, command=calcular_dados).pack(anchor="w", padx=10, pady=(2, 10))

frame_passo2.pack_forget()

# ================= RODAPÉ RESULTADO =================
frame_rodape = tk.Frame(scrollable_frame, bg=COR_BRANCO, highlightbackground="#ddd", highlightthickness=1)
frame_resultado_texto = tk.Frame(frame_rodape, bg=COR_BRANCO)
frame_resultado_texto.pack(side="left", expand=True, fill="both")
tk.Label(frame_resultado_texto, text="PENALIDADE SUGERIDA", font=("Segoe UI", 12, "bold"), fg="#7f8c8d", bg=COR_BRANCO).pack(anchor="w")
lbl_resultado_final = tk.Label(frame_resultado_texto, text="--", font=("Segoe UI", 20, "bold"), fg=COR_AZUL_PRINCIPAL, bg=COR_BRANCO)
lbl_resultado_final.pack(anchor="w", pady=5)
lbl_tac = tk.Label(frame_resultado_texto, text="--", font=("Segoe UI", 11, "bold"), fg="#e67e22", bg=COR_BRANCO)
lbl_tac.pack(anchor="w")

frame_pontos = tk.Frame(frame_rodape, bg=COR_AZUL_PRINCIPAL, padx=20, pady=10)
frame_pontos.pack(side="right", padx=(20, 0))
tk.Label(frame_pontos, text="MESES", font=("Segoe UI", 10), fg="white", bg=COR_AZUL_PRINCIPAL).pack()
lbl_soma = tk.Label(frame_pontos, text="0", font=("Segoe UI", 32, "bold"), fg="white", bg=COR_AZUL_PRINCIPAL)
lbl_soma.pack()

# ================= BOTÕES DE AÇÃO =================
frame_botoes = ttk.Frame(scrollable_frame, style="Fundo.TFrame"); frame_botoes.pack(fill="x", padx=30, pady=(0, 20))
tk.Button(frame_botoes, text="LIMPAR DADOS", font=("Segoe UI", 11, "bold"), bg="#95a5a6", fg="white", relief="flat", command=limpar_tudo, height=2, width=20).pack(side="left", padx=(0, 10))
tk.Button(frame_botoes, text="🖨️ GERAR RELATÓRIO HTML", font=("Segoe UI", 12, "bold"), bg=COR_VERDE_ACAO, fg="white", relief="flat", command=gerar_relatorio_html, height=2).pack(side="left", expand=True, fill="x")

# ================= DIREITOS AUTORAIS =================
tk.Label(scrollable_frame, text="Desenvolvido por Aldalécio Vital | © HU Brasil", font=("Segoe UI", 9), fg="#999", bg=COR_AZUL_FUNDO).pack(side="bottom", pady=20)

app.mainloop()