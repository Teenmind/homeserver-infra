"""Exercise publication with synthetic trees and mocked service actions only."""
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

update = runpy.run_path(str(Path(__file__).with_name('update')))['main'].__globals__


class HealthTest(unittest.TestCase):
    def test_timeout_then_success(self):
        from io import BytesIO
        opener = Mock()
        opener.open.side_effect = [TimeoutError(), BytesIO(b'{"status":"ok"}')]
        with patch.dict(update, http=opener, time=Mock()):
            self.assertEqual(update['read_health']('http://localhost')['status'], 'ok')
        self.assertEqual(opener.open.call_count, 2)

    def test_timeout_is_bounded(self):
        opener = Mock()
        opener.open.side_effect = TimeoutError()
        with patch.dict(update, http=opener, time=Mock()):
            with self.assertRaises(TimeoutError):
                update['read_health']('http://localhost')
        self.assertEqual(opener.open.call_count, 3)


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.old = self.root / 'releases' / 'old'
        self.candidate = self.root / 'candidate'
        self.state = self.root / 'state'
        self.state.mkdir()
        for tree in (self.old, self.candidate):
            for name in ('backend/bin/serve-readings.cjs', 'backend/src/shelly/controller.cjs',
                         'dashboard/index.html', 'dashboard/assets/app.js'):
                path = tree / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('<script src="/assets/app.js"></script>')
        self.checkpoint = self.root / 'energy-state.json'
        self.checkpoint.write_text('prior state')
        self.current = self.root / 'current'
        self.current.symlink_to(self.old)
        self.system = Mock()
        context = patch.dict(update, ROOT=self.root, RELEASES=self.old.parent, CANDIDATE=self.candidate,
                             STATE=self.state, CHECKPOINT=self.checkpoint, require_ready=Mock(), wait_ready=Mock(),
                             check_dashboard=Mock(), subprocess=Mock(run=self.system))
        context.start()
        self.addCleanup(context.stop)
        self.old_pair = ('a' * 40, 'b' * 40)
        (self.old / 'REVISIONS').write_text('backend %s\ndashboard %s\n' % self.old_pair)

    def publish(self, backend, dashboard):
        pair = (backend * 40, dashboard * 40)
        (self.candidate / 'REVISIONS').write_text('backend %s\ndashboard %s\n' % pair)
        (self.state / 'lock').touch()
        with patch('sys.argv', ['update']):
            update['main']()

    def actions(self):
        return [call.args[0][1] for call in self.system.call_args_list if call.args[0][0] == 'systemctl']

    def test_unchanged(self):
        self.publish('a', 'b')
        self.assertEqual(self.current.resolve(), self.old)
        self.assertFalse((self.root / 'previous').exists())
        self.assertEqual(self.actions(), [])

    def test_interrupted_dashboard_switch(self):
        (self.root / 'previous').symlink_to(self.old)
        (self.state / 'pending').write_text('a' * 12 + '-' + 'c' * 12)
        self.publish('a', 'c')
        self.assertEqual(self.current.resolve(), self.old)
        self.assertTrue((self.state / 'failed').is_file())
        self.assertEqual(self.actions(), [])
        self.system.assert_not_called()

    def test_dashboard_only(self):
        (self.candidate / 'backend').rename(self.root / 'unused')
        self.publish('a', 'c')
        self.assertEqual(self.actions(), [])
        self.assertEqual(update['revisions'](self.current), ('a' * 40, 'c' * 40))
        self.assertEqual((self.root / 'previous').resolve(), self.old)

    def test_backend_only(self):
        (self.candidate / 'dashboard').rename(self.root / 'unused')
        self.publish('d', 'b')
        self.assertEqual((self.state / 'energy-before.json').read_text(), 'prior state')
        self.assertEqual(self.actions(), ['stop', 'start'])
        self.assertEqual(update['revisions'](self.current), ('d' * 40, 'b' * 40))

    def test_network_or_build_failure(self):
        self.system.side_effect = RuntimeError('offline')
        with self.assertRaises(RuntimeError):
            self.publish('c', 'd')
        self.assertEqual(self.current.resolve(), self.old)
        self.system.side_effect = None
        self.publish('c', 'd')
        self.assertEqual(self.actions(), ['stop', 'start'])

    def test_bad_assets(self):
        (self.candidate / 'dashboard/assets/app.js').unlink()
        with self.assertRaises(ValueError):
            self.publish('a', 'c')
        self.assertEqual(self.current.resolve(), self.old)
        self.assertEqual(self.actions(), [])

    def test_failed_health_holds_the_pair(self):
        update['wait_ready'].side_effect = RuntimeError('unhealthy')
        with self.assertRaises(RuntimeError):
            self.publish('d', 'e')
        self.assertEqual(self.current.resolve(), self.old)
        self.assertEqual(self.actions(), ['stop', 'start', 'stop', 'start'])
        with self.assertRaises(RuntimeError):
            self.publish('d', 'e')
        self.assertEqual(len(self.actions()), 4)

    def test_dashboard_failure_leaves_collector_running(self):
        update['check_dashboard'].side_effect = [None, ValueError('stale HTML')]
        with self.assertRaises(ValueError):
            self.publish('a', 'd')
        self.assertEqual(self.actions(), [])
        self.assertEqual(self.current.resolve(), self.old)


if __name__ == '__main__':
    unittest.main()
