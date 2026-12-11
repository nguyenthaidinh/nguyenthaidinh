import unittest
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

from update_profile import calendar_year_start, collect_public, collect_verified, date_label, language_segments, render_languages, render_stats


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

    def test_year_starts_at_january_first_in_vietnam(self):
        now = datetime(2026, 12, 11, 10, tzinfo=timezone.utc)
        self.assertEqual(calendar_year_start(now).isoformat(), '2026-01-01T00:00:00+07:00')

    def test_year_rollover_follows_vietnam_midnight(self):
        before = datetime(2026, 12, 31, 16, 59, tzinfo=timezone.utc)
        after = datetime(2026, 12, 31, 17, 0, tzinfo=timezone.utc)
        self.assertEqual(calendar_year_start(before).year, 2026)
        self.assertEqual(calendar_year_start(after).year, 2027)

    def test_verified_query_uses_calendar_year_and_card_displays_it(self):
        class API:
            def get(self, path, payload=None):
                if path == '/user':
                    return {'login': 'lio', 'owned_private_repos': 22}
                self.payload = payload
                return {'data': {'user': {'repositories': {'totalCount': 22},
                         'contributionsCollection': {'totalCommitContributions': 501,
                           'contributionCalendar': {'totalContributions': 535}}}}}

        api = API()
        now = datetime(2026, 12, 11, 10, tzinfo=timezone.utc)
        verified = collect_verified(api, 'lio', now)
        self.assertEqual(api.payload['variables']['from'], '2026-01-01T00:00:00+07:00')
        self.assertEqual(verified['year'], 2026)
        data = {'public': {'repos': 23, 'updated_at': now.isoformat()}, 'verified': verified}
        for mobile in (False, True):
            card = render_stats(data, mobile)
            ET.fromstring(card)
            self.assertIn('Commit năm 2026', card)
            self.assertIn('01/01 – 11/12/2026', card)
            self.assertNotIn('365 ngày', card)


if __name__ == '__main__':
    unittest.main()
