# 08 · 把 Issue 事件接入后端

假设每出现一个新 Issue，后端就要登记一次。REST 适合按需读取仓库当前状态；Webhook 可以在事件发生时将请求投递到订阅端。对这个需求，先约定只接收 `issues` 事件中 `action = opened` 的消息，再解决验签和重复投递。下列实验在本机直接调用接收函数，用最小 JSON 表示一次投递，无需开放端口。[GitHub Webhooks 概述](https://docs.github.com/en/webhooks/about-webhooks) · [Issues 事件与载荷](https://docs.github.com/en/webhooks/webhook-events-and-payloads#issues)

## 1. 从请求头一路读到业务记录

从笔记根目录运行：

```powershell
python -m examples.webhook_lab
```

| 观察输出 | 接收端据此作出的决定 |
| --- | --- |
| `first: accepted` | 本地生成签名，事件类型为 `issues`，正文中 `action` 为 `opened`，把 Issue 编号 42 加入收件表。 |
| `redelivery: duplicate` | 用同一个投递 ID 和正文再次投递，唯一键命中，已有记录保留一条。 |
| `changed bytes: invalid signature` | 保留原签名，在正文结尾追加换行，接收端拒绝这一份数据。 |
| `ping: ignored event` | `ping` 有正确签名，但本业务只订阅新 Issue，无须写业务记录。 |
| `inbox: [('demo-42', 42)]` | 模拟的四次投递只登记了一个新 Issue。 |

**验证一个反例。** 打开接收函数 `receive`，沿它的判断顺序找到事件头 `X-GitHub-Event` 和正文 `action`。运行下面的测试，只选中 `issues.closed` 的例子。它给关闭事件重新计算了有效签名。测试通过，说明验签成功后，业务还会按动作筛选。事件头、动作和 Issue 编号各有不同用途。[示例接收函数](../examples/webhook_lab.py) · [GitHub 对事件和动作的建议](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks)

```powershell
python -m unittest discover -s tests -p test_webhook.py -k closed -v
```

## 2. 用 GitHub 的标准向量检查验签实现

配有 secret 的 GitHub Webhook 在 `X-Hub-Signature-256` 中携带 `sha256=` 加十六进制签名。接收端用同一个 secret 对收到的**原始请求体字节**计算 HMAC-SHA256，再用恒定时间比较函数核对两者。PHP、Java、Go 或 Python 实现都可以对照同一组标准输入和预期签名。[GitHub 官方校验向量与验签步骤](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries)

```powershell
python -m unittest discover -s tests -p test_webhook.py -k signature -v
```

**验收。** 两项用例通过。`test_github_signature_vector` 将计算结果与官方公布的固定值比较，可发现「发送端和接收端恰好写错成同一种算法」的问题。`test_invalid_signature_leaves_inbox_empty` 检查缺签名、错签名及正文变化时均未入库。回看主实验，JSON 后面多一个换行，解析出的对象相同，原始字节和签名已经变了。[配套测试](../tests/test_webhook.py)

## 3. 用投递 ID 验证重复投递

`X-GitHub-Delivery` 标识一次投递。GitHub 对同一次投递执行 redelivery 时会复用原 ID。本例把 ID 设为 SQLite 主键，用单条 `INSERT … ON CONFLICT DO NOTHING` 完成收件和去重。先查是否存在再单独插入，在并发到达时会有竞态。[GitHub 关于投递 ID 的约定](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#use-the-x-github-delivery-header)

```powershell
python -m unittest discover -s tests -p test_webhook.py -k redelivery -v
```

**验收。** `test_redelivery_adds_one_row` 通过。先后两次调用同一接收函数，依次得到 `accepted`、`duplicate`；数据库返回恰好一条 `("example-id", 42)`。本练习使用内存数据库，重新启动后从空表开始。如果业务需要跨进程重启去重，应将记录保存在持久化数据库。发通知或触发后续任务时，还要让业务副作用具备自己的幂等约束。

**套回实际投递。** 已有仓库 Webhook 和管理员权限时，可以在 **Settings → Webhooks → 目标 Webhook → Recent deliveries** 查看一次投递的头、正文和响应。选一个近三天的沙箱事件，记录 delivery ID 后执行 **Redeliver**，对照两次的 ID 与接收端记录行数。GitHub 对失败投递不会自动重试，接收端应在 10 秒内响应；需要慢处理时，先持久化收件任务，再返回 `2xx`。这一节的离线用例可以反复验证去重，对接真实 GitHub 时另需其可访问的 HTTPS 接收地址。[重送条件与界面操作](https://docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/redelivering-webhooks) · [响应时限](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks#respond-within-10-seconds)

## 闭卷复习

1. 反向代理解析了 JSON 再序列化交给验签函数。字段一模一样，为什么仍可能失败？
2. 一个 Issue 先打开后关闭。若把 Issue 编号当作投递 ID，两次事件可能发生什么？
3. 接收端先返回 `200` 再把消息仅放进内存，随后进程退出。怎样改善？

<details>
<summary>对照答案</summary>

1. 签名覆盖原始字节。空白、转义、编码或字段顺序变化都可能影响结果，应在解析或改写之前取原始正文。
2. 两个不同动作可能被误判为重复。同一投递重送用 delivery ID 去重，业务类型用事件头和 action 判断，Issue 编号用来定位业务对象。
3. 先校验并持久化收件记录或任务，成功后快速响应，由后台工作器处理。对故障期间的投递查记录并按需重送。

</details>

[返回复习目录](../README.md)
