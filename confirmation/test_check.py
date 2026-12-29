import unittest
from pathlib import Path
from check import read, verify

class Evidence(unittest.TestCase):
    def setUp(self):
        self.inputs = [read(Path(__file__).parent,n+'.csv') for n in ('events','trace','final')]

    def test_original(self):
        self.assertEqual(verify(*self.inputs),[('order',4,2), ('version',1,0)])

    def test_alterations(self):
        for table,row,field,value in [(0,0,'jan08','10'),(1,6,'short','0'),(1,12,'tasks','0'),
                (1,15,'result','write'),(2,3,'deadline','2027-01-15'),(2,4,'received','1'),
                (2,2,'line','1'),(2,5,'review_tasks','1')]:
            with self.subTest(field=field):
                self.setUp()
                self.inputs[table][row][field]=value
                with self.assertRaises(ValueError):
                    verify(*self.inputs)

if __name__=='__main__':
    unittest.main()
