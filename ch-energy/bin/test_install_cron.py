"""Test cron handover without accessing a real crontab."""

import subprocess
import unittest
from unittest.mock import patch

from install_cron import COMMAND, DEFAULT, install, migrate


class CronTest(unittest.TestCase):
    def test_move_existing_jobs_once(self):
        old = 'cd /var/www/maxp/html/climate/ch-energy && make import'
        other = f'MAILTO=""\n# 0 3 * * * {old}\n0 8 * * * cd /tmp/app && make import\n'
        jobs = (f'0 2 * * 0 {old} >> /tmp/ch-energy-import.log 2>&1\n'
                f'24 06 * * * {old} > /tmp/custom.log 2>&1\n')
        expected = other + jobs.replace(old, COMMAND)
        self.assertEqual(migrate(other + jobs), expected)
        self.assertEqual(migrate(expected), expected)
        self.assertEqual(migrate(expected + jobs.replace('06', '6')), expected)

    def test_conflicting_log_files(self):
        with self.assertRaises(SystemExit):
            migrate(DEFAULT + DEFAULT.replace('ch-energy-import.log', 'alternate.log'))

    def test_leave_unrecognized_jobs_for_review(self):
        with self.assertRaises(SystemExit):
            migrate('0 3 * * * cd /var/www/climate/ch-energy && make import custom\n')

    @patch('install_cron.subprocess.run')
    def test_first_install(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, '', 'no crontab for maxp\n')
        install()
        run.assert_called_with(['crontab', '-'], input=DEFAULT, text=True, check=True)

    @patch('install_cron.subprocess.run')
    def test_no_write_on_failure_or_repeat(self, run):
        run.return_value = subprocess.CompletedProcess([], 1, '', 'permission denied')
        with self.assertRaises(SystemExit):
            install()
        run.assert_called_once()
        run.reset_mock()
        run.return_value = subprocess.CompletedProcess([], 0, DEFAULT, '')
        install()
        run.assert_called_once()


if __name__ == '__main__':
    unittest.main()
