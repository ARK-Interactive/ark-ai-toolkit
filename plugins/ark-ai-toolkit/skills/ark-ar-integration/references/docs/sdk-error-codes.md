---
title: 错误码与恢复
description: 从 NSError、Android JSON/Future 和阅读事件取错误码，判断宿主下一步。
---

通过 ARSDKReader 接入时先查[统一错误与恢复](./sdk-reader.md#错误与恢复)。同一请求读取 `error.stage`、`error.code`、`error.retryable`、`error.recovery`，并等待 `terminal=true`。以下说明用于分步接口及旧版诊断。

适用 **1.7.0**。报告故障时，按来源记录失败阶段和实际修订，保留任务 ID 或请求 ID。

<a id="read-errors"></a>

## 从哪里读取错误

| 来源 | 取值位置 | 判定 |
| --- | --- | --- |
| iOS AR内容包客户端 | `NSError.userInfo["reason"]`，阶段取 `userInfo["phase"]` | 错误域是 `com.bookboo.arsdk.book`，数值 `code` 固定为 1。说明文本看 `localizedFailureReason`。 |
| Android AR内容包客户端 | `books[bookId].error` 或 `updateError` | Future 自身也可能异常结束。对正常回调始终检查 `state`，取 `ready` 才打开。 |
| 两端阅读控制器 | `phase`、`reason`、`requestId`、`terminal` | `openRejected` 表示本次调用被拒绝。其它失败以 `terminal` 判定能否释放宿主。 |

<a id="download-errors"></a>

## 下载和授权

使用带 `grantExpiresAt` 的示例时，先核对设备时钟和该字段的 Unix 秒值。到期当刻开始，点准备可能在发出网络请求之前就被拒绝，iOS 返回 `unauthorized`，Android 返回 `forbidden`。若只读缓存且没有可用授权，冷启动可能返回 `unavailable`。记录过明确拒绝后，先恢复有效授权并联网重新准备，再验证离线阅读。

| 错误码 | 常见原因 | 下一步 |
| --- | --- | --- |
| `unauthorized` | 读者令牌无效或已过期 | SDK 可让提供器刷新。持续失败时恢复登录或读者凭据，再准备。 |
| `forbidden` | 读者无该书权限，或项目范围、渠道不匹配 | 校对回执与宿主授权。权限恢复后重新准备。 |
| `unavailable` / `incompatible` | 渠道无可用AR内容包，或当前运行库不兼容 | 核对书籍、平台、渠道和运行库，检查发布状态。 |
| `invalidCatalog` / `integrity` | 清单、对象内容或路径不符合约定 | 校验发布归档和版本清单。保留修订和失败阶段。 |
| `transport` / `expiredObjectURL` | 网络异常，或短时对象地址失效 | 恢复网络，通过原客户端重试。SDK 针对可续传的对象重新申请签名地址。 |
| `diskFull` / `cacheLimit` | 可用空间或缓存预算不足 | 先结束阅读，再按平台接口释放空间并重新准备。 |
| `cancelled` / `inUse` / `staleSession` | 操作已取消、同册仍有会话或该会话已失效 | 等当前任务或请求结束，核对用于取消或关闭的 ID。 |

<a id="update-recovery"></a>

## 更新失败后还能打开书吗

先核对实际 `revision` 和 `updateError`。若返回 `ready` 且存在更新错误，可能打开的是上次成功的修订。确认线上目标修订后再记录升级结果。没有可用旧版或当前授权不允许离线时，先处理故障再重试。

| 收到的信号 | 下一步 |
| --- | --- |
| `transport` | 检查网络、网关可达性与请求阶段，恢复后重新准备。 |
| `unavailable` | 版本查询返回 404 时核对项目、书籍、渠道及发布状态。离线开书时检查缓存和离线授权。 |
| `incompatible` | 对照 SDK 与 Player 的完整运行库标识，再核对版本响应及清单中的平台、运行库和书籍。 |
| 对象存储返回 401 或 403 | 下载地址可能失效。SDK 会在符合重试条件时重新申请一次。若持续报 `expiredObjectURL`，核对签发服务、对象权限及有效期。不要在工单粘贴签名地址。 |
| 读取网关明确拒绝读授权 | 不使用旧书绕过拒绝。按读者身份和书权恢复授权后，先联网重新准备。未发网络请求时还需检查本地授权时间。 |

回退时核对新渠道代次和实际修订。重新发布旧内容后，若旧文件仍在缓存且校验通过，下载字节可以为 0。

<a id="reading-errors"></a>

## 打开和关闭

| 原因 | 下一步 |
| --- | --- |
| `cameraOrForeground` | 检查相机权限和宿主前台状态，再由用户发起新的打开请求。 |
| `easyarLicenseRequired` | 请将应用标识发给 ARK 技术支持，获取 [AR 识别配置](https://ark-developers.ark-interact-8171.chatgpt.site/docs/sdk-setup/)。 |
| `easyarLicenseRejected` | 核对最终应用标识与 [AR 识别配置](https://ark-developers.ark-interact-8171.chatgpt.site/docs/sdk-setup/)，更新后重新构建并安装。 |
| `unityStartFailed` / `unityStartTimeout` / `easyarDispatchFailed` | 核对 Unity 框架、Data、运行库与事件转接。确认本次请求已经终止，再重试。 |
| `openDispatchFailed` / `loadFailed` / `loadTimeout` | 保留现有桥接，观察随后释放或回退结果。得到终态后才重新打开。 |
| `unityCloseFailed` / `closeDispatchFailed` / `unityCloseTimeout` | 保留桥接。对仍活跃且已提交给 Unity 的请求，使用原请求 ID 重试关闭。超时后也等待最终回执。 |

优先记录真正出错的环节。若 `contentReady` 已经到达但实体页无法识别，按相机权限、采集方式、样页规格和 `targetFound` 逐项核对。 [提交接入反馈](https://ark-developers.ark-interact-8171.chatgpt.site/docs/acceptance/#report-an-issue)
