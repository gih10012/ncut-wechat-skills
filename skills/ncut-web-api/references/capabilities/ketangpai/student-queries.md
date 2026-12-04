---
id: ketangpai-student-queries
service: ketangpai
keywords: ["课堂派", "课堂派课程", "课堂派作业", "课堂派通知", "课堂派资料", "课堂派测验"]
status: runtime_verified
transport: cli
runtime_verified_at: "2026-12-04"
requests: [{"method":"POST","path":"/CourseApi/semesterList","effect":"read"},{"method":"POST","path":"/CourseApi/semesterCourseList","effect":"read"},{"method":"POST","path":"/FutureV2/CourseMeans/getCourseContent","effect":"read"}]
note: "优先本机 ~/.local/bin/ktp，命令见契约。本人课程列表和七天内作业已通过真实登录验收。"
---
# 课堂派学生端查询

复用 [E7G/ketangpai-cli](https://github.com/E7G/ketangpai-cli) 的 Rust CLI。在本机用 `~/.local/bin/ktp`，通常已在 PATH。重装可从同一开源仓库使用 `cargo build --release --locked`，再把 `target/release/ktp` 安装到 `~/.local/bin/ktp`。本次安装的源码版本为 `b0317b4badc99177b622f28885711004e507bd20`。

`ktp login` 由本人在终端输入凭证；网页扫码或二次验证时，按上游说明在官方网页完成后用 `ktp login --token` 交互导入本人 Token。凭证留在本机，不粘贴到对话。CLI 默认将会话写入 `~/.config/ketangpai-cli/session.token`，按 XDG 配置目录调整。课堂派为独立身份。外网访问需要代理时，仅为本次命令设置 `HTTPS_PROXY=http://127.0.0.1:7890`。

- 课程和学期用 `ktp courses --json` 和 `ktp semesters --json`。列表返回的课程 ID 可用于下游命令；也支持唯一课程名关键词。
- 未来七天作业用 `ktp hw --days 7 --json`，单课作业用 `ktp hw-ls 课程ID --json`。
- 通知中心用 `ktp notifications --unread --json`，课程资料与测试分别用 `ktp materials 课程ID --json`、`ktp exam --course 课程ID --json`。
- 部分课程失败时返回退出码 3 并带 `errors`；状态未知单独保留。2026-12-04 已用本人独立会话验证 `courses --json` 和 `hw --days 7 --json`，均返回真实学期和对应列表。通知、资料与测验是上游已实现的命令，本次经本人会话验收的范围为课程和作业。
