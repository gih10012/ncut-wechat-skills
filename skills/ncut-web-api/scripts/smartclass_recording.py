"""Read recording metadata and download tracks advertised by NCUT SmartClass."""
from datetime import date
import json
import os
import re
import shutil
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, ProxyHandler

from ncut import emit, NoRedirect
from smartclass import ORIGIN, query


def media_open(url):
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.netloc not in
            ('lubo.ncut.edu.cn', 'lubo.ncut.edu.cn:8083')):
        raise ValueError('Unexpected recording media origin')
    return build_opener(ProxyHandler({}), NoRedirect()).open(url, timeout=60)


def recordings(args):
    page, limit = max(1, args.page), max(1, min(100, args.limit))
    params = dict(SchoolID=2049, PageSize=limit, PageNumber=page,
                  Sort='StartTime', Order=1, TitleKey=args.query)
    if args.date:
        params['StartDate'] = params['EndDate'] = date.fromisoformat(args.date).isoformat()
    info, value = query('/Webapi/V1/Video/GetMyVideoList', params, args.account)
    if not info['ok']:
        return emit(info)
    fields = ('Title', 'StartTime', 'StopTime', 'Teachers', 'ClassRoomName', 'NewID', 'Duration')
    rows = [{k: row.get(k) for k in fields} for row in value['Data']]
    for row in rows:
        row['player'] = ORIGIN + '/PlayPages/Video.aspx?NewID=' + row['NewID']
    emit({**info, 'total': value['TotalCount'], 'rows': rows,
          'has_more': page * limit < value['TotalCount']})


def tracks(args):
    if not re.fullmatch('[0-9a-fA-F]{32}', args.video_id or ''):
        raise ValueError('--video-id must be a recording NewID')
    if bool(args.download) != bool(args.output):
        raise ValueError('--download and --output are required together')
    info, value = query('/Video/GetVideoInfoDtoByID', {'NewId': args.video_id}, args.account)
    if not info['ok']:
        return emit(info)
    segments = []
    for segment in value.get('VideoSegmentInfo', []):
        with media_open(segment['IndexJsonFileUri']) as response:
            body = response.read(1_000_000).decode('utf-8-sig')
        index = json.loads(re.sub(r'^\s*var\s+Info\s*=\s*', '', body).rstrip('; \t\n\r'))
        sources = {}
        for key in ('VGA', 'Video1', 'Video2', 'Video3'):
            item = index.get(key) or {}
            name = item.get('Src') or ''
            if re.fullmatch(r'[\w.-]+\.mp4', name):
                sources[key] = item
        entry = {'segment': segment['Index'],
                 'tracks': {key: {'start_ms': item.get('StartTime'),
                                  'width': item.get('Width'), 'height': item.get('Height')}
                            for key, item in sources.items()}}
        if args.download and args.download in sources:
            entry['path'] = download(segment, sources[args.download]['Src'], args.output)
        segments.append(entry)
    if args.download and not any('path' in entry for entry in segments):
        return emit({'ok': False, 'code': 'TRACK_NOT_FOUND', 'segments': segments})
    emit({**info, 'title': value.get('Title'), 'segments': segments})


def download(segment, name, directory):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"segment-{segment['Index']}-{name}"
    tmp = None
    try:
        with media_open(urljoin(segment['PlayFileUri'], name)) as response:
            if response.headers.get_content_type() != 'video/mp4':
                raise ValueError('Unexpected recording track type')
            length = int(response.headers.get('Content-Length', 0))
            with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
                tmp = stream.name
                shutil.copyfileobj(response, stream, 1024 * 1024)
        if length and os.stat(tmp).st_size != length:
            raise ValueError('Incomplete recording download')
        os.replace(tmp, target)
        return str(target.resolve())
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def run(args):
    if not args.account:
        raise ValueError('Recording queries require --account me')
    try:
        if args.scope == 'recordings':
            return recordings(args)
        return tracks(args)
    except HTTPError as exc:
        emit({'ok': False, 'code': 'MEDIA_HTTP_ERROR', 'status': exc.code})
    except (URLError, TimeoutError):
        emit({'ok': False, 'code': 'MEDIA_NETWORK_ERROR'})
