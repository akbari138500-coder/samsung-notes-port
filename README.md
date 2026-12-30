# Samsung Notes port (4.4.49.68, Galaxy Store official)

Port for non-Samsung arm64 Android 16 (CMF Phone 1, Nothing A015).

Latest beta found 2026-12-30: **4.4.51.7** (APKMirror, uploaded
2026-12-16, 143.13 MB; a 4.4.51.9 teardown also exists). APKMirror
blocks scripted download (403 / connection closed) and the other
mirrors carrying 4.4.51.7 are MOD/patched builds, which are not used.
The Galaxy Store stub API (SM-S948B, sdk37, One UI 90500, several
device/CSC combos checked) serves **4.4.49.68** — newer than the One UI
9.5 leak build 4.4.49.62, older than the beta. That official build is
ported here, labelled honestly. A direct APKMirror download link for
4.4.51.7 from Mahdi would let us redo the port on the beta.

Source APK: 174,555,458 bytes, SHA-256
`fb4ffaae7999eb85328542e147cf05dcdabc81b051028ac92914013bc04829f9`,
signed by Samsung Corporation (cert SHA-256
`34:DF:0E:7A:9F:1C:F1:89:2E:45:C0:56:B4:97:3C:D8:1C:CF:14:8A:40:50:D1:1A:EA:4A:C5:A6:5F:90:0A:42`).

Patches: targetSdk 34 / minSdk 28, Samsung uses-library/feature
optional, sharedUserId/coreApp removed, 70 generated stubs for missing
Samsung framework classes (exact call-site signatures, contract-safe
defaults), sem* methods/fields neutralised, SEM=160000,
extractNativeLibs + legacy storage + largeHeap, locale shrink fa/en,
dex/.so deflate-9 repack (resources.arsc stored), v2/v3 signing.
Public repo: CI signing key is effectively public — update continuity,
not signature security.

Provider authorities: all Notes authorities are notes-namespaced
(no clash with Gallery/My Files/Dialer/Keyboard/Music/Weather ports,
checked 2026-12-30). Notes queries `content://secmedia` in two
places; those URIs are rewritten to a Notes-private stub provider
(`com.samsung.android.app.notes.port.secmedia`) instead of declaring
the real `secmedia` authority, which would clash at install time with
the Gallery/My Files ports. CI smoke installs Notes alongside Gallery,
then alongside My Files (Gallery and My Files ports both declare
secmedia/sectrash and cannot coexist with each other — pre-existing).

Samsung Account / cloud sync / Galaxy AI / S Pen hardware features
need Samsung account/hardware and will not work on CMF. Pen/drawing,
Persian/RTL, handwriting, PDF annotation, folders and search are kept
as-is from the original app.
