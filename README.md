# Sistema de Gestión de Riego (`caudalesis`)

Proyecto en Python con Flask que integra tres estructuras de datos fundamentales (**Tabla Hash**, **Árbol AVL** y **Grafo dirigido ponderado**) para gestionar caudales de canales, parcelas/lotes de tierra y rutas de distribución de agua.

---

## Estructura del proyecto

```text
caudalesis/
├── Hash.py        # Tabla Hash para consultar caudales de canales
├── geobase.py     # Árbol AVL para indexar y buscar lotes de tierra
├── riegoGraf.py   # Grafo dirigido para modelar la red de canales y rutas
└── serverweb.py   # Servidor web Flask que conecta las tres estructuras
```

---

## Explicación del código

### 1. `Hash.py` — Tabla Hash de Caudales (`TablaHashCaudales`)
Almacena y consulta información de caudales por ID de canal en tiempo promedio $O(1)$.

- **`__init__(self, tamanio=50)`**: Crea la tabla como una lista de 50 cubetas (listas vacías) para manejar colisiones mediante **encadenamiento**.
- **`_funcion_hash(self, llave)`**: Suma los códigos ASCII (`ord(c)`) de cada carácter del ID del canal y aplica módulo `tamanio` (`suma % self.tamanio`) para obtener el índice.
- **`insertar(self, id_canal, datos_caudal)`**: Calcula el índice con `_funcion_hash`. Si `id_canal` ya existe en esa cubeta, actualiza su valor; si no, agrega la tupla `(id_canal, datos_caudal)`.
- **`buscar(self, id_canal)`**: Calcula el índice y recorre la cubeta correspondiente buscando la llave; devuelve el diccionario de datos o `None` si no existe.
- **`redificar(self, id_canal, nuevo_caudal)`**: Busca el canal y, si existe, actualiza `datos['caudal_actual'] = nuevo_caudal` devolviendo `True` (o `False` si no se encontró).

---

### 2. `geobase.py` — Árbol AVL de Tierras (`NodoAVL`, `ArbolAVLTierras`)
Mantiene los lotes de tierra ordenados por `id_tierra` en un árbol binario de búsqueda **autobalanceado** (AVL), garantizando búsquedas e inserciones en $O(\log n)$.

- **`NodoAVL`**: Representa cada lote con `id_tierra`, `datos` (por ejemplo propietario y hectáreas), referencias `izquierda`/`derecha` y `altura` (inicia en `1`).
- **`_altura(nodo)` y `_balance(nodo)`**: Devuelven la altura del nodo (`0` si es `None`) y el factor de balance (`altura(izquierda) - altura(derecha)`).
- **`_rotacion_derecha(z)` y `_rotacion_izquierda(z)`**: Reequilibran subárboles cuando el factor de balance sale del rango `[-1, 1]` y actualizan las alturas.
- **`insertar(self, nodo_raiz, id_tierra, datos)`**:
  1. Inserta recursivamente como un BST según la comparación de `id_tierra`.
  2. Actualiza la altura del nodo actual.
  3. Calcula el factor de balance y aplica la rotación necesaria para los 4 casos de desbalance: Izquierda-Izquierda, Derecha-Derecha, Izquierda-Derecha y Derecha-Izquierda.
- **`buscar(self, nodo_raiz, id_tierra)`**: Búsqueda binaria recursiva que devuelve el `NodoAVL` encontrado o `None`.

---

### 3. `riegoGraf.py` — Grafo de la Red de Riego (`GrafoRiego`)
Modela la red hidráulica como un **grafo dirigido con pesos** usando una lista de adyacencia (`self.adyacencia`), donde cada arista representa un canal desde un origen hacia un destino con un costo/peso.

- **`agregar_nodo(self, nodo)`**: Registra un nodo en `self.adyacencia` si aún no existe.
- **`agregar_canal(self, origen, destino, peso)`**: Asegura que ambos nodos existan y agrega la arista dirigida `(destino, peso)` a la lista de `origen`.
- **`bfs_verificar_afectados(self, nodo_caido)`**: Realiza un recorrido en anchura (**BFS**) a partir de `nodo_caido` para devolver el conjunto (`set`) de nodos aguas abajo que dejarían de recibir agua si ese punto falla.
- **`ruta_mas_corta(self, inicio, fin)`**: Implementa el **algoritmo de Dijkstra** usando una cola de prioridad (`heapq`) para calcular la ruta de menor costo desde `inicio` hasta `fin`, reconstruyendo el camino mediante el diccionario `anteriores` y devolviendo `(ruta, distancia_total)`.

---

### 4. `serverweb.py` — API Web con Flask
Conecta los tres módulos anteriores en una aplicación Flask:

1. **Importación e inicialización**:
   Importa `TablaHashCaudales` (`Hash.py`), `ArbolAVLTierras` y `NodoAVL` (`geobase.py`), y `GrafoRiego` (`riegoGraf.py`), e instancia las estructuras globales `db_caudales`, `arbol_tierras` y `red_riego`.
2. **Datos iniciales de prueba**:
   - Canales en la tabla hash: `"CANAL-001"` (`150.5`, `"Óptimo"`) y `"CANAL-002"` (`80.0`, `"Bajo"`).
   - Lotes en el árbol AVL: `"LOTE-100"` (`"Juan"`, `2.5` ha) y `"LOTE-050"` (`"Maria"`, `1.2` ha).
   - Red de riego en el grafo: `"Represa"` → `"Canal Principal"` (peso `10`), `"Canal Principal"` → `"LOTE-100"` (peso `5`) y `"Canal Principal"` → `"LOTE-050"` (peso `4`).
3. **Rutas disponibles**:
   - `GET /`: Mensaje de bienvenida.
   - `GET /api/caudal/<id_canal>`: Consulta un canal en la Tabla Hash (`db_caudales.buscar`).
   - `GET /api/tierra/<id_tierra>`: Consulta un lote en el Árbol AVL (`arbol_tierras.buscar`).
   - `GET /api/ruta_riego/<inicio>/<fin>`: Calcula la ruta más corta y su costo total con Dijkstra (`red_riego.ruta_mas_corta`).

---

## Cómo ejecutar el servidor

1. Asegúrate de tener **Flask** instalado:
   ```bash
   pip install flask
   ```
2. Inicia el servidor desde la carpeta del proyecto:
   ```bash
   python serverweb.py
   ```
3. Prueba los endpoints en el navegador o con `curl`:
   - `http://127.0.0.1:5000/`
   - `http://127.0.0.1:5000/api/caudal/CANAL-001`
   - `http://127.0.0.1:5000/api/tierra/LOTE-100`
   - `http://127.0.0.1:5000/api/ruta_riego/Represa/LOTE-100`
