"""Run an isolated, synthetic Dart fixture with already-installed dependencies."""
from pathlib import Path
import tempfile, subprocess, os, sys, hashlib, json
app=Path(sys.argv[1]).resolve()
sdk=Path(sys.argv[2]).resolve()
core=app/'lib/core'
here=Path(__file__).resolve().parent
env=dict(os.environ,NUDGE_LIBRARY=str(app/'build/tor/target/aarch64-apple-darwin/release/libnudge_tor.dylib'))
with tempfile.TemporaryDirectory(dir=here) as tmp:
    d=Path(tmp)
    manifest={}
    for name in ['crypto.dart','protocol.dart','ratchet.dart','dsa.dart']:
        raw=(core/name).read_bytes()
        manifest[name]=hashlib.sha256(raw).hexdigest()
        code=raw.decode()
        if name=='crypto.dart':
            code=code.replace("import 'package:flutter_secure_storage/flutter_secure_storage.dart';",'')
            code=code[:code.index('  static const _vault = FlutterSecureStorage(')]+code[code.index('  /// Signs with both keys.'):]
        if name=='ratchet.dart':
            old='static int _now() => DateTime.now().millisecondsSinceEpoch;'
            assert old in code
            code=code.replace(old,'static int shift=0; static int _now()=>DateTime.now().millisecondsSinceEpoch + shift;')
        (d/name).write_text(code)
    files=(core/'files.dart').read_text()
    manifest['files.dart']=hashlib.sha256(files.encode()).hexdigest()
    ids=files[files.index('  static final _id ='):files.index('  static bool isId(')]+next(l for l in files.splitlines() if 'static bool isId(' in l)
    constants=''.join(line for line in files.splitlines() if line.startswith(('const partSize','const mediaLimit')))
    (d/'parts.dart').write_text("import 'protocol.dart'; import 'dart:convert'; import 'dart:typed_data';"+constants+"class Files { "+ids+" }"+files[files.index('class Part {'):])
    for name in ['queue.js','node-db.js']:
        raw=(app.parent/'server/src'/name).read_bytes()
        manifest[name]=hashlib.sha256(raw).hexdigest()
        (d/name).write_bytes(raw)
    for name in ['relay.mjs','group.dart']:
        (d/name).write_bytes((here/name).read_bytes())
    (d/'package.json').write_text('{"type":"module"}')
    fixture='group.dart' if 'group' in sys.argv[3:] else 'recovery.dart'
    def source(name):
        data=(core/name).read_text()
        manifest[name]=hashlib.sha256(data.encode()).hexdigest()
        return data
    (d/'groups.dart').write_text(source('groups.dart'))
    age=source('ageing.dart')
    (d/'ageing.dart').write_text(next(l for l in age.splitlines() if l.startswith('const lifetimes =')))
    identity=source('identity.dart')
    (d/'identity.dart').write_text("import 'crypto.dart';"+identity[identity.index('const newFriend'):identity.index('/// Letters that look')]+
        "class Invite { "+next(l for l in identity.splitlines() if 'static bool isValidId(' in l)+" }")
    store=source('store_groups.dart')
    binding=store[store.index('  String _decision('):store.index('  Future<void> _handoff(')]
    (d/'binding.dart').write_text("import 'dart:convert'; import 'crypto.dart'; import 'package:crypto/crypto.dart';"+binding.replace('_decision(', 'decision(').replace('_includes(', 'includes('))
    (d/'main.dart').write_bytes((here/fixture).read_bytes())
    subprocess.run([sdk/'bin/dartaotruntime',sdk/'bin/snapshots/gen_kernel_aot.dart.snapshot',
        '--platform',sdk/'lib/_internal/vm_platform.dill','--packages',app/'.dart_tool/package_config.json',
        '--native-assets',app/'build/native_assets/macos/native_assets.json',
        '-o',d/'test.dill',d/'main.dart'],cwd=d,check=True)
    out=subprocess.check_output([sdk/'bin/dartvm',d/'test.dill'],env=env,cwd=d,text=True)
    results=json.loads(out)
    results['source_sha256']=manifest
    print(json.dumps(results,indent=2))
