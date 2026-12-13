"""Check a saved DNAME target."""


def survey(entries):
    """Accept a listing only when it contains no symlinks."""
    for name, is_dir, is_symlink in entries:
        if is_symlink:
            return False
    return True
