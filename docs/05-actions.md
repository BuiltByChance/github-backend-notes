# 05 · 用 GitHub Actions 检查后端改动

`GET /healthz` 的约定是「服务可响应时返回 HTTP 200」。在同一个 PR 中先引入一个错误期望，再修复它。对照两次运行记录，你能找出失败的断言，也能辨认当时测试的提交。

**准备**　在项目根目录打开 PowerShell，安装了 Git 和 Python 即可做本地练习。网页步骤用自己的 GitHub 练习仓库，默认分支 `main` 已包含本套文件，Actions 已启用，账号有写权限。分支名重复时换一个新名字。

## 1. 从测试命令找到对应的检查

先运行工作流最后两行命令。

```powershell
python --version
python -m unittest discover -s tests -v
```

**验收**　输出列出 `test_healthz` 等测试名，末尾为 `OK`。`discover -s tests` 从指定目录发现测试，`-v` 打印每个用例。记录测试数量。如果出现 `Ran 0 tests`，先确认当前目录下有 `tests/test_service.py`，仅看到 `OK` 无法证明这个接口被测过。

打开配套的 CI 配置，按顺序找出下表各项。每一行都能在下一节的同一次运行中核对。[工作流文件](../.github/workflows/ci.yml) · [GitHub Actions 基本概念](https://docs.github.com/en/actions/get-started/understand-github-actions)

| 要找的对象 | 在这个项目里的含义 | 用什么核对 |
| --- | --- | --- |
| workflow（工作流） | `.github/workflows/ci.yml` 中的 `name: CI` 给整套流程命名 | Actions 左侧列出 `CI` |
| event（事件） | `on` 把一次推送、PR 活动或手动请求转换为一次运行 | 运行列表列出触发方式和分支 |
| job（作业） | `backend-tests` 是一个 GitHub 可报告结论的检查单元 | 运行详情的 Jobs 下找到同名作业 |
| runner（运行器） | `runs-on: ubuntu-24.04` 指定执行这个作业的 GitHub 托管环境 | `Set up job` 日志包含操作系统与镜像信息 |
| step（步骤） | 同一作业的步骤按顺序执行、共享工作目录。`uses` 调用 action 取代码和准备 Python，`run` 在 shell 中跑测试 | 展开 `Run backend tests` 可见 Python 3.12.x、用例名和结果 |

## 2. 触发三种事件，观察同一个作业

| 在练习仓库做的操作 | 触发什么 | 验收 |
| --- | --- | --- |
| 打开 **Actions → CI → Run workflow**，分支选 `main`，点击运行 | `workflow_dispatch` | 新记录显示手动触发。打开 `backend-tests` 并按上表逐步看日志 |
| 完成下一节，打开以 `main` 为目标的 PR，再往 PR 分支推送修复 | `pull_request`（默认响应 opened、synchronize 和 reopened） | PR 的 Checks 中先后有两次不同提交对应的检查结果 |
| 合并个人练习仓库中一个通过测试的 PR，或查看首次把整套文件推到 `main` 的记录 | 对 `main` 的 `push` | 在 Actions 中打开由 push 触发的 `main` 运行，测试此时主分支上的代码 |

本配置只对 `main` 的推送监听 `push`。单独推送一个尚未开 PR 的特性分支时，可以先预判运行数，再到 Actions 核对。手动运行的按钮要求工作流文件已在默认分支声明 `workflow_dispatch`。[事件和触发条件](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) · [手动运行工作流](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## 3. 在同一个 PR 里从红灯走到绿灯

**建立独立分支。** 在个人练习仓库的干净克隆中执行。只有本地文件时，也可以在一份单独的项目副本里直接做下面两次断言修改和测试，跳过远端步骤。

```powershell
git switch main
git pull --ff-only
git switch -c lab/healthz-ci
```

1. 打开 `tests/test_service.py`，在 `test_healthz` 方法内把 `self.assertEqual(response.status, 200)` 改成 `self.assertEqual(response.status, 503)`。再次运行 `python -m unittest discover -s tests -v`。期望看到 `test_healthz` 失败，实际值和期望值为 `200 != 503`，PowerShell 随后执行 `$LASTEXITCODE` 得到 `1`。
2. 保留这个有意写错的断言，提交并推到练习分支。

```powershell
git add tests/test_service.py
git commit -m "test: demonstrate a failing health check"
git push -u origin lab/healthz-ci
```

3. 在 GitHub 网页打开 PR，base 选 `main`，compare 选 `lab/healthz-ci`。等待检查结束。打开 PR 的 **Checks → backend-tests → Run backend tests**，在 traceback 中找到 `test_healthz` 以及 `200 != 503`。取代码、装 Python 均已完成时，先查测试断言和实现。这里的接口约定仍是 200，应修复测试期望。
4. 把该行改为 `self.assertEqual(response.status, 200, "GET /healthz must return HTTP 200")`。本地确认绿灯，再推送到同一分支。

```powershell
python -m unittest discover -s tests -v
git add tests/test_service.py
git commit -m "test: describe the health endpoint contract"
git push
```

**验收**　最新检查 `backend-tests` 成功，`Run backend tests` 列出 `test_healthz ... ok`。在 Actions 历史中仍能找到首次失败的运行。此时可以关闭这个演示 PR，也可以在个人练习仓库合并并观察 `main` 的 push 运行。若第 04 章已把这个 job 设为必需检查，比较红灯与绿灯时 PR 合并区域的提示。[查看运行日志](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) · [第 04 章的分支规则](04-governance.md)

### 同是红灯，要重试还是改代码？

在失败的旧运行页面点 **Re-run jobs**，重跑失败的作业。它沿用原来的 `GITHUB_SHA` 与 `GITHUB_REF`，确定写错的 503 仍会失败。一次临时网络失败可能随重试恢复。本例需要新提交纠正断言，修复结果属于新运行。[重新运行工作流与作业](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)

### 这个 PR 实际测了哪个提交？

打开同一个 PR 的成功运行，展开 **Check out repository**，找到检出的提交号。再看 PR **Commits** 标签页最后一个提交。在本章这种可合并、仍打开的 PR 上，checkout 默认测试 `refs/pull/编号/merge` 的临时合并结果，其 SHA 通常与特性分支最后一个提交不同。这能发现两个分支合在一起才出现的问题。[pull_request 的合并引用](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#how-the-merge-branch-affects-your-workflow)

## 自测

1. 误把返回 200 的接口写成期望 503，重新运行旧作业为何修不好？
2. 组里想把接口测试设为合并门槛，应该在规则里找哪个检查名？在这之前如何确认它已经产生过？
3. 仅把新分支推到远端，没有开 PR，为什么本例没有自动运行？

<details>
<summary>核对答案</summary>

1. 重跑沿用原事件的提交与引用，错误断言仍在。修复分支并再推送会触发新的 PR 检查。
2. 找 `backend-tests`。默认分支上的手动运行可以先产生这个检查，也可在 PR 的 Checks 中核对名称和结论。
3. `push.branches` 只选择 `main`。建立 PR 后，分支的后续推送会以 `pull_request` 的 synchronize 活动触发。

</details>

[返回复习目录](../README.md)
