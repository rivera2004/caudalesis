class NodoAVL:
    def __init__(self, id_tierra, datos):
        self.id_tierra = id_tierra
        self.datos = datos
        self.izquierda = None
        self.derecha = None
        self.altura = 1

class ArbolAVLTierras:
    def __init__(self):
        self.raiz = None

    def _altura(self, nodo):
        if not nodo: return 0
        return nodo.altura

    def _balance(self, nodo):
        if not nodo: return 0
        return self._altura(nodo.izquierda) - self._altura(nodo.derecha)

    def _rotacion_derecha(self, z):
        y = z.izquierda
        T3 = y.derecha
        # Rotación
        y.derecha = z
        z.izquierda = T3
        # Actualizar alturas
        z.altura = 1 + max(self._altura(z.izquierda), self._altura(z.derecha))
        y.altura = 1 + max(self._altura(y.izquierda), self._altura(y.derecha))
        return y

    def _rotacion_izquierda(self, z):
        y = z.derecha
        T2 = y.izquierda
        # Rotación
        y.izquierda = z
        z.derecha = T2
        # Actualizar alturas
        z.altura = 1 + max(self._altura(z.izquierda), self._altura(z.derecha))
        y.altura = 1 + max(self._altura(y.izquierda), self._altura(y.derecha))
        return y

    def insertar(self, nodo_raiz, id_tierra, datos):
        # 1. Inserción normal de BST
        if not nodo_raiz:
            return NodoAVL(id_tierra, datos)
        elif id_tierra < nodo_raiz.id_tierra:
            nodo_raiz.izquierda = self.insertar(nodo_raiz.izquierda, id_tierra, datos)
        else:
            nodo_raiz.derecha = self.insertar(nodo_raiz.derecha, id_tierra, datos)

        # 2. Actualizar altura
        nodo_raiz.altura = 1 + max(self._altura(nodo_raiz.izquierda), self._altura(nodo_raiz.derecha))

        # 3. Obtener el factor de balance
        balance = self._balance(nodo_raiz)

        # 4. Casos de desbalance (Rotaciones AVL)
        # Izquierda-Izquierda
        if balance > 1 and id_tierra < nodo_raiz.izquierda.id_tierra:
            return self._rotacion_derecha(nodo_raiz)
        # Derecha-Derecha
        if balance < -1 and id_tierra > nodo_raiz.derecha.id_tierra:
            return self._rotacion_izquierda(nodo_raiz)
        # Izquierda-Derecha
        if balance > 1 and id_tierra > nodo_raiz.izquierda.id_tierra:
            nodo_raiz.izquierda = self._rotacion_izquierda(nodo_raiz.izquierda)
            return self._rotacion_derecha(nodo_raiz)
        # Derecha-Izquierda
        if balance < -1 and id_tierra < nodo_raiz.derecha.id_tierra:
            nodo_raiz.derecha = self._rotacion_derecha(nodo_raiz.derecha)
            return self._rotacion_izquierda(nodo_raiz)

        return nodo_raiz

    def buscar(self, nodo_raiz, id_tierra):
        if not nodo_raiz or nodo_raiz.id_tierra == id_tierra:
            return nodo_raiz
        if id_tierra < nodo_raiz.id_tierra:
            return self.buscar(nodo_raiz.izquierda, id_tierra)
        return self.buscar(nodo_raiz.derecha, id_tierra)