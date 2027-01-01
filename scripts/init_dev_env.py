import os
from pathlib import Path
import secrets
import subprocess
import sys
from urllib.parse import quote


def create_env(repository_root: Path) -> Path:
    repository_root = repository_root.resolve()
    env_path = repository_root / '.env'
    template_path = repository_root / '.env.example'

    if env_path.exists():
        raise FileExistsError(f'{env_path} already exists; refusing to overwrite it.')

    ignored = subprocess.run(
        ['git', 'check-ignore', '--quiet', '--', '.env'],
        cwd=repository_root,
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if ignored.returncode == 1:
        raise RuntimeError('.env is not ignored by Git; refusing to write a secret.')
    if ignored.returncode != 0:
        raise RuntimeError('Could not verify that .env is ignored by Git.')

    lines = template_path.read_text(encoding='utf-8').splitlines(keepends=True)
    entries = {}
    for key in ('DJANGO_SECRET_KEY', 'DATABASE_URL', 'POSTGRES_DB', 'POSTGRES_USER', 'POSTGRES_PASSWORD'):
        indexes = [
            index
            for index, line in enumerate(lines)
            if line.rstrip('\r\n').partition('=')[0] == key
        ]
        if len(indexes) != 1:
            raise ValueError(f'.env.example must contain exactly one {key} entry.')
        entries[key] = indexes[0]

    def template_value(key: str) -> str:
        return lines[entries[key]].rstrip('\r\n').partition('=')[2]

    database_name = template_value('POSTGRES_DB')
    database_user = template_value('POSTGRES_USER')
    if not database_name or not database_user:
        raise ValueError('POSTGRES_DB and POSTGRES_USER must not be empty.')

    database_password = secrets.token_urlsafe(32)
    values = {
        'DJANGO_SECRET_KEY': secrets.token_urlsafe(50),
        'DATABASE_URL': (
            f'postgresql://{quote(database_user, safe="")}:'
            f'{quote(database_password, safe="")}@db:5432/{quote(database_name, safe="")}'
        ),
        'POSTGRES_PASSWORD': database_password,
    }
    for key, value in values.items():
        index = entries[key]
        newline = '\r\n' if lines[index].endswith('\r\n') else '\n'
        lines[index] = f'{key}={value}{newline}'

    descriptor = os.open(env_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='') as env_file:
            env_file.writelines(lines)
    except OSError:
        env_path.unlink(missing_ok=True)
        raise

    return env_path


def main() -> int:
    repository_root = Path(__file__).resolve().parents[1]
    try:
        env_path = create_env(repository_root)
    except (OSError, RuntimeError, ValueError) as error:
        print(f'Could not initialize local environment: {error}', file=sys.stderr)
        return 1

    print(f'Created {env_path.name} with a private Django secret.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
