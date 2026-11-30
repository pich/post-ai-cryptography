#!/usr/bin/env python3
"""Refresh this repository's data files and PLAYBOOK.md from the article sources.

The guide at https://piszczek.pl/blog/post-ai-cryptography is generated from JSON files. This script
copies the same files here and renders the playbook as Markdown, so the repository never drifts from
the published pages.

Usage: python3 scripts/sync_from_article.py /path/to/content/post-ai-cryptography
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
COPIES = {'blast.json': 'blast-radius.json', 'catalogue.json': 'algorithms.json', 'claims.json': 'claims.json',
          'ai-cryptanalysis-timeline.json': 'ai-cryptanalysis-timeline.json', 'playbook.json': 'playbook.json'}
ROLES = {'you': 'Individual', 'dev': 'Developer', 'ops': 'Operations', 'lead': 'Lead'}


def absolute(text):
    """Site-relative links become absolute so they work on GitHub."""
    return re.sub(r'\]\(/', '](https://piszczek.pl/', text)


def playbook(data):
    out = ['# The RSA break playbook', '',
           'What to do in the first hour, week, quarter and year if a break of RSA is announced, and what is worth doing before one is.',
           'Full version with configuration examples: https://piszczek.pl/blog/rsa-break-playbook', '',
           'As of 29 November 2026 no break of RSA-2048 has been published. Do not rotate keys because of a rumor.',
           'Roles: ' + ', '.join(ROLES.values()) + '.', '']
    for horizon in data['horizons']:
        out += [f"## {horizon['title']}", '']
        for item in horizon['items']:
            roles = 'Everyone' if not item['roles'] or set(item['roles']) >= set(ROLES) else ', '.join(ROLES.get(r, r) for r in item['roles'])
            out.append(f"- [ ] **{item['title']}** {absolute(item['text'])} _({roles})_")
            if item.get('cmd'):
                out += ['', '  ```bash', *('  ' + line for line in item['cmd'].splitlines()), '  ```', '']
        out.append('')
    return '\n'.join(out).rstrip() + '\n'


def main():
    source = Path(sys.argv[1]) / 'data'
    done = []
    for name, target in COPIES.items():
        if (source / name).exists():
            data = json.loads((source / name).read_text())
            (REPO / 'data' / target).write_text(absolute(json.dumps(data, indent=1, ensure_ascii=False)) + '\n')
            done.append(target)
            if name == 'playbook.json':
                (REPO / 'playbook').mkdir(exist_ok=True)
                (REPO / 'playbook/PLAYBOOK.md').write_text(playbook(data))
                done.append('playbook/PLAYBOOK.md')
    for name in ('tls-survey-2026-11-29.csv', 'jwks-survey-2026-11-29.csv'):
        if (REPO / 'data' / name).exists() and (source / name).exists():
            assert (REPO / 'data' / name).read_bytes() == (source / name).read_bytes(), f'{name} differs between the repository and the article'
    print('Synced: ' + ', '.join(done))


if __name__ == '__main__':
    main()
