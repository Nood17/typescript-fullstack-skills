"""Build an allowlisted release ZIP with embedded and external SHA-256 checksums."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zipfile

from kit_files import bundle_files

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    subprocess.run([sys.executable, str(ROOT/'scripts/workspace_skills.py'), 'verify'], check=True)
    version = (ROOT/'VERSION').read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('VERSION must be a numeric semantic version')
    files = bundle_files(ROOT)
    output = ROOT/'dist'
    output.mkdir(exist_ok=True)
    archive = output/f'typescript-fullstack-skills-v{version}.zip'
    checks = []
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            data = p.read_bytes()
            # Deterministic archive timestamps and ordering.
            info = zipfile.ZipInfo('typescript-fullstack-skills/' + rel, (2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
            checks.append(hashlib.sha256(data).hexdigest() + '  ' + rel)
        info = zipfile.ZipInfo('typescript-fullstack-skills/PACKAGED_FILES.sha256', (2026, 12, 6, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        z.writestr(info, '\n'.join(checks)+'\n')
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(checksum+'  '+archive.name+'\n', encoding='ascii')
    print(f'Built {archive}: {len(files)} files, {archive.stat().st_size} bytes')
    print('SHA256 ' + checksum)


if __name__ == '__main__':
    main()
