from pqc_migration_tool.worker.controls150 import *
import pytest

def test_mirror(tmp_path):
    for alias in ('../test','ssh://host','repo.git','-x/y'):
        with pytest.raises(ValueError):private_revision(tmp_path,alias,'a'*40)
    repo=tmp_path/'test.git'
    subprocess.run(['git','init','--bare',str(repo)],check=True)
    tree=subprocess.check_output(['git','--git-dir='+str(repo),'mktree'],input=b'').decode().strip()
    sha=subprocess.check_output(['git','--git-dir='+str(repo),'-c','user.name=test','-c','user.email=test@example.invalid','commit-tree',tree,'-m','fixture'],text=True).strip()
    assert private_revision(tmp_path,'test',sha)[1]==sha
