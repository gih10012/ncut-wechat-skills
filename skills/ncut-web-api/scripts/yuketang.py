"""Read-only queries for the NCUT Rain Classroom tenant."""

import ncut

ORIGIN = 'https://ncut.yuketang.cn'
PATHS = {
    'identity': '/api/v3/user/basic-info',
    'lessons': '/api/v3/classroom/on-lesson',
}


def query(account, operation):
    if not ncut.account_path(account).exists():
        return {'ok': False, 'code': 'AUTH_REQUIRED'}
    info, _ = ncut.fetch(ORIGIN + PATHS[operation],
                         state=ncut.load_session(account), expect='json')
    envelope = info.pop('data', None)
    if isinstance(envelope, dict) and envelope.get('msg') == 'UNAUTHENTICATED':
        info.update(ok=False, code='AUTH_REQUIRED')
    if not info['ok']:
        return info

    if not isinstance(envelope, dict):
        return {**info, 'ok': False, 'code': 'RESPONSE_UNEXPECTED'}
    if envelope.get('code') not in (None, 0, '0'):
        return {**info, 'ok': False, 'code': 'BUSINESS_ERROR'}
    payload = envelope.get('data', envelope.get('result', envelope))
    if operation == 'identity':
        if isinstance(payload, dict):
            user = payload.get('userInfo', payload.get('user_info', payload))
            if isinstance(user, dict) and any(user.get(key) for key in ('id', 'userId', 'user_id')):
                return {**info, 'code': 'LOGIN_READY', 'verified_scope': 'yuketang_identity'}
    else:
        if isinstance(payload, dict):
            payload = payload.get('onLessonClassrooms', payload.get('on_lesson_classrooms'))
        if isinstance(payload, list) and all(isinstance(item, dict) for item in payload):
            fields = ('id', 'lessonId', 'lesson_id', 'title', 'name', 'lessonName', 'lesson_name',
                      'classroomId', 'classroom_id', 'classroomName', 'classroom_name',
                      'courseName', 'course_name', 'presentationId', 'presentation_id')
            return {**info, 'total': len(payload),
                    'lessons': [{key: item[key] for key in fields if key in item} for item in payload]}
    return {**info, 'ok': False, 'code': 'RESPONSE_UNEXPECTED'}
