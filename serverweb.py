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

# --- RUTAS DE LA API ---

@app.route('/')
def index():
    return "<h1>Bienvenido al Sistema de Gestión de Riego</h1><p>Usa /api/... para probar las estructuras.</p>"

@app.route('/api/caudal/<id_canal>', methods=['GET'])
def buscar_caudal(id_canal):
    # Búsqueda Hash O(1)
    resultado = db_caudales.buscar(id_canal)
    if resultado:
        return jsonify({"status": "success", "data": resultado})
    return jsonify({"status": "error", "message": "Canal no encontrado"}), 404

@app.route('/api/tierra/<id_tierra>', methods=['GET'])
def buscar_tierra(id_tierra):
    # Búsqueda AVL O(log n)
    nodo = arbol_tierras.buscar(arbol_tierras.raiz, id_tierra)
    if nodo:
        return jsonify({"status": "success", "data": nodo.datos})
    return jsonify({"status": "error", "message": "Tierra no encontrada"}), 404

@app.route('/api/ruta_riego/<inicio>/<fin>', methods=['GET'])
def calcular_ruta(inicio, fin):
    # Algoritmo Dijkstra en Grafo
    try:
        ruta, distancia = red_riego.ruta_mas_corta(inicio, fin)
        return jsonify({"status": "success", "ruta": ruta, "costo_total": distancia})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)