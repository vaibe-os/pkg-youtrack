"""A user's YouTrack servers share one private YAML file. No repository choices here."""
import os
from pathlib import Path
import re
import stat
import tempfile

import yaml

from adapter import origin


class Loader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        if len(node.value) != len(result):
            raise ValueError("duplicate key")
        return result


def _file():
    return Path.home().resolve() / ".config" / "vaibe" / "secrets.yml"


def _read(path):
    if path.resolve() != path or path.is_symlink():
        raise ValueError("unexpected link")
    if not path.exists():
        return {}
    s = path.stat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_size > 1024 * 1024:
        raise ValueError("invalid secrets file")
    if os.name == "posix" and (s.st_uid != os.getuid() or s.st_mode & 0o077):
        raise ValueError("private permissions required")
    try:
        config = yaml.load(path.read_text(encoding="utf-8"), Loader=Loader)
    except (yaml.YAMLError, RecursionError, TypeError):
        raise ValueError("invalid secrets file") from None
    if not isinstance(config, dict) or not isinstance(config.get("youtrack", {}), dict):
        raise ValueError("expected a server map")
    return config


def _key(host):
    name, port = origin(host)
    return name if port == 443 else f"{name}:{port}"


def _valid(value):
    return isinstance(value, str) and re.fullmatch(r"[!-~]{1,8192}", value)


def load_token(host):
    value = _read(_file()).get("youtrack", {}).get(_key(host))
    if not _valid(value):
        raise ValueError("missing token")
    return value


def store_token(host, token, *, replace=False):
    name = _key(host)
    if not _valid(token):
        raise ValueError("invalid token")
    path = _file()
    if path.resolve() != path:
        raise ValueError("unexpected link")
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    s = path.parent.stat()
    if os.name == "posix" and (s.st_uid != os.getuid() or s.st_mode & 0o022):
        raise ValueError("unsafe settings directory")
    # One writer at a time. Never overwrite another login's update.
    lock = path.with_suffix(".yml.lock")
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        _store(path, name, token, replace)
    finally:
        lock.unlink(missing_ok=True)


def _store(path, name, token, replace):
    config = _read(path)
    servers = config.setdefault("youtrack", {})
    if servers.get(name) == token:
        return
    if name in servers and not replace:
        raise ValueError("token already configured")
    servers[name] = token
    data = yaml.safe_dump(config, allow_unicode=True, sort_keys=False)
    if len(data.encode()) > 1024 * 1024:
        raise ValueError("oversized configuration")
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(data)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)
