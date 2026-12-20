import unittest
from ipsesita import responder, PREGUNTAS, AYUDA, NO


class Pruebas(unittest.TestCase):
    def test_menu(self):
        self.assertEqual(len(PREGUNTAS), 15)
        for numero, pregunta in enumerate(PREGUNTAS, 1):
            with self.subTest(numero=numero):
                respuesta = responder(pregunta)
                self.assertIn("[", respuesta)
                self.assertEqual(respuesta, responder(str(numero)))

    def test_limites(self):
        self.assertEqual(responder("What is the balance for ICA?"), AYUDA)
        self.assertEqual(responder("Saldo del cliente INEXISTENTE"), NO)
        self.assertIn("NIT/CC", responder("Saldo del cliente HSL"))
        self.assertIn("inequívoco", responder("Pagos del usuario DCB"))
        self.assertIn("567.628.775,00", responder("Cuánto se consignó para la factura 4616"))
        self.assertIn("Pendiente por aplicar", responder("Pago de factura X--WX4685"))
        self.assertEqual(responder("¿Qué saldo quedaría si el cliente ICA paga el 120%?"), NO)

    def test_conversacion(self):
        self.assertIn("¡Sí! Estoy aquí", responder("sigues ahi"))
        self.assertIn("¡Hola! Soy Ipsesita", responder("holaaa"))

    def test_estadisticas_cartera(self):
        casos = {
            "cuantos son los clientes que presentan cartera": "Clientes con cartera: 40",
            "promedio de cartera por cliente": "Promedio de saldo de cartera por cliente:",
            "saldo de cartera de cada cliente": "Saldo de cartera por cliente",
            "usuario con mas facturas": "Usuario con más facturas:",
            "usuario con mayor saldo": "Usuario con mayor saldo acumulado:",
            "que valor pagaron en 2018": "Valor total legalizado en pagos RBT de 2018:",
            "promedio de facturas pagadas": "Promedio legalizado por factura pagada en 2018:",
            "cliente con menor saldo": "Cliente con menor saldo:",
            "factura no aplicada con mayor saldo": "Factura no aplicada con mayor valor legalizado:",
        }
        for pregunta, esperado in casos.items():
            with self.subTest(pregunta=pregunta):
                self.assertIn(esperado, responder(pregunta))

    def test_cruces_rbt(self):
        self.assertIn("103 pagos cruzan", responder("cuales pagos RBT quedaron sin cruzar"))
        self.assertIn("1461", responder("cuales facturas estan por aplicar"))
        self.assertIn("Pago más alto registrado:", responder("pago mas alto"))
        self.assertIn("radicado", responder("radicado pagado"))
        self.assertIn("Fecha registrada de pago", responder("fecha de pago factura 4616"))
        self.assertIn("1564 facturas", responder("curante el 2018 cuantas facturan pagadas"))
        self.assertIn("1564 facturas", responder("durante el 2018 cuantos pagos realizaron"))
        self.assertIn("$457.861.383,00", responder("cual fue el valor de los pagos realizados en 2018"))

    def test_documentos_word_pdf(self):
        casos = {
            "que ajustes se solicitaron para facturacion de evento": "facturación de evento",
            "que campos adicionales se deben incluir en el comprobante": "3 diagnósticos",
            "como se corrige una formula digitada incorrectamente": "ajuste de entrada",
            "que se definio para el manejo de copagos": "caja por punto",
            "que se solicito para automatizar la facturacion incluyendo LMA": "LMA",
            "que se establecio para el manejo de cajas y unidades": "CAJAS y UNIDADES",
            "que opciones manejan presentacion en caja": "Compras, traslados",
            "que opcion permite gentar unidades": "única opción de generar unidades",
            "que se solicito en el oficio": "proyección y ejecución de pagos",
            "cual era el valor de la morosidad informada": "53.129.121.214",
            "cual es el valor actualizado de la cartera mencionado": "80.442.486.904",
            "que entidad presenta la morosidad": "Secretaría de Salud Departamental",
            "que ocurrio despues de no recibir una respuesta satisfactoria": "cierre de servicios",
            "cuando se notifico el cierre de servicios": "28 de febrero de 2019",
            "a que usuarios o servicios afectaba la comunicacion": "usuarios de EPS",
            "que entidad fue notificada": "Gobernación",
            "que medida persuasiva se utilizo frente al incumplimiento": "proyección y ejecución de pagos",
        }
        for pregunta, esperado in casos.items():
            with self.subTest(pregunta=pregunta):
                self.assertIn(esperado, responder(pregunta))

    def test_caja_y_cajas(self):
        plural = responder("que se establecio para el manejo de cajas y unidades")
        singular = responder("que se establecio para el manejo de caja y unidades")
        self.assertIn("CAJAS y UNIDADES", plural)
        self.assertEqual(plural, singular)
        self.assertEqual(responder("caja"), responder("cajas"))
        self.assertIn("CAJAS y UNIDADES", responder("cajas"))
