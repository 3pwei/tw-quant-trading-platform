import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'deploy/security/runtime-poc'
metrics = runpy.run_path(str(ROOT / 'compare.py'))['metrics']


class RuntimeComparison(unittest.TestCase):
    def setUp(self):
        self.os = dict(Class='os-pkgs', Packages=[dict(Name='libc6', Version='1', SrcName='glibc')])
        self.report = dict(Metadata=dict(OS=dict(Family='debian', Name='13')), Results=[
            self.os, dict(Type='python-pkg', Packages=[dict(Name=x) for x in ('numpy', 'tw-quant-core')])])

    def test_missing_package_cannot_pass_zero_findings(self):
        with self.assertRaises(AssertionError):
            metrics(self.report, {'libc6', 'libuuid1'})

    def test_missing_source_rejected(self):
        self.os['Packages'][0]['SrcName'] = ''
        with self.assertRaises(AssertionError):
            metrics(self.report, {'libc6'})

    def test_mixed_fix_status_remains_unfixed(self):
        item = dict(Severity='HIGH', VulnerabilityID='test')
        self.os['Vulnerabilities'] = [item, dict(item, FixedVersion='2')]
        result = metrics(self.report, {'libc6'})
        self.assertEqual((result['high'], result['unique'], result['fixable'], result['unfixed']), (2, 1, 0, 1))

    def test_wrong_os_fails_closed(self):
        self.report['Metadata']['OS']['Family'] = 'unknown'
        with self.assertRaises(AssertionError):
            metrics(self.report, {'libc6'})

    def test_interpreter_supplement_preserves_findings_and_dependencies(self):
        supplement = runpy.run_path(str(ROOT / 'compare.py'))['supplement']
        bom = {'metadata': {'component': {'bom-ref': 'root'}},
               'components': [{'name': 'original'}], 'vulnerabilities': [{'id': 'test'}],
               'dependencies': [{'ref': 'root', 'dependsOn': ['original']}]}
        result = supplement(bom, {'version': '3.14.0', 'files': {
            '/usr/local/bin/python3.14': 'a'*64, '/usr/local/lib/libpython3.14.so.1.0': 'b'*64}})
        self.assertEqual([p['name'] for p in result['components']], ['original', 'CPython', 'libpython'])
        self.assertEqual(result['vulnerabilities'], [{'id': 'test'}])
        self.assertEqual(len(result['dependencies'][0]['dependsOn']), 3)

    def test_remediation_boundary(self):
        fragment = (ROOT / 'remediate.dockerfile').read_text()
        self.assertIn('sha256sum -c -', fragment)
        self.assertIn('dpkg -i /tmp/poc-sqlite.deb', fragment)
        self.assertNotIn('apt-get', fragment)
        self.assertNotIn('libuuid.so', fragment)
        self.assertNotIn('/var/lib/dpkg', fragment)
        self.assertNotIn('poc-sqlite', (ROOT / 'Dockerfile').read_text())
        scan = (ROOT / 'scan.sh').read_text()
        for tag in ['base-market', 'base-worker', 'old-market', 'old-worker',
                    'min-market', 'min-worker', 'min-fixture']:
            self.assertIn(tag, scan)
