"""Acquire a public hosted Git source tree; never execute its code or hooks."""
import os
from pathlib import Path
import re
import subprocess
import signal
import time
from urllib.parse import urlsplit

HOSTS={'github.com','gitlab.com','bitbucket.org'}


def normalize_url(raw):
    value=raw.strip()
    if re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',value):
        value='https://github.com/'+value
    url=urlsplit(value)
    if url.scheme!='https' or url.hostname not in HOSTS or url.username or url.password or url.port not in (None,443) or url.query or url.fragment:
        raise ValueError('Use a public HTTPS repository on GitHub, GitLab or Bitbucket')
    path=url.path.rstrip('/')
    if path.endswith('.git'): path=path[:-4]
    parts=path.lstrip('/').split('/')
    if len(parts)<2 or (url.hostname!='gitlab.com' and len(parts)!=2):
        raise ValueError('Use the repository root URL, not a file or branch page')
    if any(not re.fullmatch(r'[A-Za-z0-9_.-]+',p) or p in ('.','..') or p.startswith('-') for p in parts):
        raise ValueError('Invalid repository path')
    return 'https://'+url.hostname+'/'+('/'.join(parts))+'.git'


def validate_ref(value):
    value=(value or '').strip()
    if value and (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,149}',value) or '..' in value or value.endswith(('.lock','/'))):
        raise ValueError('Invalid branch or tag')
    return value


def check_size(source,max_bytes):
    size=0
    for current,dirs,files in os.walk(source,followlinks=False):
        dirs[:]=[d for d in dirs if not (Path(current)/d).is_symlink()]
        for name in files:
            path=Path(current)/name
            try:
                if not path.is_symlink():size+=path.stat().st_size
            except FileNotFoundError:pass
            if size>max_bytes:raise ValueError('Repository exceeds the acquisition size budget')
    return size


def terminate(child):
    if os.name=='nt':
        subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
    else:
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
    child.wait(timeout=10)


def acquire_repository(raw_url,ref,output,heartbeat,timeout=120,max_bytes=250_000_000):
    url=normalize_url(raw_url)
    ref=validate_ref(ref)
    output=Path(output)
    source=output/'repository'
    hooks=output/'empty-hooks';hooks.mkdir(exist_ok=True)
    template=output/'empty-template';template.mkdir(exist_ok=True)
    environment={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_CONFIG_NOSYSTEM':'1',
                 'GIT_CONFIG_GLOBAL':os.devnull,'GIT_ALLOW_PROTOCOL':'https','GIT_LFS_SKIP_SMUDGE':'1'}
    command=['git','-c','http.followRedirects=false','-c','credential.helper=',
             '-c',f'core.hooksPath={hooks.resolve()}','-c',f'init.templateDir={template.resolve()}',
             '-c','protocol.file.allow=never','-c','filter.lfs.required=false',
             'clone','--depth=1','--single-branch','--no-tags','--no-recurse-submodules']
    if ref:command.append('--branch='+ref)
    command += ['--',url,str(source)]
    heartbeat()
    with (output/'acquisition.log').open('w',encoding='utf-8') as log:
        settings={'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}
        child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=environment,**settings)
        started=time.monotonic();last_check=started
        try:
            while child.poll() is None:
                if time.monotonic()-started>timeout:raise TimeoutError('Repository acquisition exceeded 120 seconds')
                if time.monotonic()-last_check>3:
                    heartbeat()
                    check_size(source,max_bytes)
                    last_check=time.monotonic()
                time.sleep(.25)
            if child.returncode:
                raise ValueError('Could not acquire this public repository. Check its canonical URL, public access and branch/tag. See acquisition.log for Git diagnostics.')
        finally:
            if child.poll() is None:
                terminate(child)
    check_size(source,max_bytes)
    # No target commands are run. rev-parse reads Git metadata only.
    commit=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],env=environment,text=True,timeout=10).strip()
    if not re.fullmatch(r'[0-9a-f]{40,64}',commit):raise ValueError('Could not establish the acquired source revision')
    return source,{'repository_url':url,'requested_ref':ref or 'default branch','source_commit':commit,
                   'acquisition':'isolated shallow clone; redirects, hooks, credentials and submodules disabled'}
