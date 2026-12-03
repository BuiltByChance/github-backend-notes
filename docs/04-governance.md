# 04 · 谁能改代码，什么条件下能合并

同一位开发者可以把代码推到主题分支，却可能无法将它合进 `main`。排查时依次确认仓库角色、目标分支上的规则、当前提交的检查结果，以及改动文件是否需要指定负责人审批。

**实验环境**　用已放入全套示例的个人练习仓库，默认分支为 `main`。第 2 节和第 3 节需仓库管理员权限。GitHub Free 的公开仓库可用分支规则集和 CODEOWNERS，个人私有仓库需要支持这些功能的套餐，例如 GitHub Pro。单独练习可完成角色、CI 阻止合并和文件负责人匹配检查。要验证其他人审批，需一名同意参与且有仓库写权限的协作者。参考 [分支规则集的可用范围](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)、[CODEOWNERS 的可用范围](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)。

## 1. 确认当前身份能做什么

**个人仓库。** 所有者可以管理访问、修改仓库设置。接受邀请的协作者可以读写代码。分支规则仍会约束合并。以所有者账号在仓库 **Settings → Collaborators** 查看名单。如果使用已登录的 GitHub CLI，在 PowerShell 输入以下命令，把名称换成自己的练习仓库。

```powershell
$labRepo = 'OWNER/REPO'
gh repo view $labRepo --json nameWithOwner,isInOrganization,viewerPermission,viewerCanAdminister
```

**验收**　个人仓库的 `isInOrganization` 为 `false`。所有者在具备相应访问权限的 CLI 会话中应看到 `viewerPermission` 为 `ADMIN`、`viewerCanAdminister` 为 `true`。若有受邀协作者，可让其用自己的登录状态查询同一仓库，对照其 `WRITE` 和 `false`。参考 [个人仓库的权限](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository)、[gh repo view 的字段](https://cli.github.com/manual/gh_repo_view)。

**组织仓库。** 下面是可重复的权限查表题。打开官方权限矩阵，在每个指定操作所在行从左往右找第一个勾，遮住右列先判断。这样能按工作职责选择内置仓库角色。

| 交给成员的操作 | 矩阵中满足这一项的最低内置角色 |
| --- | --- |
| 拉取代码、打开 Issue | Read |
| 给别人开的 Issue 加一个已有的标签 | Triage |
| 编辑其他成员创建的 Issue 的标题或正文 | Moderate |
| 推送代码到普通分支 | Write |
| 修改仓库描述或配置允许的 PR 合并方式 | Maintain |
| 管理仓库协作者或分支规则集 | Admin |

**验收**　将“给 Issue 加已有标签”和“向主题分支推送修复”放在一起，后者所需的最低角色是 Write。即使拥有 Write，合并受保护分支时仍需满足适用规则。组织还可受基础权限、自定义角色及上层策略影响。参考 [组织仓库的角色与操作矩阵](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization)。

## 2. 让失败的后端测试真正阻止合并

Actions 负责把结果报告给 GitHub。要用检查结果决定 `main` 能否接收改动，还要将该项列入分支规则的 **required status checks**。配套文件将工作流命名为 `CI`，其中运行测试的作业名为 `backend-tests`。可以直接对照[配套工作流](../.github/workflows/ci.yml)和[接口测试](../tests/test_service.py)。

1. 在 **Actions → CI** 确认最近七天本仓库有一次成功的 `backend-tests`。如果尚无记录，从 `main` 开一个普通主题分支、添加一行手册说明并向 `main` 提 PR，等它的检查通过。记下 PR 中显示的作业名称。
2. 在仓库 **Settings** 左侧找到 **Rulesets**，选择 **New ruleset → New branch ruleset**。命名 `lab-main-ci`，状态设为 **Active**，目标选 **Include default branch**，Bypass list 留空。在这个练习仓库，确认没有其他会影响结果的现有审批规则。
3. 选择 **Require a pull request before merging**，单人实验的批准数设为 `0`。再选择 **Require status checks to pass**，将 `backend-tests` 加进检查列表并保存。若能选择检查来源，选发布该检查的 GitHub Actions。再次打开规则，核对持久化的检查名与目标分支。
4. 从 `main` 建分支 `lab/charset-check`，在 `tests/test_service.py` 的 `test_healthz` 方法内、现有 `get_content_type()` 断言下面新增一行 `self.assertEqual(response.headers.get_content_charset(), "ascii")`，缩进与上一行一致。提交并向 `main` 开 PR。重复练习时可改用新的分支名。
5. 等 `backend-tests` 结束，打开它的日志。断言应显示服务返回 `utf-8`，与本次刻意写错的 `ascii` 不同。查看 PR 底部的合并区域，核对**失败的必需检查阻止合并**。再在同一分支把新断言的 `"ascii"` 改为 `"utf-8"` 并提交。

**验收**　第二次运行通过，合并区域中 `backend-tests` 的限制解除。记录两个提交的 SHA，切换查看各自的 CI 结果，能解释为何前一提交上的结果不能决定后一提交的合并资格。若要多次重复这个实验，可在观察后关闭测试 PR，让练习分支外的测试保持原样。参考 [创建仓库规则集](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)、[规则选项与必需检查](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)。

**卡在 Expected 时怎么查。** 打开当前 PR 的 **Checks**，对照规则中的名称和最新提交。确认 `pull_request` 触发了该工作流并报告了 `backend-tests`。如果工作流因分支或路径过滤而整次跳过，GitHub 可能一直等待该检查。给旧提交重新运行检查也无法补上新提交的结果。如果 PR 页面指明使用测试合并提交，应核对该提交的结果。参考 [必需检查故障排查](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)。

## 3. 让改动找到正确的代码负责人

1. 准备两个真实用户名。`OWNER` 代表个人仓库所有者 A，`REVIEWER` 代表已接受协作邀请且有写权限的 B。若独自练习，两处先都填写自己的用户名，只验证文件匹配。
2. 在新分支创建 `.github/CODEOWNERS`，将下列占位名替换为实际用户名，向 `main` 开 PR 并合并。已有同名文件时，在练习仓库中保留需要的旧条目，将下列条目追加到末尾。

   ```text
   /docs/                 @OWNER
   /docs/review-note.md   @REVIEWER
   /.github/CODEOWNERS    @OWNER
   ```

3. 从更新后的 `main` 建分支 `lab/owners-note`，创建 `docs/review-note.md`，写入 `GET /healthz returns HTTP 200.`。由 A 提交以 `main` 为 base 的普通 PR。对于双人实验，该文件同时匹配前两行，最后一条命中规则决定归属，**Reviewers** 中应自动请求 B。在 Draft PR 中可改为 **Ready for review** 后观察。对于单人实验，合并后在 `main` 打开该文件，将鼠标移至负责人盾牌图标，查看对应用户名与规则行。
4. **双人验收**　在该 PR 保持打开时，由 A 编辑上节的 `lab-main-ci`，批准数设为 `1`，启用 **Require review from Code Owners**。即使测试通过，合并区域仍显示等待审批。B 到 **Files changed → Review changes → Approve → Submit review**，刷新后检查负责人审批条件已满足。若还有其他检查等待，先读出具体项目，再决定是否合并。

**复查**　规则使用 PR 的 **base 分支**中的 CODEOWNERS，所在目录依次查找 `.github/`、仓库根目录、`docs/`，采用最先找到的一个文件。申请审查与「缺少批准时阻止合并」分属文件匹配和仓库规则两个环节。重复实验可在后续 PR 编辑 `docs/review-note.md`，每次都由 A 发起，观察 B 是否被请求。独自继续后续章节时，可将**本练习**新增的批准数和 Code Owners 审批要求恢复为第 2 节的设置。参考 [CODEOWNERS 的路径匹配、分支与审批](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)、[分支规则的审批条件](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)。

## 合上笔记自测

| 症状 | 核对答案 |
| --- | --- |
| 开发者能提交主题分支，测试失败的 PR 仍可合并。先查什么？ | 查看 PR 的 base 是否在 Active 规则集的目标中、`backend-tests` 是否为必需检查、操作人是否有 bypass 权限。 |
| `docs/review-note.md` 改动没有自动请求 B。如何定位？ | 确认 base 上有 CODEOWNERS，核对文件路径、末条匹配、B 的写权限、PR 是否已进入 Ready 状态，以及 B 是否恰为作者。 |
| 已批准但检查仍在等待，重跑上一个绿色提交有用吗？ | 在当前 PR 的最新相关 SHA 上检查工作流是否触发、作业是否报告了规则要求的名称。 |
| 一个 ruleset 要求 0 人批准，另一个匹配同一分支的 ruleset 要求 1 人。需要多少批准？ | 至少 1 人。多个生效的规则集可叠加，同一条件取更严格值。还应检查适用的经典分支保护规则。参见[规则的叠加方式](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)。 |

[返回复习目录](../README.md)
