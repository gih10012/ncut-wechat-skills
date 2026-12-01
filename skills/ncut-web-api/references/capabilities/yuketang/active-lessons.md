---
id: yuketang-active-lessons
service: yuketang
keywords: ["雨课堂", "雨课堂直播", "雨课堂正在上课", "雨课堂登录"]
status: runtime_verified
runtime_verified_at: "2026-12-02T02:04:03+08:00"
transport: http
command: ["yuketang","lessons","--account","me"]
requests: [{"method":"GET","path":"/api/v3/user/basic-info","effect":"read","auth":true,"expect":"json"},{"method":"GET","path":"/api/v3/classroom/on-lesson","effect":"read","auth":true,"expect":"json"}]
note: "北工大本人身份和正在上课列表已现场验收，验收时列表为空。"
---
# 北工大雨课堂身份与正在上课

[学校专属入口](https://ncut.yuketang.cn/)已有公开门户记录。使用 `login --service yuketang --account me` 打开 NCUT 会话窗口，按网页提示完成本人登录，然后运行 `login finish --account me`。需要强制打开可加 `--open`。命令行经本机外网代理时可为本次命令设置 `https_proxy=http://127.0.0.1:7890`。会话由现有浏览器助手捕获，GET 仅向北工大专属域名发送符合范围的会话信息。

用 `yuketang identity --account me` 验证本人身份。成功要求 GET `/api/v3/user/basic-info` 返回可识别用户 ID，仅输出身份验证状态。用 `yuketang lessons --account me` 调用 GET `/api/v3/classroom/on-lesson`，课程数组取自 `data`、`result` 或其中的 `onLessonClassrooms` / `on_lesson_classrooms`。仅输出课程、课堂和课件的 ID/名称。空数组表示该次查询没有正在上课的记录。2026-12-02 已用本人登录态验证身份及列表，列表返回 0 条，当时没有正在上课的记录。2026-12-02 两个北工大端点均实测匿名返回业务码 50000 和 `UNAUTHENTICATED`，映射为 `AUTH_REQUIRED`。

[yuketang-helper-auto](https://github.com/ZaytsevZY/yuketang-helper-auto) 的 CLI 通过桌面进程访问普通、荷塘和长江雨课堂。这里只复用其只读请求证据，以 Python 直接访问学校站点。课件下载、作业和直播播放需按本人实际使用的雨课堂站点另行核验。
