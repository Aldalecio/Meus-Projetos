import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for, flash, session

app = Flask(__name__)
app.secret_key = 'huac_contratos_secret_key_super_segura'
DB_NAME = 'contratos_huac.db'

# =====================================================================
# INTERFACES VISUAIS (HTML embutido)
# =====================================================================

HTML_CABECALHO = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>SISTEMA GERENCIAL DE CONTRATOS - HUAC</title>
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 0; background-color: #f4f6f9; color: #333; }
        header { background-color: #00467f; color: white; padding: 20px; display: flex; align-items: center; justify-content: center; gap: 20px; }
        nav { background-color: #00335c; padding: 12px; text-align: center; }
        nav a { color: white; margin: 0 20px; text-decoration: none; font-weight: bold; font-size: 16px; }
        nav a:hover { text-decoration: underline; color: #ffeb3b; }
        .container { max-width: 1050px; margin: 30px auto; padding: 20px; background: white; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
        .alert { padding: 15px; margin-bottom: 20px; border-radius: 4px; font-weight: bold; }
        .alert-success { background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .alert-warning { background-color: #fff3cd; color: #856404; border: 1px solid #ffeeba; }
        .alert-danger { background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; border: 1px solid #ddd; text-align: left; }
        th { background-color: #f2f2f2; font-weight: bold; color: #00467f; }
        .btn { padding: 10px 15px; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; }
        .btn-primary { background-color: #00467f; color: white; }
        .btn-primary:hover { background-color: #00335c; }
        .btn-danger { background-color: #dc3545; color: white; }
        .btn-danger:hover { background-color: #c82333; }
        .dashboard { display: flex; gap: 20px; margin-bottom: 30px; }
        .card { flex: 1; background: #fff; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 5px solid #00467f; text-align: center; }
        .card h2 { margin: 0; font-size: 36px; color: #00467f; }
        .card p { margin: 5px 0 0 0; color: #666; font-weight: bold; text-transform: uppercase; font-size: 14px; }
        .anotacao-box { background-color: #fffdf2; border-left: 4px solid #ffc107; padding: 12px 15px; margin-bottom: 10px; border-radius: 4px; box-shadow: 0 1px 2px rgba(0,0,0,0.05); }
        .anotacao-header { display: flex; justify-content: space-between; margin-bottom: 5px; color: #856404; font-size: 0.9em; border-bottom: 1px solid #ffeeba; padding-bottom: 5px; }
        .info-block { background-color: #f8f9fa; border: 1px solid #e9ecef; padding: 12px; border-radius: 4px; }
    </style>
</head>
<body>
    <header>
        <img src="{{ url_for('static', filename='hubrasil.png') }}" alt="HU Brasil" style="height: 60px; background-color: white; padding: 8px 15px; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.2);" onerror="this.style.display='none'">
        <div style="text-align: center;">
            <h2 style="margin: 0; font-size: 24px; letter-spacing: 1px;">SISTEMA DE INFORMAÇÕES GERENCIAIS DE CONTRATOS</h2>
            <p style="margin: 5px 0 0 0; font-size: 16px; color: #d1e0ec;">Hospital Universitário Alcides Carneiro - UCONT</p>
        </div>
    </header>
    <nav>
        <a href="{{ url_for('consulta') }}">🔍 Consulta Pública</a>
        <a href="{{ url_for('admin') }}">⚙️ Painel de Controle (UCONT)</a>
    </nav>
    <div class="container">
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
"""

HTML_RODAPE = """
    </div>
</body>
</html>
"""

HTML_LOGIN = HTML_CABECALHO + """
<div style="max-width: 400px; margin: 40px auto; padding: 30px; background: white; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.15); border-top: 5px solid #00467f; text-align: center;">
    <h3 style="color: #00467f; margin-top: 0; font-size: 1.5em;">Acesso Restrito</h3>
    <p style="color: #666; margin-bottom: 25px;">Área exclusiva para a Unidade de Contratos (UCONT). Digite a senha para continuar.</p>
    
    <form action="{{ url_for('login') }}" method="POST" style="display: flex; flex-direction: column; gap: 15px;">
        <input type="password" name="senha" required placeholder="Digite a senha..." style="padding: 12px; border: 1px solid #ccc; border-radius: 4px; font-size: 16px; text-align: center; letter-spacing: 2px;">
        <button type="submit" class="btn btn-primary" style="padding: 12px; font-size: 16px; text-transform: uppercase;">Entrar no Painel</button>
    </form>
</div>
""" + HTML_RODAPE

HTML_CONSULTA = HTML_CABECALHO + """
<h3 style="color: #00467f; border-bottom: 2px solid #eee; padding-bottom: 10px;">Consulta de Contratações e Aquisições</h3>
<form action="{{ url_for('consulta') }}" method="GET" style="margin-bottom: 30px; display: flex; gap: 10px;">
    <input type="text" name="termo" value="{{ termo }}" placeholder="Pesquise por Processo SEI, Contrato, Empresa ou CNPJ..." style="flex-grow: 1; padding: 15px; font-size: 16px; border: 1px solid #ccc; border-radius: 4px; box-shadow: inset 0 1px 3px rgba(0,0,0,0.1);">
    <button type="submit" class="btn btn-primary" style="padding: 15px 30px; font-size: 16px;">Pesquisar</button>
</form>

{% if termo %}
    <h4>Resultados obtidos para "{{ termo }}":</h4>
    {% if not resultados %}
        <p style="color: #666; font-style: italic;">Nenhum contrato encontrado com os dados informados.</p>
    {% else %}
        {% for item in resultados %}
            <div style="border: 1px solid #00467f; padding: 25px; margin-bottom: 25px; border-radius: 6px; background-color: #fafafa; box-shadow: 0 2px 5px rgba(0,0,0,0.05);">
                <h4 style="color: #00467f; margin-top: 0; font-size: 1.4em; border-bottom: 1px solid #ddd; padding-bottom: 10px;">Contrato Nº: {{ item.dados.numero_contrato }}</h4>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 20px; font-size: 15px;">
                    <p style="margin: 0;"><strong>Processo SEI:</strong> {{ item.dados.processo_sei }}</p>
                    <p style="margin: 0;"><strong>Status Atual:</strong> <span style="color: #155724; background-color: #d4edda; padding: 3px 8px; border-radius: 3px; font-weight: bold;">{{ item.dados.status }}</span></p>
                    <p style="margin: 0; grid-column: 1 / -1;"><strong>Empresa:</strong> {{ item.dados.nome_empresa }} <span style="color: #666;">(CNPJ: {{ item.dados.cnpj_empresa }})</span></p>
                    <p style="margin: 0; grid-column: 1 / -1; background: #fff; padding: 10px; border: 1px solid #eee;"><strong>Objeto:</strong> {{ item.dados.objeto }}</p>
                </div>

                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 25px; font-size: 14.5px;">
                    <div class="info-block" style="border-top: 3px solid #00467f;">
                        <strong style="color: #00467f; display: block; margin-bottom: 5px;">🛡️ GARANTIA CONTRATUAL</strong>
                        <p style="margin: 3px 0;"><strong>Valor:</strong> {{ item.dados.garantia_valor if item.dados.garantia_valor else 'Não informada/Não se aplica' }}</p>
                        <p style="margin: 3px 0;"><strong>Vigência:</strong> {{ item.dados.garantia_vigencia if item.dados.garantia_vigencia else 'Não informada' }}</p>
                    </div>
                    <div class="info-block" style="border-top: 3px solid #17a2b8;">
                        <strong style="color: #17a2b8; display: block; margin-bottom: 5px;">📦 REGIME DE COMODATO</strong>
                        <p style="margin: 3px 0;"><strong>Possui Comodato?</strong> <span class="btn" style="padding: 2px 6px; font-size: 12px; background-color: {% if item.dados.tem_comodato == 'Sim' %}#17a2b8{% else %}#6c757d{% endif %}; color: white;">{{ item.dados.tem_comodato }}</span></p>
                        {% if item.dados.tem_comodato == 'Sim' %}
                            <p style="margin: 5px 0 0 0; font-size: 0.95em; background: white; padding: 5px; border: 1px solid #ddd; border-radius: 3px;">{{ item.dados.comodato_detalhes }}</p>
                        {% endif %}
                    </div>
                </div>
                
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px;">
                    <div>
                        <h5 style="background-color: #e9ecef; padding: 10px; margin-top: 0; margin-bottom: 0; border-radius: 4px 4px 0 0; color: #495057;">Histórico Formal (Aditamentos)</h5>
                        {% if not item.historico %}
                            <p style="font-style: italic; color: #777; padding: 15px; background: #fff; border: 1px solid #ddd; border-top: none; margin-top: 0;">Nenhum aditamento registrado.</p>
                        {% else %}
                            <div style="background: #fff; border: 1px solid #ddd; border-top: none; padding: 10px; max-height: 250px; overflow-y: auto;">
                                {% for hist in item.historico %}
                                <div style="margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px dashed #ccc;">
                                    <strong style="color: #00467f;">{{ hist.tipo_alteracao }}</strong><br>
                                    <span style="font-size: 0.9em; color: #333;">{{ hist.descricao }}</span><br>
                                    <small style="color: #888;">Registrado em: {{ hist.data_registro }}</small>
                                </div>
                                {% endfor %}
                            </div>
                        {% endif %}
                    </div>

                    <div>
                        <h5 style="background-color: #fff3cd; padding: 10px; margin-top: 0; margin-bottom: 10px; border-radius: 4px; color: #856404;">Acompanhamentos e Observações</h5>
                        {% if not item.anotacoes %}
                            <p style="font-style: italic; color: #777; font-size: 0.9em;">Nenhuma observação ou visita registrada para este contrato.</p>
                        {% else %}
                            <div style="max-height: 250px; overflow-y: auto; padding-right: 5px;">
                                {% for nota in item.anotacoes %}
                                    <div class="anotacao-box">
                                        <div class="anotacao-header">
                                            <strong>📌 {{ nota.tipo_anotacao }}</strong>
                                            <span>{{ nota.data_registro }}</span>
                                        </div>
                                        <div style="font-size: 0.95em; color: #333; line-height: 1.4;">
                                            {{ nota.texto }}
                                        </div>
                                    </div>
                                {% endfor %}
                            </div>
                        {% endif %}
                    </div>
                </div>

            </div>
        {% endfor %}
    {% endif %}
{% endif %}
""" + HTML_RODAPE

HTML_ADMIN = HTML_CABECALHO + """
<div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #eee; padding-bottom: 10px; margin-bottom: 20px;">
    <h3 style="color: #00467f; margin: 0;">Painel Administrativo - Visão Geral</h3>
    <a href="{{ url_for('logout') }}" class="btn btn-danger" style="padding: 8px 15px; font-size: 14px;">🚪 Sair (Logout)</a>
</div>

<div class="dashboard">
    <div class="card">
        <h2>{{ total_contratos }}</h2>
        <p>Contratos Cadastrados</p>
    </div>
    <div class="card" style="border-left-color: #28a745;">
        <h2 style="color: #28a745;">{{ total_aditamentos }}</h2>
        <p>Aditamentos Registrados</p>
    </div>
    <div class="card" style="border-left-color: #ffc107;">
        <h2 style="color: #ffc107;">{{ total_anotacoes }}</h2>
        <p>Acompanhamentos / Visitas</p>
    </div>
</div>

<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 40px;">
    <div style="background-color: #f9f9f9; padding: 20px; border-radius: 6px; border-left: 4px solid #00467f;">
        <h4 style="margin-top: 0;">1. Cadastrar Novo Contrato</h4>
        <form action="{{ url_for('admin') }}" method="POST" style="display: flex; flex-direction: column; gap: 10px;">
            <input type="hidden" name="acao" value="cadastrar_contrato">
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <input type="text" name="processo_sei" required placeholder="Processo SEI (Ex: 23520...)" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <input type="text" name="numero_contrato" required placeholder="Nº Contrato (Ex: 12/2026)" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <input type="text" name="nome_empresa" required placeholder="Nome da Empresa" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <input type="text" name="cnpj_empresa" required placeholder="CNPJ da Empresa" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
            </div>
            
            <textarea name="objeto" rows="2" placeholder="Objeto Breve da Contratação" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;"></textarea>
            
            <div style="background: #fff; padding: 10px; border: 1px solid #ddd; border-radius: 4px; display: flex; flex-direction: column; gap: 8px;">
                <strong style="font-size: 13px; color: #555;">DADOS DE GARANTIA:</strong>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <input type="text" name="garantia_valor" placeholder="Valor da Garantia (ex: R$ 5.000,00)" style="padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 13.5px;">
                    <input type="text" name="garantia_vigencia" placeholder="Vigência da Garantia (ex: 31/12/2026)" style="padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 13.5px;">
                </div>
            </div>

            <div style="background: #fff; padding: 10px; border: 1px solid #ddd; border-radius: 4px; display: flex; flex-direction: column; gap: 8px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <strong style="font-size: 13px; color: #555;">POSSUI COMODATO?</strong>
                    <select name="tem_comodato" style="padding: 5px; border: 1px solid #ccc; border-radius: 4px;">
                        <option value="Não">Não</option>
                        <option value="Sim">Sim</option>
                    </select>
                </div>
                <textarea name="comodato_detalhes" rows="2" placeholder="Se possuir comodato, descreva aqui os equipamentos/detalhes..." style="padding: 8px; border: 1px solid #ccc; border-radius: 4px; font-size: 13.5px;"></textarea>
            </div>
            
            <button type="submit" class="btn btn-primary">Salvar Contrato</button>
        </form>
    </div>

    <div style="background-color: #f9f9f9; padding: 20px; border-radius: 6px; border-left: 4px solid #28a745;">
        <h4 style="margin-top: 0;">2. Aditamento (Histórico Formal)</h4>
        <form action="{{ url_for('admin') }}" method="POST" style="display: grid; gap: 10px;">
            <input type="hidden" name="acao" value="adicionar_aditamento">
            <select name="contrato_id" required style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <option value="">-- Escolha o contrato --</option>
                {% for c in contratos %}
                    <option value="{{ c.id }}">{{ c.numero_contrato }} - {{ c.nome_empresa }}</option>
                {% endfor %}
            </select>
            <select name="tipo_alteracao" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <option value="Termo Aditivo de Prazo">Termo Aditivo de Prazo</option>
                <option value="Termo Aditivo de Valor">Termo Aditivo de Valor</option>
                <option value="Apostilamento">Apostilamento</option>
                <option value="Rescisão">Rescisão</option>
            </select>
            <textarea name="descricao" rows="5" required placeholder="Ex: Prorrogação da vigência por 12 meses. Novo valor..." style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;"></textarea>
            <button type="submit" class="btn btn-primary" style="background-color: #28a745;">Registrar Aditamento</button>
        </form>
    </div>
</div>

<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 40px;">
    <div style="background-color: #fffdf2; padding: 20px; border-radius: 6px; border-left: 4px solid #ffc107;">
        <h4 style="margin-top: 0; color: #856404;">3. Acompanhamento / Visitas / Observações</h4>
        <form action="{{ url_for('admin') }}" method="POST" style="display: grid; gap: 10px;">
            <input type="hidden" name="acao" value="adicionar_anotacao">
            <select name="contrato_id" required style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <option value="">-- Escolha o contrato --</option>
                {% for c in contratos %}
                    <option value="{{ c.id }}">{{ c.numero_contrato }} - {{ c.nome_empresa }}</option>
                {% endfor %}
            </select>
            <select name="tipo_anotacao" style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <option value="Observação Geral">Observação Geral</option>
                <option value="Visita Técnica">Visita Técnica</option>
                <option value="Acompanhamento Fiscal">Acompanhamento do Fiscal</option>
                <option value="Ocorrência">Ocorrência / Pendência</option>
            </select>
            <textarea name="texto" rows="3" required placeholder="Digite a observação ou relato da visita aqui..." style="padding: 10px; border: 1px solid #ccc; border-radius: 4px;"></textarea>
            <button type="submit" class="btn" style="background-color: #ffc107; color: black;">Salvar Anotação</button>
        </form>
    </div>

    <div style="background-color: #f9f9f9; padding: 20px; border-radius: 6px; border-left: 4px solid #dc3545;">
        <h4 style="margin-top: 0;">4. Ferramentas de Correção (Aditamentos)</h4>
        <p style="color: #666; font-size: 0.9em; margin-bottom: 15px;">Recursos para correção ágil de ADITAMENTOS incorretos.</p>
        
        <form action="{{ url_for('admin') }}" method="POST" style="display: flex; gap: 10px; align-items: center; margin-bottom: 15px;">
            <input type="hidden" name="acao" value="apagar_ultimo_historico">
            <select name="contrato_id" required style="padding: 8px; border: 1px solid #ccc; border-radius: 4px; flex-grow: 1;">
                <option value="">-- Selecione --</option>
                {% for c in contratos %}
                    <option value="{{ c.id }}">{{ c.numero_contrato }}</option>
                {% endfor %}
            </select>
            <button type="submit" class="btn" style="background-color: #ffc107; color: black;" onclick="return confirm('Apagar apenas o último aditamento inserido neste contrato?');">Apagar Último</button>
        </form>

        <form action="{{ url_for('admin') }}" method="POST" style="display: flex; gap: 10px; align-items: center;">
            <input type="hidden" name="acao" value="zerar_historico">
            <select name="contrato_id" required style="padding: 8px; border: 1px solid #ccc; border-radius: 4px; flex-grow: 1;">
                <option value="">-- Selecione --</option>
                {% for c in contratos %}
                    <option value="{{ c.id }}">{{ c.numero_contrato }}</option>
                {% endfor %}
            </select>
            <button type="submit" class="btn btn-danger" onclick="return confirm('ALERTA: Isso apagará TODOS os aditamentos deste contrato. Continuar?');">Zerar Aditamentos</button>
        </form>
    </div>
</div>
""" + HTML_RODAPE

# =====================================================================
# LÓGICA DO SISTEMA E BANCO DE DADOS
# =====================================================================

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        # Tabela contratos atualizada com os campos de garantia e comodato
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contratos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                processo_sei TEXT NOT NULL,
                numero_contrato TEXT NOT NULL,
                nome_empresa TEXT NOT NULL,
                cnpj_empresa TEXT NOT NULL,
                objeto TEXT,
                status TEXT DEFAULT 'Ativo',
                garantia_valor TEXT,
                garantia_vigencia TEXT,
                tem_comodato TEXT DEFAULT 'Não',
                comodato_detalhes TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contrato_id INTEGER,
                tipo_alteracao TEXT NOT NULL,
                descricao TEXT NOT NULL,
                data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contrato_id) REFERENCES contratos (id)
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS anotacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contrato_id INTEGER,
                tipo_anotacao TEXT NOT NULL,
                texto TEXT NOT NULL,
                data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contrato_id) REFERENCES contratos (id)
            )
        ''')
        conn.commit()

@app.route('/')
def index():
    return redirect(url_for('consulta'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        senha = request.form.get('senha')
        if senha == 'UCONT':
            session['logado'] = True
            flash('Acesso liberado ao Painel de Controle.', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Senha incorreta! Acesso negado.', 'danger')
            
    return render_template_string(HTML_LOGIN)

@app.route('/logout')
def logout():
    session.pop('logado', None)
    flash('Você saiu da sessão de segurança com sucesso.', 'success')
    return redirect(url_for('consulta'))

@app.route('/consulta', methods=['GET'])
def consulta():
    termo = request.args.get('termo', '').strip()
    resultados = []
    
    if termo:
        with sqlite3.connect(DB_NAME) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            query = '''
                SELECT * FROM contratos 
                WHERE processo_sei LIKE ? 
                   OR numero_contrato LIKE ? 
                   OR nome_empresa LIKE ? 
                   OR cnpj_empresa LIKE ?
            '''
            busca = f"%{termo}%"
            cursor.execute(query, (busca, busca, busca, busca))
            contratos_encontrados = cursor.fetchall()
            
            for contrato in contratos_encontrados:
                cursor.execute("SELECT tipo_alteracao, descricao, strftime('%d/%m/%Y %H:%M', data_registro) as data_registro FROM historico WHERE contrato_id = ? ORDER BY id DESC", (contrato['id'],))
                historico = cursor.fetchall()
                
                cursor.execute("SELECT tipo_anotacao, texto, strftime('%d/%m/%Y %H:%M', data_registro) as data_registro FROM anotacoes WHERE contrato_id = ? ORDER BY id DESC", (contrato['id'],))
                anotacoes = cursor.fetchall()
                
                resultados.append({
                    'dados': contrato,
                    'historico': historico,
                    'anotacoes': anotacoes
                })
                
    return render_template_string(HTML_CONSULTA, resultados=resultados, termo=termo)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if not session.get('logado'):
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        acao = request.form.get('acao')
        
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            
            if acao == 'cadastrar_contrato':
                processo_sei = request.form.get('processo_sei')
                numero_contrato = request.form.get('numero_contrato')
                nome_empresa = request.form.get('nome_empresa')
                cnpj_empresa = request.form.get('cnpj_empresa')
                objeto = request.form.get('objeto')
                
                # Resgate das novas variáveis enviadas pelo formulário
                garantia_valor = request.form.get('garantia_valor', '')
                garantia_vigencia = request.form.get('garantia_vigencia', '')
                tem_comodato = request.form.get('tem_comodato', 'Não')
                comodato_detalhes = request.form.get('comodato_detalhes', '')
                
                cursor.execute('''
                    INSERT INTO contratos (processo_sei, numero_contrato, nome_empresa, cnpj_empresa, objeto, garantia_valor, garantia_vigencia, tem_comodato, comodato_detalhes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (processo_sei, numero_contrato, nome_empresa, cnpj_empresa, objeto, garantia_valor, garantia_vigencia, tem_comodato, comodato_detalhes))
                flash('Novo contrato cadastrado com sucesso!', 'success')
                
            elif acao == 'adicionar_aditamento':
                contrato_id = request.form.get('contrato_id')
                tipo = request.form.get('tipo_alteracao')
                descricao = request.form.get('descricao')
                
                cursor.execute('''
                    INSERT INTO historico (contrato_id, tipo_alteracao, descricao)
                    VALUES (?, ?, ?)
                ''', (contrato_id, tipo, descricao))
                flash('Aditamento formal registrado com sucesso!', 'success')

            elif acao == 'adicionar_anotacao':
                contrato_id = request.form.get('contrato_id')
                tipo = request.form.get('tipo_anotacao')
                texto = request.form.get('texto')
                
                cursor.execute('''
                    INSERT INTO anotacoes (contrato_id, tipo_anotacao, texto)
                    VALUES (?, ?, ?)
                ''', (contrato_id, tipo, texto))
                flash('Acompanhamento/Observação registrada com sucesso!', 'success')
                
            elif acao == 'apagar_ultimo_historico':
                contrato_id = request.form.get('contrato_id')
                cursor.execute('''
                    DELETE FROM historico 
                    WHERE id = (SELECT MAX(id) FROM historico WHERE contrato_id = ?)
                ''', (contrato_id,))
                flash('Último aditamento removido para correção.', 'warning')

            elif acao == 'zerar_historico':
                contrato_id = request.form.get('contrato_id')
                cursor.execute('DELETE FROM historico WHERE contrato_id = ?', (contrato_id,))
                flash('Todo o histórico formal de aditamentos foi zerado.', 'danger')
                
            conn.commit()
        return redirect(url_for('admin'))
        
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM contratos')
        total_contratos = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM historico')
        total_aditamentos = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM anotacoes')
        total_anotacoes = cursor.fetchone()[0]
        
        cursor.execute('SELECT id, numero_contrato, nome_empresa FROM contratos ORDER BY id DESC')
        lista_contratos = cursor.fetchall()
        
    return render_template_string(HTML_ADMIN, contratos=lista_contratos, total_contratos=total_contratos, total_aditamentos=total_aditamentos, total_anotacoes=total_anotacoes)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)