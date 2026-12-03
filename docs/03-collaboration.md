# 03 · 从健康检查需求到合并记录

值班同事拿到一个探活地址，需要知道该用哪种请求、怎样判断成功。本章把这件事写成 Issue，用两个提交补齐操作说明，再从 PR 追溯到需求。复习时可以追问，谁需要什么、哪几行发生了变化、谁确认可以合并？

**实验环境**　使用你拥有的 GitHub.com 练习仓库，默认分支为 `main`，已放入本套代码并启用 Issues 和 Actions。建议先做本章，再配置第 04 章的审批规则。前四节可用一个账号在网页完成。文中的 `N` 请替换为新建 Issue 的实际编号。重做时使用新的编号。

## 1. 用 Issue 写下验收条件，再通过标签找回需求

1. 打开 **Issues → Labels → New label**，创建 `area-backend`。若标签已存在，直接使用。标签属于当前仓库。
2. 在 **Issues → New issue** 新建 `补充 /healthz 值班手册`，正文填入下面两项条件。将 `area-backend` 添加到 Labels，并在 Assignees 中选自己。

   ```markdown
   - [ ] 给出本地服务的 GET 请求示例。
   - [ ] 给出成功时的 HTTP 状态码和 JSON 字段，方便值班同事核对。
   ```

3. 记下标题旁的 `#N`。回到仓库 Issues 列表，把搜索栏替换为 `is:issue is:open label:area-backend assignee:@me`。再把 `is:open` 换成 `is:closed`。

**验收**　第一条查询能找到自己负责的 `#N`，第二条暂时找不到它。Issue 的任务清单记录验收条件，勾选完成与 Issue 的开关状态分别保存。参考 [创建 Issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue)、[管理标签](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/managing-labels)、[搜索 Issue 和 PR](https://docs.github.com/en/search-github/searching-on-github/searching-issues-and-pull-requests)。

## 2. 用个人 Project 看这项工作到了哪一步

1. 打开自己的 **Your profile → Projects → New project**，选空白 Table，命名为 `后端值班改进`。重做时可复用该 Project。
2. 在表格底部的 **Add item** 粘贴 `#N` 的完整网址并回车。将这行的 `Status` 设为 `Todo`。
3. 新建一个视图，布局选 **Board**，以 `Status` 分列。把该卡片从 `Todo` 拖到 `In Progress`，再切回表格视图查看这一行。

**验收**　表格的 `Status` 也变为 `In Progress`。点开卡片会看到同一个仓库 Issue，状态仍为 Open。Project 可以汇集多个仓库的条目。同事要查看其中的私有 Issue，需要同时具备 Project 和相应仓库的读取权限。参考 [Projects 快速入门](https://docs.github.com/en/issues/planning-and-tracking-with-projects/learning-about-projects/quickstart-for-projects)、[Project 的访问权限](https://docs.github.com/en/issues/planning-and-tracking-with-projects/managing-your-project/managing-access-to-your-projects)。

## 3. 在同一个 PR 中提议、审查、修订并关闭 Issue

1. 在仓库 **Code** 页从 `main` 的分支选择器创建并切换到 `docs/health-N`。在这个分支上用 **Add file → Create new file** 建立 `labs/health-N.md`，内容写作 ``本地探活使用 `curl -i http://127.0.0.1:8000/healthz` ``。提交到当前主题分支，提交消息填 `Document the health probe request`。Windows PowerShell 如果将 `curl` 解析成别名，运行探活时使用 `curl.exe`。
2. 打开 **Pull requests → New pull request**，选择 **base** `main` 和 **compare/head** `docs/health-N`。Base 接收变更，head 提供变更。检查差异只有刚新增的手册。创建 PR，标题填 `补齐健康检查说明`，在 **PR 正文**独占一行写 `Closes #N`，把 `N` 换成实际数字，例如 `Closes #17`。
3. 打开 **Files changed**。在探活命令所在行点 `+`，留下具体反馈「请补充成功时的 HTTP 状态码和 JSON 字段」。单人练习可用单条行评论。若有另一位有写权限的同事，可在 **Reviewers** 请求其审查，让对方由 **Review changes → Request changes** 提交此意见。`Comment` 记录反馈，`Request changes` 表达要求修改，`Approve` 表示同意合并。PR 作者无法批准自己的 PR。
4. 回到 **Code**，确认选中 `docs/health-N`，在原文件追加第二行 ``成功时返回 HTTP 200，响应 JSON 的 `status` 字段为 `ok`。``。以 `Document the successful probe response` 提交到同一分支。在同一 PR 的 **Commits** 应能看到两条提交。回复行评论并点 **Resolve conversation**。若做双人练习，请原审查者查看新提交并 **Approve**。
5. 核对 **Files changed**、最新 **Checks** 及 Issue 的两项验收条件，回到 Issue 勾选两项。此时 Issue 仍为 Open。回到 PR，选择仓库允许的合并方式并确认。再到 Issues 用 `is:issue is:closed label:area-backend assignee:@me` 查询。

**验收**　PR 显示 Merged，`main` 上的手册包含请求和成功响应，刚才的查询能找到 `#N`，Issue 时间线能追溯回 PR。关键字要写在以**默认分支**为目标的 PR 正文中。同样的正文若发往另一个集成分支，这次合并不会自动关闭该 Issue。是否把审查意见作为强制门槛由仓库规则决定。参考 [创建 PR](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request)、[提交审查与批准的限制](https://docs.github.com/en/pull-requests/how-tos/review-pull-requests/reviewing-proposed-changes-in-a-pull-request)、[PR 和 Issue 的关联及关闭条件](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)。

## 4. 用同样的两个提交比较三种合并历史

**前提**　在自己的练习仓库 **Settings → General → Pull Requests** 允许 merge commit、squash 和 rebase，且目标分支的规则允许这三种方式。依次做以下三轮。每轮都从当时最新的 `main` 建新分支，避开分支落后或冲突带来的干扰。

| 轮次 | 创建分支 | 选择的合并方式 | `main` 上的可观察结果 |
| --- | --- | --- | --- |
| 1 | `lab/merge-N` | Create a merge commit | 保留原来的两条提交，再增加一个有两个父提交的合并提交。 |
| 2 | `lab/squash-N` | Squash and merge | 两条提交的净变更合为一条新提交，一个父提交。 |
| 3 | `lab/rebase-N` | Rebase and merge | 两条提交被逐一重放。GitHub 为其生成新的 SHA，主线新增两条单父提交。 |

**每轮操作**　在新分支用网页创建 `labs/方式-N.txt`（把“方式”换为 `merge`、`squash` 或 `rebase`），写入 `request` 并提交，再另起一行写 `response` 并提交。向 `main` 开 PR，在 PR 的 **Commits** 页记下两条 SHA，再用表中对应方式合并。到 **Code → main → Commits** 核对新增记录。点入最新提交可查看父提交链接。比对 SHA 时以 `main` 的历史为准，已合并的 PR 页面仍保留原始评审记录。

**验收**　三种方式合并后，三个文件的内容都相同。只有第一轮的两条原始 SHA 仍在从 `main` 可达的历史中。第二轮适合将「一次 PR」当作回退单位，第三轮适合保留可分别追踪的逻辑提交。参考 [GitHub 的三种 PR 合并语义](https://docs.github.com/en/pull-requests/reference/pull-request-merges)、[仓库的合并选项](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges)。

## 5. 从 Fork 向上游贡献

**前提**　两人各用自己的账号。A 拥有本练习用公开沙箱，B 能访问它。两人操作的都是约好的练习仓库。没有搭档时可先做第 02 章的本地远端实验。

1. B 在 A 的仓库点 **Fork**，Owner 选 B 的个人账号。到 B 的 fork，从其 `main` 建分支 `docs/probe-note-N`，新建 `labs/fork-probe-N.txt`，写入 `GET /healthz` 并提交。
2. B 到 A 的沙箱选 **Pull requests → New pull request → compare across forks**。选择 base repository 为 **A 的仓库**、base 为 `main`，head repository 为 **B 的 fork**、compare 为 `docs/probe-note-N`。检查差异后创建 PR。
3. A 在自己的沙箱查看并合并这条 PR。B 切到自己 fork 的 `main`，点 **Sync fork → Update branch**。本例使用未单独改动过的 fork `main`，可以直接同步。

**验收**　PR 位于 A 的仓库，提交来自 B 的分支。同步之后，B 的 `main` 上也出现 `labs/fork-probe-N.txt`。Fork 在 GitHub 上建立源仓库关系，clone 则把所选仓库下载到本地。参考 [创建 Fork](https://docs.github.com/en/pull-requests/how-tos/work-with-forks/fork-a-repo)、[从 Fork 建 PR](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request-from-a-fork)、[同步 Fork](https://docs.github.com/en/pull-requests/how-tos/work-with-forks/syncing-a-fork)。

## 合上笔记自测

| 问题 | 核对答案 |
| --- | --- |
| PR 已开，评审要求修订。提交到哪个分支能让同一条 PR 自动更新？ | 原 PR 的 head 分支。本例为 `docs/health-N`。 |
| PR 正文写了 `Closes #17`，合进 `staging` 后 Issue 仍为 Open。先查什么？ | 查看仓库默认分支和 PR 的 base。正文关闭关键字只对目标为默认分支的 PR 生效。 |
| 想用一个提交回退手册的全部改动，应在合并时怎么选？ | 用 squash，记录合并后的新 SHA。后续可对该提交执行 `git revert`。 |
| 同事能打开 Project，却看不到某个私有 Issue，先查哪一层权限？ | 查 Issue 所在仓库的读取权限，再查 Project 的访问设置。 |

[返回复习目录](../README.md)
