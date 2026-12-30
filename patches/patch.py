#!/usr/bin/env python3
"""Samsung Notes port patches for non-Samsung arm64 (CMF Phone 1).

- targetSdk 34 / minSdk 28 (apktool.yml)
- Samsung uses-library / uses-feature optional, sharedUserId/coreApp off
- extractNativeLibs=true (libs deflate-compressed at repack), largeHeap,
  requestLegacyExternalStorage, profileable for smoke dumps
- locale shrink: keep fa + en (+ defaults), drop other values-*/locale dirs
  only where a default fallback exists
- sem* methods/fields on android.* neutralised; SEM_PLATFORM_INT/SEM_INT
  pinned to 160000 (One UI 7 level; zeroing it broke Gallery's Ged path)
- content://secmedia queries rewritten to a Notes-private stub provider
  authority. Declaring the real 'secmedia' authority would clash at
  install time with the Gallery/My Files ports; querying it unguarded
  would throw unknown-authority when neither is installed.
- generated Samsung-framework stubs copied into the last smali dir

Usage: patch.py <decoded-dir> <stubs-dir>
"""
import os
import re
import shutil
import sys

root, stubs_src = sys.argv[1], sys.argv[2]
manifest = os.path.join(root, 'AndroidManifest.xml')
s = open(manifest).read()

s = re.sub(r'(<uses-library android:name="(?:com\.samsung|com\.sec)[^"]*")'
           r'(?: android:required="(?:true|false)")?/>',
           r'\1 android:required="false"/>', s)
s = re.sub(r'(<uses-feature android:name="com\.samsung[^"]*")'
           r'(?: android:required="(?:true|false)")?/>',
           r'\1 android:required="false"/>', s)
s = re.sub(r'\s*android:sharedUserId="[^"]*"', '', s)
s = re.sub(r'\s*android:coreApp="[^"]*"', '', s)
s = s.replace('android:extractNativeLibs="false"',
              'android:extractNativeLibs="true"')
if 'extractNativeLibs' not in s:
    s = s.replace('<application ',
                  '<application android:extractNativeLibs="true" ', 1)
if 'requestLegacyExternalStorage' not in s:
    s = s.replace('<application ',
                  '<application android:requestLegacyExternalStorage="true" ',
                  1)
if 'largeHeap' not in s:
    s = s.replace('<application ', '<application android:largeHeap="true" ', 1)
if 'profileable' not in s:
    s = s.replace('</application>',
                  '    <profileable android:shell="true"/>\n    </application>',
                  1)
# Notes-private secmedia stub provider (unique authority, no clash with
# Gallery/My Files ports which declare the real secmedia/sectrash).
AUTH = 'com.samsung.android.app.notes.port.secmedia'
if AUTH not in s:
    s = s.replace('</application>',
                  '    <provider android:name='
                  '"com.samsung.android.app.notes.port.PortProvider" '
                  f'android:authorities="{AUTH}" '
                  'android:exported="false"/>\n    </application>', 1)

# FGS types: CollectService/NotesWordDocumentService crashed with
# MissingForegroundServiceTypeException on targetSdk 37 analysis.
for svc in ('com.samsung.android.support.senl.nt.document.operation.collector.CollectService',
            'com.samsung.android.support.senl.nt.document.core.service.NotesWordDocumentService',
            'androidx.work.impl.foreground.SystemForegroundService'):
    s = re.sub(r'(<service(?![^>]*foregroundServiceType)[^>]*android:name="' + re.escape(svc) + r'")',
               r'\1 android:foregroundServiceType="dataSync"', s)
print('manifest patched; sharedUserId left:', 'sharedUserId' in s)
open(manifest, 'w').write(s)

# --- locale shrink -------------------------------------------------------
KEEP = {'fa', 'en'}
res_dir = os.path.join(root, 'res')
dropped_dirs = dropped_files = 0
if os.path.isdir(res_dir):
    for d in sorted(os.listdir(res_dir)):
        p = os.path.join(res_dir, d)
        if not os.path.isdir(p):
            continue
        drop = False
        m = re.match(r'values-(?:b\+)?([a-z]{2,3})(?:\+.*|-r[A-Z]{2})?'
                     r'(?:-v\d+)?$', d)
        if m and m.group(1) not in KEEP:
            drop = True
        if re.match(r'values-mcc\d+', d):
            drop = True
        m2 = re.match(r'(drawable|layout|menu|xml|color|anim|raw|mipmap)'
                      r'-([a-z]{2,3})(?:-.*)?$', d)
        if m2 and m2.group(2) not in KEEP:
            base = os.path.join(res_dir, m2.group(1))
            files = os.listdir(p)
            if files and all(os.path.exists(os.path.join(base, f))
                             for f in files):
                drop = True
        if drop:
            dropped_files += len(os.listdir(p))
            shutil.rmtree(p)
            dropped_dirs += 1
print(f'locale shrink: dropped {dropped_dirs} res dirs '
      f'({dropped_files} files), kept fa/en')

# --- sdk levels ----------------------------------------------------------
yml = os.path.join(root, 'apktool.yml')
y = open(yml).read()
y = re.sub(r'targetSdkVersion:.*', 'targetSdkVersion: 34', y)
y = re.sub(r'minSdkVersion:.*', 'minSdkVersion: 28', y)
open(yml, 'w').write(y)

# --- stubs + port provider ----------------------------------------------
smali_dirs = sorted(d for d in os.listdir(root) if d.startswith('smali'))
dest = os.path.join(root, smali_dirs[-1])
shutil.copytree(stubs_src, dest, dirs_exist_ok=True)

PORT_PROVIDER = '''
.class public final Lcom/samsung/android/app/notes/port/PortProvider;
.super Landroid/content/ContentProvider;

.method public constructor <init>()V
    .locals 0
    invoke-direct {p0}, Landroid/content/ContentProvider;-><init>()V
    return-void
.end method

.method public onCreate()Z
    .locals 1
    const/4 v0, 0x1
    return v0
.end method

.method public query(Landroid/net/Uri;[Ljava/lang/String;Ljava/lang/String;[Ljava/lang/String;Ljava/lang/String;)Landroid/database/Cursor;
    .locals 4
    if-eqz p2, :cond_0
    array-length v0, p2
    if-eqz v0, :cond_0
    goto :goto_0
    :cond_0
    const/4 v0, 0x1
    new-array p2, v0, [Ljava/lang/String;
    const/4 v0, 0x0
    const-string v1, "_id"
    aput-object v1, p2, v0
    :goto_0
    new-instance v0, Landroid/database/MatrixCursor;
    invoke-direct {v0, p2}, Landroid/database/MatrixCursor;-><init>([Ljava/lang/String;)V
    const/4 v1, 0x0
    aget-object v1, p2, v1
    if-eqz v1, :cond_1
    const-string v2, "COUNT"
    invoke-virtual {v1, v2}, Ljava/lang/String;->contains(Ljava/lang/CharSequence;)Z
    move-result v1
    if-eqz v1, :cond_1
    const/4 v1, 0x1
    new-array v1, v1, [Ljava/lang/Object;
    const/4 v2, 0x0
    const/4 v3, 0x0
    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v3
    aput-object v3, v1, v2
    invoke-virtual {v0, v1}, Landroid/database/MatrixCursor;->addRow([Ljava/lang/Object;)V
    :cond_1
    return-object v0
.end method

.method public getType(Landroid/net/Uri;)Ljava/lang/String;
    .locals 1
    const-string v0, "vnd.android.cursor.dir/vnd.port.stub"
    return-object v0
.end method

.method public insert(Landroid/net/Uri;Landroid/content/ContentValues;)Landroid/net/Uri;
    .locals 0
    return-object p1
.end method

.method public delete(Landroid/net/Uri;Ljava/lang/String;[Ljava/lang/String;)I
    .locals 1
    const/4 v0, 0x1
    return v0
.end method

.method public update(Landroid/net/Uri;Landroid/content/ContentValues;Ljava/lang/String;[Ljava/lang/String;)I
    .locals 1
    const/4 v0, 0x1
    return v0
.end method

.method public call(Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;)Landroid/os/Bundle;
    .locals 1
    new-instance v0, Landroid/os/Bundle;
    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V
    return-object v0
.end method
'''
port_dir = os.path.join(dest, 'com', 'samsung', 'android', 'app', 'notes',
                        'port')
os.makedirs(port_dir, exist_ok=True)
open(os.path.join(port_dir, 'PortProvider.smali'), 'w').write(PORT_PROVIDER)

# --- sem* neutralisation -------------------------------------------------
SEM_FIELD = re.compile(
    r'(?P<indent>[ ]*)sget(?P<obj>-object)? (?P<reg>[vp]\d+), '
    r'Landroid/os/(?:Build\$VERSION|UserHandle);->(?P<field>SEM\w+):[\w/$;]+')


def sem_value(field):
    if field in ('SEM_PLATFORM_INT', 'SEM_INT'):
        return '0x27100'  # 160000
    if field == 'SEM_FIRST_SDK_INT':
        return '0x22'     # 34
    return '0x0'


SEM_CALL = re.compile(
    r'(?P<indent>[ ]*)invoke-(?:static|virtual|direct|super|interface)'
    r'(?P<range>/range)? \{(?P<regs>[^}]*)\}, '
    r'Landroid/[\w/$]+;->(?P<name>sem\w+)\((?P<params>[^)]*)\)'
    r'(?P<ret>[\w/\[;\]$]+)\n'
    r'(?P<mid>(?:[ ]*\.line \d+\n|[ ]*\n)*)'
    r'(?P<move>[ ]*move-result(?P<wide>-wide|-object)? (?P<mreg>[vp]\d+)\n)?')


def fix_sem_call(m):
    indent, name, ret = m.group('indent'), m.group('name'), m.group('ret')
    if name == 'semSetMarginsRelative':
        return m.group(0).replace('semSetMarginsRelative',
                                  'setMarginsRelative')
    if ret == 'V' or not m.group('mreg'):
        return f'{indent}nop\n'
    mreg = m.group('mreg')
    if ret.startswith('L') and name.startswith(('semSet', 'semAdd', 'semWith')):
        receiver = m.group('regs').split(',')[0].strip().split(' ')[0]
        if '..' in receiver:
            receiver = receiver.split('..')[0].strip()
        return f'{indent}move-object {mreg}, {receiver}\n'
    if ret in 'JD':
        return f'{indent}const-wide/16 {mreg}, 0x0\n'
    return f'{indent}const/4 {mreg}, 0x0\n'


SEM_FIELD_ACCESS = re.compile(
    r'(?P<indent>[ ]*)(?P<op>[is](?:get|put)(?P<kind>-boolean|-byte|-char'
    r'|-short|-object|-wide)?) (?P<reg>[vp]\d+)(?:, [vp]\d+)?, '
    r'Landroid/[\w/$]+;->sem[A-Z]\w*:[\w/\[;\]$]+')


def fix_sem_field(m):
    indent, op, reg = m.group('indent'), m.group('op'), m.group('reg')
    if 'put' in op:
        return f'{indent}nop'
    if m.group('kind') == '-wide':
        return f'{indent}const-wide/16 {reg}, 0x0'
    return f'{indent}const/4 {reg}, 0x0'


changed = secmedia = 0
for d in smali_dirs:
    for dp, _, fs in os.walk(os.path.join(root, d)):
        for f in fs:
            if not f.endswith('.smali'):
                continue
            p = os.path.join(dp, f)
            t = open(p, errors='ignore').read()
            orig = t
            if 'content://secmedia' in t:
                secmedia += t.count('content://secmedia')
                t = t.replace('content://secmedia', f'content://{AUTH}')
            t = SEM_FIELD.sub(
                lambda m: (f"{m.group('indent')}const/4 {m.group('reg')}, 0x0"
                           if m.group('obj') else
                           f"{m.group('indent')}const {m.group('reg')}, "
                           f"{sem_value(m.group('field'))}"), t)
            t = SEM_CALL.sub(fix_sem_call, t)
            t = SEM_FIELD_ACCESS.sub(fix_sem_field, t)
            if t != orig:
                open(p, 'w').write(t)
                changed += 1
print(f'patched {changed} smali files; secmedia URIs rewritten: {secmedia}; '
      f'stubs into {dest}')
