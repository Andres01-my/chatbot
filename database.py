import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analytics.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analisis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
            texto TEXT,
            emocion TEXT,
            toxicidad TEXT,
            intencion TEXT,
            ghosting INTEGER,
            riesgo TEXT,
            confianza INTEGER,
            interpretacion TEXT,
            sugerencia TEXT,
            origen TEXT
        )
    """)
    conn.commit()
    
    # Poblar con ejemplos iniciales si la base de datos está vacía
    cursor.execute("SELECT COUNT(*) FROM analisis")
    if cursor.fetchone()[0] == 0:
        ejemplos = [
            ("Hola, ¿cómo estás? Te extraño mucho", "positivo", "no", "afecto", 0, "🟢 Bajo", 92, "Está expresando cariño y buenos sentimientos.", "Corresponde: 'Yo también te quiero mucho ❤️'", "telegram"),
            ("Por qué tardas tanto en contestarme?? Siempre me ignoras", "enojo", "no", "reclamo", 45, "🟡 Medio", 88, "Hay frustración porque esperaba una respuesta y no llegó.", "Reconoce su molestia: 'Tienes razón, no respondí rápido. Hablemos.'", "telegram"),
            ("Ok", "neutral", "no", "desinteres", 85, "🟢 Bajo", 95, "No muestra interés en seguir la conversación.", "Dale espacio: 'Cuando quieras hablar, aquí estoy.'", "telegram"),
            ("¿Con quién andabas anoche? No te hagas el tonto", "enojo", "no", "celos", 25, "🟡 Medio", 84, "Siente inseguridad y teme que haya un tercero.", "Responde con calma: 'No hay nadie más, entiendo tu inseguridad.'", "telegram"),
            ("Eres una basura, te odio imbécil de mierda", "enojo", "si", "agresion", 35, "🔴 Alto", 98, "Está muy enojado y busca herir o provocar.", "Establece límite: 'No voy a responder si me hablas así.'", "telegram"),
            ("Creo que lo nuestro ya no da para más, quiero terminar", "tristeza", "no", "ruptura", 60, "🔴 Alto", 91, "Está considerando seriamente terminar la relación.", "Responde: 'Hablemos esto en persona, es importante.'", "telegram"),
            ("Si de verdad me quisieras harías esto por mí", "tristeza", "no", "manipulacion", 30, "🟡 Medio", 87, "Está usando culpa o condiciones para obtener lo que quiere.", "No cedas por culpa: 'Si me quieres pedir algo, hazlo sin chantajes.'", "telegram"),
            ("Me siento súper solo hoy, no sé qué hacer con mi vida", "tristeza", "no", "tristeza", 20, "🟢 Bajo", 94, "Está pasando por un momento difícil o de dolor.", "Muestra apoyo: 'Estoy aquí para ti. ¿Quieres hablar de lo que pasa?'", "telegram"),
            ("¿Dónde estás? Envíame tu ubicación ahora mismo", "neutral", "no", "control", 15, "🟡 Medio", 82, "Quiere saber todo lo que haces y con quién.", "Marca espacio: 'Está bien que quieras saber, pero necesito mi espacio.'", "telegram"),
            ("Genial, seguimos hablando después entonces", "positivo", "no", "normal", 5, "🟢 Bajo", 90, "Conversación cotidiana sin carga emocional.", "Mantén el tono: 'Genial, cualquier cosa me dices.'", "telegram")
        ]
        cursor.executemany("""
            INSERT INTO analisis (texto, emocion, toxicidad, intencion, ghosting, riesgo, confianza, interpretacion, sugerencia, origen)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, ejemplos)
        conn.commit()
    conn.close()

def guardar_analisis(texto, emocion, toxicidad, intencion, ghosting, riesgo, confianza, interpretacion="", sugerencia="", origen="telegram"):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO analisis (texto, emocion, toxicidad, intencion, ghosting, riesgo, confianza, interpretacion, sugerencia, origen)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (texto, emocion, toxicidad, intencion, ghosting, riesgo, confianza, interpretacion, sugerencia, origen))
    conn.commit()
    conn.close()

def obtener_metricas():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM analisis")
    total = cursor.fetchone()[0]
    
    if total == 0:
        conn.close()
        return {
            "total": 0,
            "emociones": {},
            "intenciones": {},
            "toxicidad": {"si": 0, "no": 0},
            "riesgo": {},
            "promedio_ghosting": 0,
            "promedio_confianza": 0
        }
        
    cursor.execute("SELECT emocion, COUNT(*) as c FROM analisis GROUP BY emocion ORDER BY c DESC")
    emociones = {row["emocion"]: row["c"] for row in cursor.fetchall()}
    
    cursor.execute("SELECT intencion, COUNT(*) as c FROM analisis GROUP BY intencion ORDER BY c DESC")
    intenciones = {row["intencion"]: row["c"] for row in cursor.fetchall()}
    
    cursor.execute("SELECT toxicidad, COUNT(*) as c FROM analisis GROUP BY toxicidad")
    toxicidad = {row["toxicidad"]: row["c"] for row in cursor.fetchall()}
    
    cursor.execute("SELECT riesgo, COUNT(*) as c FROM analisis GROUP BY riesgo")
    riesgo = {row["riesgo"]: row["c"] for row in cursor.fetchall()}
    
    cursor.execute("SELECT AVG(ghosting), AVG(confianza) FROM analisis")
    avg_row = cursor.fetchone()
    avg_ghosting = round(avg_row[0] or 0, 1)
    avg_confianza = round(avg_row[1] or 0, 1)
    
    conn.close()
    return {
        "total": total,
        "emociones": emociones,
        "intenciones": intenciones,
        "toxicidad": toxicidad,
        "riesgo": riesgo,
        "promedio_ghosting": avg_ghosting,
        "promedio_confianza": avg_confianza
    }

def obtener_historial(limite=50):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, fecha, texto, emocion, toxicidad, intencion, ghosting, riesgo, confianza, interpretacion, sugerencia, origen
        FROM analisis
        ORDER BY id DESC
        LIMIT ?
    """, (limite,))
    filas = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return filas
