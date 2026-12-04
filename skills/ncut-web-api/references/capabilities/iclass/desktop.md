---
id: iclass-desktop
service: iclass
keywords: ["多模式教学网", "多模式网络教学平台", "iclass", "网络教学平台", "课程资料"]
status: source_verified
transport: http
note: 2026-09-22本人浏览器与HTTP均读到个人桌面；通用fetch会因页面公告含统一身份认证而误报AUTH_REQUIRED，尚无专用解析命令。先读本契约。
requests: [{"method":"GET","path":"/iclass/netclass/desktop/index.php","effect":"read","auth":true,"expect":"html"}]
---

# 多模式教学网个人桌面

2026-09-22校内直连实测；属于已观察并实际读回的入口，专用CLI尚未实现。

- CAS入口：https://iclass.ncut.edu.cn/iclass/index_cas.php 。已有学校SSO可自动进入本人桌面，无需重新输入密码。
- 登录后业务读取：GET `/iclass/netclass/desktop/index.php`，本人Cookie按精确域/path携带；页面实际编码GBK，可用gb18030解码。
- 当天桌面包含本人课程、往年春秋课程、站内短信、日程、公告和个人信息入口。页面公告仍写2026暑假小学期已导入；不能用此页面当前课程列表替代教务本学期课表。
- 课程链接来自页面：`/iclass/netclass/course/index.php?cid=...`；cid必须取本人页面，不猜。课程菜单与作业路由见[课程作业契约](homework.md)。
- 2026-10-07 22:54本人SSO再次自动进入桌面，并打开本人页面返回的一门课程。课程导航包含课程简介、课程计划、通知、资料、练习、自主学习、作业、讨论等；该课程页也仅有指回smartclass的“录播系统”，未发现独立直播观看入口。此结论只覆盖这门课程页面，不能推广到所有课程。私有快照 `discovery/smartclass-20261007/iclass-desktop.html`、`iclass-personal-course.html`。
- `录播系统`菜单指向 `http://ncut.smartclass.cn/`，本次未发现独立普通教室直播源。
- 另见虚拟交通仿真 `http://10.32.10.66:8181/`、微网虚拟仿真 `http://www.s6_1.moocmooe.com/uundnj`；仅记录页面入口，未访问、未验证、未自动加入HTTP认证白名单。

## 网络与会话

本人在校内时绕过127.0.0.1:7890代理。2026-09-22代理路径误落学校ipauth限制页，Python禁用代理及Chrome `--no-proxy-server`后正常。无需WebVPN。详见[校内网络](../../workflows/campus-network.md)。

使用 `browser-session.mjs open me iclass --headless --direct` 可恢复已有Cookie。脚本以realpath执行；`--direct`只影响新启动的浏览器，已运行实例需核实启动配置。会话Cookie只存本机账号状态并与其他服务合并；不要调用会清空其他认证头的旧全量capture来覆盖现有账号文件。

## 避免误报

通用 `fetch` 的登录页检测会匹配桌面公告中的“统一身份认证”，即使HTTP200、本人姓名和课程都已读回仍返回AUTH_REQUIRED。判断应结合实际登录表单、个人桌面和课程链接，不能只凭关键词；未来实现专用解析时修正该误报并验收。

读取 `/index_cas.php` 或 `/index.php` 可能返回302续接SSO；日常优先上述desktop业务路径。不要输出完整Cookie、CAS票据、学号或私人课程数据到公共文档。
