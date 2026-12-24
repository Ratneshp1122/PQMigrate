"""Repository input boundary checks; network acquisition is checked by a separate live replay."""
import pytest
from worker.acquisition import normalize_url,validate_ref

@pytest.mark.parametrize('raw,expected',[
 ('golang-jwt/jwt','https://github.com/golang-jwt/jwt.git'),
 ('https://github.com/pyca/cryptography/','https://github.com/pyca/cryptography.git'),
 ('https://gitlab.com/group/subgroup/repo.git','https://gitlab.com/group/subgroup/repo.git'),
 ('https://bitbucket.org/team/project','https://bitbucket.org/team/project.git'),
])
def test_public_repository_normalization(raw,expected):
    assert normalize_url(raw)==expected

@pytest.mark.parametrize('url',[
 'file:///etc/passwd','http://127.0.0.1/repo','https://localhost/a/b',
 'https://github.com.evil.example/a/b','https://user:token@github.com/a/b',
 'ssh://github.com/a/b','https://github.com/a/b?token=secret',
 'https://github.com/a/b#ref','https://github.com/a/b/tree/main',
 'https://github.com/a/%2e%2e','https://github.com/a/../b','https://github.com:123/a/b',
 'https://github.com//b','https://github.com/-a/b',
])
def test_non_public_or_ambiguous_repository_rejected(url):
    with pytest.raises(ValueError):normalize_url(url)

@pytest.mark.parametrize('ref',['--upload-pack=evil','../../escape','main.lock','a@{b','x;rm','feature/'])
def test_unsafe_ref_rejected(ref):
    with pytest.raises(ValueError):validate_ref(ref)


def test_valid_ref():
    assert validate_ref('feature/crypto-v2')=='feature/crypto-v2'


def test_size_budget_is_checked_after_acquisition(tmp_path):
    from worker.acquisition import check_size
    (tmp_path/'large.txt').write_bytes(b'x'*30)
    with pytest.raises(ValueError,match='size budget'):check_size(tmp_path,10)


def test_clone_uses_no_target_execution_or_user_credentials(tmp_path,monkeypatch):
    import worker.acquisition as acquisition
    captured={}
    class Child:
        returncode=0
        def poll(self):return 0
    def popen(command,**kwargs):
        captured['command']=command;captured['options']=kwargs
        (tmp_path/'repository').mkdir()
        return Child()
    monkeypatch.setattr(acquisition.subprocess,'Popen',popen)
    monkeypatch.setattr(acquisition.subprocess,'check_output',lambda *a,**kw:'a'*40+'\n')
    source,meta=acquisition.acquire_repository('owner/repo','main',tmp_path,lambda:None)
    assert source==tmp_path/'repository'
    assert '--no-recurse-submodules' in captured['command']
    assert 'http.followRedirects=false' in captured['command']
    assert '--branch=main' in captured['command']
    assert captured['command'][-2]=='https://github.com/owner/repo.git'
    assert captured['options']['env']['GIT_ALLOW_PROTOCOL']=='https'
    assert captured['options']['env']['GIT_TERMINAL_PROMPT']=='0'
    assert meta['source_commit']=='a'*40
