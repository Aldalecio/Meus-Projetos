import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import sqlite3
from datetime import datetime
import webbrowser
import os
import sys

# ==========================================
# 0. CONFIGURAÇÃO DE CAMINHOS SEGUROS
# ==========================================
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

LOGO_PNG = os.path.join(application_path, "logo.png")
LOGO_ICO = os.path.join(application_path, "logo.ico")

# Pasta invisível e segura em Documentos para o Banco de Dados
PASTA_DOCUMENTOS = os.path.join(os.environ['USERPROFILE'], 'Documents', 'Sistema_Tesouraria_2IEC')
if not os.path.exists(PASTA_DOCUMENTOS):
    os.makedirs(PASTA_DOCUMENTOS)

DB_PATH = os.path.join(PASTA_DOCUMENTOS, 'tesouraria_igreja.db')

# Categorias de ENTRADA via PIX
TIPOS_PIX = ["DÍZIMO P/ PIX", "OFERTA P/ PIX"]

# Despesas que exigem campo de descrição livre obrigatório
DESPESAS_COM_DESCRICAO = [
    "Oferta para Pregador",
    "Oferta para Cantor",
    "Alimentação ou Hospedagem",
    "Despesas Diversas + Ajuda de Custos",
    "Gás de Cozinha e Ajuda Diversa",
    "Despesa Diversa (Descrição Livre)",   # novo item
]

# Despesas que exigem campo de descrição livre opcional (recomendado)
DESPESAS_COM_DESCRICAO_OPCIONAL = [
    "Combustível",
    "Material de Expediente",
    "Material de Limpeza",
    "Material de Construção",
    "Concerto de Equipamento",
    "Aquisição de Patrimônio/Equipamento",
]

# Força a barra de tarefas do Windows a fixar o ícone oficial (remove a pena do Tkinter)
try:
    from ctypes import windll
    windll.shell32.SetCurrentProcessExplicitAppUserModelID('2iec.tesouraria.sistema.1.0')
except:
    pass

# ==========================================
# 1. CONFIGURAÇÃO DO BANCO DE DADOS
# ==========================================
def inicializar_banco():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS entradas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT, tipo TEXT, envelope TEXT, valor REAL)''')

    # MELHORIA: coluna "descricao_livre" adicionada para guardar detalhes das despesas
    cursor.execute('''CREATE TABLE IF NOT EXISTS saidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT, categoria TEXT, detalhamento TEXT, descricao_livre TEXT, valor REAL)''')

    # Migração segura: adiciona a coluna se ainda não existir (banco antigo)
    try:
        cursor.execute("ALTER TABLE saidas ADD COLUMN descricao_livre TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass  # Coluna já existe — ok

    cursor.execute('''CREATE TABLE IF NOT EXISTS configs (
            chave TEXT PRIMARY KEY, valor REAL)''')

    cursor.execute("INSERT OR IGNORE INTO configs (chave, valor) VALUES ('saldo_inicial_caixa', 0.0)")
    cursor.execute("INSERT OR IGNORE INTO configs (chave, valor) VALUES ('saldo_conta_bancaria', 0.0)")

    conn.commit()
    conn.close()


def get_config(chave):
    conn = sqlite3.connect(DB_PATH)
    val = conn.execute("SELECT valor FROM configs WHERE chave=?", (chave,)).fetchone()
    conn.close()
    return val[0] if val else 0.0


def set_config(chave, valor):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO configs (chave, valor) VALUES (?, ?)", (chave, float(valor)))
    conn.commit()
    conn.close()


# ==========================================
# 2. FUNÇÕES DE MÁSCARA E CÁLCULO CONTÁBIL
# ==========================================
def formatar_para_moeda(valor):
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def extrair_numeros_moeda(texto):
    numeros = ''.join(filter(str.isdigit, texto))
    if not numeros:
        return 0.0
    return int(numeros) / 100


def calcular_saldos_historicos(data_alvo_str, tipo_relatorio):
    conn = sqlite3.connect(DB_PATH)
    entradas = conn.execute("SELECT data, tipo, valor FROM entradas").fetchall()
    saidas = conn.execute("SELECT data, detalhamento, categoria, valor FROM saidas").fetchall()
    conn.close()

    saldo_caixa = get_config('saldo_inicial_caixa')
    saldo_banco = get_config('saldo_conta_bancaria')

    if tipo_relatorio == "DIARIO":
        try:
            data_limite = datetime.strptime(data_alvo_str, "%d/%m/%Y")
        except ValueError:
            return saldo_caixa, saldo_banco
    else:
        mes, ano = data_alvo_str.split('/')
        try:
            data_limite = datetime.strptime(f"01/{mes}/{ano}", "%d/%m/%Y")
        except ValueError:
            return saldo_caixa, saldo_banco

    for data_str, tipo, valor in entradas:
        try:
            if datetime.strptime(data_str, "%d/%m/%Y") < data_limite:
                if tipo in TIPOS_PIX:
                    saldo_banco += valor
                else:
                    saldo_caixa += valor
        except ValueError:
            pass

    for data_str, detalhamento, categoria, valor in saidas:
        try:
            if datetime.strptime(data_str, "%d/%m/%Y") < data_limite:
                if categoria == "CONTA BANCÁRIA":
                    if detalhamento == "Depósito em Conta (Tira do Caixa / Entra no Banco)":
                        saldo_caixa -= valor
                        saldo_banco += valor
                    else:
                        saldo_banco -= valor
                else:
                    saldo_caixa -= valor
        except ValueError:
            pass

    return saldo_caixa, saldo_banco


def pedir_senha_para_config(callback):
    senha_janela = tk.Toplevel()
    senha_janela.title("Autenticação")
    senha_janela.geometry("280x160")
    senha_janela.grab_set()
    senha_janela.resizable(False, False)

    try:
        senha_janela.iconbitmap(LOGO_ICO)
    except:
        pass

    tk.Label(senha_janela, text="Senha de Autorização:",
             font=("Arial", 10, "bold")).pack(pady=12)
    entrada_senha = tk.Entry(senha_janela, show="*", justify="center", font=("Arial", 12))
    entrada_senha.pack(pady=5, ipadx=10, ipady=4)
    entrada_senha.focus()

    def verificar(event=None):
        if entrada_senha.get() == "2IEC":
            senha_janela.destroy()
            callback()
        else:
            messagebox.showerror("Erro", "Senha Incorreta!")
            entrada_senha.delete(0, tk.END)

    entrada_senha.bind('<Return>', verificar)
    tk.Button(senha_janela, text="Confirmar", command=verificar,
              bg="#004a80", fg="white", font=("Arial", 10, "bold"),
              width=14).pack(pady=12)


def abrir_dialogo_saldo(titulo, instrucao, chave_banco):
    dialogo = tk.Toplevel()
    dialogo.title(titulo)
    dialogo.geometry("360x170")
    dialogo.grab_set()
    dialogo.resizable(False, False)

    try:
        dialogo.iconbitmap(LOGO_ICO)
    except:
        pass

    tk.Label(dialogo, text=instrucao, font=("Arial", 11, "bold")).pack(pady=12)
    entry_valor = tk.Entry(dialogo, width=18, font=("Arial", 14), justify="center")
    entry_valor.pack(pady=5, ipadx=5, ipady=3)

    valor_atual = get_config(chave_banco)
    if valor_atual > 0:
        entry_valor.insert(0, formatar_para_moeda(valor_atual))

    def mask_moeda(event=None):
        val = extrair_numeros_moeda(entry_valor.get())
        entry_valor.delete(0, tk.END)
        if val > 0:
            entry_valor.insert(0, formatar_para_moeda(val))

    entry_valor.bind("<KeyRelease>", mask_moeda)

    def salvar():
        val = extrair_numeros_moeda(entry_valor.get())
        set_config(chave_banco, val)
        messagebox.showinfo("Sucesso", f"{titulo} atualizado com sucesso!")
        dialogo.destroy()

    tk.Button(dialogo, text="Salvar", bg="#28a745", fg="white",
              width=16, font=("Arial", 10, "bold"), command=salvar).pack(pady=12)
    entry_valor.focus()


# ==========================================
# 3. TELAS DE AÇÃO (Lançamentos)
# ==========================================
def abrir_tela_entradas():
    janela = tk.Toplevel()
    janela.title("Lançar Entradas")
    janela.geometry("620x420")
    janela.grab_set()
    janela.resizable(False, False)

    try:
        janela.iconbitmap(LOGO_ICO)
    except:
        pass

    tk.Label(janela, text="Cadastro de Entradas",
             font=("Arial", 16, "bold"), fg="#004a80").pack(pady=12)

    frame = tk.Frame(janela, padx=20)
    frame.pack(pady=5, fill=tk.X)

    def atualizar_campo_envelope(event=None):
        if "Dízimo" in combo_tipo.get():
            lbl_envelope.grid()
            entry_envelope.grid()
        else:
            lbl_envelope.grid_remove()
            entry_envelope.grid_remove()
            entry_envelope.delete(0, tk.END)

    def mask_moeda(event=None):
        val = extrair_numeros_moeda(entry_valor.get())
        entry_valor.delete(0, tk.END)
        if val > 0:
            entry_valor.insert(0, formatar_para_moeda(val))

    def registrar():
        tipo = combo_tipo.get()
        envelope = entry_envelope.get().strip() if "Dízimo" in tipo else ""
        val = extrair_numeros_moeda(entry_valor.get())

        if not tipo or val <= 0:
            messagebox.showwarning("Aviso", "Preencha o tipo e o valor!")
            return

        if "Dízimo" in tipo:
            if not envelope.isdigit():
                messagebox.showerror("Erro", "O número do envelope deve conter apenas números!")
                return
            num_env = int(envelope)
            if num_env < 1 or num_env > 500:
                messagebox.showerror("Ação Bloqueada",
                                     "Número inválido!\nOs envelopes vão apenas de 001 até 500.")
                return
            envelope = f"{num_env:03d}"

        data_atual = datetime.now().strftime("%d/%m/%Y")
        conn = sqlite3.connect(DB_PATH)

        if "Dízimo" in tipo and envelope:
            ja_existe = conn.execute(
                "SELECT id FROM entradas WHERE data=? AND tipo=? AND envelope=?",
                (data_atual, tipo, envelope)
            ).fetchone()
            if ja_existe:
                messagebox.showerror(
                    "Ação Bloqueada",
                    f"O envelope nº {envelope} já foi registrado HOJE!\n"
                    "Para evitar duplicidade, o lançamento foi cancelado."
                )
                conn.close()
                return

        conn.execute(
            "INSERT INTO entradas (data, tipo, envelope, valor) VALUES (?, ?, ?, ?)",
            (data_atual, tipo, envelope, val)
        )
        conn.commit()
        conn.close()

        # Feedback visual de sucesso sem popup
        lbl_status.config(
            text=f"✔ Lançado: {tipo} — R$ {formatar_para_moeda(val)}",
            fg="#28a745"
        )
        entry_envelope.delete(0, tk.END)
        entry_valor.delete(0, tk.END)
        if "Dízimo" in tipo:
            entry_envelope.focus()
        else:
            entry_valor.focus()

    def apagar_ultimo():
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        ultimo = cursor.execute(
            "SELECT id, tipo, valor FROM entradas ORDER BY id DESC LIMIT 1"
        ).fetchone()

        if ultimo and messagebox.askyesno(
            "Apagar",
            f"Apagar último lançamento?\n{ultimo[1]} — R$ {formatar_para_moeda(ultimo[2])}"
        ):
            cursor.execute("DELETE FROM entradas WHERE id = ?", (ultimo[0],))
            conn.commit()
            lbl_status.config(text="✖ Último lançamento apagado.", fg="#d9534f")
        conn.close()

    # Formulário
    tk.Label(frame, text="Tipo de Receita:", anchor="w").grid(
        row=0, column=0, sticky="w", pady=6)
    tipos_receita = [
        "Dízimos", "DÍZIMO P/ PIX",
        "Ofertas dos Cultos Solenes", "OFERTA P/ PIX",
        "Ofertas EBD", "Receita Especial"
    ]
    combo_tipo = ttk.Combobox(frame, values=tipos_receita, width=32, state="readonly")
    combo_tipo.grid(row=0, column=1, pady=6, sticky="w")
    combo_tipo.bind("<<ComboboxSelected>>", atualizar_campo_envelope)

    lbl_envelope = tk.Label(frame, text="Nº Envelope:", anchor="w")
    entry_envelope = tk.Entry(frame, width=10, font=("Arial", 11))
    lbl_envelope.grid(row=1, column=0, sticky="w", pady=6)
    entry_envelope.grid(row=1, column=1, sticky="w", pady=6)

    tk.Label(frame, text="Valor (R$):", anchor="w").grid(
        row=2, column=0, sticky="w", pady=6)
    entry_valor = tk.Entry(frame, width=16, font=("Arial", 11))
    entry_valor.grid(row=2, column=1, sticky="w", pady=6)
    entry_valor.bind("<KeyRelease>", mask_moeda)

    lbl_envelope.grid_remove()
    entry_envelope.grid_remove()

    # Barra de status
    lbl_status = tk.Label(janela, text="", font=("Arial", 10, "italic"))
    lbl_status.pack(pady=4)

    f_btn = tk.Frame(janela)
    f_btn.pack(pady=10)
    tk.Button(f_btn, text="✔  Registrar Entrada", bg="#28a745", fg="white",
              font=("Arial", 11, "bold"), width=22, command=registrar).grid(row=0, column=0, padx=8)
    tk.Button(f_btn, text="✖  Apagar Último", bg="#ffc107", fg="#333",
              font=("Arial", 11), width=16, command=apagar_ultimo).grid(row=0, column=1, padx=8)


def abrir_tela_saidas():
    janela = tk.Toplevel()
    janela.title("Lançar Saídas")
    janela.geometry("680x500")
    janela.grab_set()
    janela.resizable(False, False)

    try:
        janela.iconbitmap(LOGO_ICO)
    except:
        pass

    tk.Label(janela, text="Cadastro de Saídas",
             font=("Arial", 16, "bold"), fg="#d9534f").pack(pady=12)

    frame = tk.Frame(janela, padx=20)
    frame.pack(pady=5, fill=tk.X)

    despesas = {
        "PRIORITÁRIAS": [
            "Contribuição da ALIANÇA 10%", "Salário da Zeladoria",
            "FGTS / INSS da Zeladoria", "Férias da Zeladoria",
            "13º Salário da Zeladoria", "Prebendas Presbiterais",
            "FGTM Presbiteral", "13º Prebendas Presbiterais",
            "Prebendas Pastorais", "FGTM Pastoral", "13º Prebendas Pastorais",
            "Contribuição do Aluguel Presbítero"
        ],
        "SECUNDÁRIAS": [
            "Combustível", "Extensão do STEC em Esperança", "Energisa",
            "Água para Gasto / CAGEPA", "Água Mineral",
            "Material de Expediente", "Material de Limpeza"
        ],
        "EVENTOS": [
            "Oferta para Pregador",
            "Oferta para Cantor",
            "Alimentação ou Hospedagem",
        ],
        "PATRIMONIAIS": [
            "Material de Construção",
            "Concerto de Equipamento",
            "Aquisição de Patrimônio/Equipamento"
        ],
        "DIVERSAS": [
            "Despesas Diversas + Ajuda de Custos",
            "Gás de Cozinha e Ajuda Diversa",
            "Despesa Diversa (Descrição Livre)",   # NOVO
        ],
        "CONTA BANCÁRIA": [
            "Depósito em Conta (Tira do Caixa / Entra no Banco)",
            "Pagamento via PIX (Apenas Banco)",
            "Pagamento de Boleto (Apenas Banco)",
            "Pagamento via Cheque (Apenas Banco)",
            "Tarifas / Taxas Bancárias (Apenas Banco)"
        ]
    }

    # ----- helpers para o campo de descrição livre -----
    def _exige_descricao(det):
        return det in DESPESAS_COM_DESCRICAO

    def _sugere_descricao(det):
        return det in DESPESAS_COM_DESCRICAO_OPCIONAL

    def atualizar_det(event=None):
        combo_det['values'] = despesas.get(combo_cat.get(), [])
        combo_det.set('')
        atualizar_descricao()

    def atualizar_descricao(event=None):
        det = combo_det.get()
        if _exige_descricao(det):
            lbl_desc.config(text="Descrição da Despesa *:", fg="#d9534f")
            frame_desc.grid()
            entry_desc.delete("1.0", tk.END)
            entry_desc.focus()
        elif _sugere_descricao(det):
            lbl_desc.config(text="Descrição (opcional):", fg="#555")
            frame_desc.grid()
            entry_desc.delete("1.0", tk.END)
        else:
            frame_desc.grid_remove()
            entry_desc.delete("1.0", tk.END)

    def mask_moeda(event=None):
        val = extrair_numeros_moeda(entry_valor.get())
        entry_valor.delete(0, tk.END)
        if val > 0:
            entry_valor.insert(0, formatar_para_moeda(val))

    def registrar():
        cat = combo_cat.get()
        det = combo_det.get()
        val = extrair_numeros_moeda(entry_valor.get())
        descricao = entry_desc.get("1.0", tk.END).strip()

        if not cat or not det or val <= 0:
            messagebox.showwarning("Aviso", "Preencha categoria, detalhamento e valor!")
            return

        # Valida campo obrigatório de descrição
        if _exige_descricao(det) and not descricao:
            messagebox.showerror(
                "Campo Obrigatório",
                f'A despesa "{det}" exige uma descricao.\n'
                "Por favor, descreva o motivo ou beneficiário."
            )
            entry_desc.focus()
            return

        data_atual = datetime.now().strftime("%d/%m/%Y")
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO saidas (data, categoria, detalhamento, descricao_livre, valor) "
            "VALUES (?, ?, ?, ?, ?)",
            (data_atual, cat, det, descricao, val)
        )
        conn.commit()
        conn.close()

        # Feedback visual sem popup
        resumo = f"{det}" + (f" — {descricao[:40]}" if descricao else "")
        lbl_status.config(
            text=f"✔ Lançado: {resumo} — R$ {formatar_para_moeda(val)}",
            fg="#28a745"
        )
        entry_valor.delete(0, tk.END)
        entry_desc.delete("1.0", tk.END)
        entry_valor.focus()

    def apagar_ultimo():
        conn = sqlite3.connect(DB_PATH)
        ultimo = conn.execute(
            "SELECT id, detalhamento, valor FROM saidas ORDER BY id DESC LIMIT 1"
        ).fetchone()

        if ultimo and messagebox.askyesno(
            "Apagar",
            f"Apagar último lançamento?\n{ultimo[1]} — R$ {formatar_para_moeda(ultimo[2])}"
        ):
            conn.execute("DELETE FROM saidas WHERE id = ?", (ultimo[0],))
            conn.commit()
            lbl_status.config(text="✖ Último lançamento apagado.", fg="#d9534f")
        conn.close()

    # ----- Formulário -----
    tk.Label(frame, text="Categoria:", anchor="w").grid(
        row=0, column=0, sticky="w", pady=6)
    combo_cat = ttk.Combobox(frame, values=list(despesas.keys()), width=36, state="readonly")
    combo_cat.grid(row=0, column=1, pady=6, sticky="w")
    combo_cat.bind("<<ComboboxSelected>>", atualizar_det)

    tk.Label(frame, text="Detalhamento:", anchor="w").grid(
        row=1, column=0, sticky="w", pady=6)
    combo_det = ttk.Combobox(frame, width=36, state="readonly")
    combo_det.grid(row=1, column=1, pady=6, sticky="w")
    combo_det.bind("<<ComboboxSelected>>", atualizar_descricao)

    # Campo de descrição livre (aparece dinamicamente)
    lbl_desc = tk.Label(frame, text="Descrição da Despesa *:", anchor="w", fg="#d9534f")
    lbl_desc.grid(row=2, column=0, sticky="nw", pady=6)

    frame_desc = tk.Frame(frame)
    frame_desc.grid(row=2, column=1, sticky="w", pady=6)

    # Área de texto com barra de rolagem para a descrição
    entry_desc = tk.Text(frame_desc, width=37, height=3,
                         font=("Arial", 10), wrap=tk.WORD,
                         relief=tk.SOLID, bd=1)
    scroll_desc = tk.Scrollbar(frame_desc, command=entry_desc.yview)
    entry_desc.configure(yscrollcommand=scroll_desc.set)
    entry_desc.pack(side=tk.LEFT)
    scroll_desc.pack(side=tk.LEFT, fill=tk.Y)

    # Placeholder de ajuda
    lbl_desc_hint = tk.Label(frame, text="", font=("Arial", 8, "italic"), fg="#888")
    lbl_desc_hint.grid(row=3, column=1, sticky="w")

    frame_desc.grid_remove()   # começa oculto

    tk.Label(frame, text="Valor (R$):", anchor="w").grid(
        row=4, column=0, sticky="w", pady=6)
    entry_valor = tk.Entry(frame, width=16, font=("Arial", 11))
    entry_valor.grid(row=4, column=1, sticky="w", pady=6)
    entry_valor.bind("<KeyRelease>", mask_moeda)

    # Barra de status
    lbl_status = tk.Label(janela, text="", font=("Arial", 10, "italic"))
    lbl_status.pack(pady=4)

    f_btn = tk.Frame(janela)
    f_btn.pack(pady=10)
    tk.Button(f_btn, text="✔  Registrar Saída", bg="#d9534f", fg="white",
              font=("Arial", 11, "bold"), width=22, command=registrar).grid(row=0, column=0, padx=8)
    tk.Button(f_btn, text="✖  Apagar Último", bg="#ffc107", fg="#333",
              font=("Arial", 11), width=16, command=apagar_ultimo).grid(row=0, column=1, padx=8)


# ==========================================
# 4. ENGINE DE EMISSÃO DE RELATÓRIOS (HTML/CSS)
# ==========================================
def abrir_tela_relatorios(combo_mes_main, combo_ano_main):
    janela = tk.Toplevel()
    janela.title("Emitir Relatórios")
    janela.geometry("420x260")
    janela.grab_set()
    janela.resizable(False, False)

    try:
        janela.iconbitmap(LOGO_ICO)
    except:
        pass

    mes_selecionado = combo_mes_main.get()
    ano_selecionado = combo_ano_main.get()

    tk.Label(
        janela,
        text=f"Gerar Relatórios de:\n{mes_selecionado} de {ano_selecionado}",
        font=("Arial", 14, "bold"), fg="#004a80"
    ).pack(pady=20)

    frame_gerar = tk.Frame(janela)
    frame_gerar.pack(pady=10)

    tk.Label(frame_gerar, text="Data Específica do Culto:").grid(
        row=0, column=0, pady=10, padx=5)
    entry_data_culto = tk.Entry(frame_gerar, width=14, justify="center", font=("Arial", 11))
    entry_data_culto.grid(row=0, column=1, pady=10)
    entry_data_culto.insert(0, datetime.now().strftime("%d/%m/%Y"))

    def mask_data(event=None):
        if event and event.keysym in ('BackSpace', 'Delete', 'Left', 'Right'):
            return
        texto = entry_data_culto.get()
        numeros = ''.join(filter(str.isdigit, texto))[:8]
        resultado = ""
        for i, digito in enumerate(numeros):
            if i in [2, 4]:
                resultado += "/"
            resultado += digito
        entry_data_culto.delete(0, tk.END)
        entry_data_culto.insert(0, resultado)

    entry_data_culto.bind("<KeyRelease>", mask_data)

    def gerar_html(tipo_relatorio):
        data_culto = entry_data_culto.get()
        mes_num = mes_selecionado.split(" - ")[0]
        mes_nome = mes_selecionado.split(" - ")[1].upper()
        ano_str = str(ano_selecionado)

        conn = sqlite3.connect(DB_PATH)
        caminho_logo = "file:///" + os.path.abspath(LOGO_PNG).replace("\\", "/")

        total_dinheiro = 0
        total_pix = 0
        total_saidas_caixa = 0
        total_saidas_banco = 0
        total_depositos_periodo = 0

        if tipo_relatorio == "DIARIO":
            saldo_ant_caixa, saldo_ant_banco = calcular_saldos_historicos(data_culto, "DIARIO")
            entradas = conn.execute(
                "SELECT tipo, envelope, valor FROM entradas WHERE data=?",
                (data_culto,)
            ).fetchall()
            # MELHORIA: inclui descricao_livre na consulta
            saidas = conn.execute(
                "SELECT detalhamento, valor, categoria, descricao_livre FROM saidas WHERE data=?",
                (data_culto,)
            ).fetchall()
            titulo = f"Relatório Diário de Caixa — {data_culto}"

            total_dinheiro = sum([e[2] for e in entradas if e[0] not in TIPOS_PIX])
            total_pix = sum([e[2] for e in entradas if e[0] in TIPOS_PIX])

            for s in saidas:
                if s[2] == "CONTA BANCÁRIA":
                    if s[0] == "Depósito em Conta (Tira do Caixa / Entra no Banco)":
                        total_saidas_caixa += s[1]
                        total_depositos_periodo += s[1]
                    else:
                        total_saidas_banco += s[1]
                else:
                    total_saidas_caixa += s[1]

        else:
            saldo_ant_caixa, saldo_ant_banco = calcular_saldos_historicos(
                f"{mes_num}/{ano_str}", "MENSAL"
            )
            padrao_data = f"%/{mes_num}/{ano_str}"

            entradas_dizimos = conn.execute(
                "SELECT data, tipo, envelope, SUM(valor) FROM entradas "
                "WHERE data LIKE ? AND tipo LIKE 'Dízimo%' "
                "GROUP BY data, tipo, envelope ORDER BY data",
                (padrao_data,)
            ).fetchall()

            entradas_ofertas = conn.execute(
                "SELECT tipo, SUM(valor) FROM entradas "
                "WHERE data LIKE ? AND tipo NOT LIKE 'Dízimo%' "
                "GROUP BY tipo ORDER BY tipo",
                (padrao_data,)
            ).fetchall()

            # MELHORIA: inclui descricao_livre agrupada
            saidas = conn.execute(
                "SELECT data, detalhamento, categoria, SUM(valor), "
                "GROUP_CONCAT(DISTINCT NULLIF(descricao_livre,'')) "
                "FROM saidas WHERE data LIKE ? "
                "GROUP BY data, detalhamento, categoria ORDER BY data",
                (padrao_data,)
            ).fetchall()
            titulo = f"Relatório Mensal — {mes_nome} / {ano_str}"

            for d in entradas_dizimos:
                if d[1] in TIPOS_PIX:
                    total_pix += d[3]
                else:
                    total_dinheiro += d[3]

            for o in entradas_ofertas:
                if o[0] in TIPOS_PIX:
                    total_pix += o[1]
                else:
                    total_dinheiro += o[1]

            for s in saidas:
                if s[2] == "CONTA BANCÁRIA":
                    if s[1] == "Depósito em Conta (Tira do Caixa / Entra no Banco)":
                        total_saidas_caixa += s[3]
                        total_depositos_periodo += s[3]
                    else:
                        total_saidas_banco += s[3]
                else:
                    total_saidas_caixa += s[3]

        conn.close()

        final_caixa = (saldo_ant_caixa + total_dinheiro) - total_saidas_caixa
        final_banco = (saldo_ant_banco + total_pix + total_depositos_periodo) - total_saidas_banco

        cor_ant_caixa  = "text-red" if saldo_ant_caixa < 0 else "text-green"
        cor_ant_banco  = "text-red" if saldo_ant_banco < 0 else "text-blue"
        cor_final_caixa = "text-red" if final_caixa < 0 else "text-green"
        cor_final_banco = "text-red" if final_banco < 0 else "text-blue"

        # ── CSS ────────────────────────────────────────────────────
        css = """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

            *, *::before, *::after { box-sizing: border-box; }

            body {
                font-family: 'Inter', 'Open Sans', sans-serif;
                margin: 0; padding: 32px 36px;
                color: #1a1a2e; font-size: 11.5px;
                background: #f5f7fa;
            }

            /* ── Botão de impressão ── */
            .btn-imprimir {
                position: fixed; bottom: 28px; right: 28px;
                background: #004a80; color: #fff;
                border: none; padding: 13px 26px;
                border-radius: 32px; font-size: 13px; font-weight: 700;
                cursor: pointer; box-shadow: 0 4px 14px rgba(0,74,128,.35);
                transition: background .2s, transform .15s; z-index: 1000;
                letter-spacing: .3px;
            }
            .btn-imprimir:hover { background: #003462; transform: translateY(-2px); }

            @media print {
                .btn-imprimir { display: none !important; }
                body { padding: 16px; background: #fff; font-size: 10.5px; }
                .card { box-shadow: none; border: 1px solid #d0d6de; }
                .coluna { box-shadow: none; border: 1px solid #d0d6de; }
                .dashboard { gap: 8px; margin-bottom: 16px; }
            }

            /* ── Cabeçalho ── */
            .cabecalho {
                display: flex; align-items: center;
                border-bottom: 3px solid #004a80;
                padding-bottom: 18px; margin-bottom: 28px;
            }
            .logo { max-width: 130px; margin-right: 28px; }
            .titulos h2 { margin: 0 0 4px; font-size: 22px; color: #004a80; letter-spacing: .4px; }
            .titulos h3 { margin: 0 0 10px; font-size: 13px; color: #666; font-weight: 500; }
            .badge-titulo {
                display: inline-block; background: #004a80; color: #fff;
                padding: 6px 16px; border-radius: 4px; font-size: 13px; font-weight: 700;
            }

            /* ── Dashboard de cards ── */
            .dashboard { display: flex; gap: 14px; margin-bottom: 28px; }
            .card {
                flex: 1; padding: 14px 16px; border-radius: 8px;
                border-left: 5px solid; background: #fff;
                box-shadow: 0 2px 8px rgba(0,0,0,.07);
            }
            .card-titulo {
                font-size: 10px; text-transform: uppercase; letter-spacing: .6px;
                color: #888; margin-bottom: 8px; font-weight: 600;
                border-bottom: 1px solid #f0f0f0; padding-bottom: 6px;
            }
            .card-item { display: flex; justify-content: space-between; margin-bottom: 4px; font-size: 12px; }
            .card-val { font-weight: 700; }

            /* ── Cores dinâmicas ── */
            .text-red   { color: #c0392b !important; }
            .text-green { color: #27ae60 !important; }
            .text-blue  { color: #004a80 !important; }

            .bd-gray  { border-color: #9ea8b3; }
            .bd-blue  { border-color: #004a80; }
            .bd-red   { border-color: #c0392b; }
            .bd-green { border-color: #27ae60; }

            /* ── Tabelas ── */
            .container-tabelas { display: flex; gap: 22px; align-items: flex-start; }
            .coluna {
                flex: 1; min-width: 0; background: #fff;
                box-shadow: 0 2px 8px rgba(0,0,0,.07);
                border-radius: 8px; overflow: hidden;
            }
            .titulo-tabela {
                background: #f0f4f8; padding: 11px 14px;
                font-size: 13px; font-weight: 700; color: #004a80;
                border-bottom: 2px solid #d0dce8; text-align: center;
                letter-spacing: .3px;
            }

            table { width: 100%; border-collapse: collapse; }
            th {
                background: #fafbfc; border-bottom: 2px solid #e0e6ed;
                padding: 9px 8px; text-align: center;
                font-size: 10.5px; color: #666; font-weight: 600;
                text-transform: uppercase; letter-spacing: .4px;
            }
            td { padding: 7px 9px; border-bottom: 1px solid #eef1f5; text-align: left; vertical-align: top; }
            tr:nth-child(even) td { background: #fafbfc; }
            .val  { text-align: right; white-space: nowrap; font-family: 'Courier New', monospace; font-size: 12px; font-weight: 700; }
            .center { text-align: center; }
            .totais td { font-weight: 700; background: #eaf2fb; border-top: 2px solid #004a80; color: #004a80; font-size: 12px; }

            /* NOVO: estilo para a descrição livre na tabela */
            .desc-livre {
                font-size: 10px; color: #555; font-style: italic;
                margin-top: 3px; padding-left: 4px;
                border-left: 2px solid #c0ddf5;
                line-height: 1.4;
            }

            /* ── Assinaturas ── */
            .assinaturas {
                display: flex; justify-content: space-around;
                flex-wrap: wrap; margin-top: 55px;
                border-top: 1px dashed #bbb; padding-top: 30px;
            }
            .ass-linha {
                width: 28%; text-align: center;
                border-top: 1px solid #333;
                padding-top: 6px; font-size: 10.5px;
                margin-bottom: 28px; color: #333;
            }
            .ass-cargo { font-size: 9.5px; color: #666; margin-top: 2px; }

            /* ── Rodapé ── */
            .rodape {
                text-align: center; margin-top: 30px;
                font-size: 9.5px; color: #bbb;
                border-top: 1px solid #eee; padding-top: 10px;
            }
        </style>
        """

        # ── HTML ────────────────────────────────────────────────────
        html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>{titulo}</title>
    {css}
</head>
<body>
    <button class="btn-imprimir" onclick="window.print()">🖨️&nbsp; Imprimir Relatório</button>

    <div class="cabecalho">
        <img src="{caminho_logo}" class="logo" alt="Logo da Igreja">
        <div class="titulos">
            <h2>SISTEMA DE TESOURARIA</h2>
            <h3>2IEC ESPERANÇA PB</h3>
            <div class="badge-titulo">{titulo}</div>
        </div>
    </div>

    <div class="dashboard">
        <div class="card bd-gray">
            <div class="card-titulo">Saldos Anteriores</div>
            <div class="card-item">
                <span>Caixa Físico:</span>
                <span class="card-val {cor_ant_caixa}">R$ {formatar_para_moeda(saldo_ant_caixa)}</span>
            </div>
            <div class="card-item">
                <span>Conta / PIX:</span>
                <span class="card-val {cor_ant_banco}">R$ {formatar_para_moeda(saldo_ant_banco)}</span>
            </div>
        </div>
        <div class="card bd-blue">
            <div class="card-titulo">Entradas do Fluxo</div>
            <div class="card-item">
                <span>No Caixa:</span>
                <span class="card-val text-green">R$ {formatar_para_moeda(total_dinheiro)}</span>
            </div>
            <div class="card-item">
                <span>No PIX:</span>
                <span class="card-val text-green">R$ {formatar_para_moeda(total_pix)}</span>
            </div>
            {f"<div class='card-item'><span>Depósitos:</span><span class='card-val text-green'>+ R$ {formatar_para_moeda(total_depositos_periodo)}</span></div>" if total_depositos_periodo > 0 else ""}
        </div>
        <div class="card bd-red">
            <div class="card-titulo">Saídas do Fluxo</div>
            <div class="card-item">
                <span>Do Caixa Físico:</span>
                <span class="card-val text-red">R$ {formatar_para_moeda(total_saidas_caixa)}</span>
            </div>
            <div class="card-item">
                <span>Direto da Conta:</span>
                <span class="card-val text-red">R$ {formatar_para_moeda(total_saidas_banco)}</span>
            </div>
        </div>
        <div class="card bd-green">
            <div class="card-titulo">Saldos Finais</div>
            <div class="card-item">
                <span>Caixa Físico:</span>
                <span class="card-val {cor_final_caixa}">R$ {formatar_para_moeda(final_caixa)}</span>
            </div>
            <div class="card-item">
                <span>Conta Bancária:</span>
                <span class="card-val {cor_final_banco}">R$ {formatar_para_moeda(final_banco)}</span>
            </div>
        </div>
    </div>

    <div class="container-tabelas">
        <div class="coluna">
            <div class="titulo-tabela">📥 DISCRIMINAÇÃO DE RECEITAS</div>
            <table>
                <tr>
                    {"<th>DATA</th>" if tipo_relatorio == "MENSAL" else ""}
                    <th style="text-align:left;">DESCRIÇÃO</th>
                    <th class="val">VALOR (R$)</th>
                </tr>
        """

        # Tabela de entradas
        if tipo_relatorio == "MENSAL":
            for d in entradas_dizimos:
                desc = f"{d[1]} (Env: {d[2]})" if d[2] else d[1]
                html += (
                    f"<tr><td class='center'>{d[0]}</td>"
                    f"<td>{desc}</td>"
                    f"<td class='val text-green'>R$ {formatar_para_moeda(d[3])}</td></tr>"
                )
            for o in entradas_ofertas:
                html += (
                    f"<tr><td class='center'>—</td>"
                    f"<td>{o[0]}</td>"
                    f"<td class='val text-green'>R$ {formatar_para_moeda(o[1])}</td></tr>"
                )
        else:
            for e in entradas:
                desc = f"{e[0]} (Env: {e[1]})" if e[1] else e[0]
                html += (
                    f"<tr><td>{desc}</td>"
                    f"<td class='val text-green'>R$ {formatar_para_moeda(e[2])}</td></tr>"
                )

        html += f"""
                <tr class='totais'>
                    <td colspan='{2 if tipo_relatorio == "MENSAL" else 1}'>TOTAL DE RECEITAS</td>
                    <td class='val text-green'>R$ {formatar_para_moeda(total_dinheiro + total_pix)}</td>
                </tr>
            </table>
        </div>

        <div class="coluna">
            <div class="titulo-tabela">📤 DISCRIMINAÇÃO DE DESPESAS</div>
            <table>
                <tr>
                    {"<th>DATA</th>" if tipo_relatorio == "MENSAL" else ""}
                    <th style="text-align:left;">DESCRIÇÃO</th>
                    <th class="val">VALOR (R$)</th>
                </tr>
        """

        # Tabela de saídas — com descrição livre exibida como sub-linha
        if tipo_relatorio == "MENSAL":
            for s in saidas:
                # s = (data, detalhamento, categoria, valor_soma, desc_concat)
                desc_livre_html = ""
                desc_concat = s[4] if len(s) > 4 and s[4] else ""
                if desc_concat:
                    desc_livre_html = f"<div class='desc-livre'>{desc_concat}</div>"
                html += (
                    f"<tr><td class='center'>{s[0]}</td>"
                    f"<td>{s[1]}{desc_livre_html}</td>"
                    f"<td class='val text-red'>R$ {formatar_para_moeda(s[3])}</td></tr>"
                )
        else:
            for s in saidas:
                # s = (detalhamento, valor, categoria, desc_livre)
                desc_livre_html = ""
                desc_livre = s[3] if len(s) > 3 and s[3] else ""
                if desc_livre:
                    desc_livre_html = f"<div class='desc-livre'>{desc_livre}</div>"
                html += (
                    f"<tr><td>{s[0]}{desc_livre_html}</td>"
                    f"<td class='val text-red'>R$ {formatar_para_moeda(s[1])}</td></tr>"
                )

        html += f"""
                <tr class='totais'>
                    <td colspan='{2 if tipo_relatorio == "MENSAL" else 1}'>TOTAL DE DESPESAS</td>
                    <td class='val text-red'>R$ {formatar_para_moeda(total_saidas_caixa + total_saidas_banco)}</td>
                </tr>
            </table>
        </div>
    </div>

    <div class="assinaturas">
        <div class="ass-linha">
            Diác. ÂNGELO PEDRO DE ARAÚJO<br>
            <span class="ass-cargo">1º Tesoureiro</span>
        </div>
        <div class="ass-linha">
            Diác. JOSIVAN AMARANTE DA SILVA<br>
            <span class="ass-cargo">2º Tesoureiro</span>
        </div>
        <div class="ass-linha">
            GILMAR PEREIRA DE SOUZA<br>
            <span class="ass-cargo">3º Tesoureiro</span>
        </div>
        <div class="ass-linha">
            <br>
            <span class="ass-cargo">Presidente</span>
        </div>
        <div class="ass-linha">
            <br>
            <span class="ass-cargo">Exame de Contas</span>
        </div>
    </div>

    <div class="rodape">
        Gerado em {datetime.now().strftime("%d/%m/%Y às %H:%M")} &nbsp;·&nbsp;
        Sistema de Tesouraria 2IEC Esperança PB &nbsp;·&nbsp;
        Desenvolvido por Presb. Aldalécio Vital
    </div>
</body>
</html>"""

        nome_arquivo = os.path.join(PASTA_DOCUMENTOS, "relatorio_impresso.html")
        with open(nome_arquivo, "w", encoding="utf-8") as file:
            file.write(html)

        webbrowser.open('file://' + os.path.realpath(nome_arquivo))

    tk.Button(frame_gerar, text="📄  Relatório do DIA", bg="#004a80", fg="white",
              font=("Arial", 11, "bold"), width=22,
              command=lambda: gerar_html("DIARIO")).grid(row=1, column=0, padx=5, pady=5)
    tk.Button(frame_gerar, text="📊  Relatório do MÊS", bg="#28a745", fg="white",
              font=("Arial", 11, "bold"), width=22,
              command=lambda: gerar_html("MENSAL")).grid(row=1, column=1, padx=5, pady=5)


# ==========================================
# 5. TELA PRINCIPAL E LOGIN
# ==========================================
def abrir_sistema_principal():
    root = tk.Tk()
    root.title("SISTEMA DE TESOURARIA — 2IEC ESPERANÇA PB")
    root.geometry("820x720")
    root.state('zoomed')

    try:
        root.iconbitmap(LOGO_ICO)
    except:
        pass

    # ── Topo com logo ──
    frame_topo = tk.Frame(root, bg="white", pady=12)
    frame_topo.pack(fill=tk.X)
    try:
        img = Image.open(LOGO_PNG)
        proporcao = (240 / float(img.size[0]))
        img = img.resize(
            (240, int(float(img.size[1]) * proporcao)),
            Image.Resampling.LANCZOS
        )
        logo_img = ImageTk.PhotoImage(img)
        lbl_logo = tk.Label(frame_topo, image=logo_img, bg="white")
        lbl_logo.image = logo_img
        lbl_logo.pack(side=tk.LEFT, padx=20)
    except:
        tk.Label(frame_topo, text="[Logo]", bg="white").pack(side=tk.LEFT, padx=20)

    tk.Label(
        frame_topo,
        text="SISTEMA DE TESOURARIA\n2IEC ESPERANÇA PB",
        font=("Arial", 22, "bold"), bg="white", fg="#004a80", justify=tk.LEFT
    ).pack(side=tk.LEFT, padx=20)

    # Data e hora ao vivo no canto superior direito
    lbl_relogio = tk.Label(frame_topo, text="", font=("Arial", 10), bg="white", fg="#555")
    lbl_relogio.pack(side=tk.RIGHT, padx=20, anchor="ne")

    def atualizar_relogio():
        lbl_relogio.config(text=datetime.now().strftime("%d/%m/%Y   %H:%M:%S"))
        root.after(1000, atualizar_relogio)

    atualizar_relogio()

    # ── Filtros de mês/ano ──
    frame_filtros = tk.Frame(root, pady=10, bg="#f0f4f8")
    frame_filtros.pack(fill=tk.X, padx=0)

    tk.Label(frame_filtros, text="  Ano:", font=("Arial", 11, "bold"),
             bg="#f0f4f8").pack(side=tk.LEFT, padx=(20, 2))
    combo_ano = ttk.Combobox(
        frame_filtros,
        values=[datetime.now().year - 1, datetime.now().year, datetime.now().year + 1],
        width=8, state="readonly"
    )
    combo_ano.set(datetime.now().year)
    combo_ano.pack(side=tk.LEFT, padx=(0, 15))

    tk.Label(frame_filtros, text="Mês:", font=("Arial", 11, "bold"),
             bg="#f0f4f8").pack(side=tk.LEFT, padx=(0, 2))
    meses = [
        "01 - Janeiro", "02 - Fevereiro", "03 - Março", "04 - Abril",
        "05 - Maio", "06 - Junho", "07 - Julho", "08 - Agosto",
        "09 - Setembro", "10 - Outubro", "11 - Novembro", "12 - Dezembro"
    ]
    combo_mes = ttk.Combobox(frame_filtros, values=meses, width=16, state="readonly")
    combo_mes.set(meses[datetime.now().month - 1])
    combo_mes.pack(side=tk.LEFT, padx=(0, 10))

    # ── Área central de trabalho ──
    frame_trabalho = tk.Frame(root, pady=30)
    frame_trabalho.pack(fill=tk.BOTH, expand=True, padx=0)

    btn_style = {"font": ("Arial", 14, "bold"), "width": 28, "height": 3, "cursor": "hand2"}

    tk.Button(frame_trabalho, text="📥  Lançar Entradas",
              bg="#004a80", fg="white",
              command=abrir_tela_entradas, **btn_style).pack(pady=10)
    tk.Button(frame_trabalho, text="📤  Lançar Saídas",
              bg="#c0392b", fg="white",
              command=abrir_tela_saidas, **btn_style).pack(pady=10)
    tk.Button(frame_trabalho, text="📊  Emitir Relatórios",
              bg="#27ae60", fg="white",
              command=lambda: abrir_tela_relatorios(combo_mes, combo_ano),
              **btn_style).pack(pady=10)

    # ── Painel de configurações restritas ──
    frame_configs = tk.LabelFrame(
        root, text="  ⚙  Acesso Restrito da Tesouraria  ",
        font=("Arial", 10, "bold"), fg="#c0392b", pady=10, padx=15
    )
    frame_configs.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=15)

    def alterar_saldo_inicial():
        abrir_dialogo_saldo(
            "Saldo Inicial do Caixa (Físico)",
            "Dinheiro Físico em Caixa (R$):",
            "saldo_inicial_caixa"
        )

    def alterar_saldo_bancario():
        abrir_dialogo_saldo(
            "Saldo Bancário (PIX)",
            "Saldo na Conta Bancária (R$):",
            "saldo_conta_bancaria"
        )

    tk.Button(
        frame_configs, text="🏦  Definir Saldo Inicial (Caixa)",
        font=("Arial", 10), width=28,
        command=lambda: pedir_senha_para_config(alterar_saldo_inicial)
    ).pack(side=tk.LEFT, padx=10)

    tk.Button(
        frame_configs, text="💳  Definir Saldo Inicial (Banco/PIX)",
        font=("Arial", 10), width=30,
        command=lambda: pedir_senha_para_config(alterar_saldo_bancario)
    ).pack(side=tk.LEFT, padx=10)

    tk.Label(
        root, text="Desenvolvido por: Presb. Aldalécio Vital",
        font=("Arial", 9, "italic"), fg="#999"
    ).pack(side=tk.BOTTOM, pady=4)

    root.mainloop()


# ==========================================
# 6. LOGIN
# ==========================================
def verificar_senha(event=None):
    if entry_senha.get() == "2IEC":
        login_window.destroy()
        abrir_sistema_principal()
    else:
        messagebox.showerror("Acesso Negado", "Senha incorreta. Tente novamente.")
        entry_senha.delete(0, tk.END)
        entry_senha.focus()


# ── Inicialização ──────────────────────────────────────────────
if __name__ == "__main__":
    inicializar_banco()

    login_window = tk.Tk()
    login_window.title("Acesso Restrito — Tesouraria 2IEC")
    login_window.geometry("320x210")
    login_window.resizable(False, False)

    try:
        login_window.iconbitmap(LOGO_ICO)
    except:
        pass

    frame_login = tk.Frame(login_window, padx=20, pady=10)
    frame_login.pack(expand=True)

    tk.Label(
        frame_login,
        text="SISTEMA DE TESOURARIA\n2IEC ESPERANÇA PB",
        font=("Arial", 13, "bold"), justify=tk.CENTER, fg="#004a80"
    ).pack(pady=10)

    tk.Label(frame_login, text="Digite a senha de acesso:").pack(pady=4)

    entry_senha = tk.Entry(frame_login, show="*", font=("Arial", 14), justify="center", width=18)
    entry_senha.pack(pady=5, ipadx=5, ipady=4)
    entry_senha.bind('<Return>', verificar_senha)
    entry_senha.focus()

    tk.Button(
        frame_login, text="Entrar", command=verificar_senha,
        width=16, bg="#004a80", fg="white",
        font=("Arial", 11, "bold"), cursor="hand2"
    ).pack(pady=12)

    login_window.mainloop()
