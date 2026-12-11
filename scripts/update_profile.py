"""Refresh aggregate profile cards without exporting private repo metadata."""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / '.github/profile-stats.json'
VIETNAM = timezone(timedelta(hours=7))
COLORS = {'JavaScript': '#f1e05a', 'TypeScript': '#60a5fa', 'Python': '#67e8f9',
          'PHP': '#b4a7ff', 'C++': '#f38ba8', 'C#': '#8bd49c',
          'Dart': '#38bdf8', 'HTML': '#fb923c', 'Khác': '#94a3b8'}


class GitHub:
    def __init__(self, token=None):
        self.token = token

    def get(self, path, payload=None):
        headers = {'User-Agent': 'Lio-Profile', 'Accept': 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2026-03-10'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        body = None
        if payload is not None:
            body = json.dumps(payload).encode()
            headers['Content-Type'] = 'application/json'
        request = urllib.request.Request('https://api.github.com' + path, data=body, headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)


def collect_public(api, owner, timestamp):
    user = api.get('/users/' + owner)
    repos = []
    page = 1
    while True:
        batch = api.get(f'/users/{owner}/repos?type=owner&per_page=100&page={page}')
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    languages = Counter(r['language'] for r in repos
                        if not r['fork'] and r.get('language')
                        and r['owner']['login'].lower() == owner.lower())
    return {'repos': user['public_repos'], 'updated_at': timestamp,
            'language_repos': sum(languages.values()), 'languages': dict(languages)}


def calendar_year_start(now):
    return datetime(now.astimezone(VIETNAM).year, 1, 1, tzinfo=VIETNAM)


def collect_verified(api, owner, now):
    user = api.get('/user')
    if user['login'].lower() != owner.lower():
        raise ValueError('Authenticated account must match profile owner')
    start = calendar_year_start(now)
    query = '''query($login:String!,$from:DateTime!,$to:DateTime!){
      user(login:$login){
        repositories(privacy:PRIVATE,ownerAffiliations:OWNER){totalCount}
        contributionsCollection(from:$from,to:$to){
          totalCommitContributions contributionCalendar{totalContributions}
        }
      }
    }'''
    result = api.get('/graphql', {'query': query, 'variables': {
        'login': owner, 'from': start.isoformat(), 'to': now.isoformat()}})
    if result.get('errors'):
        raise ValueError('GitHub could not verify all aggregate statistics')
    data = result['data']['user']
    private = user.get('owned_private_repos')
    if private is None:
        raise ValueError('Account credential cannot verify owned private repository count')
    if private != data['repositories']['totalCount']:
        raise ValueError('Private repository scope is incomplete; preserving previous snapshot')
    activity = data['contributionsCollection']
    return {'private_repos': private, 'commits': activity['totalCommitContributions'],
            'year': start.year, 'period': 'calendar-year',
            'contributions': activity['contributionCalendar']['totalContributions'],
            'from': start.isoformat(), 'to': now.isoformat(), 'verified_at': now.isoformat()}


def date_label(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(VIETNAM).strftime('%d/%m/%Y')


def text(x, y, value, size=18, fill='#a8b7cb', extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(value))}</text>'


def svg(width, height, title, content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0c1425"/><stop offset="1" stop-color="#122738"/></linearGradient></defs>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="22" fill="url(#bg)" stroke="#294155"/>
<g font-family="'Segoe UI',Arial,sans-serif">{content}</g></svg>'''


def render_stats(data, mobile=False):
    width, height = (700, 610) if mobile else (1200, 310)
    pub, verified = data['public'], data['verified']
    updated, checked = date_label(pub['updated_at']), date_label(verified['verified_at'])
    values = [(pub['repos'] + verified['private_repos'], 'Tổng repository', 'Thuộc tài khoản'),
              (pub['repos'], 'Public repos', 'Xác minh ' + updated),
              (verified['private_repos'], 'Private repos', 'Xác minh ' + checked),
              (verified['commits'], 'Commit năm ' + str(verified['year']),
               '01/01 – ' + checked)]
    content = text(36, 44, 'GITHUB / AT A GLANCE', 14, '#67e8f9', 'letter-spacing="2"')
    content += text(36, 82, 'Từng dự án, từng bước tiến.', 28, '#f1f5f9', 'font-weight="700"')
    for index, (value, label, note) in enumerate(values):
        x = 36 + (index % 2) * 330 if mobile else 36 + index * 289
        y = 118 + (index // 2) * 202 if mobile else 112
        tile_width = 298 if mobile else 269
        content += f'<rect x="{x}" y="{y}" width="{tile_width}" height="166" rx="14" fill="#122235" stroke="#2b405a"/>'
        content += text(x+20, y+57, f'{value:,}', 46, '#e6f7ff', 'font-weight="700"')
        content += text(x+20, y+96, label, 23 if mobile else 19, '#bcd3e5', 'font-weight="600"')
        content += text(x+20, y+132, note, 18 if mobile else 14, '#91a6bd')
    if mobile:
        content += text(36, 555, 'Số liệu đã xác minh · GitHub API', 20)
        content += text(36, 583, 'Private chỉ công khai tổng số repository.', 20)
    else:
        content += text(36, 299, 'GitHub API · Số liệu có ngày xác minh · Private chỉ hiển thị số tổng', 12, '#91a6bd')
    return svg(width, height, 'Thống kê GitHub: ' + ', '.join(f'{v} {label}' for v, label, _ in values), content)


def language_segments(languages, limit=7):
    ranked = sorted(languages.items(), key=lambda item: (-item[1], item[0]))
    shown = ranked[:limit]
    remaining = sum(value for _, value in ranked[limit:])
    if remaining:
        shown.append(('Khác', remaining))
    return shown


def render_languages(data, mobile=False):
    width, height = (700, 640) if mobile else (1200, 340)
    pub = data['public']
    total = pub['language_repos']
    entries = language_segments(pub['languages'])
    content = text(36, 44, 'LANGUAGES / PUBLIC CODE', 14, '#67e8f9', 'letter-spacing="2"')
    content += text(36, 82, 'Ngôn ngữ hay dùng', 28, '#f1f5f9', 'font-weight="700"')
    content += text(36, 115, f'Ngôn ngữ chính của {total} repo public có mã nguồn · bỏ qua fork', 15)
    offset = 36
    for language, count in entries:
        segment_width = (width-72) * count / total if total else 0
        content += f'<rect x="{offset:.2f}" y="140" width="{segment_width:.2f}" height="14" fill="{COLORS.get(language, "#94a3b8")}"/>'
        offset += segment_width
    for index, (language, count) in enumerate(entries):
        x = 36 if mobile else 36 + (index % 4) * 289
        y = 203 + index * 50 if mobile else 205 + (index // 4) * 63
        color = COLORS.get(language, '#94a3b8')
        percent = 100 * count / total if total else 0
        content += f'<circle cx="{x+6}" cy="{y-6}" r="6" fill="{color}"/>'
        content += text(x+23, y, language, 25 if mobile else 19, '#e2e8f0', 'font-weight="600"')
        if mobile:
            content += text(660, y, f'{count} repo · {percent:.0f}%', 23, '#a8b7cb', 'text-anchor="end"')
        else:
            content += text(x+23, y+25, f'{count} repo · {percent:.0f}%', 15)
    note = ('Theo số repo · Xác minh ' if mobile else 'Theo số repository, không phải mức độ thành thạo · ')
    content += text(36, height-20, note + date_label(pub['updated_at']), 21 if mobile else 14, '#91a6bd')
    if not entries:
        content += text(36, 205, 'Chưa có repository public được nhận diện ngôn ngữ.', 18)
    return svg(width, height, 'Ngôn ngữ chính trong repository công khai, theo số repository.', content)


def write_outputs(data):
    # All collection and validation finish before any published file changes.
    outputs = {DATA: json.dumps(data, ensure_ascii=False, indent=2) + '\n'}
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        outputs[ROOT / f'assets/stats{suffix}.svg'] = render_stats(data, mobile)
        outputs[ROOT / f'assets/languages{suffix}.svg'] = render_languages(data, mobile)
    for path, content in outputs.items():
        path.write_text(content, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--git-credential', action='store_true', help='Verify private totals locally with the existing Git login')
    parser.add_argument('--render-only', action='store_true', help='Render saved aggregates without network access')
    args = parser.parse_args()
    data = json.loads(DATA.read_text(encoding='utf-8'))
    if not args.render_only:
        token = os.environ.get('PROFILE_STATS_TOKEN')
        if args.git_credential:
            result = subprocess.run(['git', '-c', 'credential.interactive=never', 'credential', 'fill'],
                                    input='protocol=https\nhost=github.com\n\n', text=True,
                                    capture_output=True, timeout=30, check=True)
            credential = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
            token = credential.get('password')
            if not token:
                raise ValueError('No account credential available')
        now = datetime.now(timezone.utc)
        data['public'] = collect_public(GitHub(token or os.environ.get('GITHUB_TOKEN')), data['owner'], now.isoformat())
        if token:
            data['verified'] = collect_verified(GitHub(token), data['owner'], now)
        elif os.environ.get('GITHUB_ACTIONS') == 'true':
            print('::warning::PROFILE_STATS_TOKEN is missing. Public data refreshed; private totals and yearly commits retain their last verified date.')
    write_outputs(data)
    print('Updated aggregate cards. No private repository names or credentials are exported.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, urllib.error.URLError, subprocess.SubprocessError) as error:
        # Never log API response bodies or subprocess stdout containing credentials.
        raise SystemExit('Profile update failed (' + type(error).__name__ + '); check access and retry.') from None
