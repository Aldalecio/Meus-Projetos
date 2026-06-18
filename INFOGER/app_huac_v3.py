import sqlite3
import webbrowser
import os
import csv
import io
import logging
from threading import Timer
from flask import Flask, render_template_string, request, redirect, url_for, flash, session, Response
import re
from datetime import datetime, timedelta
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')

app = Flask(__name__)
app.secret_key = os.environ.get('HUAC_SECRET_KEY', 'huac_contratos_2026_dev_only')
app.permanent_session_lifetime = timedelta(minutes=60)

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'contratos_huac.db')

# =====================================================================
# DECORADORES E HELPERS
# =====================================================================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logado'):
            flash('Faça login para acessar esta área.', 'warning')
            return redirect(url_for('login'))
        ultimo = session.get('ultimo_acesso')
        if ultimo:
            delta = datetime.now() - datetime.fromisoformat(ultimo)
            if delta.total_seconds() > 3600:
                session.clear()
                flash('Sessão expirada por inatividade. Faça login novamente.', 'warning')
                return redirect(url_for('login'))
        session['ultimo_acesso'] = datetime.now().isoformat()
        return f(*args, **kwargs)
    return decorated


def limpar_moeda(valor_str):
    if not valor_str:
        return 0.0
    apenas = re.sub(r'[^0-9,]', '', str(valor_str))
    if not apenas:
        return 0.0
    return float(apenas.replace(',', '.'))


def formatar_moeda(valor_float):
    return 'R$ {:,.2f}'.format(valor_float).replace(',', 'X').replace('.', ',').replace('X', '.')


def extrair_ano_numero(numero_contrato):
    match = re.search(r'(\d+)[^\d]*(\d{4})', str(numero_contrato))
    if match:
        return (int(match.group(2)), int(match.group(1)))
    return (9999, 9999)


def calcular_dias_vencimento(data_fim_str):
    if not data_fim_str:
        return 999
    try:
        return (datetime.strptime(data_fim_str.strip(), '%d/%m/%Y') - datetime.now()).days
    except Exception:
        return 999


def validar_cnpj(cnpj):
    return len(re.sub(r'\D', '', str(cnpj))) == 14


def cor_dias(dias):
    if dias < 0:    return '#c82333'
    if dias <= 30:  return '#e74c3c'
    if dias <= 60:  return '#f39c12'
    if dias <= 90:  return '#f1c40f'
    return '#27ae60'

# =====================================================================
# BANCO DE DADOS
# =====================================================================

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def init_db():
    with get_db() as conn:
        c = conn.cursor()

        # --- TABELA DE USUÁRIOS ---
        c.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                login TEXT UNIQUE NOT NULL,
                senha TEXT NOT NULL,
                perfil TEXT DEFAULT 'operador',
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        for col in [('perfil', "TEXT DEFAULT 'operador'"), ('criado_em', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')]:
            try: c.execute(f'ALTER TABLE usuarios ADD COLUMN {col[0]} {col[1]}')
            except sqlite3.OperationalError: pass
        # Usuário padrão se não existir nenhum
        if c.execute('SELECT COUNT(*) FROM usuarios').fetchone()[0] == 0:
            c.execute('INSERT INTO usuarios (nome, login, senha, perfil) VALUES (?,?,?,?)',
                      ('Administrador UCONT', 'admin', generate_password_hash('UCONT'), 'admin'))

        # --- TABELA DE CONTRATOS ---
        c.execute('''
            CREATE TABLE IF NOT EXISTS contratos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                processo_sei TEXT NOT NULL,
                numero_contrato TEXT NOT NULL UNIQUE,
                doc_sei TEXT,
                nome_empresa TEXT NOT NULL,
                cnpj_empresa TEXT NOT NULL,
                objeto TEXT,
                valor_global TEXT,
                vigencia_inicio TEXT,
                vigencia_fim TEXT,
                status TEXT DEFAULT 'Ativo',
                garantia_valor TEXT,
                garantia_vigencia TEXT,
                garantia_doc_sei TEXT,
                tem_comodato TEXT DEFAULT 'Não',
                comodato_detalhes TEXT,
                email_empresa TEXT,
                endereco_empresa TEXT,
                fiscal_titular TEXT,
                fiscal_substituto TEXT,
                portaria_designacao TEXT,
                modalidade_licitacao TEXT,
                numero_empenho TEXT,
                criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        for col, tp in [
            ('email_empresa','TEXT'),('endereco_empresa','TEXT'),('fiscal_titular','TEXT'),
            ('fiscal_substituto','TEXT'),('portaria_designacao','TEXT'),
            ('modalidade_licitacao','TEXT'),('numero_empenho','TEXT'),
            ('criado_em','TIMESTAMP DEFAULT CURRENT_TIMESTAMP'),
            ('atualizado_em','TIMESTAMP DEFAULT CURRENT_TIMESTAMP'),
        ]:
            try: c.execute(f'ALTER TABLE contratos ADD COLUMN {col} {tp}')
            except sqlite3.OperationalError: pass

        # --- TABELA DE HISTÓRICO ---
        c.execute('''
            CREATE TABLE IF NOT EXISTS historico (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contrato_id INTEGER NOT NULL,
                tipo_alteracao TEXT NOT NULL,
                objeto_aditivo TEXT NOT NULL,
                doc_sei_aditivo TEXT,
                data_inicio TEXT,
                data_fim TEXT,
                valor_aditivo TEXT,
                renovacao_garantia TEXT DEFAULT 'Não',
                garantia_inicio TEXT,
                garantia_fim TEXT,
                garantia_valor_aditivo TEXT,
                observacoes TEXT,
                autor TEXT,
                data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contrato_id) REFERENCES contratos (id) ON DELETE CASCADE
            )
        ''')
        try: c.execute('ALTER TABLE historico ADD COLUMN autor TEXT')
        except sqlite3.OperationalError: pass

        # --- TABELA DE ANOTAÇÕES ---
        c.execute('''
            CREATE TABLE IF NOT EXISTS anotacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contrato_id INTEGER NOT NULL,
                tipo_anotacao TEXT NOT NULL,
                texto TEXT NOT NULL,
                autor TEXT,
                data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contrato_id) REFERENCES contratos (id) ON DELETE CASCADE
            )
        ''')
        try: c.execute('ALTER TABLE anotacoes ADD COLUMN autor TEXT')
        except sqlite3.OperationalError: pass

        # --- ÍNDICES ---
        c.executescript('''
            CREATE INDEX IF NOT EXISTS idx_contratos_numero ON contratos(numero_contrato);
            CREATE INDEX IF NOT EXISTS idx_contratos_empresa ON contratos(nome_empresa);
            CREATE INDEX IF NOT EXISTS idx_historico_contrato ON historico(contrato_id);
            CREATE INDEX IF NOT EXISTS idx_anotacoes_contrato ON anotacoes(contrato_id);
        ''')
        conn.commit()

# =====================================================================
# TEMPLATES HTML
# =====================================================================

_CSS = """
*{box-sizing:border-box;}
body{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;margin:0;padding:0;background:#f4f6f9;color:#333;}
header{background:#00467f;color:#fff;padding:16px 20px;display:flex;align-items:center;justify-content:center;gap:20px;}
nav{background:#00335c;padding:10px;text-align:center;position:sticky;top:0;z-index:100;box-shadow:0 2px 4px rgba(0,0,0,.3);}
nav a{color:#fff;margin:0 16px;text-decoration:none;font-weight:bold;font-size:15px;}
nav a:hover{color:#ffeb3b;}
.container{max-width:1280px;margin:24px auto;padding:20px;background:#fff;border-radius:8px;box-shadow:0 4px 6px rgba(0,0,0,.1);}
.alert{padding:12px 16px;margin-bottom:14px;border-radius:4px;font-weight:bold;font-size:14px;}
.alert-success{background:#d4edda;color:#155724;border:1px solid #c3e6cb;}
.alert-warning{background:#fff3cd;color:#856404;border:1px solid #ffeeba;}
.alert-danger{background:#f8d7da;color:#721c24;border:1px solid #f5c6cb;}
table{width:100%;border-collapse:collapse;margin:14px 0;font-size:14px;}
th,td{padding:10px 12px;border:1px solid #ddd;text-align:left;}
th{background:#f2f2f2;font-weight:bold;color:#00467f;}
tr:hover td{background:#f9f9f9;}
.btn{padding:8px 14px;border:none;border-radius:4px;cursor:pointer;font-weight:bold;text-decoration:none;display:inline-block;font-size:14px;line-height:1.4;}
.btn-primary{background:#00467f;color:#fff;} .btn-primary:hover{background:#00335c;}
.btn-warning{background:#ffc107;color:#333;} .btn-warning:hover{background:#e0a800;}
.btn-danger{background:#dc3545;color:#fff;} .btn-danger:hover{background:#c82333;}
.btn-success{background:#28a745;color:#fff;} .btn-success:hover{background:#218838;}
.btn-info{background:#17a2b8;color:#fff;} .btn-info:hover{background:#138496;}
.btn-secondary{background:#6c757d;color:#fff;} .btn-secondary:hover{background:#5a6268;}
.btn-sm{padding:4px 9px;font-size:12px;}
.dashboard{display:flex;gap:16px;margin-bottom:22px;flex-wrap:wrap;}
.card{flex:1;min-width:200px;background:#fff;padding:16px;border-radius:8px;box-shadow:0 2px 4px rgba(0,0,0,.1);border-left:5px solid #00467f;text-align:center;}
.card h2{margin:0;font-size:26px;color:#00467f;}
.card p{margin:4px 0 0;color:#666;font-weight:bold;text-transform:uppercase;font-size:12px;}
.card-small{font-size:11px;margin-top:5px;color:#888;}
.badge{padding:3px 10px;border-radius:20px;font-size:12px;font-weight:bold;display:inline-block;}
.badge-ativo{background:#d4edda;color:#155724;}
.badge-vencido{background:#f8d7da;color:#721c24;}
.badge-alerta{background:#fff3cd;color:#856404;}
.badge-encerrado{background:#e2e3e5;color:#383d41;}
.badge-suspenso{background:#cce5ff;color:#004085;}
.info-block{background:#f8f9fa;border:1px solid #e9ecef;padding:12px;border-radius:4px;}
.form-group{display:flex;flex-direction:column;gap:4px;margin-bottom:10px;}
.form-group label{font-weight:bold;color:#444;font-size:13px;}
.form-control{padding:8px 10px;border:1px solid #ccc;border-radius:4px;font-size:14px;font-family:inherit;width:100%;}
.form-control:focus{outline:none;border-color:#00467f;box-shadow:0 0 0 2px rgba(0,70,127,.12);}
.grid-2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px;margin-bottom:22px;}
.tabs-container{background:#fff;border:1px solid #ddd;border-radius:6px;overflow:hidden;margin-top:12px;}
.tabs-menu{display:flex;background:#f8f9fa;border-bottom:1px solid #ddd;gap:2px;padding:5px 5px 0;flex-wrap:wrap;}
.tab-link{border:1px solid transparent;border-bottom:none;background:none;padding:8px 14px;font-weight:bold;font-size:13px;color:#555;cursor:pointer;border-radius:6px 6px 0 0;transition:.2s;}
.tab-link:hover{background:#e9ecef;color:#00467f;}
.tab-link.active{background:#fff;color:#00467f;border-color:#ddd;position:relative;z-index:2;margin-bottom:-1px;}
.tab-content{display:none;padding:18px;background:#fff;}
.tab-content.active-content{display:block;}
.anotacao-box{background:#fffdf2;border-left:4px solid #ffc107;padding:10px 14px;margin-bottom:8px;border-radius:4px;}
.anotacao-header{display:flex;justify-content:space-between;margin-bottom:4px;color:#856404;font-size:.83em;border-bottom:1px solid #ffeeba;padding-bottom:4px;flex-wrap:wrap;gap:4px;}
.chart-bar{background:#e0e0e0;height:13px;border-radius:8px;overflow:hidden;margin-top:4px;}
.chart-fill{height:100%;border-radius:8px;}
.pagination{display:flex;gap:6px;align-items:center;margin-top:14px;flex-wrap:wrap;}
.page-link{padding:5px 11px;border:1px solid #ddd;border-radius:4px;text-decoration:none;color:#00467f;font-size:13px;}
.page-link:hover,.page-link.active{background:#00467f;color:#fff;border-color:#00467f;}
.req::after{content:" *";color:#dc3545;}
.section-box{padding:16px;border-radius:6px;border-left:4px solid #00467f;background:#f9f9f9;margin-bottom:20px;}
.user-bar{text-align:right;margin-bottom:12px;font-size:13px;color:#00467f;font-weight:bold;}
.user-bar a{color:#dc3545;text-decoration:none;margin-left:8px;}
"""

_JS = """
function applyDateMask(e){
  let v=e.target.value.replace(/[^0-9]/g,'');
  if(v.length>8)v=v.slice(0,8);
  if(v.length>4)v=v.replace(/^(\\d{2})(\\d{2})(\\d+)/,'$1/$2/$3');
  else if(v.length>2)v=v.replace(/^(\\d{2})(\\d+)/,'$1/$2');
  e.target.value=v;
}
function applyCurrencyMask(e){
  let v=e.target.value.replace(/[^0-9]/g,'');
  if(!v){e.target.value='';return;}
  v=(parseInt(v,10)/100).toFixed(2).replace('.',',').replace(/(\\d)(?=(\\d{3})+(?!\\d))/g,'$1.');
  e.target.value='R$ '+v;
}
function alternarAba(event,id,aba){
  let c=event.currentTarget.closest('.tabs-container');
  c.querySelectorAll('.tab-content').forEach(x=>x.style.display='none');
  c.querySelectorAll('.tab-link').forEach(b=>b.classList.remove('active'));
  c.querySelector('#'+aba+'-'+id).style.display='block';
  event.currentTarget.classList.add('active');
}
document.addEventListener('DOMContentLoaded',()=>{
  document.querySelectorAll('.mask-date').forEach(i=>i.addEventListener('input',applyDateMask));
  document.querySelectorAll('.mask-currency').forEach(i=>{
    i.addEventListener('input',applyCurrencyMask);
    if(i.value)i.dispatchEvent(new Event('input'));
  });
});
"""

def _base(titulo_pagina=''):
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>UCONT – HUAC{' | '+titulo_pagina if titulo_pagina else ''}</title>
<style>{_CSS}</style>
</head>
<body>
<header>
  <img src="{{{{ url_for('static',filename='hubrasil.png') }}}}" alt="HU Brasil"
       style="height:52px;background:#fff;padding:6px 12px;border-radius:6px;"
       onerror="this.style.display='none'">
  <div style="text-align:center;">
    <h2 style="margin:0;font-size:21px;letter-spacing:1px;">SISTEMA DE INFORMAÇÕES GERENCIAIS DE CONTRATOS</h2>
    <p style="margin:4px 0 0;font-size:13px;color:#d1e0ec;">Hospital Universitário Alcides Carneiro &mdash; UCONT</p>
  </div>
</header>
<nav>
  <a href="{{{{ url_for('consulta') }}}}">🔍 Dados Básicos</a>
  <a href="{{{{ url_for('dashboard') }}}}">📊 Gestão Contratual</a>
  <a href="{{{{ url_for('admin') }}}}">⚙️ Painel de Controle (UCONT)</a>
</nav>
<div class="container">
  {{% if session.logado %}}
  <div class="user-bar">
    👤 {{{{ session.usuario_nome }}}}
    {{% if session.perfil == 'admin' %}}<span style="background:#00467f;color:#fff;border-radius:3px;padding:1px 6px;font-size:11px;margin-left:4px;">ADMIN</span>{{% endif %}}
    <a href="{{{{ url_for('logout') }}}}">Sair 🚪</a>
  </div>
  {{% endif %}}
  {{% with messages = get_flashed_messages(with_categories=true) %}}
    {{% if messages %}}{{% for cat,msg in messages %}}
      <div class="alert alert-{{{{ cat }}}}">{{{{ msg }}}}</div>
    {{% endfor %}}{{% endif %}}
  {{% endwith %}}
"""

_RODAPE = """
  <div style="text-align:center;margin-top:36px;padding-top:14px;border-top:1px solid #eee;color:#aaa;font-size:12px;">
    &copy; 2026 Aldalécio Vital &mdash; Todos os direitos reservados.
  </div>
</div>
<script>""" + _JS + """</script>
</body></html>"""


# ============================================================
# TEMPLATE: CONSULTA
# ============================================================
HTML_CONSULTA = _base('Consulta') + """
<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #eee;padding-bottom:10px;margin-bottom:18px;flex-wrap:wrap;gap:8px;">
  <h3 style="color:#00467f;margin:0;">🔍 Consulta de Dados Básicos</h3>
  <a href="{{ url_for('exportar_csv') }}{% if termo %}?termo={{ termo }}{% endif %}" class="btn btn-success btn-sm">⬇ Exportar CSV</a>
</div>

<form action="{{ url_for('consulta') }}" method="GET" style="display:flex;gap:10px;margin-bottom:20px;">
  <input type="text" name="termo" value="{{ termo }}"
         placeholder="Buscar por Processo SEI, Nº Contrato, Empresa, CNPJ ou Fiscal..."
         style="flex-grow:1;padding:12px;font-size:15px;border:1px solid #ccc;border-radius:4px;">
  <button type="submit" class="btn btn-primary" style="padding:12px 26px;">Pesquisar</button>
  {% if termo %}<a href="{{ url_for('consulta') }}" class="btn btn-secondary" style="padding:12px;">✕ Limpar</a>{% endif %}
</form>

{% if termo %}
  <p style="color:#666;font-size:13px;margin-bottom:12px;">
    <strong>{{ total_resultados }}</strong> resultado(s) para "<em>{{ termo }}</em>"
    {% if total_paginas > 1 %} — Página {{ pagina }} de {{ total_paginas }}{% endif %}
  </p>

  {% if not resultados %}
    <div class="alert alert-warning">Nenhum contrato encontrado com os critérios informados.</div>
  {% else %}
    {% for item in resultados %}
    <div style="border:1px solid #00467f;padding:16px;margin-bottom:22px;border-radius:6px;background:#fff;box-shadow:0 2px 8px rgba(0,0,0,.06);">

      <div style="display:flex;justify-content:space-between;align-items:flex-start;border-bottom:1px solid #eee;padding-bottom:10px;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
        <div>
          <h4 style="color:#00467f;margin:0;font-size:1.25em;">CONTRATO {{ item.dados.numero_contrato }}</h4>
          <span style="font-size:13px;color:#666;">
            <strong>Proc.:</strong> {{ item.dados.processo_sei }}
            {% if item.dados.doc_sei %} &bull; <strong>Doc. SEI:</strong> {{ item.dados.doc_sei }}{% endif %}
          </span>
        </div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          {% if item.dias_vencimento is not none %}
            <span style="background:{{ item.cor_vencimento }};color:#fff;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:bold;">
              {% if item.dias_vencimento < 0 %}Vencido há {{ item.dias_vencimento|abs }}d
              {% else %}{{ item.dias_vencimento }}d restantes{% endif %}
            </span>
          {% endif %}
          <span class="badge badge-{{ item.status_classe }}">{{ item.dados.status }}</span>
          {% if session.logado %}
            <a href="{{ url_for('editar', id=item.dados.id) }}" class="btn btn-warning btn-sm">✏️ Editar</a>
            {% if session.perfil == 'admin' %}
            <form action="{{ url_for('excluir', id=item.dados.id) }}" method="POST" style="display:inline;"
                  onsubmit="return confirm('Excluir permanentemente o contrato {{ item.dados.numero_contrato }} e todos os seus dados?');">
              <button type="submit" class="btn btn-danger btn-sm">🗑 Excluir</button>
            </form>
            {% endif %}
          {% endif %}
        </div>
      </div>

      <div class="tabs-container">
        <div class="tabs-menu">
          <button class="tab-link active" type="button" onclick="alternarAba(event,'{{ item.dados.id }}','basico')">📋 Identificação</button>
          <button class="tab-link" type="button" onclick="alternarAba(event,'{{ item.dados.id }}','fiscalizacao')">👥 Fiscalização</button>
          <button class="tab-link" type="button" onclick="alternarAba(event,'{{ item.dados.id }}','alteracoes')">⚖️ Aditivos</button>
          <button class="tab-link" type="button" onclick="alternarAba(event,'{{ item.dados.id }}','seguro')">🛡️ Garantia</button>
          <button class="tab-link" type="button" onclick="alternarAba(event,'{{ item.dados.id }}','comodato')">📦 Equip./Ocorrências</button>
        </div>

        <div id="basico-{{ item.dados.id }}" class="tab-content active-content">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
            <div style="grid-column:1/-1;background:#f0f4f8;padding:12px;border-radius:4px;border-left:4px solid #00467f;">
              <strong style="color:#00467f;font-size:13px;">CONTRATADA:</strong>
              <span style="font-size:15px;font-weight:bold;display:block;margin-top:3px;">{{ item.dados.nome_empresa }}</span>
              <span style="color:#555;font-size:13px;">CNPJ: {{ item.dados.cnpj_empresa }}</span>
            </div>
            <div class="info-block">
              <strong>⚖️ Origem Legal:</strong>
              <p style="margin:5px 0 0;color:#555;font-size:13px;"><strong>Modalidade:</strong> {{ item.dados.modalidade_licitacao or 'Não informada' }}</p>
              <p style="margin:3px 0 0;color:#555;font-size:13px;"><strong>Empenho:</strong> {{ item.dados.numero_empenho or 'Não informado' }}</p>
            </div>
            <div class="info-block">
              <strong>✉️ Contato:</strong>
              <p style="margin:5px 0 0;color:#555;font-size:13px;"><strong>E-mail:</strong> {{ item.dados.email_empresa or 'Não informado' }}</p>
              <p style="margin:3px 0 0;color:#555;font-size:13px;"><strong>Endereço:</strong> {{ item.dados.endereco_empresa or 'Não informado' }}</p>
            </div>
            <div class="info-block" style="grid-column:1/-1;">
              <strong>📄 Objeto:</strong>
              <p style="margin:5px 0 8px;color:#444;line-height:1.5;font-size:13px;">{{ item.dados.objeto }}</p>
              <hr style="border:none;border-top:1px solid #eee;margin:6px 0;">
              <span style="font-size:13px;margin-right:20px;"><strong>Valor Inicial:</strong> {{ item.dados.valor_global or 'N/I' }}</span>
              <span style="font-size:13px;"><strong>Vigência Original:</strong> {{ item.dados.vigencia_inicio or 'N/I' }} até {{ item.dados.vigencia_fim or 'N/I' }}</span>
            </div>
          </div>
        </div>

        <div id="fiscalizacao-{{ item.dados.id }}" class="tab-content">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
            <div class="info-block" style="border-left:4px solid #00467f;">
              <strong>👤 Equipe de Fiscalização:</strong>
              <p style="margin:8px 0 0;font-size:14px;"><strong>Titular:</strong> {{ item.dados.fiscal_titular or 'Não designado' }}</p>
              <p style="margin:4px 0 0;font-size:14px;"><strong>Substituto:</strong> {{ item.dados.fiscal_substituto or 'Não designado' }}</p>
            </div>
            <div class="info-block" style="border-left:4px solid #ffc107;">
              <strong>📋 Ato de Designação:</strong>
              <p style="margin:8px 0 0;font-size:14px;"><strong>Portaria SEI:</strong> {{ item.dados.portaria_designacao or 'Não vinculada' }}</p>
            </div>
          </div>
        </div>

        <div id="alteracoes-{{ item.dados.id }}" class="tab-content">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
            <div style="background:#f4fdf6;border:1px solid #c3e6cb;border-left:4px solid #28a745;padding:12px;border-radius:4px;">
              <strong style="color:#155724;display:block;margin-bottom:4px;">✅ Posição Atualizada</strong>
              <p style="margin:3px 0;font-size:13px;"><strong>Valor Atual:</strong> <span style="color:#28a745;font-weight:bold;">{{ item.valor_atual or item.dados.valor_global or 'N/I' }}</span></p>
              <p style="margin:3px 0;font-size:13px;"><strong>Vigência Atual:</strong> {{ item.vigencia_atual or (item.dados.vigencia_inicio ~ ' a ' ~ item.dados.vigencia_fim if item.dados.vigencia_inicio else 'N/I') }}</p>
            </div>
            <div style="background:#fff3cd;border:1px solid #ffeeba;border-left:4px solid #ffc107;padding:12px;border-radius:4px;">
              <strong style="color:#856404;display:block;margin-bottom:4px;">⚖️ Limite de Aditivos (25%)</strong>
              <p style="margin:3px 0;font-size:13px;"><strong>Utilizado:</strong>
                <span style="font-weight:bold;color:{% if item.perc_float >= 25 %}#dc3545{% elif item.perc_float >= 20 %}#fd7e14{% else %}#28a745{% endif %};">{{ item.perc_str }}</span>
              </p>
              <div class="chart-bar"><div class="chart-fill" style="width:{{ [item.perc_float,100]|min }}%;background:{% if item.perc_float >= 25 %}#dc3545{% elif item.perc_float >= 20 %}#fd7e14{% else %}#28a745{% endif %};"></div></div>
              <p style="margin:4px 0 0;font-size:12px;color:#666;">Base: {{ item.base_calc_str }}</p>
            </div>
          </div>
          <h5 style="background:#00467f;color:#fff;padding:8px 12px;margin:0;border-radius:4px 4px 0 0;font-size:13px;">Histórico de Aditamentos</h5>
          <div style="border:1px solid #ddd;border-top:none;padding:12px;max-height:300px;overflow-y:auto;">
            {% if not item.historico %}
              <p style="font-style:italic;color:#777;text-align:center;margin:0;">Nenhum aditamento registrado.</p>
            {% else %}
              {% for hist in item.historico %}
              <div style="margin-bottom:12px;padding-bottom:12px;border-bottom:1px dashed #ddd;">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px;">
                  <strong style="color:#00467f;font-size:13px;">{{ hist.tipo_alteracao }}</strong>
                  <small style="color:#888;">{{ hist.data_registro_fmt }}
                    {% if hist.autor %}<span style="color:#00467f;font-weight:bold;"> ({{ hist.autor }})</span>{% endif %}
                  </small>
                </div>
                <div style="margin-top:4px;font-size:13px;color:#333;">
                  {% if hist.doc_sei_aditivo %}<div><strong>Doc. SEI:</strong> <code style="background:#e2eafc;padding:1px 5px;border-radius:3px;">{{ hist.doc_sei_aditivo }}</code></div>{% endif %}
                  <div><strong>Objeto:</strong> {{ hist.objeto_aditivo }}</div>
                  {% if hist.data_inicio or hist.data_fim %}<div><strong>Vigência:</strong> {{ hist.data_inicio or 'N/I' }} a {{ hist.data_fim or 'N/I' }}</div>{% endif %}
                  {% if hist.valor_aditivo %}<div><strong>Valor Atualizado:</strong> <span style="color:#28a745;font-weight:500;">{{ hist.valor_aditivo }}</span></div>{% endif %}
                  {% if hist.observacoes %}<div style="font-style:italic;color:#666;background:#fafafa;padding:4px 8px;border-left:2px solid #ddd;margin-top:4px;">{{ hist.observacoes }}</div>{% endif %}
                </div>
              </div>
              {% endfor %}
            {% endif %}
          </div>
        </div>

        <div id="seguro-{{ item.dados.id }}" class="tab-content">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
            <div class="info-block" style="border-top:3px solid #00467f;">
              <strong style="color:#00467f;display:block;margin-bottom:6px;">🛡️ Apólice Inicial</strong>
              <p style="margin:3px 0;font-size:13px;"><strong>Valor:</strong> {{ item.dados.garantia_valor or 'Isento / Não exigido' }}</p>
              <p style="margin:3px 0;font-size:13px;"><strong>Validade:</strong> {{ item.dados.garantia_vigencia or 'Não cadastrada' }}</p>
              <p style="margin:3px 0;font-size:13px;"><strong>Doc. SEI:</strong> {{ item.dados.garantia_doc_sei or 'Não anexado' }}</p>
            </div>
            <div class="info-block" style="border-top:3px solid #28a745;">
              <strong style="color:#28a745;display:block;margin-bottom:6px;">🔄 Renovações em Aditivos</strong>
              {% set ns = namespace(teve=false) %}
              {% for hist in item.historico %}{% if hist.renovacao_garantia == 'Sim' %}{% set ns.teve = true %}
                <div style="margin-bottom:8px;font-size:13px;border-bottom:1px solid #eee;padding-bottom:6px;">
                  <small style="color:#666;">{{ hist.tipo_alteracao }} (SEI: {{ hist.doc_sei_aditivo or 'N/I' }})</small>
                  <div><strong>Novo Valor:</strong> {{ hist.garantia_valor_aditivo }}</div>
                  <div><strong>Prazo:</strong> {{ hist.garantia_inicio }} a {{ hist.garantia_fim }}</div>
                </div>
              {% endif %}{% endfor %}
              {% if not ns.teve %}<p style="font-style:italic;color:#888;font-size:13px;">Nenhuma renovação em aditivos.</p>{% endif %}
            </div>
          </div>
        </div>

        <div id="comodato-{{ item.dados.id }}" class="tab-content">
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
            <div class="info-block" style="border-top:3px solid #17a2b8;">
              <strong style="color:#17a2b8;display:block;margin-bottom:6px;">📦 Comodato</strong>
              <p style="margin:3px 0;font-size:13px;"><strong>Possui:</strong>
                <span style="background:{% if item.dados.tem_comodato=='Sim' %}#17a2b8{% else %}#6c757d{% endif %};color:#fff;padding:2px 8px;border-radius:10px;font-size:12px;">{{ item.dados.tem_comodato }}</span>
              </p>
              {% if item.dados.tem_comodato == 'Sim' %}
                <p style="background:#fff;padding:8px;border:1px solid #ddd;border-radius:4px;font-size:13px;margin-top:6px;white-space:pre-line;">{{ item.dados.comodato_detalhes }}</p>
              {% endif %}
            </div>
            <div>
              <strong style="color:#856404;display:block;margin-bottom:6px;">📌 Ocorrências / Acompanhamento</strong>
              <div style="max-height:220px;overflow-y:auto;">
                {% if not item.anotacoes %}
                  <p style="font-style:italic;color:#777;font-size:13px;">Nenhum apontamento registrado.</p>
                {% else %}
                  {% for nota in item.anotacoes %}
                  <div class="anotacao-box">
                    <div class="anotacao-header">
                      <strong>📌 {{ nota.tipo_anotacao }}</strong>
                      <span>{{ nota.data_registro }}{% if nota.autor %} &mdash; <span style="color:#00467f;font-weight:bold;">{{ nota.autor }}</span>{% endif %}</span>
                    </div>
                    <div style="font-size:13px;color:#333;line-height:1.4;">{{ nota.texto }}</div>
                  </div>
                  {% endfor %}
                {% endif %}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    {% endfor %}

    {% if total_paginas > 1 %}
    <div class="pagination">
      {% if pagina > 1 %}<a href="?termo={{ termo }}&pagina={{ pagina-1 }}" class="page-link">← Ant.</a>{% endif %}
      {% for p in range(1, total_paginas+1) %}<a href="?termo={{ termo }}&pagina={{ p }}" class="page-link {% if p==pagina %}active{% endif %}">{{ p }}</a>{% endfor %}
      {% if pagina < total_paginas %}<a href="?termo={{ termo }}&pagina={{ pagina+1 }}" class="page-link">Próx. →</a>{% endif %}
    </div>
    {% endif %}
  {% endif %}
{% else %}
  <div style="text-align:center;padding:48px 0;color:#bbb;">
    <div style="font-size:52px;margin-bottom:12px;">🔍</div>
    <p style="font-size:16px;">Digite um termo acima para pesquisar contratos.</p>
  </div>
{% endif %}
""" + _RODAPE

# ============================================================
# TEMPLATE: DASHBOARD
# ============================================================
HTML_DASHBOARD = _base('Gestão Contratual') + """
<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #eee;padding-bottom:10px;margin-bottom:18px;flex-wrap:wrap;gap:8px;">
  <h3 style="color:#00467f;margin:0;">📊 Painel de Gestão Contratual</h3>
  <span style="font-size:13px;color:#888;">Consolidado em <strong>{{ data_atual }}</strong></span>
</div>

<div class="dashboard">
  <div class="card"><h2>{{ total_contratos }}</h2><p>Total Cadastrados</p><div class="card-small">Ativos: {{ ativos }} | Vencidos/Encerrados: {{ vencidos }}</div></div>
  <div class="card" style="border-left-color:#28a745;"><h2>{{ valor_total_anual }}</h2><p>Carteira Global (Anual)</p></div>
  <div class="card" style="border-left-color:#17a2b8;"><h2>{{ valor_total_mensal }}</h2><p>Impacto Mensal Est.</p></div>
  <div class="card" style="border-left-color:#ffc107;"><h2>{{ contratos_alerta }}</h2><p>Alertas (≤60 dias)</p></div>
</div>

<div class="grid-2">
  <div style="background:#f9f9f9;padding:16px;border-radius:8px;border:1px solid #e0e0e0;">
    <h4 style="margin-top:0;color:#00467f;font-size:14px;">📈 Situação da Carteira</h4>
    <div style="font-size:13px;">
      <div style="margin-bottom:10px;">✅ Regulares (&gt;60d): <strong>{{ ativos - alerta_30_60 }}</strong>
        <div class="chart-bar"><div class="chart-fill" style="width:{{ perc_ativos }}%;background:#28a745;"></div></div>
      </div>
      <div style="margin-bottom:10px;">⚠️ Alertas (≤60d): <strong>{{ alerta_30_60 }}</strong> ({{ perc_alerta_30_60 }}%)
        <div class="chart-bar"><div class="chart-fill" style="width:{{ perc_alerta_30_60 }}%;background:#ffc107;"></div></div>
      </div>
      <div>🔴 Vencidos/Encerrados: <strong>{{ vencidos }}</strong> ({{ perc_vencidos }}%)
        <div class="chart-bar"><div class="chart-fill" style="width:{{ perc_vencidos }}%;background:#dc3545;"></div></div>
      </div>
    </div>
  </div>
  <div style="background:#f9f9f9;padding:16px;border-radius:8px;border:1px solid #e0e0e0;">
    <h4 style="margin-top:0;color:#00467f;font-size:14px;">⏰ Top 10 Próximos Vencimentos</h4>
    <div style="max-height:210px;overflow-y:auto;">
      {% for venc in vencimentos_proximos %}
      <div style="padding:8px;margin-bottom:6px;background:{% if venc.dias_restantes<=60 %}#fff3cd{% else %}#e8f4fd{% endif %};border-left:4px solid {{ venc.cor }};border-radius:4px;font-size:13px;">
        <strong>{{ venc.numero_contrato }}</strong> — {{ venc.nome_empresa[:32] }}<br>
        <span style="font-weight:bold;color:{{ venc.cor }};">Faltam {{ venc.dias_restantes }} dias ({{ venc.vigencia_fim }})</span>
      </div>
      {% else %}
      <p style="color:#28a745;text-align:center;padding:30px;font-size:13px;">✅ Nenhum contrato vigente cadastrado.</p>
      {% endfor %}
    </div>
  </div>
</div>

<div style="margin-top:18px;">
  <h4 style="color:#00467f;font-size:14px;">🚨 Contratos em Situação de Alerta</h4>
  {% if alertas_tabela %}
  <table>
    <thead><tr><th>Contrato</th><th>Fornecedor</th><th>Vencimento</th><th>Fiscal Titular</th><th>Status</th><th>Ação</th></tr></thead>
    <tbody>
      {% for a in alertas_tabela %}
      <tr>
        <td><strong>{{ a.numero_contrato }}</strong></td>
        <td>{{ a.nome_empresa[:38] }}</td>
        <td>{{ a.vigencia_fim or '—' }}</td>
        <td>{{ a.fiscal_titular or 'Não designado' }}</td>
        <td><span class="badge badge-{{ a.status_classe }}">{{ a.status_texto }}</span></td>
        <td><a href="{{ url_for('consulta') }}?termo={{ a.numero_contrato }}" class="btn btn-primary btn-sm">Ver</a></td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
  {% else %}
  <p style="text-align:center;color:#28a745;padding:16px;font-size:13px;">✅ Todos os contratos dentro dos prazos legais.</p>
  {% endif %}
</div>

<div style="margin-top:26px;">
  <h4 style="color:#00467f;font-size:14px;">🏆 Top 5 Fornecedores por Volume</h4>
  <table>
    <thead><tr><th>Razão Social</th><th>Contratos</th><th>Volume Total</th></tr></thead>
    <tbody>
      {% for f in top_fornecedores %}
      <tr><td><strong>{{ f.nome_empresa }}</strong></td><td>{{ f.total_contratos }}</td><td style="color:#28a745;font-weight:bold;">{{ f.valor_total }}</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""" + _RODAPE

# ============================================================
# TEMPLATE: LOGIN
# ============================================================
HTML_LOGIN = _base('Login') + """
<div style="max-width:380px;margin:40px auto;padding:28px;background:#fff;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,.15);border-top:5px solid #00467f;text-align:center;">
  <h3 style="color:#00467f;margin-top:0;">🔒 Acesso Restrito</h3>
  <p style="color:#666;margin-bottom:20px;font-size:14px;">Área exclusiva da Unidade de Contratos (UCONT).</p>
  <form action="{{ url_for('login') }}" method="POST" style="display:flex;flex-direction:column;gap:12px;">
    <input type="text" name="login" required placeholder="Usuário (login)..."
           style="padding:12px;border:1px solid #ccc;border-radius:4px;font-size:15px;text-align:center;">
    <input type="password" name="senha" required placeholder="Senha..."
           style="padding:12px;border:1px solid #ccc;border-radius:4px;font-size:15px;text-align:center;letter-spacing:2px;">
    <button type="submit" class="btn btn-primary" style="padding:12px;font-size:15px;">Entrar</button>
  </form>
</div>
""" + _RODAPE

# ============================================================
# TEMPLATE: ADMIN
# ============================================================
HTML_ADMIN = _base('Painel de Controle') + """
<div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #eee;padding-bottom:10px;margin-bottom:18px;">
  <h3 style="color:#00467f;margin:0;">⚙️ Painel de Controle — UCONT</h3>
</div>

<div class="dashboard">
  <div class="card"><h2>{{ total_contratos }}</h2><p>Contratos</p></div>
  <div class="card" style="border-left-color:#28a745;"><h2>{{ total_aditamentos }}</h2><p>Aditamentos</p></div>
  <div class="card" style="border-left-color:#ffc107;"><h2>{{ total_anotacoes }}</h2><p>Ocorrências</p></div>
</div>

<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:26px;">

  <!-- 1. CADASTRAR CONTRATO -->
  <div class="section-box">
    <h4 style="margin-top:0;color:#00467f;">1. Cadastrar Novo Contrato</h4>
    <form action="{{ url_for('admin') }}" method="POST" style="display:flex;flex-direction:column;gap:7px;">
      <input type="hidden" name="acao" value="cadastrar_contrato">
      <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;">
        <div class="form-group"><label class="req">Proc. SEI</label><input type="text" name="processo_sei" required class="form-control"></div>
        <div class="form-group"><label class="req">Nº Contrato</label><input type="text" name="numero_contrato" required class="form-control" placeholder="Ex: 12/2026"></div>
        <div class="form-group"><label>Doc. SEI</label><input type="text" name="doc_sei" class="form-control"></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;">
        <div class="form-group"><label class="req">Empresa</label><input type="text" name="nome_empresa" required class="form-control"></div>
        <div class="form-group"><label class="req">CNPJ (14 dígitos)</label><input type="text" name="cnpj_empresa" required class="form-control" placeholder="Somente números"></div>
      </div>
      <div style="background:#fff;padding:9px;border:1px solid #ddd;border-radius:4px;">
        <strong style="font-size:12px;color:#555;">FISCALIZAÇÃO:</strong>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:6px;">
          <div class="form-group" style="margin:0;"><label>Fiscal Titular</label><input type="text" name="fiscal_titular" class="form-control"></div>
          <div class="form-group" style="margin:0;"><label>Fiscal Substituto</label><input type="text" name="fiscal_substituto" class="form-control"></div>
        </div>
        <div class="form-group" style="margin-top:7px;"><label>Portaria SEI</label><input type="text" name="portaria_designacao" class="form-control"></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;">
        <div class="form-group"><label>Modalidade Licitação</label><input type="text" name="modalidade_licitacao" class="form-control"></div>
        <div class="form-group"><label>Nota de Empenho</label><input type="text" name="numero_empenho" class="form-control"></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;">
        <div class="form-group"><label>E-mail Fornecedor</label><input type="text" name="email_empresa" class="form-control"></div>
        <div class="form-group"><label>Endereço Sede</label><input type="text" name="endereco_empresa" class="form-control"></div>
      </div>
      <div class="form-group"><label class="req">Objeto</label><textarea name="objeto" rows="2" class="form-control" required></textarea></div>
      <div style="background:#e2eafc;padding:9px;border-radius:4px;">
        <strong style="font-size:12px;color:#00467f;">VIGÊNCIA E VALOR:</strong>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;margin-top:6px;">
          <input type="text" name="valor_global" placeholder="Valor Inicial (R$)" class="form-control mask-currency">
          <input type="text" name="vigencia_inicio" placeholder="Início (DD/MM/AAAA)" class="form-control mask-date" maxlength="10">
          <input type="text" name="vigencia_fim" placeholder="Fim (DD/MM/AAAA)" class="form-control mask-date" maxlength="10">
        </div>
      </div>
      <div style="background:#fff;padding:9px;border:1px solid #ddd;border-radius:4px;">
        <strong style="font-size:12px;">🛡️ GARANTIA INICIAL:</strong>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;margin-top:6px;">
          <input type="text" name="garantia_valor" placeholder="Valor Garantia" class="form-control mask-currency">
          <input type="text" name="garantia_vigencia" placeholder="Validade" class="form-control mask-date" maxlength="10">
          <input type="text" name="garantia_doc_sei" placeholder="Doc. SEI Apólice" class="form-control">
        </div>
      </div>
      <div style="background:#fff;padding:9px;border:1px solid #ddd;border-radius:4px;">
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <strong style="font-size:12px;">COMODATO?</strong>
          <select name="tem_comodato" class="form-control" style="width:auto;padding:5px;">
            <option value="Não">Não</option><option value="Sim">Sim</option>
          </select>
          <strong style="font-size:12px;">STATUS:</strong>
          <select name="status" class="form-control" style="width:auto;padding:5px;">
            <option value="Ativo">Ativo</option>
            <option value="Encerrado">Encerrado</option>
            <option value="Suspenso">Suspenso</option>
          </select>
        </div>
        <textarea name="comodato_detalhes" rows="2" placeholder="Equipamentos em comodato..." class="form-control" style="margin-top:7px;"></textarea>
      </div>
      <button type="submit" class="btn btn-primary">💾 Salvar Contrato</button>
    </form>
  </div>

  <!-- 2. ADITAMENTO -->
  <div style="background:#f4fdf6;padding:16px;border-radius:6px;border-left:4px solid #28a745;">
    <h4 style="margin-top:0;color:#28a745;">2. Registrar Aditamento Formal</h4>
    <form action="{{ url_for('admin') }}" method="POST" style="display:flex;flex-direction:column;gap:7px;">
      <input type="hidden" name="acao" value="adicionar_aditamento">
      <select name="contrato_id" required class="form-control">
        <option value="">— Selecione o contrato —</option>
        {% for c in contratos %}<option value="{{ c.id }}">{{ c.numero_contrato }} — {{ c.nome_empresa[:28] }}…</option>{% endfor %}
      </select>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:7px;">
        <select name="tipo_alteracao" required class="form-control">
          <option value="Termo Aditivo">Termo Aditivo (Prazo/Valor)</option>
          <option value="Apostilamento">Apostilamento</option>
          <option value="Repactuação / Reequilíbrio">Repactuação / Reequilíbrio</option>
          <option value="Rescisão">Rescisão</option>
        </select>
        <input type="text" name="doc_sei_aditivo" placeholder="Doc. nº SEI" class="form-control">
      </div>
      <textarea name="objeto_aditivo" rows="2" required placeholder="Objeto da alteração..." class="form-control"></textarea>
      <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;">
        <input type="text" name="data_inicio" placeholder="Início vigência" class="form-control mask-date" maxlength="10">
        <input type="text" name="data_fim" placeholder="Fim vigência" class="form-control mask-date" maxlength="10">
        <input type="text" name="valor_aditivo" placeholder="Novo total (R$)" class="form-control mask-currency">
      </div>
      <div style="background:#fff;padding:9px;border:1px solid #c3e6cb;border-radius:4px;">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:6px;">
          <strong style="font-size:12px;color:#155724;">RENOVAÇÃO DE GARANTIA?</strong>
          <select name="renovacao_garantia" class="form-control" style="width:auto;padding:5px;">
            <option value="Não">Não</option><option value="Sim">Sim</option>
          </select>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;">
          <input type="text" name="garantia_inicio" placeholder="Início garantia" class="form-control mask-date" maxlength="10">
          <input type="text" name="garantia_fim" placeholder="Fim garantia" class="form-control mask-date" maxlength="10">
          <input type="text" name="garantia_valor_aditivo" placeholder="Valor garantia" class="form-control mask-currency">
        </div>
      </div>
      <textarea name="observacoes" rows="2" placeholder="Observações adicionais..." class="form-control"></textarea>
      <button type="submit" class="btn btn-success">📝 Registrar Aditamento</button>
    </form>
  </div>
</div>

<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-bottom:26px;">

  <!-- 3. ANOTAÇÃO -->
  <div style="background:#fffdf2;padding:16px;border-radius:6px;border-left:4px solid #ffc107;">
    <h4 style="margin-top:0;color:#856404;">3. Ocorrência / Acompanhamento</h4>
    <form action="{{ url_for('admin') }}" method="POST" style="display:grid;gap:7px;">
      <input type="hidden" name="acao" value="adicionar_anotacao">
      <select name="contrato_id" required class="form-control">
        <option value="">— Selecione o contrato —</option>
        {% for c in contratos %}<option value="{{ c.id }}">{{ c.numero_contrato }} — {{ c.nome_empresa[:28] }}…</option>{% endfor %}
      </select>
      <select name="tipo_anotacao" class="form-control">
        <option value="Observação Geral">Observação Geral</option>
        <option value="Visita Técnica">Visita Técnica</option>
        <option value="Acompanhamento Fiscal">Acompanhamento do Fiscal</option>
        <option value="Ocorrência">Ocorrência / Pendência</option>
      </select>
      <textarea name="texto" rows="4" required placeholder="Relato detalhado..." class="form-control"></textarea>
      <button type="submit" class="btn btn-warning">📌 Salvar Anotação</button>
    </form>
  </div>

  <!-- 4. FERRAMENTAS DE CORREÇÃO -->
  <div style="background:#fff5f5;padding:16px;border-radius:6px;border-left:4px solid #dc3545;">
    <h4 style="margin-top:0;color:#dc3545;">4. Ferramentas de Correção</h4>
    <p style="font-size:13px;color:#666;margin-bottom:12px;">Remover aditamentos registrados incorretamente.</p>
    <form action="{{ url_for('admin') }}" method="POST" style="display:flex;gap:7px;margin-bottom:10px;">
      <input type="hidden" name="acao" value="apagar_ultimo_historico">
      <select name="contrato_id" required class="form-control">
        <option value="">— Selecione —</option>
        {% for c in contratos %}<option value="{{ c.id }}">{{ c.numero_contrato }}</option>{% endfor %}
      </select>
      <button type="submit" class="btn btn-warning btn-sm" onclick="return confirm('Apagar o último aditamento deste contrato?');">Apagar Último</button>
    </form>
    <form action="{{ url_for('admin') }}" method="POST" style="display:flex;gap:7px;">
      <input type="hidden" name="acao" value="zerar_historico">
      <select name="contrato_id" required class="form-control">
        <option value="">— Selecione —</option>
        {% for c in contratos %}<option value="{{ c.id }}">{{ c.numero_contrato }}</option>{% endfor %}
      </select>
      <button type="submit" class="btn btn-danger btn-sm" onclick="return confirm('ATENÇÃO: Apagar TODOS os aditamentos? Ação irreversível.');">Zerar Todos</button>
    </form>
  </div>
</div>

<!-- 5. EDITAR / EXCLUIR CONTRATOS -->
<div style="background:#fff;padding:16px;border-radius:6px;border:1px solid #ddd;border-top:4px solid #00467f;margin-bottom:26px;">
  <h4 style="margin-top:0;color:#00467f;">5. Editar / Excluir Contratos</h4>
  <form action="{{ url_for('admin') }}" method="GET" style="display:flex;gap:7px;margin-bottom:12px;">
    <input type="text" name="busca_admin" value="{{ busca_admin }}" placeholder="Buscar contrato para editar ou excluir..." class="form-control">
    <button type="submit" class="btn btn-primary">Buscar</button>
    {% if busca_admin %}<a href="{{ url_for('admin') }}" class="btn btn-secondary">✕</a>{% endif %}
  </form>
  {% if busca_admin %}
    {% if not lista_editar %}<div class="alert alert-warning">Nenhum contrato encontrado.</div>
    {% else %}
    <table>
      <thead><tr><th>Contrato</th><th>Empresa</th><th>Status</th><th style="width:190px;text-align:center;">Ações</th></tr></thead>
      <tbody>
        {% for c in lista_editar %}
        <tr>
          <td><strong>{{ c.numero_contrato }}</strong></td>
          <td>{{ c.nome_empresa }}</td>
          <td><span class="badge badge-{{ 'ativo' if c.status=='Ativo' else ('suspenso' if c.status=='Suspenso' else 'encerrado') }}">{{ c.status }}</span></td>
          <td style="text-align:center;">
            <a href="{{ url_for('editar', id=c.id) }}" class="btn btn-warning btn-sm">✏️ Editar</a>
            {% if session.perfil == 'admin' %}
            <form action="{{ url_for('excluir', id=c.id) }}" method="POST" style="display:inline;"
                  onsubmit="return confirm('Excluir permanentemente o contrato {{ c.numero_contrato }}?');">
              <button type="submit" class="btn btn-danger btn-sm">🗑 Excluir</button>
            </form>
            {% endif %}
          </td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
    {% endif %}
  {% endif %}
</div>

<!-- 6. GESTÃO DE USUÁRIOS -->
<div style="background:#f4fdf6;padding:16px;border-radius:6px;border:1px solid #ddd;border-top:4px solid #17a2b8;margin-bottom:26px;">
  <h4 style="margin-top:0;color:#17a2b8;">👥 6. Gestão de Usuários</h4>
  <p style="color:#666;font-size:13px;margin-bottom:12px;">Cadastre colegas da UCONT. Somente admins podem criar/excluir usuários.</p>

  {% if session.perfil == 'admin' %}
  <form action="{{ url_for('admin') }}" method="POST"
        style="display:grid;grid-template-columns:1fr 1fr 1fr auto auto;gap:8px;margin-bottom:18px;align-items:end;">
    <input type="hidden" name="acao" value="cadastrar_usuario">
    <div class="form-group" style="margin:0;"><label>Nome Completo</label><input type="text" name="nome_usuario" required class="form-control"></div>
    <div class="form-group" style="margin:0;"><label>Login</label><input type="text" name="login_usuario" required class="form-control" placeholder="nome.sobrenome"></div>
    <div class="form-group" style="margin:0;"><label>Senha</label><input type="password" name="senha_usuario" required class="form-control"></div>
    <div class="form-group" style="margin:0;"><label>Perfil</label>
      <select name="perfil_usuario" class="form-control">
        <option value="operador">Operador</option>
        <option value="admin">Admin</option>
      </select>
    </div>
    <button type="submit" class="btn btn-info" style="align-self:flex-end;">＋ Criar</button>
  </form>
  {% else %}
  <div class="alert alert-warning" style="font-size:13px;">Somente administradores podem gerenciar usuários.</div>
  {% endif %}

  <table>
    <thead><tr><th>Nome</th><th>Login</th><th>Perfil</th><th style="width:100px;text-align:center;">Ação</th></tr></thead>
    <tbody>
      {% for u in usuarios %}
      <tr>
        <td>{{ u.nome }}</td>
        <td><code>{{ u.login }}</code></td>
        <td><span class="badge {% if u.perfil == 'admin' %}badge-ativo{% else %}badge-encerrado{% endif %}">{{ u.perfil }}</span></td>
        <td style="text-align:center;">
          {% if session.perfil == 'admin' and session.usuario_login != u.login %}
          <form action="{{ url_for('admin') }}" method="POST" style="margin:0;">
            <input type="hidden" name="acao" value="excluir_usuario">
            <input type="hidden" name="id_usuario" value="{{ u.id }}">
            <button type="submit" class="btn btn-danger btn-sm"
                    onclick="return confirm('Excluir o usuário {{ u.login }}?');">🗑️</button>
          </form>
          {% elif session.usuario_login == u.login %}
          <span style="color:#888;font-size:12px;font-weight:bold;">(Você)</span>
          {% endif %}
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
""" + _RODAPE

# ============================================================
# TEMPLATE: EDITAR
# ============================================================
HTML_EDITAR = _base('Editar Contrato') + """
<h3 style="color:#00467f;border-bottom:2px solid #eee;padding-bottom:10px;">✏️ Editar Contrato {{ contrato.numero_contrato }}</h3>
<form action="{{ url_for('editar', id=contrato.id) }}" method="POST"
      style="background:#f9f9f9;padding:20px;border-radius:6px;border:1px solid #ddd;">
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;">
    <div class="form-group"><label class="req">Processo SEI</label><input type="text" name="processo_sei" value="{{ contrato.processo_sei }}" class="form-control" required></div>
    <div class="form-group"><label class="req">Nº Contrato</label><input type="text" name="numero_contrato" value="{{ contrato.numero_contrato }}" class="form-control" required></div>
    <div class="form-group"><label>Doc. SEI</label><input type="text" name="doc_sei" value="{{ contrato.doc_sei or '' }}" class="form-control"></div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
    <div class="form-group"><label class="req">Empresa</label><input type="text" name="nome_empresa" value="{{ contrato.nome_empresa }}" class="form-control" required></div>
    <div class="form-group"><label class="req">CNPJ</label><input type="text" name="cnpj_empresa" value="{{ contrato.cnpj_empresa }}" class="form-control" required></div>
  </div>
  <div style="background:#fff;padding:10px;border:1px solid #eee;border-radius:4px;margin-bottom:10px;">
    <strong style="font-size:12px;color:#555;">FISCALIZAÇÃO:</strong>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:7px;">
      <div class="form-group"><label>Fiscal Titular</label><input type="text" name="fiscal_titular" value="{{ contrato.fiscal_titular or '' }}" class="form-control"></div>
      <div class="form-group"><label>Fiscal Substituto</label><input type="text" name="fiscal_substituto" value="{{ contrato.fiscal_substituto or '' }}" class="form-control"></div>
    </div>
    <div class="form-group"><label>Portaria SEI</label><input type="text" name="portaria_designacao" value="{{ contrato.portaria_designacao or '' }}" class="form-control"></div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
    <div class="form-group"><label>Modalidade Licitação</label><input type="text" name="modalidade_licitacao" value="{{ contrato.modalidade_licitacao or '' }}" class="form-control"></div>
    <div class="form-group"><label>Nota de Empenho</label><input type="text" name="numero_empenho" value="{{ contrato.numero_empenho or '' }}" class="form-control"></div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
    <div class="form-group"><label>E-mail</label><input type="text" name="email_empresa" value="{{ contrato.email_empresa or '' }}" class="form-control"></div>
    <div class="form-group"><label>Endereço</label><input type="text" name="endereco_empresa" value="{{ contrato.endereco_empresa or '' }}" class="form-control"></div>
  </div>
  <div class="form-group"><label class="req">Objeto</label><textarea name="objeto" rows="2" class="form-control" required>{{ contrato.objeto }}</textarea></div>
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:10px;margin-bottom:10px;">
    <div class="form-group"><label>Valor Inicial</label><input type="text" name="valor_global" value="{{ contrato.valor_global or '' }}" class="form-control mask-currency"></div>
    <div class="form-group"><label>Vigência Início</label><input type="text" name="vigencia_inicio" value="{{ contrato.vigencia_inicio or '' }}" class="form-control mask-date" maxlength="10"></div>
    <div class="form-group"><label>Vigência Fim</label><input type="text" name="vigencia_fim" value="{{ contrato.vigencia_fim or '' }}" class="form-control mask-date" maxlength="10"></div>
    <div class="form-group"><label>Status</label>
      <select name="status" class="form-control">
        <option value="Ativo" {% if contrato.status=='Ativo' %}selected{% endif %}>Ativo</option>
        <option value="Encerrado" {% if contrato.status=='Encerrado' %}selected{% endif %}>Encerrado</option>
        <option value="Suspenso" {% if contrato.status=='Suspenso' %}selected{% endif %}>Suspenso</option>
      </select>
    </div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;background:#fff;padding:10px;border:1px solid #eee;border-radius:4px;margin-bottom:10px;">
    <div class="form-group"><label>Valor Garantia</label><input type="text" name="garantia_valor" value="{{ contrato.garantia_valor or '' }}" class="form-control mask-currency"></div>
    <div class="form-group"><label>Validade Garantia</label><input type="text" name="garantia_vigencia" value="{{ contrato.garantia_vigencia or '' }}" class="form-control mask-date" maxlength="10"></div>
    <div class="form-group"><label>Doc. SEI Apólice</label><input type="text" name="garantia_doc_sei" value="{{ contrato.garantia_doc_sei or '' }}" class="form-control"></div>
  </div>
  <div style="background:#fff;padding:10px;border:1px solid #eee;border-radius:4px;margin-bottom:16px;">
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:7px;">
      <label style="margin:0;font-weight:bold;font-size:13px;">Possui Comodato?</label>
      <select name="tem_comodato" class="form-control" style="width:auto;padding:5px;">
        <option value="Não" {% if contrato.tem_comodato=='Não' %}selected{% endif %}>Não</option>
        <option value="Sim" {% if contrato.tem_comodato=='Sim' %}selected{% endif %}>Sim</option>
      </select>
    </div>
    <div class="form-group"><label>Detalhes Comodato</label><textarea name="comodato_detalhes" rows="2" class="form-control">{{ contrato.comodato_detalhes or '' }}</textarea></div>
  </div>
  <div style="display:flex;gap:10px;">
    <button type="submit" class="btn btn-primary">💾 Salvar Alterações</button>
    <a href="{{ url_for('admin') }}" class="btn btn-secondary">Cancelar</a>
  </div>
</form>
""" + _RODAPE

# =====================================================================
# ROTAS
# =====================================================================

@app.route('/')
def index():
    return redirect(url_for('consulta'))


@app.route('/consulta')
def consulta():
    termo = request.args.get('termo', '').strip()
    pagina = max(1, int(request.args.get('pagina', 1)))
    por_pagina = 5
    resultados, total_resultados, total_paginas = [], 0, 1

    if termo:
        try:
            with get_db() as conn:
                busca = f'%{termo}%'
                base_q = '''SELECT * FROM contratos
                    WHERE processo_sei LIKE ? OR numero_contrato LIKE ?
                       OR nome_empresa LIKE ? OR cnpj_empresa LIKE ?
                       OR fiscal_titular LIKE ?
                    ORDER BY vigencia_fim ASC, numero_contrato ASC'''
                params = (busca,) * 5
                total_resultados = conn.execute(f'SELECT COUNT(*) FROM ({base_q})', params).fetchone()[0]
                total_paginas = max(1, (total_resultados + por_pagina - 1) // por_pagina)
                pagina = min(pagina, total_paginas)
                contratos_pg = conn.execute(base_q + ' LIMIT ? OFFSET ?', params + (por_pagina, (pagina-1)*por_pagina)).fetchall()

                for contrato in contratos_pg:
                    h_desc = conn.execute(
                        "SELECT *, strftime('%d/%m/%Y %H:%M', data_registro) as data_registro_fmt "
                        "FROM historico WHERE contrato_id=? ORDER BY id DESC", (contrato['id'],)).fetchall()
                    h_asc  = conn.execute("SELECT * FROM historico WHERE contrato_id=? ORDER BY id ASC", (contrato['id'],)).fetchall()
                    anotacoes = conn.execute(
                        "SELECT tipo_anotacao, texto, autor, strftime('%d/%m/%Y %H:%M', data_registro) as data_registro "
                        "FROM anotacoes WHERE contrato_id=? ORDER BY id DESC", (contrato['id'],)).fetchall()

                    valor_atual = next((h['valor_aditivo'] for h in h_desc if h['valor_aditivo']), None)
                    vfim = next((h['data_fim'] for h in h_desc if h['data_fim']), contrato['vigencia_fim'])
                    vinicio = next((h['data_inicio'] for h in h_desc if h['data_inicio']), None)
                    vigencia_atual = f"{vinicio or contrato['vigencia_inicio'] or 'N/I'} a {vfim}" if vfim else None

                    # Cálculo % aditivos (Lei 14.133/2021, §65)
                    base = limpar_moeda(contrato['valor_global'])
                    corrente, perc = base, 0.0
                    for h in h_asc:
                        if h['valor_aditivo']:
                            novo = limpar_moeda(h['valor_aditivo'])
                            diff = novo - corrente
                            if h['tipo_alteracao'] in ('Apostilamento', 'Repactuação / Reequilíbrio'):
                                base += diff
                            elif h['tipo_alteracao'] == 'Termo Aditivo' and base > 0:
                                perc += (abs(diff) / base) * 100
                            corrente = novo

                    dias = calcular_dias_vencimento(vfim)
                    if contrato['status'] in ('Encerrado', 'Suspenso'):
                        sc = 'encerrado'
                    elif dias < 0: sc = 'vencido'
                    elif dias <= 60: sc = 'alerta'
                    else: sc = 'ativo'

                    resultados.append({
                        'dados': contrato, 'historico': h_desc, 'anotacoes': anotacoes,
                        'valor_atual': valor_atual, 'vigencia_atual': vigencia_atual,
                        'perc_float': perc, 'perc_str': f'{perc:.2f}%',
                        'base_calc_str': formatar_moeda(base),
                        'dias_vencimento': dias if vfim else None,
                        'cor_vencimento': cor_dias(dias) if vfim else '#888',
                        'status_classe': sc,
                    })
        except Exception as e:
            logging.exception('Erro na consulta')
            flash(f'Erro ao consultar: {e}', 'danger')

    return render_template_string(HTML_CONSULTA, resultados=resultados, termo=termo,
                                  pagina=pagina, total_paginas=total_paginas,
                                  total_resultados=total_resultados, por_pagina=por_pagina)


@app.route('/dashboard')
def dashboard():
    try:
        with get_db() as conn:
            todos = conn.execute('SELECT * FROM contratos').fetchall()
            total_contratos = len(todos)
            ativos = vencidos = alerta_30_60 = 0
            valor_total = 0.0
            venc_prox, alertas, fornecedores = [], [], {}

            for c in todos:
                hist = conn.execute(
                    'SELECT data_fim, valor_aditivo FROM historico WHERE contrato_id=? ORDER BY id DESC', (c['id'],)).fetchall()
                vfim   = next((h['data_fim'] for h in hist if h['data_fim']), c['vigencia_fim'])
                vval   = next((h['valor_aditivo'] for h in hist if h['valor_aditivo']), c['valor_global'])
                dias   = calcular_dias_vencimento(vfim)
                vf     = limpar_moeda(vval)
                valor_total += vf
                cor = cor_dias(dias)

                if c['status'] in ('Encerrado',) or dias < 0:
                    vencidos += 1; st, sc = 'Vencido/Encerrado', 'vencido'
                elif dias <= 30:
                    ativos += 1; alerta_30_60 += 1; st, sc = 'Alerta (≤30d)', 'alerta'
                elif dias <= 60:
                    ativos += 1; alerta_30_60 += 1; st, sc = 'Atenção (≤60d)', 'alerta'
                else:
                    ativos += 1; st, sc = 'Ativo', 'ativo'

                if dias >= 0:
                    venc_prox.append({'numero_contrato': c['numero_contrato'], 'nome_empresa': c['nome_empresa'],
                                      'vigencia_fim': vfim, 'dias_restantes': dias, 'cor': cor})
                if dias <= 60:
                    alertas.append({'numero_contrato': c['numero_contrato'], 'nome_empresa': c['nome_empresa'],
                                    'vigencia_fim': vfim, 'fiscal_titular': c['fiscal_titular'],
                                    'dias': dias, 'status_texto': st, 'status_classe': sc})
                n = c['nome_empresa']
                fornecedores.setdefault(n, {'total': 0.0, 'qtd': 0})
                fornecedores[n]['total'] += vf; fornecedores[n]['qtd'] += 1

            def pct(n): return round(n/total_contratos*100, 1) if total_contratos else 0
            top5 = sorted(
                [{'nome_empresa':k,'valor_total':formatar_moeda(v['total']),'total_contratos':v['qtd']} for k,v in fornecedores.items()],
                key=lambda x: limpar_moeda(x['valor_total']), reverse=True)[:5]

    except Exception as e:
        logging.exception('Erro dashboard')
        flash(f'Erro: {e}', 'danger')
        total_contratos=ativos=vencidos=alerta_30_60=0; valor_total=0.0
        venc_prox=alertas=top5=[]
        def pct(_): return 0

    return render_template_string(HTML_DASHBOARD,
        total_contratos=total_contratos, ativos=ativos, vencidos=vencidos,
        alerta_30_60=alerta_30_60, perc_ativos=pct(ativos), perc_vencidos=pct(vencidos),
        perc_alerta_30_60=pct(alerta_30_60),
        valor_total_anual=formatar_moeda(valor_total),
        valor_total_mensal=formatar_moeda(valor_total/12 if valor_total else 0),
        contratos_alerta=alerta_30_60,
        vencimentos_proximos=sorted(venc_prox, key=lambda x: x['dias_restantes'])[:10],
        alertas_tabela=sorted(alertas, key=lambda x: x['dias'])[:15],
        top_fornecedores=top5,
        data_atual=datetime.now().strftime('%d/%m/%Y %H:%M'))


@app.route('/exportar-csv')
def exportar_csv():
    termo = request.args.get('termo', '').strip()
    try:
        with get_db() as conn:
            if termo:
                b = f'%{termo}%'
                rows = conn.execute(
                    'SELECT * FROM contratos WHERE processo_sei LIKE ? OR numero_contrato LIKE ? '
                    'OR nome_empresa LIKE ? OR cnpj_empresa LIKE ? ORDER BY numero_contrato', (b,b,b,b)).fetchall()
            else:
                rows = conn.execute('SELECT * FROM contratos ORDER BY numero_contrato').fetchall()
    except Exception as e:
        flash(f'Erro ao exportar: {e}', 'danger')
        return redirect(url_for('consulta'))

    out = io.StringIO()
    w = csv.writer(out, delimiter=';')
    w.writerow(['Nº Contrato','Processo SEI','Empresa','CNPJ','Status',
                'Fiscal Titular','Valor Inicial','Vigência Início','Vigência Fim',
                'Modalidade','Empenho','Objeto'])
    for r in rows:
        w.writerow([r['numero_contrato'],r['processo_sei'],r['nome_empresa'],r['cnpj_empresa'],
                    r['status'],r['fiscal_titular'] or '',r['valor_global'] or '',
                    r['vigencia_inicio'] or '',r['vigencia_fim'] or '',
                    r['modalidade_licitacao'] or '',r['numero_empenho'] or '',
                    (r['objeto'] or '').replace('\n',' ')])
    out.seek(0)
    nome = f"contratos_huac_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    return Response('\ufeff'+out.getvalue(), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="{nome}"'})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('logado'):
        return redirect(url_for('admin'))
    if request.method == 'POST':
        login_str = (request.form.get('login') or '').strip()
        senha_str = (request.form.get('senha') or '').strip()
        try:
            with get_db() as conn:
                u = conn.execute('SELECT * FROM usuarios WHERE login=?', (login_str,)).fetchone()
            if u and check_password_hash(u['senha'], senha_str):
                session.permanent = True
                session['logado'] = True
                session['usuario_nome']  = u['nome']
                session['usuario_login'] = u['login']
                session['perfil']        = u['perfil'] or 'operador'
                session['ultimo_acesso'] = datetime.now().isoformat()
                flash(f"Bem-vindo(a), {u['nome']}!", 'success')
                return redirect(url_for('admin'))
            flash('Usuário ou senha incorretos.', 'danger')
        except Exception as e:
            logging.exception('Erro no login')
            flash(f'Erro: {e}', 'danger')
    return render_template_string(HTML_LOGIN)


@app.route('/logout')
def logout():
    session.clear()
    flash('Sessão encerrada com segurança.', 'success')
    return redirect(url_for('consulta'))


@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    if request.method == 'POST':
        acao = request.form.get('acao')
        autor = session.get('usuario_nome', 'Sistema')
        try:
            with get_db() as conn:
                if acao == 'cadastrar_contrato':
                    cnpj = request.form.get('cnpj_empresa', '')
                    if not validar_cnpj(cnpj):
                        flash('CNPJ inválido. Informe os 14 dígitos numéricos.', 'danger')
                        return redirect(url_for('admin'))
                    conn.execute('''INSERT INTO contratos (
                        processo_sei,numero_contrato,doc_sei,nome_empresa,cnpj_empresa,objeto,
                        valor_global,vigencia_inicio,vigencia_fim,status,garantia_valor,
                        garantia_vigencia,garantia_doc_sei,tem_comodato,comodato_detalhes,
                        email_empresa,endereco_empresa,fiscal_titular,fiscal_substituto,
                        portaria_designacao,modalidade_licitacao,numero_empenho
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
                        request.form.get('processo_sei'), request.form.get('numero_contrato'),
                        request.form.get('doc_sei',''), request.form.get('nome_empresa'),
                        re.sub(r'\D','',cnpj), request.form.get('objeto'),
                        request.form.get('valor_global',''), request.form.get('vigencia_inicio',''),
                        request.form.get('vigencia_fim',''), request.form.get('status','Ativo'),
                        request.form.get('garantia_valor',''), request.form.get('garantia_vigencia',''),
                        request.form.get('garantia_doc_sei',''), request.form.get('tem_comodato','Não'),
                        request.form.get('comodato_detalhes',''), request.form.get('email_empresa',''),
                        request.form.get('endereco_empresa',''), request.form.get('fiscal_titular',''),
                        request.form.get('fiscal_substituto',''), request.form.get('portaria_designacao',''),
                        request.form.get('modalidade_licitacao',''), request.form.get('numero_empenho',''),
                    ))
                    flash('Contrato cadastrado com sucesso!', 'success')

                elif acao == 'adicionar_aditamento':
                    conn.execute('''INSERT INTO historico (
                        contrato_id,tipo_alteracao,objeto_aditivo,doc_sei_aditivo,
                        data_inicio,data_fim,valor_aditivo,renovacao_garantia,
                        garantia_inicio,garantia_fim,garantia_valor_aditivo,observacoes,autor
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', (
                        request.form.get('contrato_id'), request.form.get('tipo_alteracao'),
                        request.form.get('objeto_aditivo'), request.form.get('doc_sei_aditivo',''),
                        request.form.get('data_inicio'), request.form.get('data_fim'),
                        request.form.get('valor_aditivo'), request.form.get('renovacao_garantia','Não'),
                        request.form.get('garantia_inicio'), request.form.get('garantia_fim'),
                        request.form.get('garantia_valor_aditivo'), request.form.get('observacoes'), autor,
                    ))
                    flash('Aditamento registrado com sucesso!', 'success')

                elif acao == 'adicionar_anotacao':
                    conn.execute('INSERT INTO anotacoes (contrato_id,tipo_anotacao,texto,autor) VALUES (?,?,?,?)',
                                 (request.form.get('contrato_id'), request.form.get('tipo_anotacao'),
                                  request.form.get('texto'), autor))
                    flash('Ocorrência registrada com sucesso!', 'success')

                elif acao == 'apagar_ultimo_historico':
                    conn.execute('DELETE FROM historico WHERE id=(SELECT MAX(id) FROM historico WHERE contrato_id=?)',
                                 (request.form.get('contrato_id'),))
                    flash('Último aditamento removido.', 'warning')

                elif acao == 'zerar_historico':
                    conn.execute('DELETE FROM historico WHERE contrato_id=?', (request.form.get('contrato_id'),))
                    flash('Todos os aditamentos foram removidos.', 'danger')

                elif acao == 'cadastrar_usuario':
                    if session.get('perfil') != 'admin':
                        flash('Apenas administradores podem criar usuários.', 'danger')
                    else:
                        try:
                            conn.execute('INSERT INTO usuarios (nome,login,senha,perfil) VALUES (?,?,?,?)', (
                                request.form.get('nome_usuario'),
                                request.form.get('login_usuario'),
                                generate_password_hash(request.form.get('senha_usuario','')),
                                request.form.get('perfil_usuario','operador'),
                            ))
                            flash(f"Usuário '{request.form.get('login_usuario')}' criado com sucesso!", 'success')
                        except sqlite3.IntegrityError:
                            flash(f"Login '{request.form.get('login_usuario')}' já existe.", 'danger')

                elif acao == 'excluir_usuario':
                    if session.get('perfil') != 'admin':
                        flash('Apenas administradores podem excluir usuários.', 'danger')
                    else:
                        uid = request.form.get('id_usuario')
                        conn.execute('DELETE FROM usuarios WHERE id=? AND login!=?',
                                     (uid, session.get('usuario_login')))
                        flash('Usuário removido.', 'success') if conn.execute('SELECT changes()').fetchone()[0] else \
                            flash('Não foi possível remover (você não pode excluir a si mesmo).', 'warning')

                conn.commit()
        except sqlite3.IntegrityError:
            flash('Erro: já existe um contrato com este número.', 'danger')
        except Exception as e:
            logging.exception('Erro admin POST')
            flash(f'Erro ao processar: {e}', 'danger')
        return redirect(url_for('admin'))

    busca_admin = request.args.get('busca_admin', '').strip()
    lista_editar, lista_usuarios = [], []
    try:
        with get_db() as conn:
            total_contratos  = conn.execute('SELECT COUNT(*) FROM contratos').fetchone()[0]
            total_aditamentos= conn.execute('SELECT COUNT(*) FROM historico').fetchone()[0]
            total_anotacoes  = conn.execute('SELECT COUNT(*) FROM anotacoes').fetchone()[0]
            brutos = conn.execute('SELECT id, numero_contrato, nome_empresa FROM contratos').fetchall()
            lista_contratos  = sorted(brutos, key=lambda c: extrair_ano_numero(c['numero_contrato']))
            lista_usuarios   = conn.execute('SELECT id, nome, login, perfil FROM usuarios ORDER BY nome').fetchall()
            if busca_admin:
                b = f'%{busca_admin}%'
                eb = conn.execute('SELECT id, numero_contrato, nome_empresa, status FROM contratos '
                                  'WHERE numero_contrato LIKE ? OR nome_empresa LIKE ? OR processo_sei LIKE ?',
                                  (b,b,b)).fetchall()
                lista_editar = sorted(eb, key=lambda c: extrair_ano_numero(c['numero_contrato']))
    except Exception as e:
        logging.exception('Erro admin GET')
        flash(f'Erro: {e}', 'danger')
        total_contratos=total_aditamentos=total_anotacoes=0; lista_contratos=[]

    return render_template_string(HTML_ADMIN,
        contratos=lista_contratos, total_contratos=total_contratos,
        total_aditamentos=total_aditamentos, total_anotacoes=total_anotacoes,
        busca_admin=busca_admin, lista_editar=lista_editar, usuarios=lista_usuarios)


@app.route('/admin/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar(id):
    if request.method == 'POST':
        try:
            with get_db() as conn:
                conn.execute('''UPDATE contratos SET
                    processo_sei=?,numero_contrato=?,doc_sei=?,nome_empresa=?,cnpj_empresa=?,
                    objeto=?,valor_global=?,vigencia_inicio=?,vigencia_fim=?,status=?,
                    garantia_valor=?,garantia_vigencia=?,garantia_doc_sei=?,
                    tem_comodato=?,comodato_detalhes=?,email_empresa=?,endereco_empresa=?,
                    fiscal_titular=?,fiscal_substituto=?,portaria_designacao=?,
                    modalidade_licitacao=?,numero_empenho=?,atualizado_em=CURRENT_TIMESTAMP
                    WHERE id=?''', (
                    request.form.get('processo_sei'), request.form.get('numero_contrato'),
                    request.form.get('doc_sei'), request.form.get('nome_empresa'),
                    re.sub(r'\D','',request.form.get('cnpj_empresa','')),
                    request.form.get('objeto'), request.form.get('valor_global'),
                    request.form.get('vigencia_inicio'), request.form.get('vigencia_fim'),
                    request.form.get('status','Ativo'),
                    request.form.get('garantia_valor'), request.form.get('garantia_vigencia'),
                    request.form.get('garantia_doc_sei'), request.form.get('tem_comodato'),
                    request.form.get('comodato_detalhes'), request.form.get('email_empresa'),
                    request.form.get('endereco_empresa'), request.form.get('fiscal_titular'),
                    request.form.get('fiscal_substituto'), request.form.get('portaria_designacao'),
                    request.form.get('modalidade_licitacao'), request.form.get('numero_empenho'), id,
                ))
                conn.commit()
            flash('Contrato atualizado com sucesso!', 'success')
            return redirect(url_for('admin'))
        except Exception as e:
            logging.exception('Erro editar')
            flash(f'Erro ao salvar: {e}', 'danger')
            return redirect(url_for('editar', id=id))

    try:
        with get_db() as conn:
            contrato = conn.execute('SELECT * FROM contratos WHERE id=?', (id,)).fetchone()
        if not contrato:
            flash('Contrato não encontrado.', 'danger')
            return redirect(url_for('admin'))
    except Exception as e:
        flash(f'Erro ao carregar: {e}', 'danger')
        return redirect(url_for('admin'))
    return render_template_string(HTML_EDITAR, contrato=contrato)


@app.route('/admin/excluir/<int:id>', methods=['POST'])
@login_required
def excluir(id):
    if session.get('perfil') != 'admin':
        flash('Apenas administradores podem excluir contratos.', 'danger')
        return redirect(request.referrer or url_for('admin'))
    try:
        with get_db() as conn:
            c = conn.execute('SELECT numero_contrato FROM contratos WHERE id=?', (id,)).fetchone()
            if not c:
                flash('Contrato não encontrado.', 'danger')
                return redirect(url_for('admin'))
            conn.execute('DELETE FROM contratos WHERE id=?', (id,))
            conn.commit()
        flash(f'Contrato {c["numero_contrato"]} excluído permanentemente.', 'warning')
    except Exception as e:
        logging.exception('Erro excluir')
        flash(f'Erro ao excluir: {e}', 'danger')
    return redirect(request.referrer or url_for('admin'))


def abrir_navegador():
    webbrowser.open_new('http://127.0.0.1:8080/')


if __name__ == '__main__':
    init_db()
    Timer(1.5, abrir_navegador).start()
    app.run(host='0.0.0.0', port=8080, debug=False)
