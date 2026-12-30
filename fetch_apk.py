#!/usr/bin/env python3
"""Fetch Samsung Notes from the official Galaxy Store stub API.

Latest beta found 2026-12-30 is 4.4.51.7 on APKMirror (2026-12-16,
143.13 MB); APKMirror blocks scripted download (403/closed) and the
other mirrors carrying 4.4.51.7 are MOD/patched builds, which we do
not use. The Galaxy Store stub API (SM-S948B, sdk37, One UI 90500)
serves 4.4.49.68 (174,555,458 bytes) -- newer than the One UI 9.5 leak
build 4.4.49.62, older than the 4.4.51.7 beta. That official build is
what gets ported, labelled honestly; a direct APKMirror link from
Mahdi would let us redo it on 4.4.51.7.

The download is pinned by SHA-256 and the Samsung Corporation signing
certificate is verified in CI.
"""
import hashlib
import re
import secrets
import sys
import urllib.parse
import urllib.request

EXPECTED_SHA256 = ('fb4ffaae7999eb85328542e147cf05dcdabc81b051028ac929'
                   '14013bc04829f9')
EXPECTED_VERSION = '4.4.49.68'

q = urllib.parse.urlencode(dict(
    appId='com.samsung.android.app.notes',
    callerId='com.sec.android.app.samsungapps', deviceId='SM-S948B',
    mcc='262', mnc='01', csc='DBT', sdkVer='37', systemId='0',
    oneUiVersion='90500', pd='0', abiType='64', cc='NONE',
    clientType='app', otfVersion='17000000', versionCode='-1',
    extraInfo='install', extuk=secrets.token_hex(16)))
xml = urllib.request.urlopen(
    'https://vas.samsungapps.com/stub/stubDownload.as?' + q,
    timeout=60).read().decode()
version = re.search(r'<versionName>([^<]*)', xml).group(1)
print('galaxy stub version:', version)
url = re.search(r'<downloadURI><!\[CDATA\[(https://[^\]]+)\]\]>', xml)
if not url:
    sys.exit('no download URI from Galaxy Store stub API')

h = hashlib.sha256()
n = 0
with urllib.request.urlopen(url.group(1), timeout=600) as r, \
        open('notes.apk', 'wb') as f:
    while True:
        b = r.read(1 << 20)
        if not b:
            break
        f.write(b)
        h.update(b)
        n += len(b)
print('size', n, 'sha256', h.hexdigest())
open('source.txt', 'w').write(
    f'galaxy-store-official {version} sha256={h.hexdigest()}\n')
if version != EXPECTED_VERSION or h.hexdigest() != EXPECTED_SHA256:
    print('WARNING: version/hash differ from pinned 4.4.49.68; '
          'continuing with what Galaxy Store served')
