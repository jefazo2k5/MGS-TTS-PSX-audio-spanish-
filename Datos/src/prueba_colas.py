"""Comprobaciones sin discos para las colas de voz y los cortes de pausa."""
import unittest
import numpy as np
from colas_voz import decidir, marcar_limite, cruzar_pausa, espacios, PASO
from mgs_uno import _montar


class PruebaColas(unittest.TestCase):
    def setUp(self):
        self.q = 10*PASO
        t = np.arange(47*PASO, dtype='f')/PASO - 10
        x = .06*np.exp(-.12*t)*np.sin(.71*t*PASO)
        self.x = np.stack((x, .38*x), axis=1)
        self.b = dict(fuente='toma', accion='ES', inicio=0.,
                      receta=dict(psx_f=[0,self.q], salida_f=[0,self.q],
                                  ventana_psx_f=[0,len(x)]))

    def cola(self, margen=12000):
        return decidir(self.x, self.b, (margen, len(self.x)), 1)[0]

    def test_sin_salto(self):
        y = self.cola()
        self.assertEqual(len(y),24*PASO)
        np.testing.assert_array_equal(y[0],self.x[self.q])
        np.testing.assert_array_equal(y[-1],[0.,0.])
        np.testing.assert_allclose(y[:,1], .38*y[:,0], atol=1e-7)
        self.assertEqual(len(self.cola(8*PASO)), 8*PASO)
        self.assertIsNone(self.cola(2*PASO))

    def test_estable_o_silencio(self):
        self.x[:] = .04
        self.assertIsNone(self.cola())
        self.x[:] = 0.
        self.assertIsNone(self.cola())

    def test_ataque(self):
        self.x[self.q+10*PASO:] *= 15
        y = self.cola()
        self.assertTrue(y is None or len(y)<=8*PASO)
        self.x[self.q:] *= 10
        self.assertIsNone(self.cola())

    def test_final_archivo(self):
        self.x = self.x[:self.q]
        self.assertIsNone(self.cola())

    def test_marcas(self):
        marcar_limite(self.b,[(1,'',.04,.09),(2,'',.22,.31)])
        self.assertLessEqual(self.b['limite_cola_f'],round(.185*44100)+1)
        siguiente = dict(accion='FONDO', inicio=.135)
        f = dict(n=len(self.x), bloques=[self.b,siguiente])
        self.assertIsNone(decidir(self.x,self.b,espacios(f)[0],1)[0])
        marcar_limite(self.b,[(1,'',.09,.11)])
        self.assertEqual(self.b['limite_cola_f'], self.q)

    def test_pausa(self):
        x = np.full((12000,2), .003, dtype='f')
        d = dict(psx_f=[0,len(x)], cambios=[dict(corte_f=[4000,7000], insertar_f=0)],
                 pausas=[dict(interior_f=[3000,8000])])
        log = {}
        y = _montar(x,d,log,1)
        self.assertEqual(len(y),9000)
        self.assertEqual(log['empalmes'][0]['cruce_f'],618)
        np.testing.assert_allclose(y,.003,atol=1.e-8)
        x[4000:4300] = .25
        self.assertIsNone(cruzar_pausa(x,4000,7000,309,d['pausas']))
        self.assertIsNone(cruzar_pausa(x,4000,7000,309,[]))


if __name__ == '__main__':
    unittest.main()
