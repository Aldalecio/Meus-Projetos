# Copyright (c) 2026 Aldalécio Vital. Todos os direitos reservados.
# Logomarca: HU Brasil

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. Configuração da Página da Aplicação
st.set_page_config(page_title="Dashboard EDSERV", layout="wide")

# 2. Base de Dados Consolidada
meses = ['Nov/18', 'Dez/18', 'Jan/19', 'Fev/19', 'Mar/19', 'Abr/19', 'Mai/19', 'Jun/19', 'Jul/19', 'Ago/19', 'Set/19', 'Out/19', 'Nov/19', 'Dez/19']
totais = [94, 94, 94, 94, 94, 94, 94, 93, 93, 96, 95, 94, 95, 95]
valores = [242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 239999.12, 239999.12, 252377.20, 253650.43, 252032.12, 252804.73, 253839.57]

funcoes_data = {
    'Auxiliares Operacionais': [39, 39, 39, 39, 39, 39, 39, 39, 39, 38, 40, 39, 39, 37],
    'Recepcionistas': [21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21],
    'Maqueiros': [8, 8, 8, 8, 8, 8, 8, 8, 8, 6, 8, 8, 8, 8],
    'Porteiros': [8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 9, 9],
    'Digitadores': [7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7],
    'Motoristas': [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5],
    'Outros (Admin/Enc/Tel)': [6, 6, 6, 6, 6, 6, 6, 5, 5, 11, 6, 6, 6, 8]
}

# 3. Cabeçalho do App
st.title("📊 Painel de Evolução Contratual")
st.markdown("### Contrato nº 28/2017 - EDSERV Locações e Serviços Ambientais")
st.markdown("---")

# 4. Construção do Gráfico
fig = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    vertical_spacing=0.1,
    subplot_titles=("Visão Geral: Efetivo Total vs. Medições (R$)", "Detalhamento: Composição por Posto de Trabalho"),
    specs=[[{"secondary_y": True}], [{"secondary_y": False}]]
)

# Gráfico Superior (Total e Valores)
fig.add_trace(
    go.Bar(x=meses, y=totais, name="Efetivo Total", marker_color='#1F3B4D', text=totais, textposition='inside'),
    row=1, col=1, secondary_y=False
)

fig.add_trace(
    go.Scatter(x=meses, y=valores, name="Valor Medição (R$)", line=dict(color='#C0392B', width=4), mode='lines+markers',
               hovertemplate="R$ %{y:,.2f}<extra></extra>"),
    row=1, col=1, secondary_y=True
)

# Gráfico Inferior (Barras Empilhadas dos Postos)
colors = ['#2E86C1', '#1ABC9C', '#F1C40F', '#E67E22', '#8E44AD', '#34495E', '#95A5A6']
for i, (posto, vals) in enumerate(funcoes_data.items()):
    fig.add_trace(
        go.Bar(x=meses, y=vals, name=posto, marker_color=colors[i]),
        row=2, col=1
    )

# Estilização
fig.update_layout(
    barmode='stack',
    height=700,
    template="plotly_white",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(t=80, b=40, l=40, r=40),
    hovermode="x unified"
)

fig.update_yaxes(title_text="Total de Colaboradores", row=1, col=1, secondary_y=False)
fig.update_yaxes(title_text="Valor Faturado (R$)", row=1, col=1, secondary_y=True)
fig.update_yaxes(title_text="Quantidade por Posto", row=2, col=1)

# 5. Renderização no Streamlit
st.plotly_chart(fig, use_container_width=True)

# 6. Rodapé Institucional
st.markdown("---")
st.markdown("<p style='text-align: center; color: gray;'>© 2026 Aldalécio Vital. Todos os direitos reservados. | Desenvolvido para uso institucional. <br> Logomarca: HU Brasil</p>", unsafe_allow_html=True)