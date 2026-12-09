from flask import Flask, render_template, request, jsonify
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


# --- RUTAS WEB Y DE LA API ---

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/caudales', methods=['GET'])
def listar_caudales():
    items = []
    for cubeta in db_caudales.tabla:
        for id_canal, datos in cubeta:
            items.append({"id_canal": id_canal, **datos})
    return jsonify({"status": "success", "data": items})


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
    items = []
    _recorrer_avl_inorden(arbol_tierras.raiz, items)
    return jsonify({"status": "success", "data": items})


@app.route('/api/tierra', methods=['POST'])
def guardar_tierra():
    payload = request.get_json(silent=True) or {}
    id_tierra = (payload.get("id_tierra") or "").strip()
    propietario = (payload.get("propietario") or "").strip()
    try:
        hectareas = float(payload.get("hectareas"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Hectáreas inválidas"}), 400

    if not id_tierra or not propietario:
        return jsonify({"status": "error", "message": "ID de tierra y propietario son obligatorios"}), 400

    existente = arbol_tierras.buscar(arbol_tierras.raiz, id_tierra)
    if existente:
        existente.datos = {"propietario": propietario, "hectareas": hectareas}
    else:
        arbol_tierras.raiz = arbol_tierras.insertar(
            arbol_tierras.raiz, id_tierra, {"propietario": propietario, "hectareas": hectareas}
        )
    return jsonify({"status": "success", "data": {"id_tierra": id_tierra, "propietario": propietario, "hectareas": hectareas}})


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


if __name__ == '__main__':
    app.run(debug=True)
