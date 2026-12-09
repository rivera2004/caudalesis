from io import BytesIO
from flask import Flask, render_template, request, jsonify, send_file
from openpyxl import Workbook, load_workbook
from Hash import TablaHashCaudales
from geobase import ArbolAVLTierras, NodoAVL
from riegoGraf import GrafoRiego

app = Flask(__name__)

# --- Inicializar Estructuras Globales (En producción usarías una BD) ---
db_caudales = TablaHashCaudales()
arbol_tierras = ArbolAVLTierras()
red_riego = GrafoRiego()

# Datos de prueba iniciales
db_caudales.insertar("CANAL-001", {"caudal_actual": 150.5, "estado": "Óptimo"})
db_caudales.insertar("CANAL-002", {"caudal_actual": 80.0, "estado": "Bajo"})

arbol_tierras.raiz = arbol_tierras.insertar(arbol_tierras.raiz, "LOTE-100", {"propietario": "Juan", "hectareas": 2.5})
arbol_tierras.raiz = arbol_tierras.insertar(arbol_tierras.raiz, "LOTE-050", {"propietario": "Maria", "hectareas": 1.2})

red_riego.agregar_canal("Represa", "Canal Principal", 10)
red_riego.agregar_canal("Canal Principal", "LOTE-100", 5)
red_riego.agregar_canal("Canal Principal", "LOTE-050", 4)


def _recorrer_avl_inorden(nodo, acumulado):
    if not nodo:
        return
    _recorrer_avl_inorden(nodo.izquierda, acumulado)
    acumulado.append({"id_tierra": nodo.id_tierra, **nodo.datos})
    _recorrer_avl_inorden(nodo.derecha, acumulado)


def _obtener_todos_caudales():
    items = []
    for cubeta in db_caudales.tabla:
        for id_canal, datos in cubeta:
            items.append({"id_canal": id_canal, **datos})
    return items


def _obtener_todas_tierras():
    items = []
    _recorrer_avl_inorden(arbol_tierras.raiz, items)
    return items


def _insertar_o_actualizar_tierra(id_tierra, datos):
    existente = arbol_tierras.buscar(arbol_tierras.raiz, id_tierra)
    if existente:
        existente.datos = datos
    else:
        arbol_tierras.raiz = arbol_tierras.insertar(arbol_tierras.raiz, id_tierra, datos)


# --- RUTAS WEB Y DE LA API ---

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/caudales', methods=['GET'])
def listar_caudales():
    return jsonify({"status": "success", "data": _obtener_todos_caudales()})


@app.route('/api/caudal', methods=['POST'])
def guardar_caudal():
    payload = request.get_json(silent=True) or {}
    id_canal = (payload.get("id_canal") or "").strip()
    estado = (payload.get("estado") or "Óptimo").strip()
    try:
        caudal_actual = float(payload.get("caudal_actual"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Caudal inválido"}), 400

    if not id_canal:
        return jsonify({"status": "error", "message": "El ID del canal es obligatorio"}), 400

    db_caudales.insertar(id_canal, {"caudal_actual": caudal_actual, "estado": estado})
    return jsonify({"status": "success", "data": {"id_canal": id_canal, "caudal_actual": caudal_actual, "estado": estado}})


@app.route('/api/caudal/<id_canal>', methods=['GET'])
def buscar_caudal(id_canal):
    # Búsqueda Hash O(1)
    resultado = db_caudales.buscar(id_canal)
    if resultado:
        return jsonify({"status": "success", "data": resultado})
    return jsonify({"status": "error", "message": "Canal no encontrado"}), 404


@app.route('/api/tierras', methods=['GET'])
def listar_tierras():
    return jsonify({"status": "success", "data": _obtener_todas_tierras()})


@app.route('/api/tierra', methods=['POST'])
def guardar_tierra():
    payload = request.get_json(silent=True) or {}
    id_tierra = (payload.get("id_tierra") or "").strip()
    propietario = (payload.get("propietario") or "").strip()
    cultivo = (payload.get("cultivo") or "").strip()
    try:
        hectareas = float(payload.get("hectareas"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Hectáreas inválidas"}), 400

    if not id_tierra or not propietario:
        return jsonify({"status": "error", "message": "ID de tierra y propietario son obligatorios"}), 400

    datos = {"propietario": propietario, "hectareas": hectareas}
    if cultivo:
        datos["cultivo"] = cultivo
    _insertar_o_actualizar_tierra(id_tierra, datos)
    return jsonify({"status": "success", "data": {"id_tierra": id_tierra, **datos}})


@app.route('/api/tierra/<id_tierra>', methods=['GET'])
def buscar_tierra(id_tierra):
    # Búsqueda AVL O(log n)
    nodo = arbol_tierras.buscar(arbol_tierras.raiz, id_tierra)
    if nodo:
        return jsonify({"status": "success", "data": nodo.datos})
    return jsonify({"status": "error", "message": "Tierra no encontrada"}), 404


@app.route('/api/red', methods=['GET'])
def obtener_red():
    nodos = list(red_riego.adyacencia.keys())
    aristas = []
    for origen, vecinos in red_riego.adyacencia.items():
        for destino, peso in vecinos:
            aristas.append({"origen": origen, "destino": destino, "peso": peso})
    return jsonify({"status": "success", "nodos": nodos, "aristas": aristas})


@app.route('/api/canal_red', methods=['POST'])
def agregar_canal_red():
    payload = request.get_json(silent=True) or {}
    origen = (payload.get("origen") or "").strip()
    destino = (payload.get("destino") or "").strip()
    try:
        peso = float(payload.get("peso"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Peso/distancia inválido"}), 400

    if not origen or not destino or peso < 0:
        return jsonify({"status": "error", "message": "Origen, destino y peso positivo son obligatorios"}), 400

    red_riego.agregar_canal(origen, destino, peso)
    return jsonify({"status": "success", "data": {"origen": origen, "destino": destino, "peso": peso}})


@app.route('/api/ruta_riego/<inicio>/<fin>', methods=['GET'])
def calcular_ruta(inicio, fin):
    # Algoritmo Dijkstra en Grafo
    if inicio not in red_riego.adyacencia or fin not in red_riego.adyacencia:
        return jsonify({"status": "error", "message": "Nodo de inicio o fin no existe en la red"}), 404
    try:
        ruta, distancia = red_riego.ruta_mas_corta(inicio, fin)
        if distancia == float('infinity'):
            return jsonify({"status": "error", "message": f"No existe ruta de {inicio} a {fin}"}), 404
        return jsonify({"status": "success", "ruta": ruta, "costo_total": distancia})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/afectados/<nodo>', methods=['GET'])
def verificar_afectados(nodo):
    if nodo not in red_riego.adyacencia:
        return jsonify({"status": "error", "message": "El nodo no existe en la red"}), 404
    afectados = sorted(red_riego.bfs_verificar_afectados(nodo))
    return jsonify({"status": "success", "nodo_caido": nodo, "afectados": afectados})


@app.route('/api/plantilla_excel', methods=['GET'])
def descargar_plantilla_excel():
    wb = Workbook()

    ws_caudales = wb.active
    ws_caudales.title = "Caudales"
    ws_caudales.append(["id_canal", "caudal_actual", "estado"])
    ws_caudales.append(["CANAL-001", 150.5, "Óptimo"])
    ws_caudales.append(["CANAL-002", 80.0, "Bajo"])
    ws_caudales.append(["CANAL-003", 35.0, "Crítico"])

    ws_tierras = wb.create_sheet("Tierras")
    ws_tierras.append(["id_tierra", "propietario", "hectareas", "cultivo"])
    ws_tierras.append(["LOTE-100", "Juan", 2.5, "Maíz"])
    ws_tierras.append(["LOTE-050", "Maria", 1.2, "Arroz"])
    ws_tierras.append(["LOTE-150", "Carlos", 4.0, "Caña"])

    ws_red = wb.create_sheet("Red")
    ws_red.append(["origen", "destino", "peso"])
    ws_red.append(["Represa", "Canal Principal", 10])
    ws_red.append(["Canal Principal", "LOTE-100", 5])
    ws_red.append(["Canal Principal", "LOTE-050", 4])
    ws_red.append(["LOTE-100", "LOTE-150", 3])

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="plantilla_riego.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route('/api/cargar_excel', methods=['POST'])
def cargar_excel():
    global db_caudales, arbol_tierras, red_riego

    archivo = request.files.get("archivo")
    if not archivo or not archivo.filename:
        return jsonify({"status": "error", "message": "Debes seleccionar un archivo .xlsx"}), 400

    if not archivo.filename.lower().endswith(".xlsx"):
        return jsonify({"status": "error", "message": "El archivo debe tener extensión .xlsx"}), 400

    reemplazar = (request.form.get("reemplazar") or "").lower() == "true"

    try:
        wb = load_workbook(filename=BytesIO(archivo.read()), data_only=True)
    except Exception as exc:
        return jsonify({"status": "error", "message": f"No se pudo leer el Excel: {exc}"}), 400

    if reemplazar:
        db_caudales = TablaHashCaudales()
        arbol_tierras = ArbolAVLTierras()
        red_riego = GrafoRiego()

    resumen = {
        "caudales_cargados": 0,
        "tierras_cargadas": 0,
        "canales_red_cargados": 0,
        "errores": [],
    }

    for nombre_hoja in wb.sheetnames:
        ws = wb[nombre_hoja]
        filas = list(ws.iter_rows(values_only=True))
        if not filas:
            continue

        encabezados = [str(c).strip().lower() if c is not None else "" for c in filas[0]]
        idx = {col: i for i, col in enumerate(encabezados) if col}
        hoja_norm = nombre_hoja.strip().lower()

        es_caudales = hoja_norm == "caudales" or {"id_canal", "caudal_actual"}.issubset(idx.keys())
        es_tierras = hoja_norm == "tierras" or {"id_tierra", "propietario", "hectareas"}.issubset(idx.keys())
        es_red = hoja_norm == "red" or {"origen", "destino", "peso"}.issubset(idx.keys())

        for num_fila, fila in enumerate(filas[1:], start=2):
            if not fila or all(v is None or str(v).strip() == "" for v in fila):
                continue

            if es_caudales and {"id_canal", "caudal_actual"}.issubset(idx.keys()):
                try:
                    id_canal = str(fila[idx["id_canal"]] or "").strip()
                    caudal = float(fila[idx["caudal_actual"]])
                    estado_val = fila[idx["estado"]] if "estado" in idx and idx["estado"] < len(fila) else None
                    estado = str(estado_val).strip() if estado_val is not None and str(estado_val).strip() else "Óptimo"
                    if not id_canal:
                        raise ValueError("id_canal vacío")
                    db_caudales.insertar(id_canal, {"caudal_actual": caudal, "estado": estado})
                    resumen["caudales_cargados"] += 1
                except Exception as exc:
                    resumen["errores"].append(f"{nombre_hoja} fila {num_fila}: {exc}")

            elif es_tierras and {"id_tierra", "propietario", "hectareas"}.issubset(idx.keys()):
                try:
                    id_tierra = str(fila[idx["id_tierra"]] or "").strip()
                    propietario = str(fila[idx["propietario"]] or "").strip()
                    hectareas = float(fila[idx["hectareas"]])
                    cultivo_val = fila[idx["cultivo"]] if "cultivo" in idx and idx["cultivo"] < len(fila) else None
                    cultivo = str(cultivo_val).strip() if cultivo_val is not None and str(cultivo_val).strip() else ""
                    if not id_tierra or not propietario or hectareas <= 0:
                        raise ValueError("datos de tierra inválidos")
                    datos = {"propietario": propietario, "hectareas": hectareas}
                    if cultivo:
                        datos["cultivo"] = cultivo
                    _insertar_o_actualizar_tierra(id_tierra, datos)
                    resumen["tierras_cargadas"] += 1
                except Exception as exc:
                    resumen["errores"].append(f"{nombre_hoja} fila {num_fila}: {exc}")

            elif es_red and {"origen", "destino", "peso"}.issubset(idx.keys()):
                try:
                    origen = str(fila[idx["origen"]] or "").strip()
                    destino = str(fila[idx["destino"]] or "").strip()
                    peso = float(fila[idx["peso"]])
                    if not origen or not destino or peso < 0:
                        raise ValueError("datos de red inválidos")
                    red_riego.agregar_canal(origen, destino, peso)
                    resumen["canales_red_cargados"] += 1
                except Exception as exc:
                    resumen["errores"].append(f"{nombre_hoja} fila {num_fila}: {exc}")

    return jsonify({"status": "success", "resumen": resumen})


@app.route('/api/analisis', methods=['GET'])
def analizar_datos():
    caudales = _obtener_todos_caudales()
    tierras = _obtener_todas_tierras()
    nodos = list(red_riego.adyacencia.keys())
    total_aristas = sum(len(v) for v in red_riego.adyacencia.values())

    # Análisis de caudales
    if caudales:
        valores_caudal = [c["caudal_actual"] for c in caudales]
        promedio_caudal = round(sum(valores_caudal) / len(valores_caudal), 2)
        canal_max = max(caudales, key=lambda c: c["caudal_actual"])
        canal_min = min(caudales, key=lambda c: c["caudal_actual"])
        conteo_estados = {}
        alertas_caudal = []
        for c in caudales:
            est = c.get("estado", "Desconocido")
            conteo_estados[est] = conteo_estados.get(est, 0) + 1
            if any(p in est.lower() for p in ("bajo", "crítico", "critico")):
                alertas_caudal.append(c)
    else:
        promedio_caudal = 0
        canal_max = None
        canal_min = None
        conteo_estados = {}
        alertas_caudal = []

    # Análisis de tierras
    if tierras:
        total_hectareas = round(sum(t["hectareas"] for t in tierras), 2)
        promedio_hectareas = round(total_hectareas / len(tierras), 2)
        lote_mayor = max(tierras, key=lambda t: t["hectareas"])
        cultivos = {}
        for t in tierras:
            cult = t.get("cultivo")
            if cult:
                cultivos[cult] = round(cultivos.get(cult, 0) + t["hectareas"], 2)
    else:
        total_hectareas = 0
        promedio_hectareas = 0
        lote_mayor = None
        cultivos = {}

    # Cobertura de lotes en la red
    lotes_sin_conexion = [t["id_tierra"] for t in tierras if t["id_tierra"] not in red_riego.adyacencia]

    return jsonify({
        "status": "success",
        "analisis": {
            "caudales": {
                "total": len(caudales),
                "promedio": promedio_caudal,
                "maximo": canal_max,
                "minimo": canal_min,
                "por_estado": conteo_estados,
                "alertas": alertas_caudal,
            },
            "tierras": {
                "total": len(tierras),
                "total_hectareas": total_hectareas,
                "promedio_hectareas": promedio_hectareas,
                "lote_mayor": lote_mayor,
                "hectareas_por_cultivo": cultivos,
            },
            "red": {
                "total_nodos": len(nodos),
                "total_canales": total_aristas,
                "lotes_sin_conexion": lotes_sin_conexion,
            },
        },
    })


if __name__ == '__main__':
    app.run(debug=True)
