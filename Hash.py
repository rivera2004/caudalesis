class TablaHashCaudales:
    def __init__(self, tamanio=50):
        self.tamanio = tamanio
        # Inicializamos la tabla con listas vacías para manejar colisiones
        self.tabla = [[] for _ in range(tamanio)]

    def _funcion_hash(self, llave):
        """Convierte el ID del canal (string) en un índice numérico."""
        # Usamos el valor ASCII de los caracteres y el operador módulo
        suma = sum(ord(c) for c in llave)
        return suma % self.tamanio

    def insertar(self, id_canal, datos_caudal):
        """Inserta o actualiza un caudal. Manejo de colisiones por encadenamiento."""
        indice = self._funcion_hash(id_canal)

        # Revisamos si el canal ya existe en esa posición (colisión)
        for i, (k, v) in enumerate(self.tabla[indice]):
            if k == id_canal:
                self.tabla[indice][i] = (id_canal, datos_caudal) # Actualiza
                return
        self.tabla[indice].append((id_canal, datos_caudal)) # Inserta nuevo

    def buscar(self, id_canal):
        """Búsqueda en O(1) promedio."""
        indice = self._funcion_hash(id_canal)
        for k, v in self.tabla[indice]:
            if k == id_canal:
                return v
        return None # No encontrado

    def redificar(self, id_canal, nuevo_caudal):
        """Modifica el caudal de un canal existente."""
        datos = self.buscar(id_canal)
        if datos:
            datos['caudal_actual'] = nuevo_caudal
            # Aquí podrías guardar un historial de cambios
            return True
        return False