from worker.dependencies import dependencies
def test_manifest(tmp_path):
    for name,data in [('Gemfile.lock','    jwt (2.1)'),('build.gradle','implementation "a:b:1"'),('yarn.lock','jwt@^1:\n  version "1"'),('a.csproj','<Project><PackageReference Include="A" Version="1"/></Project>'),('composer.lock','{"packages":[{"name":"a"}]}'),('poetry.lock','[[package]]\nname="a"')]:
        p=tmp_path/name
        p.write_text(data)
        assert len(list(dependencies(p)))==1
