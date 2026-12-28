"""Optional GitHub release notification."""
import json
from http.client import HTTPException
from urllib.request import Request, urlopen

from project import GITHUB_URL, LATEST_URL, version


def latest(current):
    installed = version(current)
    if not installed:
        return None
    request = Request(LATEST_URL,
                      headers={'Accept':'application/vnd.github+json','User-Agent':'ShapeStudio/'+current})
    try:
        with urlopen(request,timeout=5) as response:
            data = json.loads(response.read(1024*1024))
    except (OSError,HTTPException,ValueError,RecursionError):
        return None
    if not isinstance(data,dict) or data.get('draft') or data.get('prerelease'):
        return None
    tag = data.get('tag_name')
    available = version(tag)
    if available and available>installed:
        return dict(tag=tag,url=f'{GITHUB_URL}/releases/tag/{tag}')
    return None
