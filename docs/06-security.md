# 06 · 谁能读仓库，谁能读密钥，谁来更新 Actions

运行健康检查需要读取源码、启动本地 HTTP 服务、访问回环地址。先写出这些操作需要的权限，再对照作业的实际授权。此章的 GitHub 网页练习使用个人练习仓库的管理员账号，`main` 已包含本套文件和工作流。校验 action 版本的命令只需 PowerShell 与网络。

## 1. 从一次成功的 CI 读出令牌权限

GitHub 在每个 job 开始时给工作流签发本仓库的 `GITHUB_TOKEN`，job 完成或令牌达到有效期时失效。配套工作流用以下配置让 checkout 读取源码，未声明的可配置权限默认为 `none`。checkout 的 `persist-credentials: false` 还避免为后续 Git 命令保留取代码所用的凭据。[GITHUB_TOKEN 生命周期](https://docs.github.com/en/actions/concepts/security/github_token) · [permissions 语法](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions) · [checkout 配置](https://github.com/actions/checkout/tree/v7.0.1)

```yaml
permissions:
  contents: read
```

**练习**　在 **Actions → CI → Run workflow** 对 `main` 运行一次，展开 **backend-tests → Set up job → GITHUB_TOKEN Permissions**。找到 `Contents: read`，再检查 `Run backend tests` 是否成功。你可能还会看到 GitHub 自动提供的 `Metadata: read`。记录这两种证据，就能向评审说明当前测试所需的仓库权限。这个练习无须创建个人访问令牌。[查看 job 日志](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs)

## 2. 用两个手动运行验证 secret 的作用域

`secrets` 上下文保存供工作流显式引用的值。配置在步骤级 `env` 后，该步骤的进程可通过环境变量取值。下面只用一个无权限的演示字符串，自己控制的分支执行两次，相同的工作流分别观察「未配置」和「已配置」。

1. 在个人练习仓库确认尚无名为 `LAB_HEALTH_MARKER` 的 Actions secret。若已经有同名项，在整段练习中换一个未使用的名称。从 `main` 新建自己的 `lab/secret-check` 分支。编辑该分支的 `.github/workflows/ci.yml`，在 `Run backend tests` 之后追加下列 step。`- name` 与上一个 step 对齐。将改动提交到练习分支。

```yaml
      - name: Check marker presence
        if: github.event_name == 'workflow_dispatch'
        env:
          LAB_MARKER: ${{ secrets.LAB_HEALTH_MARKER }}
        run: |
          if [ -z "$LAB_MARKER" ]; then
            echo "::error::LAB_HEALTH_MARKER missing"
            exit 1
          fi
          echo "Marker available"
```

2. 打开 **Actions → CI → Run workflow**，分支选 `lab/secret-check`。展开 `Check marker presence`，预期为红色，日志出现 `LAB_HEALTH_MARKER missing`。若看不到这个 step，先核对运行所选分支和提交。
3. 在 **Settings → Secrets and variables → Actions → Secrets → New repository secret** 新建 `LAB_HEALTH_MARKER`，值填 `practice-marker`。再次点 **Run workflow**，选择同一分支新开一次运行。预期步骤成功，业务输出为 `Marker available`。代码只判断值是否为空。
4. 回到 Secrets 页面，仅删除本次新建的演示项。从练习分支新开第三次手动运行，结果会再次变成 missing。练习结束后可删除该专用分支。

GitHub 对未设置的 secret 表达式返回空字符串。来自公共 fork 的普通 `pull_request` 工作流默认拿不到上游仓库的 Actions secrets。Dependabot 发起的 PR 也使用独立的 secret 规则。本例的接口测试只用标准库与回环网络，能直接用于这两类 PR。**核对方法**　在 `main` 查看 `ci.yml`，确认触发器是 `pull_request`、测试步骤没有 `secrets` 依赖。在有外部贡献者或 Dependabot PR 时，打开其 `backend-tests` 日志核对同一套测试。[在工作流中使用 secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets#using-secrets-in-a-workflow) · [fork 与 Dependabot 权限](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions)

## 3. 核对 CI 实际执行了哪一版 action

工作流里 `uses: 发布者/仓库@完整提交号` 固定 action 源码。行尾的版本号注释方便人工校对。依赖升级 PR 中即使只有一行哈希变化，runner 也会执行另一版代码。[固定 action 的官方建议](https://docs.github.com/en/actions/reference/security/secure-use#using-third-party-actions)

**练习**　在本项目根目录执行以下只读命令。先从本地文件找到两个 `uses` 引用，再用 GitHub REST API 将两个官方发布标签解析为 commit SHA。

```powershell
Select-String -Path .github/workflows/ci.yml -Pattern 'uses:'
(Invoke-RestMethod 'https://api.github.com/repos/actions/checkout/commits/v7.0.1').sha
(Invoke-RestMethod 'https://api.github.com/repos/actions/setup-python/commits/v7.1.0').sha
```

**验收**　把返回的完整 40 位与本地 `uses:` 行逐位比对。初始版本的 checkout 以 `3d3c42e` 开头，setup-python 以 `6d4fd22` 开头。如果你已合并升级 PR，请将命令中的标签同步换成新版本，再对照发布说明复核。[checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) · [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0)

## 4. 让 Dependabot 检查固定 SHA 的依赖

这个后端没有第三方 Python 包，CI 却有两个外部依赖，即上节的两项 actions。`.github/dependabot.yml` 指定 `package-ecosystem: github-actions`、`directory: "/"`、`schedule.interval: weekly`。这里的根目录指示 Dependabot 去 `.github/workflows` 找 action 引用。[配套配置](../.github/dependabot.yml) · [让 Dependabot 更新 actions](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/auto-update-actions)

1. 在个人练习仓库的 `main` 打开上述配置文件。进入 **Insights → Dependency graph → Dependabot**。在自己的独立仓库提交配置会触发首次版本检查。若使用 fork，先按官方说明在 fork 的设置中启用版本更新。[配置及 fork 的启用步骤](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-version-updates)
2. 打开 `github-actions` 对应的 **Recent update jobs → Check for updates**。等待作业结束，记录运行时间、生态和结论。打开详细日志，查找 `actions/checkout` 或 `actions/setup-python`。网络等问题会反映在本次作业日志中。[手动复查更新](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/re-run-dependabot-jobs) · [Dependabot 作业日志](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-job-logs)
3. **验收**　一次成功的版本检查就算完成。如果有符合条件的新版本，打开 Dependabot PR，核对工作流 diff、发布说明以及 `backend-tests` 的结果。当前引用已经合适时，作业可以正常结束且新建 PR 数为零。
4. 在仓库的 **Security** 或 **Security and quality → Dependabot alerts** 查看告警状态。若尚未启用，练习仓库管理员可在设置中启用 Dependabot alerts 后再看。对照记录两处的结果。上一步检查的是「有没有版本更新」，告警页检查的是「默认分支上识别出的依赖是否命中已知安全公告」。启用 security updates 时，平台会针对可修复的告警尝试提出修复 PR。空告警列表也是该例的有效观测结果。[Dependabot 告警](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-alerts) · [安全更新](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates)

## 自测

1. 要向同事证明 `/healthz` 的 CI 可以用只读权限完成，应当展示配置文件中的哪一行和哪份运行证据？
2. 已保存 secret，却遇到 `LAB_HEALTH_MARKER missing`，应检查哪些条件？
3. 一周没有依赖升级 PR，去哪里区分「检查通过且无需更新」和「更新检查本身失败」？

<details>
<summary>核对答案</summary>

1. 展示 `contents: read`，再展示同一次成功运行中 `Set up job` 记录的实际权限和测试日志。
2. 核对运行选中的仓库与分支、触发事件、secret 的名称与保存位置。对本章手动实验，还要在保存 secret 后新开运行。
3. 打开 Dependency graph 的 Dependabot 页看最近的 github-actions 更新作业。即使两种情况都没有产生 PR，作业结论和详细日志也能区分原因。

</details>

[返回复习目录](../README.md)
