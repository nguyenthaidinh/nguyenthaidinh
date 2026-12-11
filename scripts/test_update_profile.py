import unittest
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

from update_profile import collect_public, collect_verified, date_label, language_segments, render_languages


class ProfileStatsTests(unittest.TestCase):
    def test_public_pagination_and_language_scope(self):
        def repo(language, fork=False, owner='lio'):
            return {'language': language, 'fork': fork, 'owner': {'login': owner}}

        class API:
            def get(self, path):
                if path == '/users/lio':
                    return {'public_repos': 104}
                if path.endswith('page=1'):
                    return [repo('JavaScript', owner='someone-else')] * 100
                return [repo('Python'), repo('Python', True), repo(None), repo('PHP')]

        result = collect_public(API(), 'lio', '2026-12-11T00:00:00+00:00')
        self.assertEqual(result['repos'], 104)
        self.assertEqual(result['languages'], {'Python': 1, 'PHP': 1})
        self.assertEqual(result['language_repos'], 2)

    def test_wrong_account_is_rejected_before_graphql(self):
        class API:
            def get(self, path, payload=None):
                if path != '/user':
                    raise AssertionError('Must not query another account statistics')
                return {'login': 'someone-else'}

        with self.assertRaises(ValueError):
            collect_verified(API(), 'lio', datetime.now(timezone.utc))

    def test_partial_private_access_does_not_publish_a_false_total(self):
        class API:
            def get(self, path, payload=None):
                if path == '/user':
                    return {'login': 'lio', 'owned_private_repos': 22}
                return {'data': {'user': {'repositories': {'totalCount': 1}}}}

        with self.assertRaises(ValueError):
            collect_verified(API(), 'lio', datetime.now(timezone.utc))

    def test_language_remainder_keeps_denominator(self):
        counts = {str(index): index+1 for index in range(12)}
        segments = language_segments(counts)
        self.assertEqual(sum(count for _, count in segments), sum(counts.values()))
        self.assertEqual(segments[-1][0], 'Khác')

    def test_empty_language_data_still_renders_valid_svg(self):
        data = {'public': {'language_repos': 0, 'languages': {},
                           'updated_at': '2026-12-11T00:00:00+00:00'}}
        for mobile in (False, True):
            ET.fromstring(render_languages(data, mobile))

    def test_dates_use_vietnam_timezone(self):
        self.assertEqual(date_label('2026-12-10T20:00:00+00:00'), '11/12/2026')


if __name__ == '__main__':
    unittest.main()
