# 02 · 两个人同时调整超时配置

一个服务正在调整超时策略。Alice 在功能分支上做实验，Bob 同时给主分支做了线上修正。本章在一台机器上复现整个过程，对照自己工作区的值、上次获取的远端分支的值，以及团队仓库主分支当前的值。

**环境**　PowerShell、Git 2.28 或更高版本。各节共用同一个终端，从第 1 节开始。所有 `push` 都发往新建的临时目录。`git -C $alice …` 表示在 Alice 的工作目录执行命令，因此可以在同一窗口扮演两个人。

## 1. 从共享仓库复制出两个工作目录

建一个没有工作区的裸仓库 `team.git` 充当服务器。向它推送初始提交后，再让 Bob 克隆。这样两人都有工作区、独立的本地分支以及指向同一共享仓库的远端名 `origin`。[Pro Git · 远程分支](https://git-scm.com/book/en/v2/Git-Branching-Remote-Branches)

```powershell
$lab = Join-Path ([IO.Path]::GetTempPath()) ('git-team-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $lab | Out-Null
$team = Join-Path $lab 'team.git'
$alice = Join-Path $lab 'alice'
$bob = Join-Path $lab 'bob'
git init --bare -b main $team
git init -b main $alice
git -C $alice config --local user.name 'Alice'
git -C $alice config --local user.email 'alice@example.invalid'
git -C $alice config --local commit.gpgsign false
'timeout_ms=1000' | Set-Content -Encoding ascii (Join-Path $alice 'service.conf')
git -C $alice add -- service.conf
git -C $alice commit -m 'Set base timeout'
git -C $alice remote add origin $team
git -C $alice push -u origin main
git clone -o origin $team $bob
git -C $bob config --local user.name 'Bob'
git -C $bob config --local user.email 'bob@example.invalid'
git -C $bob config --local commit.gpgsign false
git -C $bob remote -v
git -C $bob branch -vv
```

**验收**　Bob 的 `origin` 收发地址都指向 `team.git`。`branch -vv` 中的 `[origin/main]` 说明 Bob 的本地 `main` 正在跟踪 `origin/main`。Alice 用 `push -u` 建立了这个跟踪关系，Bob 在克隆时获得它。

## 2. 改同一行，先观察各方各自知道什么

分支名指向提交。在当前分支提交后，该分支名随之移动。`switch -c` 从当前提交创建并切换分支。从同一个 `1000` 出发，Alice 为长请求试验 `2000`，Bob 则为了尽快释放连接把主分支改为 `800`。[Pro Git · 分支与合并](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)

```powershell
git -C $alice switch -c feat/timeout
'timeout_ms=2000' | Set-Content -Encoding ascii (Join-Path $alice 'service.conf')
git -C $alice add -- service.conf
git -C $alice commit -m 'Try a longer timeout for long requests'
'timeout_ms=800' | Set-Content -Encoding ascii (Join-Path $bob 'service.conf')
git -C $bob add -- service.conf
git -C $bob commit -m 'Limit time spent waiting for connections'
git -C $bob push origin main

git -C $alice show main:service.conf
git -C $alice show origin/main:service.conf
git -C $team show main:service.conf
```

**预测再核对**　依次得到 `1000`、`1000`、`800`。Alice 的 `origin/main` 是她本地保存的远端跟踪引用，最近一次通信后它可能已经过时。

```powershell
git -C $alice fetch origin
git -C $alice show origin/main:service.conf
git -C $alice show main:service.conf
Get-Content (Join-Path $alice 'service.conf')
git -C $alice log --oneline --left-right 'HEAD...origin/main'
```

**验收**　取回后，`origin/main` 是 `800`，本地 `main` 仍为 `1000`，当前功能分支的文件仍为 `2000`。日志中 `<` 标出 Alice 独有的提交，`>` 标出 Bob 独有的提交。此时两条线都向前走过一步。[Pro Git · 获取远端变化](https://git-scm.com/book/en/v2/Git-Branching-Remote-Branches)

## 3. 合并分歧，保留双方的历史

把最新主分支合入功能分支。在本例中，Git 能找到双方的共同祖先，却无法自行决定超时应该是多少。[Pro Git · 基本合并冲突](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging#_basic_merge_conflicts)

```powershell
git -C $alice merge --no-edit origin/main
git -C $alice status --short
git -C $alice show ':1:service.conf'
git -C $alice show ':2:service.conf'
git -C $alice show ':3:service.conf'
```

**验收**　第一条命令预期返回非零，状态显示 `UU service.conf`。在这次普通 merge 中，暂存区的阶段 1、2、3 依次保存共同祖先的 `1000`、当前分支的 `2000` 和待合入分支的 `800`。[git merge · 三方合并](https://git-scm.com/docs/git-merge#_true_merge)

假设团队同意默认请求采用 Bob 的 `800`，长请求走独立的 `2000`。在功能分支写入两项配置，再标记冲突已解决。

```powershell
@('timeout_ms=800', 'long_request_timeout_ms=2000') |
    Set-Content -Encoding ascii (Join-Path $alice 'service.conf')
git -C $alice add -- service.conf
git -C $alice diff --cached --check
git -C $alice commit -m 'Keep the default cap and configure long requests separately'
git -C $alice rev-list --parents -n 1 HEAD
git -C $alice push -u origin feat/timeout
```

**验收**　`diff --cached --check` 应无输出。`rev-list` 输出三个提交 ID，依次是合并提交和它的两个父提交。推送后，团队仓库有了 `feat/timeout` 分支，`main` 还在 Bob 的修正上。

## 4. 什么时候可以快进

Bob 取回功能分支。因为自己的 `main` 已经是功能分支合并提交的祖先，Git 可以直接把 `main` 移到该提交，这叫快进。这里由 Bob 在本地完成集成，以便离线验证。在 GitHub 上，团队通常会在 PR 中完成评审、检查和合并。[GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow) · [git pull](https://git-scm.com/docs/git-pull)

```powershell
git -C $bob fetch origin
git -C $bob merge --ff-only origin/feat/timeout
git -C $bob push origin main
git -C $alice switch main
git -C $alice pull --ff-only origin main
git -C $alice show HEAD:service.conf
(git -C $alice rev-parse HEAD) -eq (git -C $team rev-parse main)
```

**验收**　Alice 能读到两行配置，最后一条表达式为 `True`。`pull --ff-only` 先获取目标分支，再尝试快进当前分支。遇到像第 2 节结尾那样的分歧，它会停下来，留给开发者决定如何整合。

## 5. 观察 rebase 如何改变未推送的提交

另一种整合方式是把自己分支独有的提交逐个应用到新的起点。父提交属于提交身份的一部分，所以内容相同的改动也可能得到新 ID。这个实验只操作 Alice 的两个本地实验分支。需要共同维护的历史，先和协作者约定整合方式。[git rebase](https://git-scm.com/docs/git-rebase)

```powershell
git -C $alice switch -c experiment/trace main
'trace_sample_rate=0.1' | Set-Content -Encoding ascii (Join-Path $alice 'trace.conf')
git -C $alice add -- trace.conf
git -C $alice commit -m 'Sample API traces'
$before = git -C $alice rev-parse HEAD

git -C $alice switch -c experiment/new-base main
'compress=true' | Set-Content -Encoding ascii (Join-Path $alice 'transport.conf')
git -C $alice add -- transport.conf
git -C $alice commit -m 'Enable response compression'
git -C $alice switch experiment/trace
git -C $alice rebase experiment/new-base
$before -ne (git -C $alice rev-parse HEAD)
(git -C $alice rev-parse 'HEAD^') -eq (git -C $alice rev-parse experiment/new-base)
git -C $alice show HEAD:trace.conf
git -C $alice switch main
```

**验收**　两个比较均为 `True`，采样率仍为 `0.1`。跟第 3 节的双父合并提交比较，现在采样配置对应的新提交只有一个父提交，它指向新的起点。

## 6. Fork 协作中，应该从哪里取、向哪里推

GitHub 的 fork 在平台上与原仓库有关联。命令行里通常把个人副本命名为 `origin`，把原仓库命名为 `upstream`。下面用两个裸仓库模拟这两个收发地址。GitHub 网页上的 fork 关系和 PR 由平台维护。[GitHub Docs · 为 fork 配置远端](https://docs.github.com/en/pull-requests/how-tos/work-with-forks/configuring-a-remote-repository-for-a-fork)

```powershell
$fork = Join-Path $lab 'personal.git'
$work = Join-Path $lab 'contributor'
git clone --bare $team $fork
git clone -o origin $fork $work
git -C $work remote add upstream $team
git -C $work remote -v

'pool_size=8' | Set-Content -Encoding ascii (Join-Path $bob 'pool.conf')
git -C $bob add -- pool.conf
git -C $bob commit -m 'Document the connection pool size'
git -C $bob push origin main

git -C $work fetch upstream
git -C $work rev-list --left-right --count 'HEAD...upstream/main'
git -C $work merge --ff-only upstream/main
git -C $work push origin main
(git -C $fork rev-parse main) -eq (git -C $team rev-parse main)
```

**验收**　`remote -v` 中 `origin` 指向 `personal.git`，`upstream` 指向 `team.git`。计数是 `0  1`，表示个人主分支独有 0 条，原仓库独有 1 条。向 `origin` 推送后，两个裸仓库的 `main` 指向同一提交。若是贡献自己的修改，通常从同步后的主分支新建功能分支，推到个人 fork，再向原仓库发起 PR。

## 合上笔记自测

1. 同事说已修好问题，为什么本机 `git show origin/main:service.conf` 却还是旧值？
2. 第 3 节的冲突中，两边谁是 `:2:`、谁是 `:3:`？如果只保留一边，会漏掉什么需求？
3. 如何判断某次集成是快进、产生了合并提交，还是 rebase 重放了提交？

<details>
<summary>对照答案</summary>

1. `origin/main` 保存最近一次与远端通信所得的信息。先 `git fetch origin`，再比较它和本地 `HEAD`。如果两者已分歧，先决定要合并还是重放自己的改动。
2. 对这次 `git merge origin/main`，`:2:` 来自当前功能分支，`:3:` 来自抓取的主分支。只选 `2000` 会丢失默认上限，只选 `800` 会丢失长请求的独立配置。
3. 对照操作前后两个分支指向的提交及其父提交。快进把分支移到已有的后代提交。普通的分叉合并新建多父提交。本例的 rebase 为功能改动生成了新提交，其父提交换成了新起点。

</details>

[返回复习目录](../README.md)
