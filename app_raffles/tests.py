#app_rafles/tests.py
from django.test import TestCase

# Create your tests here.
class TesteBasico(TestCase):
    def test_soma(self):
        self.assertEqual(1 + 1, 2)