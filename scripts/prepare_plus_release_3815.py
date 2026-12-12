import datetime, hashlib, json, pathlib, plistlib, re, shutil, struct, zipfile, zlib

out = pathlib.Path('release')
out.mkdir(exist_ok=False)
repo = 'Whale7-git/LiveContainer-Ultimate'
tag = 'livecontainer-plus-v3.8.15'
base = f'https://github.com/{repo}/releases/download/{tag}'
sha = '117823623369b4b37b4ec9744265eb9c7a384877'
old = 'LiveContainer-Plus-M0.ipa'
new = 'LiveContainer-Plus.ipa'
app_path = 'Payload/LiveContainer.app/Info.plist'
with zipfile.ZipFile('source-artifact.zip') as artifact:
    if set(artifact.namelist()) != {old,'SHA256SUMS.txt','build-commit.txt','upstream.lock.json','xcode-version.txt'}:
        raise ValueError('Unexpected artifact contents')
    if artifact.read('build-commit.txt').decode().strip() != sha:
        raise ValueError('Unexpected build commit')
    fields = artifact.read('SHA256SUMS.txt').decode().strip().split()
    if len(fields) != 2 or fields[1].lstrip('*') != old or not re.fullmatch(r'[0-9a-f]{64}', fields[0]):
        raise ValueError('Invalid IPA manifest')
    with artifact.open(old) as src, (out / new).open('wb') as dst:
        shutil.copyfileobj(src, dst)
with (out / new).open('rb') as f:
    digest = hashlib.file_digest(f,'sha256').hexdigest()
if digest != fields[0]:
    raise ValueError('IPA hash mismatch')
with zipfile.ZipFile(out / new) as ipa:
    if ipa.testzip() is not None:
        raise ValueError('Corrupt IPA')
    info = plistlib.loads(ipa.read(app_path))
    assert 'Payload/LiveContainer.app/Frameworks/SideStoreApp.framework/zh-Hans.lproj/Localizable.strings' in ipa.namelist()
assert info['CFBundleIdentifier'] == 'com.kdt.livecontainer'
assert info['CFBundleShortVersionString'] == '3.8.15'
assert re.fullmatch(r'\d+(?:\.\d+){0,2}', info['MinimumOSVersion'])
# Plain PNG icon for the source; do not change the built app.
def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
n = 128
rows = bytearray()
for y in range(n):
    rows.append(0)
    for x in range(n):
        a = ((26 <= x < 34 and 45 <= y < 82) or (26 <= x < 60 and 74 <= y < 82))
        b = ((71 <= x < 79 and 45 <= y < 82) or (71 <= x < 103 and (45 <= y < 53 or 74 <= y < 82)))
        rows.extend((248,250,255) if a or b else (31,52,118))
(out/'icon.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
version = {'version':info['CFBundleShortVersionString'],'date':datetime.date.today().isoformat(),'downloadURL':f'{base}/{new}',
           'size':(out / new).stat().st_size,'minOSVersion':info['MinimumOSVersion']}
description = '沿用 LiveContainer-Ultimate 3.8.15 原版核心，包含内置 SideStore 与原有简体中文资源。真机安装和续签尚未验证。'
source = {'name':'LiveContainer Plus','identifier':'com.whale7.livecontainer.plus.source','subtitle':'正式版本',
          'iconURL':f'{base}/icon.png','website':f'https://github.com/{repo}',
          'apps':[{'name':'LiveContainer Plus','bundleIdentifier':info['CFBundleIdentifier'],
                   'developerName':'LiveContainer contributors · 123huaiyy · Whale7-git',
                   'localizedDescription':description,'iconURL':f'{base}/icon.png','category':'utilities',
                   'version':version['version'],'versionDate':version['date'],
                   'downloadURL':version['downloadURL'],'size':version['size'],'versions':[version]}],
          'news':[]}
(out/'source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(out/'SHA256SUMS.txt').write_text(f'{digest}  {new}\n',encoding='ascii')
(out/'release-notes.md').write_text(
    '只提供单 IPA。应用核心、签名、配对和原有 Bundle ID 不变；真机安装与续签尚未验证。\n\n'
    f'- [对应源码](https://github.com/{repo}/tree/{sha})；保留上游许可证与署名。\n'
    f'- [原始构建](https://github.com/{repo}/actions/runs/48987544350)；只改交付文件名，不改 IPA 内容。\n'
    f'- SideStore 源：`https://github.com/{repo}/releases/latest/download/source.json`\n',
    encoding='utf-8'
)
print(f'Validated {new}: version {version["version"]}, build {info["CFBundleVersion"]}, min iOS {version["minOSVersion"]}, {version["size"]} bytes')
