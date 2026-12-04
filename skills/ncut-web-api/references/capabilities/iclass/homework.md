---
id: iclass-homework
service: iclass
keywords: ["多模式教学网作业", "网络教学平台作业", "课程作业", "学校交作业", "多模式教学网", "iclass"]
status: runtime_verified
runtime_verified_at: "2026-12-04"
transport: manual-ui
requests: [{"method":"GET","path":"/iclass/netclass/work/work.php","effect":"read","auth":true,"expect":"html"}]
note: "已用本人会话打开一门课的作业列表，页面显示暂无作业。含作业的列表、详情和提交待实测。"
---
# 多模式教学网课程作业

学校[官方报道](https://www.ncut.edu.cn/info/1084/8840.htm)确认多模式教学网用于书面作业提交与批改。先按[个人桌面契约](desktop.md)进本人课程，从课程菜单进入「课程作业」。

已确认的本人课程页链接为 GET `/iclass/netclass/work/work.php?cidReset=true&cidReq=<课程ID>`。保留课程页实际给出的链接和参数，课程 ID 从本人桌面的课程链接取得。平台在校内优先直连，使用本人 iclass 会话；出现 SSO 登录页则先续接。平台 HTML 可能为 GBK，可用 GB18030 解码。

首次读取列表后，核对标题、截止时间和提交状态的实际页面字段，区分列表为空、登录失效和网络失败。提交是独立操作，按实际作业页面及当次授权处理。2026-12-04 校内直连使用本人 SSO 依次读回个人桌面、一个课程页和该课程作业列表，均为 HTTP 200。作业页同时显示「课程作业」及「暂无作业」，属于该门课当前空结果。直接 HTTP 续接时只对观察到的学校 CAS 与 iclass 重定向升级为 HTTPS，保留原路径和查询，单次消费回跳票据。
