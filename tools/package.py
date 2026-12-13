"""Build one deterministic plugin ZIP from a committed Git tree."""
import argparse
import hashlib
import json
import re
import subprocess
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
NAME = 'ninjastudy'
# The personal plugin registry requires the original package key for in-place updates.
REGISTRY_NAME = 'notion-reference-curator'


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def validate(files, imports):
    prefix = NAME + '/'
    manifest = json.loads(files[prefix + 'plugin.json'])
    if manifest['name'] != REGISTRY_NAME or not re.fullmatch(r'\d+\.\d+\.\d+', manifest['version']):
        raise ValueError('Plugin identity and version must be valid')
    if set(manifest) & {'skills', 'mcpServers', 'apps', 'interface'}:
        raise ValueError('Client fields belong in extensions')
    ui = manifest['extensions']['com.openai']['interface']
    if len(ui['shortDescription']) > 30:
        raise ValueError('Subtitle exceeds 30 characters')
    if not isinstance(ui['defaultPrompt'], list) or not 1 <= len(ui['defaultPrompt']) <= 3:
        raise ValueError('Expected one to three starter prompts')
    for key in ['logo', 'composerIcon']:
        target = prefix + ui[key].removeprefix('./')
        if target not in files:
            raise ValueError(f'Missing {key}: {target}')
    overlay = json.loads(files[prefix + '.codex-plugin/plugin.json'])
    if (prefix + '.app.json' in files or 'apps' in manifest['extensions']['com.openai']
            or 'apps' in overlay):
        raise ValueError('Select the connected library at runtime')
    skills_root = prefix + 'skills/'
    skill_names = {path.removeprefix(skills_root).split('/', 1)[0]
                   for path in files if path.startswith(skills_root)}
    if NAME not in skill_names:
        raise ValueError('Missing NinjaStudy router')
    for name in sorted(skill_names):
        entry_path = f'{skills_root}{name}/SKILL.md'
        if entry_path not in files:
            raise ValueError(f'Missing skill entry: {entry_path}')
        skill = files[entry_path].decode('utf-8')
        frontmatter = re.match(r'\A---\n(.*?)\n---\n', skill, re.DOTALL)
        if (not frontmatter
                or not re.search(r'^name: ' + re.escape(name) + r'$', frontmatter[1], re.MULTILINE)
                or not re.search(r'^description: [^\n]+$', frontmatter[1], re.MULTILINE)):
            raise ValueError(f'Invalid frontmatter: {entry_path}')
    for path, data in files.items():
        p = PurePosixPath(path)
        if '..' in p.parts or any(part in {'.DS_Store', '__pycache__', '.env', 'node_modules', 'runs', 'receipts'} for part in p.parts) or p.suffix == '.pyc':
            raise ValueError(f'Unwanted package file: {path}')
        if p.suffix == '.md':
            for link in re.findall(r'\]\(([^)]+)\)', data.decode('utf-8')):
                target = link.split('#', 1)[0]
                if not target or '://' in target:
                    continue
                parts = list(p.parent.parts)
                for part in PurePosixPath(target).parts:
                    if part == '..':
                        parts.pop()
                    elif part != '.':
                        parts.append(part)
                if '/'.join(parts) not in files:
                    raise ValueError(f'Missing relative link in {path}: {link}')
    for entry in imports['files']:
        if entry['path'] in imports['adapted_files']:
            continue
        actual = hashlib.sha256(files[f"{skills_root}register-reference/{entry['path']}"]).hexdigest()
        if actual != entry['sha256']:
            raise ValueError(f'Original helper/reference changed: {entry["path"]}')
    for host, expected in [('codex', REGISTRY_NAME), ('claude', REGISTRY_NAME),
                           ('antigravity', NAME)]:
        config = json.loads(files[f'{prefix}.{host}-plugin/plugin.json'])
        if config['name'] != expected or config['version'] != manifest['version']:
            raise ValueError(f'Host manifest mismatch: {host}')
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if git('status', '--porcelain').strip():
        raise ValueError('Commit reviewed source before packaging')
    commit = git('rev-parse', 'HEAD').decode().strip()
    paths = git('ls-tree', '-r', '-z', commit, '--', NAME).split(b'\0')
    files = {}
    for record in paths:
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        mode, kind, oid = meta.split()
        if mode not in {b'100644', b'100755'} or kind != b'blob':
            raise ValueError('Only ordinary files may be packaged')
        files[path.decode()] = git('cat-file', 'blob', oid.decode())
    imports = json.loads(git('show', f'{commit}:source-import.json'))
    manifest = validate(files, imports)
    args.output.mkdir(parents=True, exist_ok=True)
    archive = args.output / f'{NAME}-{manifest["version"]}.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(path, date_time=(2026, 10, 7, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            out.writestr(info, data)
    receipt = {'name': NAME, 'version': manifest['version'], 'commit': commit,
               'archive': archive.name, 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
               'files': [{'path': path, 'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for path, data in sorted(files.items())]}
    (args.output / 'package-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    (args.output / 'SHA256SUMS').write_text(receipt['sha256'] + '  ' + archive.name + '\n')
    print(json.dumps({'archive': str(archive), 'commit': commit, 'sha256': receipt['sha256'], 'files': len(files)}))


if __name__ == '__main__':
    main()
