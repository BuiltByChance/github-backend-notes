# 后端开发者的 GitHub 复习笔记

值班同事问：「健康检查的返回值是谁改的？改动经过哪些检查？发布包里跑的又是哪一版？」回答这三个问题，需要把 Git 提交、GitHub PR、CI 运行和 Release 串起来。本套笔记沿着这条线复习，再用 REST API 和 Webhook 把仓库接入后端服务。

每章都给出动手步骤、可观察的结果和自测答案。先预测输出，再执行例子。遇到差异时，沿当节末尾的官方文档核对。平台操作以 GitHub.com 为例，命令语义参考 Git 和 GitHub CLI 官方手册。资料核对日期为 2026 年 12 月 2 日。[GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow) · [Git 命令参考](https://git-scm.com/docs) · [GitHub CLI 手册](https://cli.github.com/manual/)

## 先运行一个例子

在含本文件的目录打开 PowerShell 7。配套代码使用 Python 3.12 或 3.13 的标准库，无需安装依赖。Git 实验需要 Git 2.28 或更高版本。只有标明使用 `gh` 的练习需要安装 GitHub CLI。

```powershell
python -m unittest discover -s tests -v
python -m service
```

第一条运行 6 项测试，预期为 `OK`。第二条启动回环地址上的 HTTP 服务。在另一个 PowerShell 窗口执行：

```powershell
$probe = Invoke-WebRequest 'http://127.0.0.1:8000/healthz'
$probe.StatusCode
($probe.Content | ConvertFrom-Json).status
```

依次得到 `200` 和 `ok`。回到服务窗口按 Ctrl+C 停止。端口被占用时用 `python -m service --port 8010`，并把请求地址改为 8010。自动测试自行分配本地端口。[服务实现](service/server.py) · [接口测试](tests/test_service.py)

## 按问题找章节

| 章节 | 复习时要答出的问题 | 动手后看什么 |
| --- | --- | --- |
| [00 · 仓库与身份](docs/00-environment.md) | Git 推送和 `gh` 查询分别用哪个身份？ | 读远端 HEAD、查 CLI 账号、确认沙箱的 `origin`。 |
| [01 · 提交与撤销](docs/01-git.md) | 同一个文件出现 `MM`，下次提交会带走哪个值？ | 对照 HEAD、暂存区与工作区，追溯超时配置并做一次 revert。 |
| [02 · 分支与远端](docs/02-branches.md) | 同事已经推送，为什么我的 `origin/main` 还是旧值？ | 在本机扮演两人，复现冲突，查看三个版本，比较 merge、快进和 rebase。 |
| [03 · Issue、Project 与 PR](docs/03-collaboration.md) | 怎样从已关闭的 Issue 找回完成它的代码？ | 把 Issue 放进看板，创建带关闭关键字的 PR，对照三种合并方式留下的 SHA。 |
| [04 · 权限与合并规则](docs/04-governance.md) | 检查失败时谁还能合并？哪些文件必须找指定人员批准？ | 让失败的检查拦住合并，再验证 CODEOWNERS 的路径匹配。 |
| [05 · GitHub Actions](docs/05-actions.md) | 这次 CI 测了哪个提交？什么情况下应重跑？ | 把 `/healthz` 的断言改到失败，从日志定位原因，再提交修正。 |
| [06 · 工作流安全与依赖](docs/06-security.md) | 测试能读哪些数据？如何追溯实际运行的 action？ | 查看 job 的权限，验证 secret 是否注入，核对 action SHA 和 Dependabot 作业。 |
| [07 · REST API 与 CLI](docs/07-api.md) | 如何读完整列表？碰到 403 应等待还是检查权限？ | 读公开仓库的两页标签，用响应头和错误消息决定后续动作。 |
| [08 · Webhook 接收端](docs/08-webhooks.md) | 签名正确、事件相符、只处理一次，各由什么保证？ | 离线验证签名、筛选事件，把同一投递发送两次并数数据库行数。 |
| [09 · 标签与 Release](docs/09-releases.md) | 怎样证明附件来自选定版本，且下载的字节一致？ | 从附注标签打包，在解压目录重跑测试，并练习核对 Release 草稿的附件。 |

**只有本机时**，先运行服务，再做 01、02、08 和 09 的前两节。**有网络但没有账号时**，加做 00 的公开读取和 07 的公开 API 实验。**有个人沙箱时**，按 00 准备 `main` 和样例文件，再做 03 → 05 → 04 → 06：先亲眼看见一个检查名，再把它设为合并门槛。Fork、双人审批以及特定套餐的前提分别写在相应实验开头。

## 综合练习：健康检查响应不能被缓存

假设监控代理缓存了成功响应。验收条件是 `GET /healthz` 保持 `200`、`status` 保持 `ok`，并且响应头明确包含 `Cache-Control: no-store`。这个练习从本套初始代码出发，使用你自己的练习副本。

1. 按第 03 章建立 Issue，写下上述验收条件，记下编号。由最新的 `main` 新建 `feat/health-no-store` 分支。
2. 在 `tests/test_service.py` 的 `test_healthz` 中，在状态码断言后增加 `self.assertEqual(response.headers.get("Cache-Control"), "no-store")`。先运行根目录的测试命令。现有服务缺少该头，应看到 `None != 'no-store'`。提交测试并开 PR，在正文写 `Closes #实际编号`。保留首次失败的 `backend-tests` 运行记录。
3. 在 `service/server.py` 的 `do_GET` 中、`self.end_headers()` 之前按下面代码补上响应头，缩进与相邻的 `self.send_header` 对齐。重新运行测试并提交到同一分支。查看 PR 中同一条检查从失败变为成功。
4. 评审通过后合并到 `main`，回到 Issue 检查关闭记录。用第 09 章的方法给这版 `main` 打标签并归档。在解压目录启动服务，再用下方命令读取实际响应头。

```python
if status == 200:
    self.send_header("Cache-Control", "no-store")
```

```powershell
(Invoke-WebRequest 'http://127.0.0.1:8000/healthz').Headers['Cache-Control']
```

**完成标准。** 能拿出 Issue 编号、PR、失败与成功的两次检查、发布标签指向的 commit SHA，并从包中运行的服务读到 `no-store`。本机复习时，完成测试先红后绿和解压验收即可；回到沙箱后再补齐协作记录。

## 第二遍复习怎么做

合上章节，只看下表的现象。先说出要检查的对象，再回到对应章节运行一个能证明判断的例子。

| 现象 | 要找的证据 |
| --- | --- |
| 同事说修复已提交，发布包还是旧行为 | 第 01、09 章：读 `git show <tag>:<路径>`，再从包内运行测试。 |
| PR 页面显示检查成功，但没有约束合并 | 第 04、05 章：比对规则目标、required check 名称以及对应提交。 |
| 手动运行有 secret，外部 PR 无法取值 | 第 06 章：查事件来源、secret 的配置范围和引用它的步骤。 |
| 报表只有第一页，另一个接口还返回 403 | 第 07 章：分别查 `Link`、`Retry-After`、限流余量和错误正文。 |
| 同一条 Issue 消息让系统重复登记 | 第 08 章：对照两次 delivery ID、收件表唯一键以及提交后的行数。 |
