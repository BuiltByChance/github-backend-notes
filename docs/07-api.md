# 07 · 写一个能翻页、会判断限流的 GitHub API 客户端

假设构建服务要记录 `actions/checkout` 的版本和对应提交。浏览器里看得到的标签，API 一次可能只返回其中一页。下面先读仓库元数据，再跟随响应头取两页标签，最后判断遇到错误时应该等待还是检查权限。

**环境**　PowerShell 7 和到 `api.github.com` 的网络连接。第 1 至 3 节共用一个终端，只读公开数据，无需令牌。第 4 节可独立离线完成。第 5 节供已安装并登录 GitHub CLI 的读者选做。

## 1. 固定 API 版本，读取仓库元数据

`GET /repos/{owner}/{repo}` 的响应里，`default_branch` 给出实际默认分支，`visibility` 给出仓库可见性。给集成显式发送 `X-GitHub-Api-Version`，版本升级时就有明确的测试边界。本例使用官方支持的 `2026-03-10`。`Accept` 选择 JSON 媒体类型。[API 版本](https://docs.github.com/en/rest/about-the-rest-api/api-versions) · [Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository)

```powershell
$headers = @{
    'Accept' = 'application/vnd.github+json'
    'X-GitHub-Api-Version' = '2026-03-10'
    'User-Agent' = 'github-backend-notes'
}
$endpoint = 'https://api.github.com/repos/actions/checkout'
$response = Invoke-WebRequest -Uri $endpoint -Headers $headers
$repo = $response.Content | ConvertFrom-Json
$response.StatusCode
$response.Headers['X-GitHub-Api-Version-Selected']
$repo | Select-Object full_name, visibility, default_branch
```

**验收**　状态为 `200`，响应版本为 `2026-03-10`，仓库名为 `actions/checkout`，可见性是 `public`。读取返回的分支名，避免把默认分支写死在构建脚本里。

## 2. 跟随 `Link` 获取下一页

标签响应的每个元素含 `name` 和 `commit.sha`。先故意把 `per_page` 设为 2，再读取响应头中的 `rel="next"`。PowerShell 的 `RelationLink` 已将 `Link` 解析为“关系名 → URL”。服务端给的下一页 URL 可能使用仓库数字 ID，直接跟随即可。[列举仓库标签](https://docs.github.com/en/rest/repos/repos#list-repository-tags) · [REST API 分页](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)

```powershell
$first = Invoke-WebRequest -Uri "$endpoint/tags?per_page=2" -Headers $headers
$first.Headers['Link']
$next = $first.RelationLink['next']
if (-not $next) { throw '本次响应没有下一页，请检查 Link 头和仓库标签数量。' }
$second = Invoke-WebRequest -Uri $next -Headers $headers

$pageNumber = 0
foreach ($page in @($first, $second)) {
    $pageNumber++
    foreach ($tag in ($page.Content | ConvertFrom-Json)) {
        [pscustomobject]@{ Page = $pageNumber; Tag = $tag.name; Commit = $tag.commit.sha }
    }
}
```

**验收**　第一份响应头出现 `rel="next"`。结果有四行，第 1、2 页各两行，每行都有标签名和提交 SHA。多个标签可以指向同一个提交。仓库发布新标签后，名称和顺序可能变化。如果业务要收集全部结果，应持续跟随 `next`，直到该关系缺失。

## 3. 从这次响应读出限流信息

对这类公开端点，匿名请求的主要配额一般为每个来源 IP 每小时 60 次。构建机可能共享出口，直接读取响应头才能知道当前窗口还剩多少。`X-RateLimit-Resource` 标识计入的资源类别，`X-RateLimit-Reset` 是 UTC Unix 秒数。次级限流还会考虑请求的频率等因素，需要结合失败响应判断。[REST API 限流](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

```powershell
$h = $second.Headers
[pscustomobject]@{
    Resource = $h['X-RateLimit-Resource'][0]
    Limit = $h['X-RateLimit-Limit'][0]
    Remaining = $h['X-RateLimit-Remaining'][0]
    ResetUtc = [DateTimeOffset]::FromUnixTimeSeconds([long]$h['X-RateLimit-Reset'][0]).UtcDateTime
}
```

**验收**　这次标签查询通常计入 `core`。`Remaining` 是 0 到 `Limit` 之间的整数，`ResetUtc` 可读成 UTC 时间。即使每页都成功，也不能用“两次读数必定相差 1”作为分页是否正确的条件。

## 4. 单看 403，值班脚本该怎么做

GitHub 会用 `403` 或 `429` 表示限流，也可能用 `403` 表示凭据权限不足。处理时一起读取状态码、响应头和 JSON 的 `message`。访问者未经正确授权读取私有资源时，还可能收到 `404`。[REST API 故障排查](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api) · [超过额度时如何处理](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api#exceeding-the-rate-limit)

**离线练习**　以下是五个精简的模拟响应，时间均为 UTC。先给每一行选择下一步。对于 A、B、C，假设收到响应时是 `2026-01-01 00:00:00`，算出最早可以重试的时刻。

| 场景 | HTTP | 响应头 | `message` |
| --- | ---: | --- | --- |
| A | 403 | `X-RateLimit-Remaining: 0`，`X-RateLimit-Reset: 1767225720` | `API rate limit exceeded` |
| B | 429 | `Retry-After: 30`，`X-RateLimit-Remaining: 44` | `You have exceeded a secondary rate limit` |
| C | 403 | `X-RateLimit-Remaining: 31` | `You have exceeded a secondary rate limit` |
| D | 403 | `X-RateLimit-Remaining: 45` | `Resource not accessible by integration` |
| E | 404 | `X-RateLimit-Remaining: 46` | `Not Found` |

```powershell
$received = [DateTimeOffset]::Parse('2026-01-01T00:00:00Z')
[DateTimeOffset]::FromUnixTimeSeconds(1767225720).ToString('u')
$received.AddSeconds(30).ToString('u')
$received.AddMinutes(1).ToString('u')
```

<details>
<summary>核对处置和时间</summary>

- **A** 的主要配额已耗尽。停止请求，到 `00:02:00` 窗口重置后再试。
- **B** 的响应给出了 `Retry-After`。暂停至少 30 秒，最早 `00:00:30` 再试。
- **C** 的消息指明次级限流，主要配额仍有剩余，也没有 `Retry-After`。至少等到 `00:01:00`。若再次因次级限流失败，逐步延长间隔并设置重试上限。
- **D** 应对照端点文档检查调用者的仓库范围和所需权限。有 `X-Accepted-GitHub-Permissions` 响应头时可用它辅助定位，原样重试不会补足权限。
- **E** 先核对 HTTP 方法、路径和 `owner/repo` 拼写。对于已知存在的私有资源，再核对认证身份和仓库授权。仅凭 `404` 无法判定仓库已删除。

</details>

## 5. 用 `gh api` 发出相同的 GET

GitHub CLI 复用已登录身份，因此额度可能与上面的匿名请求不同。`-f` 和 `-F` 会添加请求参数，通常也会让 `gh api` 默认改用 POST。用 `-X GET` 明确要求把这些参数放入查询字符串。[GitHub CLI · gh api](https://cli.github.com/manual/gh_api)

```powershell
$version = 'X-GitHub-Api-Version: 2026-03-10'
gh api -X GET -H $version repos/actions/checkout --jq '[.full_name, .visibility, .default_branch] | @tsv'
gh api -X GET -H $version repos/actions/checkout/tags -f per_page=2 -f page=1 --jq '.[].name'
gh api -X GET -H $version repos/actions/checkout/tags -f per_page=2 -f page=2 --jq '.[].name'
```

**验收**　第一条 `gh` 命令打印仓库的三个字段，后两条各打印两个标签名。与第 2 节在相近时间读取时，两组名称应能对应。如果要读取全部标签，可以给 `gh api` 加上 `--paginate` 让 CLI 自动翻页。上面的两次查询适合只抽查两页的场景。

## 合上笔记自测

1. 对一个尚未接入过的列表端点，如何判断要不要继续取下一页？
2. 客户端还剩 44 次配额，却收到 429 和 `Retry-After: 30`，应该怎么做？
3. 为什么用 PowerShell 请求成功，换成 `gh api -f per_page=2 …` 却可能得到另一种结果？

<details>
<summary>对照答案</summary>

1. 阅读端点分页文档，从响应的 `Link` 取 `rel="next"`。最后一页可以保留 `prev` 等其他关系，停止条件是没有 `next`。
2. 检查次级限流消息并至少暂停 30 秒。主要配额剩余量不能排除次级限流。
3. `-f` 会影响 `gh api` 的默认请求方法，加 `-X GET`。两种客户端使用的身份和配额也可能不同。

</details>

[返回复习目录](../README.md)
