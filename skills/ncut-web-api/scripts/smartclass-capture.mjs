// Capture only the current own SmartClass login; merge other service state intact.
import fs from 'node:fs/promises';
import {connection, state} from './browser-session.mjs';

process.umask(0o077);
const account = process.argv[2] || 'me';
if (!/^[a-zA-Z0-9_-]{1,64}$/.test(account)) throw Error('INVALID_ACCOUNT');
const origin = 'https://ncut.smartclass.cn';
const c = await connection(`${state}/browser/${account}`);
try {
  const {targetInfos} = await c.call('Target.getTargets');
  let captured = false;
  for (const tab of targetInfos.filter(t => t.type === 'page' && t.url.startsWith(origin + '/'))) {
    const {sessionId} = await c.call('Target.attachToTarget', {targetId: tab.targetId, flatten: true});
    let result;
    try {
      result = await c.call('Runtime.evaluate', {
        expression: `JSON.stringify(typeof userInfo==='undefined'?null:{userID:userInfo[0].UserID,schoolID:userInfo[0].SchoolID,token:localStorage.getItem('platform_token'),userAgent:navigator.userAgent,key:JSON.parse(localStorage.getItem('csrkKeyNew')||'null')?.val,timeDif:Number(localStorage.getItem('TimeDif')||0)})`,
        returnByValue: true,
      }, sessionId);
    } finally {
      await c.call('Target.detachFromTarget', {sessionId});
    }
    const data = JSON.parse(result.result.value || 'null');
    if (!data?.userID || data.schoolID !== 2049 || !data.key) continue;
    const file = `${state}/accounts/${account}.json`;
    const old = JSON.parse(await fs.readFile(file, 'utf8'));
    const {cookies} = await c.call('Storage.getCookies');
    const selected = cookies.filter(x => x.domain === 'ncut.smartclass.cn' || x.domain === '.smartclass.cn');
    const names = new Set(selected.map(x => [x.domain, x.path, x.name].join('|')));
    old.cookies = old.cookies.filter(x => !names.has([x.domain, x.path, x.name].join('|'))).concat(selected);
    old.headers ??= {};
    old.headers[origin] = data.token ? {platform_token: data.token} : {};
    old.user_agent = data.userAgent;
    const temp = `${file}.${process.pid}.tmp`;
    await fs.writeFile(temp, JSON.stringify(old), {mode: 0o600, flag: 'wx'});
    await fs.rename(temp, file);
    await fs.mkdir(`${state}/services`, {recursive: true, mode: 0o700});
    await fs.writeFile(`${state}/services/smartclass.json`, JSON.stringify({
      key: data.key, time_dif: data.timeDif, school_id: data.schoolID,
      origin, verified_at: new Date().toISOString(),
    }), {mode: 0o600});
    console.log(JSON.stringify({ok: true, captured: true, next: 'Run ncut.py smartclass --account me --scope rooms to verify HTTP access'}));
    captured = true;
    break;
  }
  if (!captured) console.log(JSON.stringify({ok: false, code: 'SMARTCLASS_LOGIN_REQUIRED'}));
} finally {
  c.close();
}
