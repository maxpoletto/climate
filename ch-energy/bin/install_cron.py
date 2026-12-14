"""Install the CH Energy production schedule in the import user's crontab."""

import os
import re
import subprocess

COMMAND = 'cd /var/www/ch-energy/importer && make update-shared'
DEFAULT = f'24 6 * * * {COMMAND} >> /tmp/ch-energy-import.log 2>&1\n'
# Only replace the command. Retain the user's schedule, redirection and comments.
JOB = re.compile(
    r'^(?P<schedule>\s*(?:@\w+|(?:\S+\s+){4}\S+)\s+)'
    r'cd\s+/var/www/(?:'
    r'(?:maxp(?:dotnet)?/html/)?climate/ch-energy/?\s+&&\s+make\s+import|'
    r'ch-energy/importer/?\s+&&\s+make\s+update-shared)'
    r'(?P<suffix>\s*(?:[12]?>.*|#.*)?)$'
)


def migrate(current):
    lines = []
    schedules = {}
    for line in current.splitlines(keepends=True):
        if not line.lstrip().startswith('#') and 'ch-energy' in line:
            job = JOB.fullmatch(line.rstrip('\n'))
            if job:
                schedule, suffix = job.groups()
                key = tuple(int(field) if field.isdecimal() else field for field in schedule.split())
                if key in schedules:
                    if schedules[key] != suffix:
                        raise SystemExit('Conflicting CH Energy jobs. Check crontab -l.')
                    continue
                schedules[key] = suffix
                line = schedule + COMMAND + suffix + '\n'
            elif re.search(r'\bmake\s+(?:import|update-shared)\b', line):
                raise SystemExit('Unrecognized CH Energy job. Check crontab -l.')
        lines.append(line)
    if not schedules:
        if current and not current.endswith('\n'):
            lines.append('\n')
        lines.append(DEFAULT)
    return ''.join(lines)


def install():
    result = subprocess.run(['crontab', '-l'], env=dict(os.environ, LC_ALL='C'),
                            capture_output=True, text=True)
    if result.returncode:
        if result.returncode != 1 or not result.stderr.startswith('no crontab for '):
            raise SystemExit(result.stderr.strip() or 'Could not read crontab')
    updated = migrate(result.stdout)
    if updated == result.stdout:
        return False
    subprocess.run(['crontab', '-'], input=updated, text=True, check=True)
    return True


if __name__ == '__main__':
    if install():
        print('Installed CH Energy import schedule.')
    else:
        print('CH Energy import schedule already installed.')
