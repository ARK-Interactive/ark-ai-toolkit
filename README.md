# ARK AI Toolkit

让 Codex 和 Claude Code 在现有 iOS 或 Android App 中找到 AR 阅读的接入位置，核对 SDK 和 Player 依赖，排查AR 内容包下载、退出与换号问题。两个插件入口共用同一份 [Skill](plugins/ark-ai-toolkit/skills/ark-ar-integration/SKILL.md)、离线诊断脚本与示例。

[ARK Developer](https://ark-developers.ark-interact-8171.chatgpt.site/) · [项目领取](https://ark-developers.ark-interact-8171.chatgpt.site/docs/downloads/) · [离线安装包](https://github.com/ARK-Interactive/ark-ai-toolkit/releases/latest)

## 安装

按使用的客户端选择一组命令。在自己的终端执行，安装前请确认来源为本仓库。已从离线目录添加同名市场时，请先看下方的切换说明。

### Codex

```sh
codex plugin marketplace add https://github.com/ARK-Interactive/ark-ai-toolkit.git
codex plugin add ark-ai-toolkit@ark-interactive
codex plugin list --marketplace ark-interactive --json
```

在 App 工程中新开会话，输入以下内容。

```text
$ark-ai-toolkit:ark-ar-integration 只读检查当前 App 的登录、书权和书架入口。根据实际依赖列出接入 AR 阅读需要修改的文件和验证步骤。不要输出私有配置或修改代码。
```

### Claude Code

```sh
claude plugin marketplace add https://github.com/ARK-Interactive/ark-ai-toolkit.git
claude plugin install ark-ai-toolkit@ark-interactive
claude plugin list --json
```

在 App 工程中新开会话，输入以下内容。

```text
/ark-ai-toolkit:ark-ar-integration 只读检查阅读退出和换号流程，指出迟到的回调可能影响哪些页面，列出回归测试步骤。不要输出私有配置或修改代码。
```

## 获取更新

自动更新取决于客户端版本、市场设置和组织策略。Claude Code 可在 `/plugin` 的市场设置中为 `ark-interactive` 开启自动更新。也可以按需在终端执行以下命令，然后新开会话核对版本。

**Codex**

```sh
codex plugin marketplace upgrade ark-interactive
codex plugin list --marketplace ark-interactive --json
```

**Claude Code**

```sh
claude plugin marketplace update ark-interactive
claude plugin update ark-ai-toolkit@ark-interactive
claude plugin list --json
```

## 离线与通用 Skill

从 [Releases](https://github.com/ARK-Interactive/ark-ai-toolkit/releases) 下载 `ark-toolkit-*.zip` 附件，核对发布说明中的 SHA-256。解压到固定目录，保留隐藏文件。在 `ark-toolkit` 目录中执行本地自检，需要 Python 3.9 或更高版本。

```sh
python3 -I -B plugins/ark-ai-toolkit/skills/ark-ar-integration/scripts/doctor.py --self-test
```

- 离线安装时，将安装命令第一行中的 Git 地址替换为当前目录的绝对路径。更新时保留旧目录，在同一位置放入完整新版并重新安装。
- 也可直接让其他助手阅读 `plugins/ark-ai-toolkit/skills/ark-ar-integration/SKILL.md`。使用项目级 Skill 时，将整个 `ark-ar-integration` 目录放入项目的 `.agents/skills/` 或 `.claude/skills/`，保留已有定制。插件和项目级 Skill 任选一种。
- 从本地市场切换到 Git 时，先核对同名市场的来源。确定只有此插件在使用后，按下方说明卸载插件，再用 `codex plugin marketplace remove ark-interactive` 或 `claude plugin marketplace remove ark-interactive` 移除原市场，重新按上方步骤安装。

## 项目与权限

使用 Skill 和离线自检无需项目领取码。此仓库不含 SDK、Player、AR 内容包、正式授权、项目配置或 ARK CLI。使用项目命令前请从 [ARK Developer](https://ark-developers.ark-interact-8171.chatgpt.site/docs/cli/) 安装配套的 ARK CLI。没有 CLI 也可通过网页领取，在本地按实际接入包核对接口。

领取码、邮箱验证码、授权文件和临时链接请保留在自己的环境中，不要发给助手或贴到公开的 Issue。更新插件不会更新 SDK、发布AR 内容包或改变线上服务。

## 卸载

仅执行所用客户端对应的命令，保留工程文件。

- Codex 使用 `codex plugin remove ark-ai-toolkit@ark-interactive`。
- Claude Code 使用 `claude plugin uninstall ark-ai-toolkit@ark-interactive`。
