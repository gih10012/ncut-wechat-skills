"""Read-only SmartClass lists using the observed frontend request signature."""
import json
import time
import urllib.parse as up
from datetime import date
from ncut import STATE, emit, fetch, load_session, now, private_read

ORIGIN = 'https://ncut.smartclass.cn'
PATHS = {
    'public': '/Webapi/V1/Live/GetPublicLives',
    'mine': '/Webapi/V1/Live/GetMyLiveList',
    'rooms': '/ClassRoom/QueryGjNew',
}


def query(path, params, account=None):
    config_path = STATE / 'services/smartclass.json'
    if not config_path.exists():
        return {'ok': False, 'code': 'SMARTCLASS_CONFIG_REQUIRED'}, None
    config = json.loads(private_read(config_path))
    key = config.get('key', '')
    if config.get('origin') != ORIGIN or len(key) < 10:
        return {'ok': False, 'code': 'SMARTCLASS_CONFIG_INVALID'}, None
    state = load_session(account)
    headers = state.setdefault('headers', {}).setdefault(ORIGIN, {})
    headers['Content-Language'] = 'zh-CN'
    headers['Referer'] = ORIGIN + '/'
    # This is the public frontend's ordinary unauthenticated request header.
    if not headers.get('platform_token'):
        headers['skip_token_verify'] = 'skip_token_verify'
    timestamp = int(time.time() * 1000) + int(config.get('time_dif', 0))
    params = {**params, 'csrkToken': ''.join(key[int(n)] for n in str(timestamp))}
    info, _ = fetch(ORIGIN + path + '?' + up.urlencode(params), state=state, expect='json')
    data = info.pop('data', None)
    if not info['ok']:
        return info, None
    if not isinstance(data, dict) or data.get('Success') is not True:
        message = data.get('Message') if isinstance(data, dict) else None
        code = ('SMARTCLASS_CONFIG_OR_CLOCK_STALE' if message == '验证不通过' else
                'FORBIDDEN' if message in ('无权限访问', '无权限') else 'BUSINESS_ERROR')
        if code == 'FORBIDDEN' and account and path != '/Webapi/V1/User/GetCurrentUser':
            identity_info, identity = query('/Webapi/V1/User/GetCurrentUser', {}, account)
            identity_id = identity.get('ID', identity.get('UserID')) if isinstance(identity, dict) else None
            if identity_info.get('code') == 'AUTH_REQUIRED' or (
                identity_info.get('ok') and (identity is None or identity_id in (0, '0'))
            ):
                code = 'AUTH_REQUIRED'
        return {**info, 'ok': False, 'code': code, 'message': message}, None
    return info, data.get('Value')


def main(args):
    if args.scope in ('recordings', 'tracks'):
        from smartclass_recording import run
        return run(args)
    if args.scope == 'schedules':
        list_schedules(args)
        return
    if args.scope == 'access':
        check_access(args)
        return
    if args.scope in ('mine', 'rooms') and not args.account:
        raise ValueError('Personal and classroom lists require --account me')
    if args.scope == 'rooms' and args.state != 'all':
        raise ValueError('Room state is returned per row; use --state all and paginate')
    limit = max(1, min(args.limit, 20))
    params = {'PageSize': limit, 'PageNumber': max(1, args.page)}
    if args.scope == 'rooms':
        params.update(schoolID=2049, name=args.query)
    else:
        params.update(SchoolID=2049, Sort='StartTime', Order=1)
        if args.query:
            params['TitleKey'] = args.query
        if args.state == 'now':
            params['IsLiving'] = 'true'
        elif args.state == 'upcoming':
            params.update(IsLiving='false', IsCompleted='false', Order=0,
                          StartDate=now()[:16].replace('T', ' '))
    info, value = query(PATHS[args.scope], params, args.account)
    if not info['ok']:
        emit(info)
        return
    if not isinstance(value, dict) or not isinstance(value.get('Data'), list) or not isinstance(value.get('TotalCount'), int):
        emit({**info, 'ok': False, 'code': 'BUSINESS_RESPONSE_INCOMPLETE'})
        return
    rows = []
    for item in value['Data']:
        if args.scope == 'rooms':
            fields = ('classroomID', 'classroomName', 'liveID', 'NewID', 'title', 'startTime', 'endTime')
            row = {k: item.get(k) for k in fields}
            row['live_present'] = bool(item.get('liveID'))
            row['player_entry'] = ORIGIN + '/LiveCMS/live.html?' + up.urlencode({'classroomID': item['classroomID']})
        else:
            fields = ('Title', 'NewID', 'ScheduleID', 'StartTime', 'StopTime', 'IsLiving',
                      'IsCompleted', 'CourseName', 'CourseID', 'ClassRoomName', 'TeachingBuildingName', 'Encrypt')
            row = {k: item.get(k) for k in fields}
            row['player_entry'] = ORIGIN + '/LiveCMS/live.html?' + up.urlencode({'NewID': item['NewID'], 'ScheduleID': item['ScheduleID']})
        rows.append(row)
    emit({**info, 'scope': args.scope, 'state': args.state, 'total': value['TotalCount'],
          'page': params['PageNumber'], 'page_size': limit,
          'has_more': params['PageNumber'] * limit < value['TotalCount'], 'rows': rows,
          'playback_verified': False,
          'note': 'List/entry verified only. No live rows outside class time does not prove live streaming is disabled.'})


def check_access(args):
    """Check one observed room and the player's normal permission gate; never fetch media."""
    if not args.account or not args.query or args.state != 'all':
        raise ValueError('access requires --account and --query room name, with --state all')
    info, rooms = query(PATHS['rooms'], {'schoolID': 2049, 'name': args.query, 'PageSize': 2, 'PageNumber': 1}, args.account)
    if not info['ok']:
        emit(info)
        return
    if not isinstance(rooms, dict) or rooms.get('TotalCount') != 1 or len(rooms.get('Data', [])) != 1:
        emit({**info, 'ok': False, 'code': 'ROOM_NOT_UNIQUE', 'query': args.query})
        return
    room = rooms['Data'][0]
    info, active = query('/OpeationRecordLive/GetActiveSchedule', {'ClassRoomID': room['classroomID']}, args.account)
    if not info['ok']:
        emit(info)
        return
    result = {**info, 'room': room['classroomName'], 'classroom_id': room['classroomID'],
              'active_schedule': isinstance(active, dict), 'playback_verified': False}
    if isinstance(active, (int, float)):
        emit({**result, 'schedule_state': active})
        return
    if not isinstance(active, dict) or not active.get('LiveNewID'):
        emit({**result, 'ok': False, 'code': 'BUSINESS_RESPONSE_INCOMPLETE'})
        return
    result['schedule'] = {k: active.get(k) for k in (
        'Title', 'CourseName', 'BuildingName', 'StartTime', 'StopTime', 'ScheduleID',
        'IsNeedLiving', 'IsLiving', 'IsLivingRunning', 'IsRecordRunning', 'IsPublicLive')}
    permission_info, permitted = query('/Live/CheckViewLivePermission', {'newid': active['LiveNewID']}, args.account)
    if not permission_info['ok'] or not isinstance(permitted, bool):
        emit({**result, 'ok': False, 'code': permission_info.get('code', 'PERMISSION_RESPONSE_UNEXPECTED')})
        return
    result['view_allowed'] = permitted
    result['player_entry'] = ORIGIN + '/LiveCMS/live.html?' + up.urlencode({'classroomID': room['classroomID']})
    result['note'] = 'Permission checked for this account. No media fetched; a false result is not bypassed.'
    emit(result)


def list_schedules(args):
    """Read an observed room's schedules for one day; do not expose media fields."""
    if not args.account or not args.query or not args.date or args.state != 'all':
        raise ValueError('schedules requires --account, --query room, --date YYYY-MM-DD, and --state all')
    day = date.fromisoformat(args.date).isoformat()
    info, rooms = query(PATHS['rooms'], {'schoolID': 2049, 'name': args.query,
                                      'PageSize': 2, 'PageNumber': 1}, args.account)
    if not info['ok']:
        emit(info)
        return
    if not isinstance(rooms, dict) or rooms.get('TotalCount') != 1 or len(rooms.get('Data', [])) != 1:
        emit({**info, 'ok': False, 'code': 'ROOM_NOT_UNIQUE', 'query': args.query})
        return
    room = rooms['Data'][0]
    limit, page = max(1, min(args.limit, 20)), max(1, args.page)
    params = {'SchoolID': 2049, 'QueryCondition': '', 'PageSize': limit,
              'PageNumber': page, 'QueryTeacherID': '', 'QueryCourseID': '',
              'QueryClassroomID': room['classroomID'], 'QueryStartDate': day,
              'QueryStopDate': day, 'QueryTitle': args.title, 'SortRule': 'StartTime',
              'Order': 'Desc', 'IsLiveFailed': '', 'IsRecordFailed': '',
              'IsExecutableSchedule': 'true'}
    info, value = query('/Schedule/Select', params, args.account)
    if not info['ok']:
        emit(info)
        return
    if not isinstance(value, dict) or not isinstance(value.get('Data'), list) or not isinstance(value.get('TotalCount'), int):
        emit({**info, 'ok': False, 'code': 'BUSINESS_RESPONSE_INCOMPLETE'})
        return
    fields = ('ScheduleID', 'Title', 'CourseID', 'CourseName', 'StartTime', 'StopTime',
              'IsPublicLive', 'IsNeedLiving', 'IsLivingRunning', 'ClassRoomID')
    emit({**info, 'scope': 'schedules', 'date': day, 'room': room['classroomName'],
          'total': value['TotalCount'], 'page': page, 'page_size': limit,
          'has_more': page * limit < value['TotalCount'],
          'rows': [{k: row.get(k) for k in fields} for row in value['Data']],
          'playback_verified': False,
          'note': 'Schedule metadata only. A scheduled or running class does not prove this account can watch it.'})
