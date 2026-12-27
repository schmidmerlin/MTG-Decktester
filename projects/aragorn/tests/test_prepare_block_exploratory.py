import random,unittest
from run_block_exploratory import swap_count,select

class BlockSelectionTests(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual([swap_count(n) for n in (0,1,2,5,6,15,16,30,31,50,51,75,76,82)],
                         [0,1,1,2,3,3,5,5,6,6,8,8,10,10])
    def test_priority_land_and_singleton(self):
        main=['L'+str(i) for i in range(20)]+['M'+str(i) for i in range(30)]
        side=['Lx','Ly','A','B','C','D']
        land=lambda n:n.startswith('L')
        for seed in range(20):
            v=select(main,side,3,{'Lx','B'},random.Random(seed),land,0,lambda d:str(d))
            self.assertTrue({'Lx','B'}<=set(v['added']))
            self.assertEqual(len(set(v['removed'])),3)
            self.assertEqual(sum(map(land,v['added'])),sum(map(land,v['removed'])))
            self.assertEqual(len((set(main)-set(v['removed']))|set(v['added'])),len(main))
    def test_fill_with_covered(self):
        v=select(['M1','M2','M3'],['A','B','C'],2,{'A'},random.Random(4),lambda n:False,0,str)
        self.assertIn('A',v['added'])
        self.assertEqual(len(v['added']),2)
if __name__=='__main__':unittest.main()
