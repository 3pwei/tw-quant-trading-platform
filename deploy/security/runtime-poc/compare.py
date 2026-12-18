import json
import sys
import re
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


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    for image in ['base-market', 'base-worker', 'min-market', 'min-worker', 'min-fixture']:
        required = {'libc6', 'libsqlite3-0', 'coreutils', 'libssl3t64', 'tzdata'}
        if image.startswith('min'):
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
