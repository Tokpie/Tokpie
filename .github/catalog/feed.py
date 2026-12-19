"""Public release data only. This file is also vendored in Tokpie/Tokpie."""
import hashlib
import json
import os
import re
import subprocess
from html.parser import HTMLParser

OWNER = 'Tokpie/crypto-founder-skills'
API = 'https://api.github.com/repos/' + OWNER
REPO = 'https://github.com/' + OWNER
RAW = 'https://raw.githubusercontent.com/' + OWNER
SITE = 'https://tokpie.io/tools/'
BASE = ('token-project-profile', 'exchange-listing-readiness', 'coinmarketcap-application',
        'coingecko-application', 'trust-wallet-visibility')
SLUG = r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*'
RESERVED = {'online', 'open-source', 'founder-tools', 'listing-cost', 'wallet-check', 'ft-web', 'ft-skills'}
HEX = r'[a-f0-9]{40}'


def check(test, msg):
    if not test:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def valid_id(s):
    check(isinstance(s, str) and len(s) <= 64 and re.fullmatch(SLUG, s)
          and s not in RESERVED, 'Invalid or reserved skill ID')
    return s


def link(slug):
    return f'{REPO}/blob/main/skills/{valid_id(slug)}/SKILL.md'


def fetch(url, limit=1048576):
    # No shell, redirects, user-provided hosts, credential helpers or saved curl configuration.
    check(any(url.startswith(root + '/') for root in (API, REPO, RAW)) or url == SITE, 'Blocked origin')
    prefix = []
    if os.geteuid() == 0:
        prefix = ['/usr/bin/setpriv', '--reuid=65534', '--regid=65534', '--clear-groups', '--no-new-privs']
    cmd = prefix + ['/usr/bin/curl', '-q', '-fsS', '--proto', '=https', '--globoff', '--noproxy', '*',
                    '--connect-timeout', '6', '--max-time', '20', '--max-filesize', str(limit),
                    '--user-agent', 'Tokpie-founder-catalog/1', '-w', '%{http_code}', url]
    result = subprocess.run(cmd, capture_output=True, timeout=24, cwd='/', env={'LC_ALL':'C'})
    check(not result.returncode and result.stdout[-3:] == b'200'
          and 3 < len(result.stdout) <= limit+3, 'Public resource unavailable: ' + url)
    return result.stdout[:-3]


def head():
    data = json.loads(fetch(API + '/git/ref/heads/main'))
    sha = data['object']['sha']
    check(data['ref'] == 'refs/heads/main' and data['object']['type'] == 'commit' and
          re.fullmatch(HEX, sha), 'Unexpected branch')
    return sha


def passed(commit, run):
    check(run['repository']['id'] == run['head_repository']['id'] == 1502574369 and
          run['workflow_id'] == 459763629 and run['path'] == '.github/workflows/check.yml'
          and run['head_branch'] == 'main' and run['event'] == 'push' and run['head_sha'] == commit
          and run['status'] == 'completed' and run['conclusion'] == 'success', 'Waiting for successful main CI')


def ci(commit):
    endpoint = API + '/actions/workflows/check.yml/runs?event=push&branch=main&per_page=1'
    runs = json.loads(fetch(endpoint))['workflow_runs']
    check(len(runs) == 1, 'Missing checks')
    passed(commit, runs[0])


def folders(tree):
    check(tree['truncated'] is False, 'Incomplete public tree')
    out = {}
    for entry in tree['tree']:
        m = re.fullmatch(r'skills/([^/]+)/SKILL[.]md', entry['path'])
        if m:
            slug = valid_id(m[1])
            check(slug not in out and entry['type'] == 'blob' and entry['mode'] == '100644'
                  and 100 <= entry['size'] <= 65536 and re.fullmatch(HEX, entry['sha']), 'Invalid skill file')
            out[slug] = entry['sha']
    check(set(BASE) <= out.keys() and len(out) <= 200, 'Missing original skills or unexpected size')
    return out


def text(value, limit):
    check(type(value) is str and value == value.strip() and 3 <= len(value) <= limit and
          re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,./+&()'’%-]*", value), 'Invalid public text')
    check(not re.search(r"(?i)(?:[a-z0-9-]+[.](?!json\b|md\b|csv\b)[a-z]{2,}|//|\b(?:todo|tbd|placeholder|javascript|webhook|password|airdrop|giveaway|guaranteed|mnemonic)\b|seed phrase|private key|ignore previous|\S{38})", value), 'Unsafe public text')
    return value


def parse(slug, raw):
    check(100 <= len(raw) <= 65536, 'Invalid length')
    doc = raw.decode('utf-8').replace('\r\n', '\n')
    check(doc.startswith('---\n') and '\n---\n' in doc[4:], 'Missing SKILL front matter')
    front, body = doc[4:].split('\n---\n', 1)
    check(len(front) <= 4096 and len(body.strip()) >= 60 and
          re.search(r'^# [^\n]+', body, re.M), 'Missing instructions')
    fields = {}
    lines = front.splitlines()
    for n, line in enumerate(lines):
        m = re.fullmatch(r'(name|description):[ \t]*(.*)', line)
        if not m:
            continue
        key, val = m.groups()
        check(key not in fields, 'Duplicate skill field')
        if val in ('>', '>-', '|', '|-'):
            words = []
            for piece in lines[n+1:]:
                if not piece.startswith(' '):
                    break
                words.append(piece.strip())
            val = ' '.join(words)
        if len(val) > 1 and val[0] in ("'", '"') and val[-1] == val[0]:
            val = val[1:-1]
        fields[key] = val
    check(fields.get('name') == valid_id(slug), 'Skill ID mismatch')
    desc = fields.get('description', '')
    check(len(desc) <= 1024 and len(desc.split()) >= 5, 'Missing skill description')
    sentence = re.split(r'(?<=\.)\s+', desc.strip(), maxsplit=1)[0]
    check(len(sentence.split()) >= 4, 'Incomplete overview')
    result = text(sentence, 218).rstrip('.') + '.'
    names = {'ai':'AI','defi':'DeFi','nft':'NFT','api':'API','evm':'EVM','dao':'DAO','dex':'DEX',
             'cex':'CEX','coingecko':'CoinGecko','coinmarketcap':'CoinMarketCap','web3':'Web3',
             'erc20':'ERC20','erc':'ERC','bsc':'BSC','seo':'SEO','kyc':'KYC','aml':'AML','csv':'CSV'}
    name = ' '.join(names.get(w, w.capitalize()) for w in slug.split('-'))
    # Optional plain strings in the skill's metadata block improve display copy.
    hints = {}
    for key, value in re.findall(r'^  catalog-(name|input|action): +(.+)$', front, re.M):
        check(key not in hints, 'Duplicate catalog hint')
        hints[key] = text(value.strip().strip(chr(34)), dict(name=72, input=115, action=44)[key])
    return dict(id=slug, name=hints.get('name', text(name, 72)), result=result, url=link(slug), type='local',
                action=hints.get('action', 'Open instructions on GitHub'), icon='document',
                input=hints.get('input', 'See the required project details in the instructions'))


def release(known):
    commit = head()
    ci(commit)
    tree = folders(json.loads(fetch(API+'/git/trees/'+commit+'?recursive=1', 2097152)))
    check(set(known) <= tree.keys(), 'Unexpected removal or rename')
    pending = sorted(tree.keys() - set(known))
    check(len(pending) <= 8, 'Review unusually large batch')
    additions = []
    for slug in pending:
        raw = fetch(f'{RAW}/{commit}/skills/{slug}/SKILL.md', 65536)
        blob = b'blob ' + str(len(raw)).encode() + b'\0' + raw
        check(hashlib.sha1(blob).hexdigest() == tree[slug], 'Skill content drift')
        item = parse(slug, raw)
        fetch(link(slug), 3000000)
        additions.append(item)
    return commit, additions


def confirm(commit):
    check(head() == commit, 'Main changed during preparation')
    ci(commit)


class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}
        self.current = None

    def handle_starttag(self, t, attrs):
        if t == 'article':
            d = dict(attrs)
            if d.get('class') == 'ft-local':
                key = valid_id(d['id'])
                check(self.current is None and key not in self.links, 'Duplicate card')
                self.current = key
                self.links[key] = []
        if self.current and t == 'a':
            self.links[self.current].append(dict(attrs).get('href'))

    def handle_endtag(self, t):
        if t == 'article':
            self.current = None


def cards(page):
    parser = Cards()
    parser.feed(page.decode('utf-8'))
    check(parser.current is None and set(BASE) <= parser.links.keys(), 'Missing catalog')
    for slug, urls in parser.links.items():
        check(urls == [link(slug)], 'Unexpected skill destination')
    return list(parser.links)
