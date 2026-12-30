"""Record the local files covered by the implementation run without copying source."""
from pathlib import Path
import sys,json,hashlib
root=Path(sys.argv[1])
manifest={}
for name in ['app/lib','app/test','app/tor','conformance','server/src','server/test','app/pubspec.lock','server/package-lock.json','server/wrangler.jsonc']:
    path=root/name
    for p in sorted(path.rglob('*') if path.is_dir() else [path]):
        if not p.is_file() or p.name.startswith('.') or p.name=='tk16_storage_test.dart' or '__pycache__' in p.parts:continue
        manifest[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps(manifest,indent=2))
