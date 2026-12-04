"""Check the Git index against the explicit source-release file list."""
import hashlib,json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def main():
    allowed=json.loads((ROOT/'RELEASE_FILES.json').read_text(encoding='utf-8'))['files']
    if len(allowed)!=len(set(allowed)):raise ValueError('Duplicate release paths')
    result=subprocess.run(['git','ls-files','-z'],cwd=ROOT,check=True,capture_output=True)
    tracked=set(result.stdout.decode('utf-8').split('\0'))-{''}
    if tracked!=set(allowed):
        raise ValueError(f'Unexpected tracked files: {sorted(tracked-set(allowed))}; missing: {sorted(set(allowed)-tracked)}')
    sizes=[]
    for name in sorted(tracked):
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or not p.is_file() or p.is_symlink():raise ValueError('Invalid path: '+name)
        if p.suffix.lower() in ('.nds','.sav','.srm','.dsv','.ml1','.ml2','.ml3','.ml4','.zip','.dll','.exe','.pyc'):raise ValueError('Private/generated binary: '+name)
        n=p.stat().st_size
        if n>32*1024*1024:raise ValueError('Unexpected large release file: '+name)
        blob=subprocess.run(['git','show',':'+name],cwd=ROOT,check=True,capture_output=True).stdout
        if hashlib.sha256(blob).digest()!=hashlib.sha256(p.read_bytes()).digest():raise ValueError('Unstaged content: '+name)
        sizes.append(n)
    pointer=json.loads((ROOT/'CardStudio_M23C01L/engine_components/CURRENT.json').read_text(encoding='utf-8'))
    lib=ROOT/'CardStudio_M23C01L/engine_components'/pointer['path']
    if hashlib.sha256(lib.read_bytes()).hexdigest()!=pointer['sha256']:raise ValueError('Registry pointer hash mismatch')
    print(json.dumps(dict(status='PASS_EXPLICIT_RELEASE_FILES_ONLY',files=len(tracked),bytes=sum(sizes),library_version=pointer['version']),indent=2))

if __name__=='__main__':main()
