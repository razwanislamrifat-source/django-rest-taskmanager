import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from init_dev_env import create_env


class CreateEnvTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.repository_root = Path(self.temporary_directory.name)
        self.template_path = self.repository_root / '.env.example'
        self.template_path.write_text(
            'DJANGO_SECRET_KEY=\n'
            'DEBUG=True\n'
            'DATABASE_URL=\n'
            'POSTGRES_DB=taskmanager\n'
            'POSTGRES_USER=django\n'
            'POSTGRES_PASSWORD=\n',
            encoding='utf-8',
        )

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_creates_private_env_with_generated_secret(self):
        with patch(
            'init_dev_env.subprocess.run',
            return_value=subprocess.CompletedProcess([], 0),
        ):
            env_path = create_env(self.repository_root)

        values = dict(
            line.split('=', 1)
            for line in env_path.read_text(encoding='utf-8').splitlines()
        )
        self.assertGreaterEqual(len(values['DJANGO_SECRET_KEY']), 50)
        self.assertGreaterEqual(len(values['POSTGRES_PASSWORD']), 40)
        self.assertNotEqual(values['DJANGO_SECRET_KEY'], '')
        self.assertNotEqual(values['POSTGRES_PASSWORD'], '')
        self.assertEqual(
            values['DATABASE_URL'],
            f"postgresql://django:{values['POSTGRES_PASSWORD']}@db:5432/taskmanager",
        )
        self.assertEqual(values['DEBUG'], 'True')
        if os.name == 'posix':
            self.assertEqual(stat.S_IMODE(env_path.stat().st_mode), 0o600)

    def test_refuses_to_overwrite_existing_env(self):
        env_path = self.repository_root / '.env'
        env_path.write_text('KEEP=this-value\n', encoding='utf-8')

        with patch('init_dev_env.subprocess.run') as check_ignore:
            with self.assertRaises(FileExistsError):
                create_env(self.repository_root)

        check_ignore.assert_not_called()
        self.assertEqual(env_path.read_text(encoding='utf-8'), 'KEEP=this-value\n')

    def test_refuses_to_write_when_env_is_not_ignored(self):
        with patch(
            'init_dev_env.subprocess.run',
            return_value=subprocess.CompletedProcess([], 1),
        ):
            with self.assertRaisesRegex(RuntimeError, 'not ignored'):
                create_env(self.repository_root)

        self.assertFalse((self.repository_root / '.env').exists())

    def test_refuses_template_without_exactly_one_secret_entry(self):
        self.template_path.write_text('DEBUG=True\n', encoding='utf-8')
        with patch(
            'init_dev_env.subprocess.run',
            return_value=subprocess.CompletedProcess([], 0),
        ):
            with self.assertRaisesRegex(ValueError, 'exactly one'):
                create_env(self.repository_root)

        self.assertFalse((self.repository_root / '.env').exists())

    def test_cli_creates_gitignored_env_without_printing_secret(self):
        git = shutil.which('git')
        if git is None:
            self.skipTest('git is required for the CLI integration test')

        cli_root = self.repository_root / 'cli'
        scripts_directory = cli_root / 'scripts'
        scripts_directory.mkdir(parents=True)
        (cli_root / '.gitignore').write_text('.env\n', encoding='utf-8')
        (cli_root / '.env.example').write_text(
            'DJANGO_SECRET_KEY=\n'
            'DEBUG=True\n'
            'DATABASE_URL=\n'
            'POSTGRES_DB=taskmanager\n'
            'POSTGRES_USER=django\n'
            'POSTGRES_PASSWORD=\n',
            encoding='utf-8',
        )
        script_path = scripts_directory / 'init_dev_env.py'
        shutil.copyfile(Path(__file__).with_name('init_dev_env.py'), script_path)
        subprocess.run([git, 'init', '--quiet'], cwd=cli_root, check=True)

        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=cli_root,
            capture_output=True,
            check=False,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        env_content = (cli_root / '.env').read_text(encoding='utf-8')
        values = dict(line.split('=', 1) for line in env_content.splitlines())
        secret = values['DJANGO_SECRET_KEY']
        database_password = values['POSTGRES_PASSWORD']
        self.assertGreaterEqual(len(secret), 50)
        self.assertGreaterEqual(len(database_password), 40)
        self.assertNotIn(secret, result.stdout)
        self.assertNotIn(database_password, result.stdout)
        self.assertEqual(
            values['DATABASE_URL'],
            f'postgresql://django:{database_password}@db:5432/taskmanager',
        )
        if os.name == 'posix':
            self.assertEqual(stat.S_IMODE((cli_root / '.env').stat().st_mode), 0o600)


if __name__ == '__main__':
    unittest.main()
