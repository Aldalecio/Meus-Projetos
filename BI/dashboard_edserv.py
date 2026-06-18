# Copyright (c) 2026 Aldalécio Vital. Todos os direitos reservados.
# Aplicação desenvolvida para apresentações institucionais (HU Brasil).

import matplotlib.pyplot as plt
import pandas as pd

# Dados extraídos das medições
meses = ['Nov/18', 'Dez/18', 'Jan/19', 'Fev/19', 'Mar/19', 'Abr/19', 'Mai/19', 'Jun/19', 'Jul/19', 'Ago/19', 'Set/19', 'Out/19', 'Nov/19', 'Dez/19']
totais = [94, 94, 94, 94, 94, 94, 94, 93, 93, 96, 95, 94, 95, 95]
valores = [242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 242159.84, 239999.12, 239999.12, 252377.20, 253650.43, 252032.12, 252804.73, 253839.57]

# Agrupamento dos postos para o gráfico empilhado
data = {
    'Auxiliares Operacionais': [39, 39, 39, 39, 39, 39, 39, 39, 39, 38, 40, 39, 39, 37],
    'Recepcionistas': [21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21, 21],
    'Maqueiros': [8, 8, 8, 8, 8, 8, 8, 8, 8, 6, 8, 8, 8, 8],
    'Porteiros': [8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 9, 9],
    'Digitadores': [7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7],
    'Motoristas': [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5],
    'Outros (Admin/Enc./Tel.)': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] 
}

# Calculando 'Outros' para fechar o total exato
for i in range(len(meses)):
    current_sum = sum(data[role][i] for role in data if role != 'Outros (Admin/Enc./Tel.)')
    data['Outros (Admin/Enc./Tel.)'][i] = totais[i] - current_sum

df = pd.DataFrame(data, index=meses)

# Configuração visual do Dashboard
plt.style.use('default')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 14), gridspec_kw={'height_ratios': [1.2, 1.8]})
fig.patch.set_facecolor('#F4F6F9')

# --- GRÁFICO SUPERIOR: Total e Valores ---
ax1.set_facecolor('#FFFFFF')
ax1.grid(axis='y', linestyle='--', alpha=0.4, color='gray')
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

bars = ax1.bar(meses, totais, color='#2C3E50', width=0.55, label='Efetivo Total (Qtd. Colaboradores)', zorder=2)

for bar in bars:
    yval = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2, yval - 6, int(yval), 
             ha='center', va='bottom', color='white', fontweight='bold', fontsize=12, zorder=3)

ax1.set_ylim(80, 105)
ax1.set_ylabel('Total de Colaboradores', fontsize=12, fontweight='bold', color='#2C3E50')
ax1.tick_params(axis='y', colors='#2C3E50')

ax1_2 = ax1.twinx()
ax1_2.spines['top'].set_visible(False)
ax1_2.spines['left'].set_visible(False)
line = ax1_2.plot(meses, valores, color='#E74C3C', marker='o', linewidth=3.5, markersize=10, 
                  label='Faturamento Aprovado (R$)', zorder=4)

for i, val in enumerate(valores):
    label_val = f"R$ {val/1000:,.1f}k".replace(',', 'X').replace('.', ',').replace('X', '.')
    ax1_2.annotate(label_val, (meses[i], valores[i]), textcoords="offset points", xytext=(0, 15), 
                   ha='center', fontsize=10, fontweight='bold', color='#C0392B', 
                   bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#E74C3C', lw=1.5, alpha=0.9), zorder=5)

ax1_2.set_ylim(230000, 265000)
ax1_2.set_ylabel('Valor Faturado (R$)', fontsize=12, fontweight='bold', color='#C0392B')
ax1_2.tick_params(axis='y', colors='#C0392B')

lines_1, labels_1 = ax1.get_legend_handles_labels()
lines_2, labels_2 = ax1_2.get_legend_handles_labels()
ax1.legend(lines_1 + lines_2, labels_1 + labels_2, loc='upper left', framealpha=1, edgecolor='gray', fontsize=11)
ax1.set_title('VISÃO GERAL: Evolução do Efetivo Total vs. Valor das Medições', fontsize=16, fontweight='bold', color='#2C3E50', pad=15)

# --- GRÁFICO INFERIOR: Postos ---
ax2.set_facecolor('#FFFFFF')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)

colors = ['#3498DB', '#1ABC9C', '#F1C40F', '#E67E22', '#9B59B6', '#34495E', '#95A5A6']

df.plot(kind='bar', stacked=True, ax=ax2, color=colors, width=0.7, zorder=2)
ax2.grid(axis='y', linestyle='--', alpha=0.4, color='gray', zorder=1)

for container in ax2.containers:
    labels = [int(v.get_height()) if v.get_height() > 0 else '' for v in container]
    ax2.bar_label(container, labels=labels, label_type='center', color='white', fontsize=11, fontweight='bold')

ax2.set_title('DETALHAMENTO: Composição do Efetivo Mês a Mês (Posto a Posto)', fontsize=16, fontweight='bold', color='#2C3E50', pad=15)
ax2.set_ylabel('Quantidade por Posto', fontsize=12, fontweight='bold', color='#2C3E50')
ax2.tick_params(axis='x', rotation=0, labelsize=12)
ax2.tick_params(axis='y', labelsize=11)

ax2.legend(title='Postos de Trabalho', title_fontsize=12, bbox_to_anchor=(1.02, 1), loc='upper left', 
           borderaxespad=0., framealpha=1, edgecolor='gray', fontsize=11)

# Inclusão da assinatura solicitada
plt.figtext(0.5, 0.01, '© 2026 Aldalécio Vital - Logomarca: HU Brasil', ha='center', fontsize=10, color='gray')

plt.tight_layout(rect=[0, 0.03, 1, 1])
plt.savefig('dashboard_institucional.png', dpi=300, bbox_inches='tight')
print("Dashboard gerado com sucesso!")