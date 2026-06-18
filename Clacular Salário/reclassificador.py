<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HUBrasil - Reclassificador Salarial</title>
    <style>
        :root {
            --verde-hu: #2e7d32;
            --azul-hu: #1565c0;
            --fundo: #f5f5f5;
            --texto: #333333;
        }
        body {
            font-family: 'Segoe UI', Arial, sans-serif;
            background-color: var(--fundo);
            color: var(--texto);
            margin: 0;
            padding: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }
        .container {
            background-color: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            max-width: 900px;
            width: 100%;
        }
        .header {
            text-align: center;
            margin-bottom: 20px;
        }
        .header img {
            max-height: 80px;
            margin-bottom: 10px;
        }
        .tags {
            text-align: center;
            margin-bottom: 20px;
        }
        .tag-red { color: #d32f2f; font-weight: bold; font-size: 14px;}
        .tag-grey { color: #555; font-weight: bold; font-size: 12px;}
        
        .input-group {
            display: flex;
            justify-content: center;
            gap: 20px;
            margin-bottom: 20px;
        }
        .input-box {
            display: flex;
            flex-direction: column;
        }
        input {
            padding: 10px;
            font-size: 16px;
            border: 1px solid #ccc;
            border-radius: 5px;
            width: 200px;
        }
        button {
            background-color: var(--azul-hu);
            color: white;
            border: none;
            padding: 12px 24px;
            font-size: 16px;
            font-weight: bold;
            border-radius: 5px;
            cursor: pointer;
            width: 100%;
            transition: background 0.3s;
        }
        button:hover { background-color: #0d47a1; }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            font-size: 14px;
        }
        th, td {
            border: 1px solid #ddd;
            padding: 8px;
            text-align: center;
        }
        th { background-color: #e0e0e0; font-weight: bold; }
        
        .resultados-container {
            display: flex;
            gap: 20px;
            margin-top: 25px;
        }
        .card {
            flex: 1;
            padding: 15px;
            border-radius: 8px;
            border-left: 5px solid;
        }
        .card-dez { background-color: #ffebee; border-color: #c62828; }
        .card-out { background-color: #e8f5e9; border-color: var(--verde-hu); }
        .card h3 { margin-top: 0; font-size: 16px; }
        .valor-destaque { font-size: 22px; font-weight: bold; margin: 10px 0; }
        
        .creditos {
            text-align: center;
            margin-top: 30px;
            font-size: 12px;
            color: #777;
            font-style: italic;
        }
    </style>
</head>
<body>

<div class="container">
    <div class="header">
        <img src="logo.png" alt="HU Brasil" onerror="this.style.display='none'">
        <h2 style="margin: 0; color: #333;">PAINEL DE RECLASSIFICAÇÃO SALARIAL</h2>
    </div>
    
    <div class="tags">
        <div class="tag-red">EXCLUSIVO: NÍVEL MÉDIO</div>
        <div class="tag-grey">(NOVO CÁLCULO - SEM PROGRESSÃO / COM PROGRESSÃO)</div>
    </div>

    <div class="input-group">
        <div class="input-box">
            <label>Salário Base Atual (R$):</label>
            <input type="text" id="inSalario" value="3.948,59">
        </div>
        <div class="input-box">
            <label>Índice INPC (%):</label>
            <input type="text" id="inInpc" value="4,50">
        </div>
    </div>
    
    <button onclick="calcular()">CALCULAR RECLASSIFICAÇÃO</button>

    <h4 style="text-align: center; margin-top: 30px;">Tabela Salarial Atualizada (Com INPC)</h4>
    <table>
        <thead>
            <tr>
                <th>Classe</th>
                <th>Nível I</th><th>Nível II</th><th>Nível III</th><th>Nível IV</th>
                <th>Nível V</th><th>Nível VI</th><th>Nível VII</th>
            </tr>
        </thead>
        <tbody id="tabelaCorpo">
            </tbody>
    </table>

    <h3 id="txtTeorico" style="color: var(--azul-hu); margin-top: 25px;">1. Salário Teórico (+INPC): -</h3>

    <div class="resultados-container">
        <div class="card card-dez">
            <h3 style="color: #c62828;">Cenário 1: Reenquadramento (Dez/2026)</h3>
            <span style="font-size: 13px; font-style: italic;">Regra: Apenas Irredutibilidade de Salário</span>
            <div class="valor-destaque" id="resDezSalario">R$ 0,00</div>
            <div id="resDezClasse">Classificação: -</div>
        </div>

        <div class="card card-out">
            <h3 style="color: var(--verde-hu);">Cenário 2: Se Progredir (Out/2026)</h3>
            <span style="font-size: 13px; font-style: italic;">Regra: Avança 1 Nível na mesma Classe</span>
            <div class="valor-destaque" id="resOutSalario">R$ 0,00</div>
            <div id="resOutClasse">Classificação: -</div>
        </div>
    </div>

    <div class="creditos">
        Desenvolvido por: Aldalécio Vital | UCONT - HUAC
    </div>
</div>

<script>
    const TABELA_BASE = {
        "M1": [3249.59, 3347.42, 3448.19, 3552.00, 3658.94, 3769.09, 3882.56],
        "M2": [4127.16, 4251.41, 4379.40, 4511.24, 4647.05, 4786.95, 4931.06],
        "M3": [5241.72, 5399.52, 5562.07, 5729.52, 5902.01, 6079.69, 6262.72]
    };
    const NIVEIS = ["Nível I", "Nível II", "Nível III", "Nível IV", "Nível V", "Nível VI", "Nível VII"];

    function formatarMoeda(valor) {
        return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
    }

    function renderTabela(tabelaData) {
        const tbody = document.getElementById('tabelaCorpo');
        tbody.innerHTML = '';
        for (let classe of ["M1", "M2", "M3"]) {
            let tr = document.createElement('tr');
            let tdClasse = document.createElement('td');
            tdClasse.innerHTML = `<strong>${classe}</strong>`;
            tr.appendChild(tdClasse);
            
            tabelaData[classe].forEach(valor => {
                let td = document.createElement('td');
                td.innerText = formatarMoeda(valor);
                tr.appendChild(td);
            });
            tbody.appendChild(tr);
        }
    }

    function calcular() {
        // Pega os valores e converte padrão BR para US para cálculo matemático
        let strSal = document.getElementById('inSalario').value.replace(/\./g, '').replace(',', '.');
        let strInpc = document.getElementById('inInpc').value.replace(',', '.');
        
        let salarioAtual = parseFloat(strSal);
        let inpc = parseFloat(strInpc) / 100;

        if (isNaN(salarioAtual) || isNaN(inpc)) {
            alert("Por favor, insira valores numéricos válidos.");
            return;
        }

        let salarioTeorico = salarioAtual * (1 + inpc);
        
        // Atualiza a tabela com o INPC
        let tabAtualizada = {};
        for (let classe in TABELA_BASE) {
            tabAtualizada[classe] = TABELA_BASE[classe].map(v => v * (1 + inpc));
        }
        renderTabela(tabAtualizada);

        // Lógica de Enquadramento
        let novoSalarioBase = 0, novaClasseBase = "", novoNivelIdx = 0;
        let enquadrado = false;

        for (let classe of ["M1", "M2", "M3"]) {
            for (let i = 0; i < tabAtualizada[classe].length; i++) {
                if (tabAtualizada[classe][i].toFixed(2) >= salarioTeorico.toFixed(2)) {
                    novoSalarioBase = tabAtualizada[classe][i];
                    novaClasseBase = classe;
                    novoNivelIdx = i;
                    enquadrado = true;
                    break;
                }
            }
            if (enquadrado) break;
        }

        if (!enquadrado) {
            alert("Salário acima do teto da tabela atualizada.");
            return;
        }

        // Lógica de Progressão (Anda 1 casa)
        let salarioProg = 0, textoProg = "";
        if (novoNivelIdx < NIVEIS.length - 1) {
            salarioProg = tabAtualizada[novaClasseBase][novoNivelIdx + 1];
            textoProg = `Classe ${novaClasseBase} - ${NIVEIS[novoNivelIdx + 1]}`;
        } else {
            salarioProg = novoSalarioBase;
            textoProg = `Teto da Classe ${novaClasseBase} (Aguardando Promoção)`;
        }

        // Exibe os Resultados
        document.getElementById('txtTeorico').innerText = `1. Salário Teórico (+INPC): ${formatarMoeda(salarioTeorico)}`;
        
        document.getElementById('resDezSalario').innerText = formatarMoeda(novoSalarioBase);
        document.getElementById('resDezClasse').innerText = `Classificação: Classe ${novaClasseBase} - ${NIVEIS[novoNivelIdx]}`;
        
        document.getElementById('resOutSalario').innerText = formatarMoeda(salarioProg);
        document.getElementById('resOutClasse').innerText = `Classificação: ${textoProg}`;
    }

    // Renderiza a tabela inicial ao abrir a página
    renderTabela(TABELA_BASE);
</script>

</body>
</html>