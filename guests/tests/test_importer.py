import os
from django.test import TestCase
from guests.csv_import import import_guests, export_guests
from guests.models import Guest


class GuestImporterTest(TestCase):

    @classmethod
    def setUpClass(cls):
        super(GuestImporterTest, cls).setUpClass()
        cls.path = os.path.join(os.path.dirname(__file__), 'data', 'guests-test.csv')

    def setUp(self):
        import_guests(self.path)

    def test_import(self):
        names = sorted(Guest.objects.values_list('first_name', 'last_name'))
        self.assertEqual(names, [
            ('Catelyn', 'Stark'),
            ('Mauricio', 'Margain Jr'),
            ('Ned', 'Stark'),
            ('Tyrion', 'Lannister'),
        ])

    def test_import_idempotent(self):
        for i in range(3):
            import_guests(self.path)
        self.assertEqual(4, Guest.objects.count())

    def test_export(self):
        Guest.objects.filter(first_name='Ned').update(is_attending=True)
        rows = export_guests().getvalue().splitlines()
        self.assertEqual(rows[0], 'first_name,last_name,is_attending')
        self.assertIn('Ned,Stark,True', rows)
        self.assertIn('Tyrion,Lannister,', rows)
