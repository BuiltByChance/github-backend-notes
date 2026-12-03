# 01 · 一次提交究竟包含什么

排查线上超时，怎样确定某个版本实际包含哪份配置？本机刚改的值会不会被下一次提交带走？这一章用一个超时配置走完修改、提交、追溯和撤销。

**环境**　PowerShell、Git 2.28 或更高版本。在同一个终端顺序执行。每次从新的临时目录开始，整章均可离线完成。

## 1. 用三个版本看懂工作区、暂存区和 HEAD

`HEAD` 在本例指向当前分支的最新提交，暂存区保存下一次普通 `git commit` 将记录的内容，工作区包含编辑器能读到的文件。`git add` 会把指定文件**当时的内容**写入暂存区。[Pro Git · 记录更新](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository)

```powershell
$lab = Join-Path ([IO.Path]::GetTempPath()) ('git-snapshot-' + [guid]::NewGuid())
git init -b main $lab
Push-Location $lab
git config --local user.name 'API Developer'
git config --local user.email 'developer@example.invalid'
git config --local commit.gpgsign false
'timeout_ms=1000' | Set-Content -Encoding ascii service.conf
git add -- service.conf
git commit -m 'Set initial request timeout'

'timeout_ms=1500' | Set-Content -Encoding ascii service.conf
git add -- service.conf
'timeout_ms=2000' | Set-Content -Encoding ascii service.conf
git status --short
git diff --cached -- service.conf
git diff -- service.conf
```

| 看哪里 | 这次应该读到什么 |
| --- | --- |
| `git status --short` | `MM service.conf`。第一列是暂存区相对于 HEAD 的变化，第二列是工作区相对于暂存区的变化。 |
| `git diff --cached` | `1000` 改为 `1500`，这是这次提交会带走的改动。 |
| `git diff` | `1500` 改为 `2000`，这部分还在工作区。 |

```powershell
git commit -m 'Allow a 1500 ms request timeout'
git show HEAD:service.conf
Get-Content service.conf
```

**验收**　两条读取命令依次给出 `1500`、`2000`。`git show <提交>:<路径>` 读取指定快照，可直接核实提交内容。

## 2. 区分撤销暂存、丢弃本地编辑和撤销提交

发现本地的 `2000` 尚未验证。先把它暂存，再从暂存区撤出，观察哪一份内容随操作改变。[git restore](https://git-scm.com/docs/git-restore)

```powershell
git add -- service.conf
git restore --staged -- service.conf
git diff --cached -- service.conf
Get-Content service.conf
git diff -- service.conf
```

**验收**　第一条 diff 为空，文件仍是 `2000`，第二条 diff 显示 `1500 → 2000`。默认情况下 `restore --staged` 从 HEAD 恢复暂存区。

决定丢弃临时目录中的 `2000` 这次编辑。单独使用 `restore` 会用暂存区版本覆盖工作区这个文件，因此先看过上一条 diff 再执行。

```powershell
git restore -- service.conf
Get-Content service.conf
git status --short
```

**验收**　文件回到 `1500`，状态为空。

再模拟已提交的 `1500` 导致回归。`revert` 根据目标提交的改动生成一条反向提交，团队成员能看到原改动与撤销记录。[git revert](https://git-scm.com/docs/git-revert)

```powershell
$badCommit = git rev-parse HEAD
git revert --no-edit $badCommit
git show HEAD:service.conf
git show "${badCommit}:service.conf"
git log -3 --oneline
```

**验收**　当前提交中是 `1000`，原提交中仍是 `1500`。日志从新到旧依次为撤销、调大超时、初始配置。

## 3. 从一个配置值追到引入它的提交

如果事故报告只说“有版本用过 1500 毫秒”，用 `-S` 查找某个字符串出现次数变化的提交，再按路径限定搜索范围。`--reverse` 让最早的记录排在前面。[git log](https://git-scm.com/docs/git-log)

```powershell
git log --reverse --oneline -S'timeout_ms=1500' -- service.conf
git show $badCommit -- service.conf
```

**验收**　第一条命令命中两次，一次引入该值，一次移除。第二条显示引入它的提交说明和 `1000 → 1500` 的补丁。找“何时改过”用日志，找“某版最终是什么”用上一节的 `git show <提交>:<路径>`。

## 4. 让运行时文件留在开发机上

`.gitignore` 的规则作用于未跟踪文件。下面把一个只有示例文本的日志先提交，再新增忽略规则，观察新旧两个文件的待遇。[gitignore](https://git-scm.com/docs/gitignore)

```powershell
'example event' | Set-Content -Encoding ascii service.log
git add -f -- service.log
git commit -m 'Record a sample log for this lab'
@('*.log', '.env.local') | Set-Content -Encoding ascii .gitignore
'APP_MODE=dev' | Set-Content -Encoding ascii .env.local
'another event' | Add-Content -Encoding ascii service.log
git status --short --ignored
git check-ignore -v -- .env.local
```

**验收**　`service.log` 仍显示修改，`.env.local` 标为 `!!`，`check-ignore -v` 指明命中的文件、行号和规则。开头的 `add -f` 是为了在这个练习里刻意建出“日志已经被跟踪”的起点。

```powershell
git rm --cached -- service.log
git add -- .gitignore
git commit -m 'Keep runtime files out of future commits'
Test-Path service.log
git ls-files -- service.log
git status --short --ignored
Pop-Location
```

**验收**　`Test-Path` 返回 `True`，`ls-files` 输出为空，两份本机文件现在都标为 `!!`。早期提交中仍保留那份示例日志。`--cached` 只暂存停止跟踪的动作，提交后它才进入历史。[Pro Git · 移除文件](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository#_removing_files)

## 合上笔记自测

1. 同一个文件显示 `MM` 时，哪条命令告诉你下次提交会带走什么？
2. 同事已经基于调大超时的提交开始开发，现在要撤销这次改动，怎样让历史可追溯？
3. 为什么新增 `*.log` 之后，旧日志仍出现在 diff 中？

<details>
<summary>对照答案</summary>

1. `git diff --cached -- <文件>` 比较暂存区与 HEAD。只运行普通 `git commit` 时，随后在编辑器里的改动仍留在工作区。
2. 在适当分支执行 `git revert <提交>`，评审并合入新提交。这样原提交和撤销提交均可追溯。
3. 它已经被跟踪。确认要保留本机副本后，可用 `git rm --cached -- <文件>` 暂存移除，再把忽略规则和移除动作一起提交。

</details>

[返回复习目录](../README.md)
