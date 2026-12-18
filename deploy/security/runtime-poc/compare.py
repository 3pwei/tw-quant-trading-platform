import json
import sys
import re
import uuid
from pathlib import Path


def metrics(report, expected):
    os = report['Metadata']['OS']
    assert os['Family'] == 'debian' and os['Name'].split('.')[0] == '13'
    results = report['Results']
    packages = {p['Name']: p for r in results if r.get('Class') == 'os-pkgs' for p in r.get('Packages', [])}
    assert expected <= packages.keys(), expected - packages.keys()
    assert all(p['Version'] and p['SrcName'] for p in packages.values())
    python = {p['Name'] for r in results if r.get('Type') == 'python-pkg' for p in r.get('Packages', [])}
    assert {'numpy', 'tw-quant-core'} <= python
    findings = [v for r in results for v in r.get('Vulnerabilities', []) if v['Severity'] in ('HIGH', 'CRITICAL')]
    ids = {v['VulnerabilityID'] for v in findings}
    unfixed = {v['VulnerabilityID'] for v in findings if not v.get('FixedVersion')}
    return dict(os=len(packages), python=len(python), high=sum(v['Severity']=='HIGH' for v in findings),
                critical=sum(v['Severity']=='CRITICAL' for v in findings), unique=len(ids),
                fixable=len(ids-unfixed), unfixed=len(unfixed), ids=sorted(ids))



def supplement(sbom, runtime):
    """Produce a distinct BOM, retaining all scanner components and findings."""
    assert runtime['version'].startswith('3.14.') and len(runtime['files']) == 2
    sbom['serialNumber'] = 'urn:uuid:' + str(uuid.uuid4())
    root = sbom['metadata']['component']['bom-ref']
    dependency = next((d for d in sbom['dependencies'] if d['ref'] == root), None)
    if dependency is None:
        dependency = {'ref': root, 'dependsOn': []}
        sbom['dependencies'].append(dependency)
    for path, digest in runtime['files'].items():
        assert re.fullmatch('[a-f0-9]{64}', digest)
        ref = 'urn:sha256:' + digest
        binary = path.startswith('/usr/local/bin/')
        sbom['components'].append({
            'type': 'application' if binary else 'library', 'bom-ref': ref,
            'name': 'CPython' if binary else 'libpython', 'version': runtime['version'],
            'hashes': [{'alg': 'SHA-256', 'content': digest}],
            'properties': [{'name': 'runtime:path', 'value': path}],
        })
        dependency.setdefault('dependsOn', []).append(ref)
    return sbom


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    for image in ['base-market', 'base-worker', 'old-market', 'old-worker', 'min-market', 'min-worker', 'min-fixture']:
        required = {'libc6', 'libsqlite3-0', 'coreutils', 'libssl3t64', 'tzdata'}
        if not image.startswith('base'):
            required.update(json.loads((directory / (image+'.inventory')).read_text())['packages'])
        report = json.loads((directory / (image+'.json')).read_text())
        sbom = json.loads((directory / (image+'.cdx')).read_text())
        components = {(p['name'], p.get('version')) for p in sbom['components']}
        for result in report['Results']:
            for p in result.get('Packages', []):
                version = (str(p['Epoch'])+':' if p.get('Epoch') else '') + p['Version']
                if p.get('Release'):
                    version += '-' + p['Release']
                assert (p['Name'], version) in components, (image, p['Name'], version)
        if image.startswith('min'):
            assert ('libsqlite3-0', '3.55.0-1') in components
            assert not {'libuuid1', 'libncursesw6', 'libtinfo6', 'libreadline8t64'} & {p[0] for p in components}
        installed = json.loads((directory / (image+'.python')).read_text())
        def normalized(name):
            return re.sub(r'[-_.]+', '-', name).lower()
        wheel_inventory = {(normalized(k), v) for k, v in installed.items()}
        scanned = {(normalized(p['Name']), p['Version']) for r in report['Results']
                   if r.get('Type') == 'python-pkg' for p in r.get('Packages', [])}
        assert wheel_inventory == scanned, wheel_inventory ^ scanned
        assert ('tw-quant-core', '1.2.0') in components
        if image == 'min-fixture':
            assert ('shioaji', '1.8.1') in components
        print(image, metrics(report, required))
        runtime = json.loads((directory / (image+'.interpreter')).read_text())
        print(image, 'CPython', runtime['version'])
        (directory / (image+'.supplemented.cdx.json')).write_text(json.dumps(supplement(sbom, runtime)))
