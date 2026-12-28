"""Shared project settings and build metadata."""
import os
from pathlib import Path
import re
import sys

VERSION = '1.7.6'
REPOSITORY = 'HvTcCore/SW-ShapeStudio'
AUTHOR = 'HvTcCore'

GITHUB_URL = f'https://github.com/{REPOSITORY}'
LATEST_URL = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
ROOT = Path(__file__).resolve().parent
TAG_FILE = 'release-tag.txt'


def version(tag):
    if not isinstance(tag,str):
        return None
    match = re.fullmatch(r'(?:ShSt-)?v([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})',tag)
    return tuple(map(int,match.groups())) if match else None


def build_tag(ref):
    prefix = 'refs/tags/'
    tag = ref.removeprefix(prefix)
    return tag if ref.startswith(prefix) and version(tag) else ''


def read_tag():
    try:
        tag = Path(__file__).with_name(TAG_FILE).read_text(encoding='ascii').strip()
    except (OSError,UnicodeError):
        return ''
    return tag if version(tag) else ''


def build_version(tag):
    return tag.split('v',1)[1] if version(tag) else VERSION


def windows_info(number):
    parts = tuple(map(int,number.split('.')))
    if len(parts)!=3 or not all(0<=n<=65535 for n in parts):
        raise ValueError(f'Invalid Windows version: {number}')
    template = (ROOT/'version_info.txt').read_text(encoding='utf-8')
    return template.format(parts=parts+(0,),version=number,author=AUTHOR,
                           copyright=f'© {AUTHOR} · AGPLv3')


if __name__=='__main__':
    tag = build_tag(os.environ.get('GITHUB_REF',''))
    number = build_version(tag)
    if sys.argv[1:]==['--version']:
        print(number)
    else:
        folder = ROOT/'build'
        folder.mkdir(exist_ok=True)
        (folder/TAG_FILE).write_text(tag+'\n',encoding='ascii')
        if os.name=='nt':
            (folder/'version_info.txt').write_text(windows_info(number),encoding='utf-8')
        print('Shape Studio',tag or number)
