import unittest
from .sideboard_preflight import audit, load_pool, require_ready
from .sideboard_swaps import make_variant


class SideboardTests(unittest.TestCase):
    def test_pool_and_sections(self):
        zones, board, lands, data = load_pool()
        self.assertEqual((len(zones['Maindeck']), len(board), len(lands)), (99, 50, 12))
        self.assertEqual(len(data), 62)
        self.assertIn('Ojer Axonil, Deepest Might', board)
        self.assertIn('Ancient Tomb', lands)
        self.assertEqual(zones['Commander'], ['Zurgo Stormrender'])

    def test_identity_alias_and_double_face(self):
        _, _, _, data = load_pool()
        self.assertEqual(data['Mayor Tong of Chin Village']['name'], 'Drannith Magistrate')
        self.assertIn('Land', data['Ojer Axonil, Deepest Might']['type_line'])

    def test_seeded_variants_preserve_size_and_exclude_lands(self):
        zones, board, lands, _ = load_pool()
        a = make_variant(123, require_verified=False)
        self.assertEqual(a, make_variant(123, require_verified=False))
        self.assertEqual(len(a['maindeck']), 99)
        self.assertEqual(len(set(a['in'])), 6)
        self.assertTrue(set(a['in']) <= set(board))
        self.assertFalse(set(a['in']) & set(lands))
        self.assertEqual(len(a['out']), 6)
        self.assertEqual(zones['Maindeck'], load_pool()[0]['Maindeck'])

    def test_unverified_cards_cannot_run(self):
        with self.assertRaisesRegex(ValueError, 'Unverified'):
            require_ready(['Ancient Tomb'])
        with self.assertRaisesRegex(ValueError, 'Unverified'):
            require_ready(['Unknown card'])

    def test_audit_does_not_claim_game_path_validation(self):
        rows = audit()
        self.assertEqual(len(rows), 62)
        self.assertTrue(any(r['status'] == 'needs_game_path_validation' for r in rows))


if __name__ == '__main__':
    unittest.main()
