"""Append only links which are tested on main and already served on tokpie.io."""
import os
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import feed
from feed import check

README = Path('README.md')
END = '[Browse all tools and new releases](' + feed.REPO + ')'
START = '### Run locally or with an AI assistant'
URL = feed.REPO + '/blob/main/skills/'


def known(doc):
    check(doc.count(START) == doc.count(END) == 1, 'Profile headings changed')
    section = doc.split(START)[1].split(END)[0]
    keys = re.findall(re.escape(URL) + r'([a-z0-9-]+)/SKILL\.md\)', section)
    check(len(keys) == len(set(keys)) == doc.count(URL)
          and keys[:len(feed.BASE)] == list(feed.BASE), 'Review profile links')
    return keys


def append(doc, additions):
    keys = known(doc)
    if not additions:
        return doc
    check(doc.count('\n\n' + END) == 1, 'Profile boundary changed')
    titles = {t.casefold() for t in re.findall(r'^- \[([^\]]+)\]', doc, re.M)}
    lines = []
    for row in additions:
        slug = feed.valid_id(row['id'])
        title = feed.text(row['name'], 72)
        result = feed.text(row['result'], 220)
        check(title.casefold() not in titles and slug not in keys and row['url'] == feed.link(slug),
              'Duplicate or invalid addition')
        titles.add(title.casefold())
        keys.append(slug)
        lines.append(f"- [{title}]({feed.link(slug)}) · {result}")
    new = doc.replace('\n\n' + END, '\n' + '\n'.join(lines) + '\n\n' + END)
    check(known(new) == keys and len(new) < 100000, 'Invalid README')
    return new


def run():
    check(not README.is_symlink(), 'Unexpected profile file')
    original = README.read_bytes()
    doc = original.decode('utf-8')
    keys = known(doc)
    site = feed.cards(feed.fetch(feed.SITE))
    check(set(keys) <= set(site), 'Missing published links')
    commit, extra = feed.release(keys)
    if not extra:
        check(set(site) == set(keys), 'Review public directory')
        print('Already synchronized', commit, len(keys))
        return
    needed = {row['id']:row for row in extra}
    check(set(site) == set(keys) | set(needed), 'Directory is not ready, retry on next run')
    new = append(doc, [needed[k] for k in site if k in needed])
    feed.confirm(commit)
    check(README.read_bytes() == original, 'Concurrent edit')
    README.write_bytes(new.encode())
    print('Verified', commit, sorted(needed))


if __name__ == '__main__':
    run()
