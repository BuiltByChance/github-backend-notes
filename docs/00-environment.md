# 00 · 定位仓库、账号与练习环境

假设一位同事发来「请审一下健康检查的变更」。你得先确定三个东西：代码在哪个仓库、该仓库的默认分支叫什么、这台电脑会以谁的身份访问它。以下练习以 GitHub.com 和 PowerShell 为例。

## 1. 从一个公开仓库读出坐标

在浏览器打开 `https://github.com/octocat/Hello-World`。页面左上角给出所有者和仓库名，仓库名旁标出可见性。进 **Code** 看当前分支和文件，点提交列表看提交记录，再打开 **Issues** 和 **Pull requests**。Git 提交保存在 Git 历史中，Issue 的讨论、PR 的审批和仓库权限由 GitHub 维护。把代码 clone 到本地后，这些平台记录仍到仓库页面查看。[GitHub 仓库概念](https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories)

**动手验证。** 在可联网的终端读取远端的默认引用，无需克隆历史。

```powershell
git ls-remote --symref https://github.com/octocat/Hello-World.git HEAD
```

**看结果。** `ref: refs/heads/… HEAD` 指出远端 HEAD 跟随的分支，下一行给出提交 ID。仓库坐标是 `octocat/Hello-World`；实际默认分支以命令输出为准。公开仓库允许匿名读取；向仓库提交变更还需要相应的身份和权限。[git ls-remote](https://git-scm.com/docs/git-ls-remote) · [GitHub 仓库可见性](https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories#about-repository-visibility)

## 2. 分清 Git 提交署名、Git 传输和 gh 登录

`git config user.name` 写进提交的作者字段。HTTPS 或 SSH 决定 Git 怎样连接远端；`gh` 则以登录账号调用 GitHub API。同一台电脑可以同时有不同身份，因此排错时要分别检查。[GitHub 身份验证](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-authentication-to-github)

**实验 A · 查看 CLI 账号。** 已安装 GitHub CLI 的读者先运行 `gh auth status --hostname github.com`。需要登录时，运行以下第一条并在浏览器确认账号。已经登录的读者从第二条开始。

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth status --hostname github.com
gh api user --jq .login
gh repo view octocat/Hello-World --json nameWithOwner,visibility,defaultBranchRef
```

最后两条分别读到当前登录名和仓库元数据。`visibility` 为 `PUBLIC`，`defaultBranchRef.name` 应与上节远端 HEAD 对应。如果 Git 的 HTTPS 操作也需要使用这个账号，可运行 `gh auth setup-git --hostname github.com` 配置凭据助手。不要把访问令牌粘入远端 URL。[GitHub CLI 身份验证](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli) · [gh repo view](https://cli.github.com/manual/gh_repo_view)

**实验 B · 已经使用 SSH 的读者。** 前提是已在 GitHub 账号登记公钥，且本机可用对应私钥。运行 `ssh -T git@github.com`。首次连接时按官方指纹核对主机；成功会看到带账号名的 `Hi …!` 问候。GitHub 不提供交互 shell，因此此测试成功时退出码也是 `1`。与 A 的登录名比较即可发现两个工具是否选中了不同账号。[GitHub SSH 连接验收与指纹](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection)

## 3. 准备托管练习所用的仓库

第 01、02 章会在临时目录建立本地 Git 仓库，`/healthz` 和 Webhook 实验也可离线完成。在线写入练习使用**读者自己管理的沙箱**。目录名、分支名或标签已存在时，在一个新的沙箱复做。先从下列两种入口选一个。

- **已有含全套文件的个人沙箱**：在仓库页选 **Code**，复制自己的 HTTPS URL，运行 `git clone 复制的URL`，再进入克隆目录。沙箱的默认分支应为 `main`。
- **从本地笔记准备个人私有沙箱**：需要 GitHub 账号、CLI 和建立私有仓库的权限。下列命令由读者在开始在线实验时执行，会新建私有远端并上传一个副本。先进入含本笔记 `README.md` 的目录。对 `git config` 的两行署名可按需替换，只在练习副本内生效。

```powershell
$sourceDir = (Get-Location).Path
$labName = 'backend-review-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
$labDir = Join-Path ([IO.Path]::GetTempPath()) $labName
New-Item -ItemType Directory -Path $labDir | Out-Null
foreach ($item in @('.github', '.gitignore', 'README.md', 'docs', 'examples', 'service', 'tests')) {
    Copy-Item -LiteralPath (Join-Path $sourceDir $item) -Destination $labDir -Recurse -Force
}
Set-Location $labDir
git init -b main
git config user.name "Backend Lab"
git config user.email "backend@example.invalid"
git add .
git commit -m "Set up backend GitHub review lab"
gh repo create $labName --private --source . --remote origin --push
```

**验收。** 在沙箱克隆目录执行以下命令。`origin` 应指向你有权限的沙箱，`gh` 应显示同一所有者和仓库名，默认分支为 `main`。最后两条应分别显示工作流文件路径和通过的测试。之后每章若需要切回根目录，可运行 `Set-Location (git rev-parse --show-toplevel)`。[gh repo create](https://cli.github.com/manual/gh_repo_create)

```powershell
git remote get-url origin
gh repo view --json nameWithOwner,defaultBranchRef,visibility
git ls-files .github/workflows/ci.yml
python -m unittest discover -s tests -v
```

个人免费账号可在私有沙箱练习 Issue、普通 PR 等功能。第 04 章的分支保护和 CODEOWNERS 等实验有额外套餐或仓库可见性前提，按该章说明选环境。账号登录成功也不能替代仓库授权。[GitHub 受保护分支的适用范围](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## 闭卷复习

1. `git commit` 的作者名正确，但 `git push` 报权限错误。先看哪两处？
2. 本地已有 `main`，怎样确认远端默认分支是否也叫这个名字？

<details>
<summary>对照答案</summary>

1. 看 `git remote get-url origin` 确认目标仓库和协议；再查 HTTPS 凭据助手使用的账号，或用 `ssh -T git@github.com` 看 SSH 身份，并检查该账号对目标仓库和分支的写权限。提交署名无法证明身份。
2. 用 `git ls-remote --symref origin HEAD`，或读取 `gh repo view --json defaultBranchRef`。

</details>

[返回复习目录](../README.md)
