# 09 · 从一次绿色提交做出可核对的发布包

线上出现回归时，值班同事需要知道发布包对应哪个提交，还要能从那份包重跑测试。本章固定一个经过测试的提交，把服务、Webhook 示例和测试一起打包，最后用 SHA-256 核对下载结果。

## 1. 选择一次实验的起点

**离线做标签和打包。** 从本套笔记的根目录运行。它会在系统临时目录建立独立仓库，复制演示所需的文件。第 1、2 节均可在没有 GitHub 账号时完成。

```powershell
$sourceDir = (Get-Location).Path
$releaseLab = Join-Path ([IO.Path]::GetTempPath()) ('release-lab-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $releaseLab | Out-Null
foreach ($item in @('.gitignore', 'service', 'examples', 'tests')) {
    Copy-Item -LiteralPath (Join-Path $sourceDir $item) -Destination $releaseLab -Recurse -Force
}
Set-Location $releaseLab
git init -b main
git config user.name "Release Lab"
git config user.email "release@example.invalid"
git config commit.gpgSign false
git add .
git commit -m "Prepare health service and tests for release"
```

**准备连做 GitHub Release 的读者**则从自己的沙箱克隆根目录开始，跳过上面创建离线仓库的代码。在干净的工作区执行下面的命令。附注标签需要署名；如果这台机器尚未配置 Git 身份，先在该克隆中设置 `git config user.name` 和 `git config user.email`，具体写法见第 00 章。第 3 节还需 `gh` 登录、仓库写权限，以及创建实验 tag 的权限。

```powershell
git remote get-url origin
if (git status --porcelain) { throw '请先保存当前工作区的改动' }
git switch main
if ($LASTEXITCODE -ne 0) { throw '切换到 main 失败' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw '同步 main 失败' }
if ((git rev-parse HEAD) -ne (git rev-parse origin/main)) { throw '本地 main 与 origin/main 不一致' }
```

## 2. 给提交打附注标签，打包后重新测试

分支会随新提交前进。发布记录需要一个明确的版本名指向选定提交。`git tag -a` 创建的附注标签有独立对象，包含打标签者、时间和说明。`<tag>^{commit}` 解析到它所指的提交。以下标签带随机后缀，便于重复实验。[Git 官方标签手册](https://git-scm.com/docs/git-tag)

```powershell
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw '测试未通过' }
$tagName = 'v0.1.0-lab.' + [guid]::NewGuid().ToString('N').Substring(0, 8)
git -c tag.gpgSign=false tag -a $tagName -m 'Health service with tested JSON responses'
git cat-file -t $tagName
$releaseCommit = git rev-parse "${tagName}^{commit}"
$releaseCommit -eq (git rev-parse HEAD)
```

**验收。** 测试为 `OK`，后两项观察分别为 `tag` 和 `True`。记下 `$releaseCommit`，它是此次发布指向的提交。即使后面检出其他分支，该实验标签仍可定位这里。

```powershell
$artifactDir = Join-Path ([IO.Path]::GetTempPath()) ('asset-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $artifactDir | Out-Null
$assetName = "health-$tagName.zip"
$assetPath = Join-Path $artifactDir $assetName
git archive --format=zip -o $assetPath $tagName -- service examples tests
if ($LASTEXITCODE -ne 0) { throw '归档失败' }
$expectedHash = (Get-FileHash -Algorithm SHA256 $assetPath).Hash
$expectedHash
python -m zipfile -l $assetPath
$unpacked = Join-Path $artifactDir 'unpacked'
Expand-Archive -LiteralPath $assetPath -DestinationPath $unpacked
Push-Location $unpacked
try {
    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw '发布包中的测试未通过' }
} finally {
    Pop-Location
}
```

**验收。** 列表中有 `service/server.py` 和 `tests/test_service.py`，解压目录内的测试为 `OK`。`git archive` 从给定 tag 指向的树中选文件，未提交的工作区改动不会混进压缩包。记下的 64 位十六进制摘要用于核对同一份文件的传输结果。[git archive](https://git-scm.com/docs/git-archive)

## 3. 在个人沙箱中验证 Release 草稿及附件

本节从**沙箱克隆**接上第 2 节，沿用同一 PowerShell 会话中的变量。Git 标签属于版本历史。GitHub Release 是附着于标签的发布记录，可带说明和手动上传的附件。已发布的 Release 页面还提供整仓源代码归档。本实验在草稿中核对自己上传的 ZIP，其中只包含服务、示例和测试。[GitHub Releases 概念](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)

```powershell
$repoName = gh repo view --json nameWithOwner --jq .nameWithOwner
git remote get-url origin
$repoName
```

两处坐标都应指向自己的练习仓库。下面会将**这一个 tag** 推到该远端，并在同一仓库建立 Release 草稿。`--verify-tag` 要求对应标签已经存在于远端，避免 CLI 从默认分支的另一提交自动建标签。`--draft` 供有写权限的人核对后再决定发布。[gh release create](https://cli.github.com/manual/gh_release_create)

```powershell
git push origin "refs/tags/$tagName"
if ($LASTEXITCODE -ne 0) { throw '远端标签未创建' }
gh release create $tagName $assetPath --repo $repoName --verify-tag --draft --title $tagName --notes "GET /healthz returns HTTP 200. Commit: $releaseCommit. SHA256: $expectedHash"
if ($LASTEXITCODE -ne 0) { throw 'Release 草稿创建失败' }
gh release view $tagName --repo $repoName --json tagName,isDraft,assets --jq '{tag: .tagName, draft: .isDraft, assets: [.assets[].name]}'
$downloadDir = Join-Path $artifactDir 'downloaded'
gh release download $tagName --repo $repoName --pattern $assetName --dir $downloadDir
if ($LASTEXITCODE -ne 0) { throw '附件下载失败' }
(Get-FileHash -Algorithm SHA256 (Join-Path $downloadDir $assetName)).Hash -eq $expectedHash
```

**验收。** JSON 显示相同 tag、`draft: true` 以及刚上传的文件名，最后一条为 `True`。草稿核对到此结束。实际交付时，可在仓库 **Releases** 打开草稿，复核提交和附件以后再点 **Publish release**。发布 Release 和将软件部署到运行环境是两项独立操作。[管理 Release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) · [gh release download](https://cli.github.com/manual/gh_release_download)

## 闭卷复习

1. 本机工作区的 `server.py` 比最近一次提交多了一行。哪条操作决定这行是否入包？
2. 同一个版本名，`git rev-parse TAG` 与 `git rev-parse 'TAG^{commit}'` 的结果为什么可能不同？
3. 只保留发布说明中的 commit SHA 与包的 SHA-256，各能回答什么问题？

<details>
<summary>对照答案</summary>

1. 本例从标签指向的树执行 `git archive`。只有在打标签的提交中已记录且被路径参数选中的文件版本会入包。
2. 本例使用附注标签，第一个值标识 tag 对象，第二个值标识最终提交。`git cat-file -t` 可以检查对象类型。
3. Commit SHA 定位 Git 中的代码快照。包的摘要可核对下载字节是否与记录时一致；解压包并运行测试补上了使用者视角的验证。

</details>

[返回复习目录](../README.md)
