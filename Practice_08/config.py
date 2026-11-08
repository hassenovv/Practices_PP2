from configparser import ConfigParser
from pathlib import Path


def load_config(filename="database.ini", section="postgresql"):
    """Read database.ini and return the login details as a dictionary."""
    path = Path(__file__).parent / filename
    parser = ConfigParser()
    if not parser.read(path):
        raise FileNotFoundError(f"Can't find {path}")
    if not parser.has_section(section):
        raise KeyError(f"No [{section}] line in {path}")
    return dict(parser.items(section))
