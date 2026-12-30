"""Run the project's loopback Worker suite against temporary local storage."""
import tempfile,signal,subprocess,os,sys,time,socket,pathlib
server=pathlib.Path(sys.argv[1]).resolve()
cli=pathlib.Path(sys.argv[2]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,WRANGLER_SEND_METRICS='false',WRANGLER_LOG_PATH=tmp,CI='true',HOME=tmp)
    for k in list(env):
        if k.startswith(('CLOUDFLARE_','CF_','WORKER_')):del env[k]
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    p=subprocess.Popen([cli,'dev','--local','--ip=127.0.0.1','--port='+str(port),'--var=DOMAIN:chat.test','--var=RATE_PER_SEC:1000','--var=RATE_BURST:2000','--persist-to='+tmp,'--log-level=error'],cwd=server,env=env,start_new_session=True,stdout=sys.stderr)
    try:
        for i in range(150):
            if p.poll()!=None:raise RuntimeError('local Worker stopped')
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.3):break
            except OSError:time.sleep(.2)
        else:raise RuntimeError('local Worker unavailable')
        subprocess.run(['node','--disable-warning=ExperimentalWarning','--test','--test-reporter=tap','--test-timeout=65000',*sorted(str(k.relative_to(server)) for k in (server/'test').glob('*.test.js'))],env=dict(env,WORKER_PORT=str(port)),cwd=server,timeout=125,check=True)
    finally:
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            p.wait(timeout=10)
