import json
import os
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

import database

PORT = int(os.environ.get("DASHBOARD_PORT", 5000))

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chat Analyzer - Dashboard de Métricas</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg: #0b0f19;
            --card-bg: rgba(22, 30, 49, 0.75);
            --border: rgba(255, 255, 255, 0.08);
            --primary: #6366f1;
            --primary-hover: #4f46e5;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-green: #10b981;
            --accent-yellow: #f59e0b;
            --accent-red: #ef4444;
            --accent-blue: #3b82f6;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Plus Jakarta Sans', sans-serif;
        }

        body {
            background-color: var(--bg);
            color: var(--text-main);
            min-height: 100vh;
            padding: 24px;
            background-image: radial-gradient(circle at 15% 15%, rgba(99, 102, 241, 0.12) 0%, transparent 40%),
                              radial-gradient(circle at 85% 85%, rgba(239, 68, 68, 0.08) 0%, transparent 40%);
        }

        .container {
            max-width: 1300px;
            margin: 0 auto;
        }

        /* Header */
        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 28px;
            flex-wrap: wrap;
            gap: 16px;
        }

        .header-title {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .header-title h1 {
            font-size: 26px;
            font-weight: 700;
            background: linear-gradient(135deg, #fff 0%, #cbd5e1 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .badge-live {
            background: rgba(16, 185, 129, 0.15);
            color: var(--accent-green);
            border: 1px solid rgba(16, 185, 129, 0.3);
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        .badge-live::before {
            content: '';
            width: 8px;
            height: 8px;
            background-color: var(--accent-green);
            border-radius: 50%;
            box-shadow: 0 0 8px var(--accent-green);
        }

        .header-actions {
            display: flex;
            gap: 12px;
        }

        button {
            cursor: pointer;
            border: none;
            outline: none;
            transition: all 0.2s ease;
        }

        .btn-refresh {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 8px 16px;
            border-radius: 10px;
            font-size: 14px;
            font-weight: 500;
        }

        .btn-refresh:hover {
            background: rgba(255, 255, 255, 0.12);
        }

        /* KPI Cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 20px;
            margin-bottom: 28px;
        }

        .kpi-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 20px;
            backdrop-filter: blur(12px);
            position: relative;
            overflow: hidden;
        }

        .kpi-card::after {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
            background: linear-gradient(90deg, transparent, var(--primary), transparent);
        }

        .kpi-label {
            font-size: 13px;
            color: var(--text-muted);
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .kpi-value {
            font-size: 32px;
            font-weight: 700;
            color: #fff;
        }

        .kpi-sub {
            font-size: 13px;
            color: var(--text-muted);
            margin-top: 6px;
        }

        /* Charts Grid */
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
            gap: 24px;
            margin-bottom: 28px;
        }

        .chart-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 22px;
            backdrop-filter: blur(12px);
        }

        .chart-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 18px;
        }

        .chart-header h3 {
            font-size: 16px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .chart-container {
            position: relative;
            height: 260px;
            width: 100%;
        }

        /* Simulator Section */
        .simulator-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 24px;
            backdrop-filter: blur(12px);
            margin-bottom: 28px;
        }

        .simulator-header {
            margin-bottom: 16px;
        }

        .simulator-header h3 {
            font-size: 18px;
            font-weight: 600;
        }

        .simulator-header p {
            font-size: 14px;
            color: var(--text-muted);
            margin-top: 4px;
        }

        .quick-tags {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 14px;
        }

        .tag-pill {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border);
            color: var(--text-muted);
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 13px;
            cursor: pointer;
            transition: all 0.2s;
        }

        .tag-pill:hover {
            background: rgba(99, 102, 241, 0.15);
            color: #fff;
            border-color: var(--primary);
        }

        .input-group {
            display: flex;
            gap: 12px;
        }

        .input-group input {
            flex: 1;
            background: rgba(11, 15, 25, 0.8);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 14px 18px;
            color: #fff;
            font-size: 15px;
            outline: none;
            transition: border 0.2s;
        }

        .input-group input:focus {
            border-color: var(--primary);
        }

        .btn-analyze {
            background: var(--primary);
            color: #fff;
            padding: 14px 28px;
            border-radius: 12px;
            font-size: 15px;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .btn-analyze:hover {
            background: var(--primary-hover);
        }

        .result-panel {
            margin-top: 20px;
            padding: 20px;
            border-radius: 14px;
            background: rgba(11, 15, 25, 0.6);
            border: 1px solid var(--border);
            display: none;
            animation: fadeIn 0.3s ease;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(-8px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* History Table */
        .history-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 24px;
            backdrop-filter: blur(12px);
        }

        .table-responsive {
            overflow-x: auto;
            margin-top: 16px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 14px;
        }

        th {
            color: var(--text-muted);
            font-weight: 500;
            padding: 12px 14px;
            border-bottom: 1px solid var(--border);
        }

        td {
            padding: 14px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.04);
            vertical-align: middle;
        }

        tr:hover td {
            background: rgba(255, 255, 255, 0.02);
        }

        .badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 8px;
            font-size: 12px;
            font-weight: 600;
        }

        .badge-danger {
            background: rgba(239, 68, 68, 0.15);
            color: var(--accent-red);
            border: 1px solid rgba(239, 68, 68, 0.3);
        }

        .badge-warning {
            background: rgba(245, 158, 11, 0.15);
            color: var(--accent-yellow);
            border: 1px solid rgba(245, 158, 11, 0.3);
        }

        .badge-success {
            background: rgba(16, 185, 129, 0.15);
            color: var(--accent-green);
            border: 1px solid rgba(16, 185, 129, 0.3);
        }

        .progress-bar-bg {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 6px;
            height: 8px;
            width: 80px;
            overflow: hidden;
            display: inline-block;
            vertical-align: middle;
            margin-right: 8px;
        }

        .progress-bar-fill {
            height: 100%;
            border-radius: 6px;
        }

        @media (max-width: 768px) {
            body { padding: 16px; }
            .charts-grid { grid-template-columns: 1fr; }
            .input-group { flex-direction: column; }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Encabezado -->
        <header>
            <div class="header-title">
                <h1>🤖 Chat Analyzer — Métricas & Estadísticas</h1>
                <span class="badge-live">Bot Activo</span>
            </div>
            <div class="header-actions">
                <button class="btn-refresh" onclick="cargarDatos()">🔄 Actualizar datos</button>
            </div>
        </header>

        <!-- Tarjetas KPI -->
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Total Mensajes Analizados <span>💬</span></div>
                <div class="kpi-value" id="kpi-total">0</div>
                <div class="kpi-sub">Telegram & Simulador Web</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Tasa de Toxicidad <span>🚩</span></div>
                <div class="kpi-value" id="kpi-toxic">0%</div>
                <div class="kpi-sub" id="kpi-toxic-sub">0 mensajes tóxicos detectados</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Promedio de Ghosting <span>💔</span></div>
                <div class="kpi-value" id="kpi-ghosting">0%</div>
                <div class="kpi-sub">Probabilidad de desinterés</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Confianza Promedio IA <span>🎯</span></div>
                <div class="kpi-value" id="kpi-confianza">0%</div>
                <div class="kpi-sub">Precisión de clasificación NLP</div>
            </div>
        </div>

        <!-- Simulador interactivo en vivo -->
        <div class="simulator-card">
            <div class="simulator-header">
                <h3>⚡ Simulador de Análisis en Tiempo Real</h3>
                <p>Escribe cualquier mensaje para probar los modelos de Machine Learning y actualizar las métricas al instante.</p>
            </div>
            <div class="quick-tags">
                <span class="tag-pill" onclick="usarEjemplo('¿Por qué no me respondes? Siempre me dejas en visto')">📢 Reclamo</span>
                <span class="tag-pill" onclick="usarEjemplo('Te quiero muchísimo ❤️')">💕 Afecto</span>
                <span class="tag-pill" onclick="usarEjemplo('Eres un idiota de mierda, no te soporto')">⚠️ Agresión</span>
                <span class="tag-pill" onclick="usarEjemplo('ok')">😐 Desinterés</span>
                <span class="tag-pill" onclick="usarEjemplo('¿Con quién andabas anoche? Respóndeme')">😒 Celos</span>
                <span class="tag-pill" onclick="usarEjemplo('Creo que lo nuestro ya no funciona, terminemos')">💔 Ruptura</span>
            </div>
            <div class="input-group">
                <input type="text" id="sim-input" placeholder="Escribe o pega un mensaje aquí..." onkeypress="if(event.key==='Enter') analizarMensaje()">
                <button class="btn-analyze" id="btn-submit" onclick="analizarMensaje()">🔍 Analizar Mensaje</button>
            </div>

            <!-- Panel de Resultados -->
            <div class="result-panel" id="result-panel">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 16px;">
                    <div>
                        <h4 style="font-size: 16px; margin-bottom: 6px;" id="res-title">Resultado del análisis</h4>
                        <p style="color: var(--text-muted); font-size: 14px;" id="res-interpretacion"></p>
                    </div>
                    <div style="display: flex; gap: 8px;" id="res-badges"></div>
                </div>
                <div style="margin-top: 16px; padding: 12px; background: rgba(99, 102, 241, 0.1); border: 1px solid rgba(99, 102, 241, 0.2); border-radius: 10px;">
                    <strong style="color: #cbd5e1; font-size: 13px;">💡 Sugerencia de respuesta recomendada:</strong>
                    <div style="color: #fff; font-size: 15px; margin-top: 4px;" id="res-sugerencia"></div>
                </div>
            </div>
        </div>

        <!-- Gráficos -->
        <div class="charts-grid">
            <div class="chart-card">
                <div class="chart-header">
                    <h3>🎭 Distribución de Emociones Detectadas</h3>
                </div>
                <div class="chart-container">
                    <canvas id="chart-emociones"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <div class="chart-header">
                    <h3>🧠 Clasificación de Intenciones Comunicativas</h3>
                </div>
                <div class="chart-container">
                    <canvas id="chart-intenciones"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <div class="chart-header">
                    <h3>🔥 Nivel de Riesgo de Conflicto</h3>
                </div>
                <div class="chart-container">
                    <canvas id="chart-riesgo"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <div class="chart-header">
                    <h3>🚩 Mensajes Tóxicos vs Saludables</h3>
                </div>
                <div class="chart-container">
                    <canvas id="chart-toxicidad"></canvas>
                </div>
            </div>
        </div>

        <!-- Tabla de Historial -->
        <div class="history-card">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                <h3>📋 Registro de Mensajes Analizados Recientemente</h3>
                <span style="font-size: 13px; color: var(--text-muted);">Sincronizado en tiempo real</span>
            </div>
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Fecha</th>
                            <th>Origen</th>
                            <th>Mensaje Analizado</th>
                            <th>Emoción</th>
                            <th>Intención</th>
                            <th>Ghosting</th>
                            <th>Toxicidad</th>
                            <th>Riesgo</th>
                            <th>Sugerencia</th>
                        </tr>
                    </thead>
                    <tbody id="history-tbody">
                        <tr><td colspan="9" style="text-align: center; color: var(--text-muted); padding: 24px;">Cargando historial...</td></tr>
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        let chartEmociones, chartIntenciones, chartRiesgo, chartToxicidad;

        function usarEjemplo(texto) {
            document.getElementById('sim-input').value = texto;
            analizarMensaje();
        }

        async function cargarDatos() {
            try {
                const [resMetrics, resHistory] = await Promise.all([
                    fetch('/api/metrics'),
                    fetch('/api/history')
                ]);
                const metrics = await resMetrics.json();
                const history = await resHistory.json();

                actualizarKPIs(metrics);
                actualizarGraficos(metrics);
                actualizarTabla(history);
            } catch (err) {
                console.error("Error cargando métricas:", err);
            }
        }

        function actualizarKPIs(m) {
            document.getElementById('kpi-total').textContent = m.total;
            const toxCount = (m.toxicidad && m.toxicidad['si']) || 0;
            const toxPercent = m.total > 0 ? Math.round((toxCount / m.total) * 100) : 0;
            document.getElementById('kpi-toxic').textContent = toxPercent + '%';
            document.getElementById('kpi-toxic-sub').textContent = `${toxCount} mensajes tóxicos detectados`;
            document.getElementById('kpi-ghosting').textContent = m.promedio_ghosting + '%';
            document.getElementById('kpi-confianza').textContent = m.promedio_confianza + '%';
        }

        function actualizarGraficos(m) {
            const paleta = ['#6366f1', '#ec4899', '#f59e0b', '#10b981', '#3b82f6', '#8b5cf6', '#ef4444', '#14b8a6'];

            // 1. Emociones (Dona)
            const ctxEmociones = document.getElementById('chart-emociones').getContext('2d');
            const emLabels = Object.keys(m.emociones || {});
            const emData = Object.values(m.emociones || {});
            if (chartEmociones) chartEmociones.destroy();
            chartEmociones = new Chart(ctxEmociones, {
                type: 'doughnut',
                data: {
                    labels: emLabels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
                    datasets: [{
                        data: emData,
                        backgroundColor: paleta.slice(0, emLabels.length),
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'right', labels: { color: '#cbd5e1' } }
                    }
                }
            });

            // 2. Intenciones (Barras horizontales)
            const ctxIntenciones = document.getElementById('chart-intenciones').getContext('2d');
            const intLabels = Object.keys(m.intenciones || {});
            const intData = Object.values(m.intenciones || {});
            if (chartIntenciones) chartIntenciones.destroy();
            chartIntenciones = new Chart(ctxIntenciones, {
                type: 'bar',
                data: {
                    labels: intLabels.map(l => l.charAt(0).toUpperCase() + l.slice(1)),
                    datasets: [{
                        label: 'Cantidad',
                        data: intData,
                        backgroundColor: '#6366f1',
                        borderRadius: 6
                    }]
                },
                options: {
                    indexAxis: 'y',
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                        y: { ticks: { color: '#cbd5e1' }, grid: { display: false } }
                    }
                }
            });

            // 3. Riesgo (Torta)
            const ctxRiesgo = document.getElementById('chart-riesgo').getContext('2d');
            const rLabels = Object.keys(m.riesgo || {});
            const rData = Object.values(m.riesgo || {});
            const colorRiesgo = rLabels.map(l => l.includes('Alto') ? '#ef4444' : l.includes('Medio') ? '#f59e0b' : '#10b981');
            if (chartRiesgo) chartRiesgo.destroy();
            chartRiesgo = new Chart(ctxRiesgo, {
                type: 'pie',
                data: {
                    labels: rLabels,
                    datasets: [{
                        data: rData,
                        backgroundColor: colorRiesgo,
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'right', labels: { color: '#cbd5e1' } }
                    }
                }
            });

            // 4. Toxicidad (Barras)
            const ctxToxicidad = document.getElementById('chart-toxicidad').getContext('2d');
            const toxSi = (m.toxicidad && m.toxicidad['si']) || 0;
            const toxNo = (m.toxicidad && m.toxicidad['no']) || 0;
            if (chartToxicidad) chartToxicidad.destroy();
            chartToxicidad = new Chart(ctxToxicidad, {
                type: 'bar',
                data: {
                    labels: ['Saludables (No tóxicos)', 'Tóxicos / Agresivos'],
                    datasets: [{
                        data: [toxNo, toxSi],
                        backgroundColor: ['#10b981', '#ef4444'],
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { ticks: { color: '#cbd5e1' }, grid: { display: false } },
                        y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } }
                    }
                }
            });
        }

        function actualizarTabla(historial) {
            const tbody = document.getElementById('history-tbody');
            if (!historial || historial.length === 0) {
                tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; color: var(--text-muted); padding: 20px;">No hay registros aún</td></tr>';
                return;
            }

            tbody.innerHTML = historial.map(h => {
                const badgeRiesgo = h.riesgo.includes('Alto') ? 'badge-danger' : h.riesgo.includes('Medio') ? 'badge-warning' : 'badge-success';
                const badgeTox = h.toxicidad === 'si' ? '<span class="badge badge-danger">Tóxico</span>' : '<span class="badge badge-success">Limpio</span>';
                const barColor = h.ghosting > 60 ? '#ef4444' : h.ghosting > 30 ? '#f59e0b' : '#10b981';

                return `
                    <tr>
                        <td style="color: var(--text-muted); font-size: 13px;">${h.fecha ? h.fecha.split(' ')[1] : ''}</td>
                        <td><span style="font-size: 12px; background: rgba(255,255,255,0.06); padding: 2px 8px; border-radius: 6px;">${h.origen === 'web' ? '🌐 Web' : '📱 Bot'}</span></td>
                        <td style="max-width: 250px; font-weight: 500;">${h.texto}</td>
                        <td>${h.emocion.charAt(0).toUpperCase() + h.emocion.slice(1)}</td>
                        <td>${h.intencion.charAt(0).toUpperCase() + h.intencion.slice(1)}</td>
                        <td>
                            <div class="progress-bar-bg">
                                <div class="progress-bar-fill" style="width: ${h.ghosting}%; background: ${barColor};"></div>
                            </div>
                            <span style="font-size: 13px; font-weight: 600;">${h.ghosting}%</span>
                        </td>
                        <td>${badgeTox}</td>
                        <td><span class="badge ${badgeRiesgo}">${h.riesgo}</span></td>
                        <td style="max-width: 280px; color: var(--text-muted); font-size: 13px;">${h.sugerencia || '-'}</td>
                    </tr>
                `;
            }).join('');
        }

        async function analizarMensaje() {
            const input = document.getElementById('sim-input');
            const texto = input.value.trim();
            if (!texto) return;

            const btn = document.getElementById('btn-submit');
            btn.disabled = true;
            btn.textContent = 'Analizando...';

            try {
                const res = await fetch('/api/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ texto: texto })
                });
                const data = await res.json();

                const panel = document.getElementById('result-panel');
                panel.style.display = 'block';

                document.getElementById('res-title').textContent = `${data.emoji_principal} Mensaje: "${texto}"`;
                document.getElementById('res-interpretacion').textContent = data.interpretacion;
                document.getElementById('res-sugerencia').textContent = data.sugerencia;

                const badges = [
                    `<span class="badge" style="background: rgba(99, 102, 241, 0.2); color: #a5b4fc;">${data.emoji_emocion} Emoción: ${data.emocion}</span>`,
                    `<span class="badge ${data.toxicidad === '🔴 Alta' ? 'badge-danger' : 'badge-success'}">Toxicidad: ${data.toxicidad}</span>`,
                    `<span class="badge" style="background: rgba(245, 158, 11, 0.2); color: #fcd34d;">Ghosting: ${data.ghosting}%</span>`,
                    `<span class="badge ${data.riesgo.includes('Alto') ? 'badge-danger' : data.riesgo.includes('Medio') ? 'badge-warning' : 'badge-success'}">Riesgo: ${data.riesgo}</span>`
                ];
                document.getElementById('res-badges').innerHTML = badges.join('');

                input.value = '';
                cargarDatos();
            } catch (err) {
                alert("Error al analizar el mensaje: " + err);
            } finally {
                btn.disabled = false;
                btn.textContent = '🔍 Analizar Mensaje';
            }
        }

        window.onload = function() {
            cargarDatos();
            // Refrescar automáticamente cada 8 segundos
            setInterval(cargarDatos, 8000);
        };
    </script>
</body>
</html>
"""

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/" or url.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(DASHBOARD_HTML.encode("utf-8"))
        elif url.path == "/api/metrics":
            metricas = database.obtener_metricas()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(metricas).encode("utf-8"))
        elif url.path == "/api/history":
            historial = database.obtener_historial(limite=50)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps(historial).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/api/analyze":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(body)
                texto = data.get("texto", "").strip()
                if not texto:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "Texto vacio"}')
                    return

                from predict import analizar_texto
                from bot import INTERPRETACIONES, SUGERENCIAS, EMOJIS, EMOJIS_EMOCION, obtener_texto

                emocion, toxicidad, ghosting, riesgo, intencion, confianza = analizar_texto(texto)
                interpretacion = obtener_texto(INTERPRETACIONES, intencion)
                sugerencia = obtener_texto(SUGERENCIAS, intencion)

                # Guardar en base de datos
                database.guardar_analisis(
                    texto=texto,
                    emocion=emocion,
                    toxicidad=toxicidad,
                    intencion=intencion,
                    ghosting=ghosting,
                    riesgo=riesgo,
                    confianza=confianza,
                    interpretacion=interpretacion,
                    sugerencia=sugerencia,
                    origen="web"
                )

                resultado = {
                    "texto": texto,
                    "emoji_principal": EMOJIS.get(intencion, "💬"),
                    "emoji_emocion": EMOJIS_EMOCION.get(emocion, "😐"),
                    "emocion": emocion.capitalize(),
                    "toxicidad": "🔴 Alta" if toxicidad == "si" else "🟢 Baja",
                    "intencion": intencion.capitalize(),
                    "ghosting": ghosting,
                    "riesgo": riesgo,
                    "confianza": confianza,
                    "interpretacion": interpretacion,
                    "sugerencia": sugerencia
                }

                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps(resultado).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Desactivar spam de logs HTTP para mantener limpia la consola
        return

def iniciar_servidor_dashboard(port=PORT, background=False):
    server = ThreadingHTTPServer(("0.0.0.0", port), DashboardHandler)
    print(f"🌐 Dashboard web activo y disponible en: http://localhost:{port}", flush=True)
    if background:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server
    else:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Servidor web detenido.")
            server.server_close()

if __name__ == "__main__":
    iniciar_servidor_dashboard(PORT, background=False)
