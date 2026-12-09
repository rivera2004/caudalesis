import heapq

class GrafoRiego:
    def __init__(self):
        # Diccionario: Nodo -> Lista de tuplas (vecino, peso)
        self.adyacencia = {}

    def agregar_nodo(self, nodo):
        if nodo not in self.adyacencia:
            self.adyacencia[nodo] = []

    def agregar_canal(self, origen, destino, peso):
        """Grafo dirigido: el agua fluye de origen a destino."""
        self.agregar_nodo(origen)
        self.agregar_nodo(destino)
        self.adyacencia[origen].append((destino, peso))

    def bfs_verificar_afectados(self, nodo_caido):
        """Si un canal se rompe, ver qué nodos dejan de recibir agua (Recorrido)."""
        visitados = set()
        cola = [nodo_caido]
        visitados.add(nodo_caido)

        while cola:
            actual = cola.pop(0)
            for vecino, _ in self.adyacencia.get(actual, []):
                if vecino not in visitados:
                    visitados.add(vecino)
                    cola.append(vecino)
        return visitados

    def ruta_mas_corta(self, inicio, fin):
        """Algoritmo de Dijkstra para encontrar la ruta más corta."""
        distancias = {nodo: float('infinity') for nodo in self.adyacencia}
        distancias[inicio] = 0
        pq = [(0, inicio)]
        anteriores = {nodo: None for nodo in self.adyacencia}

        while pq:
            distancia_actual, nodo_actual = heapq.heappop(pq)

            if nodo_actual == fin:
                break

            if distancia_actual > distancias[nodo_actual]:
                continue

            for vecino, peso in self.adyacencia[nodo_actual]:
                distancia = distancia_actual + peso
                if distancia < distancias[vecino]:
                    distancias[vecino] = distancia
                    anteriores[vecino] = nodo_actual
                    heapq.heappush(pq, (distancia, vecino))

        # Reconstruir la ruta
        ruta = []
        actual = fin
        while actual is not None:
            ruta.insert(0, actual)
            actual = anteriores[actual]

        return ruta, distancias[fin]