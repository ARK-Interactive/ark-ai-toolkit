---
title: 生命周期与事件
description: 阅读请求的状态顺序、终态、事件字段和AR内容包准备回执。
---

使用 [ARSDKReader](./sdk-reader.md) 时，以 `requestId` 和 `action` 区分事件。`enrollmentWaiting` 是等待录入，`microphoneDenied` 和 `microphoneUnavailable` 分别表示没有权限和设备暂不可用。录入中的事件仍可能是非终态。

适用 **0.1.0-rc.2**。iOS 和 Android 的阅读控制器使用相同的事件字段，两端准备AR内容包的结果结构各自定义。

<a id="reading-events"></a>

## 阅读事件顺序

正常读取顺序：

```text
openBook → acquiring → startingUnity → loadingBook → contentReady
close    → closing   → closed (terminal: true)
```

- `openBook` 在返回前同步报告 `acquiring` 或 `openRejected`。前者的 `requestId` 与方法返回一致，后者返回空值。重复请求被拒绝时，`openRejected` 可能带现有活跃请求 ID，应单独处理。
- 一次请求可以换会话。发生回退时，控制器先释放旧会话，再用相同 `requestId` 申请新会话。新的 `sessionId` 和 `revision` 在取得会话后出现。
- 告知控制器宿主确实进入后台时，若有活跃请求，控制器会请求关闭。Android 若使用独立 Player Activity，宿主跳转期间仍应维持正确的整体前台状态。保留 Unity 事件转接，直到请求终止。

| 阶段 | 表示什么 | 宿主动作 |
| --- | --- | --- |
| `openRejected` | 这次调用未获得新请求 ID | 按 `reason` 处理本次点击，保留现有会话。 |
| `acquiring` | 控制器正在获取可读AR内容包与租约 | 记录请求 ID，显示加载，把重复操作限制在同一个请求上。 |
| `startingUnity` | 启动 Player 或验证 EasyAR | 等待就绪；启动和授权阶段有单独的 60 秒计时。 |
| `loadingBook` | 开始向 Player 提交AR内容包，等待内容激活 | 等待 `contentReady`；发送成功后开始单独的加载计时。 |
| `contentReady` | 内容由 Unity 激活 | 可显示阅读状态，另行观察真实识别和媒体。 |
| `cameraFirstInput` / `firstFrame` | 分别是最早相机输入和阅读观察阶段的首帧 | 用于测量设备表现。 |
| `targetFound` / `targetLost` | 识别目标出现或丢失 | 可读取 `targetId`、`isCover`。 |
| `mediaFirstFrame` | 媒体首帧事件 | 用于媒体验收。 |
| `failed` | 启动、加载或取得会话失败 | 查看 `reason`，同时判断 `terminal`。 |
| `closing` / `closeFailed` | 正在释放或释放未确认 | 保留桥接。已提交的会话可按原请求 ID 重试关闭。 |
| `closed` | 对应请求已关闭 | 确认 `terminal: true` 后恢复宿主可交互状态。 |

<a id="terminal"></a>

### 终态与回退

`terminal: true` 是请求可清理的条件。失败回执可能在释放前发出，也可能就是终态。普通宿主通过控制器接收终态。Unity 原始 `contentReleased` 由控制器校验并消费。

这里是加载超时后等待释放的两个回执。例中省略了与当前判定无关的字段。

```json
[
  { "phase": "failed", "reason": "loadTimeout", "requestId": "example-request" },
  { "phase": "closed", "reason": "", "requestId": "example-request", "terminal": true }
]
```

当 Player 报告内容加载失败、已有可用旧版且宿主仍在前台时，控制器可以在完成释放后自动尝试旧版。处理 `acquiring` 和 `contentReady` 时重新读取实际修订。用户主动关闭会撤销回退意图。

<a id="reading-envelope"></a>

### 事件字段

| 字段 | 类型 | 读取规则 |
| --- | --- | --- |
| `phase`、`reason` | 字符串 | 阶段和分流原因。成功阶段的原因通常为空。 |
| `requestId` | 字符串 | 一次宿主打开请求。同一请求的回退沿用 ID，空请求的回执可能为空。 |
| `bookId`、`sessionId`、`revision` | 字符串 | 取得会话后填充，之前可能为空。 |
| `runtime`、`elapsedMs` | 字符串、数值 | 运行库及自请求开始的毫秒数。 |
| `fallback` | 布尔值 | 控制器已经开始尝试回退。以 `contentReady` 和实际修订确认最终结果。 |
| `terminal` | 布尔值，可省略 | 仅在请求结束时为 `true`。 |
| `detail` | 字符串，可省略 | iOS 部分失败回执可带进一步的诊断信息。 |
| `targetId`、`isCover` | 字符串、布尔值，可省略 | 识别事件提供的目标信息。 |

<a id="prepare-results"></a>

## AR内容包准备结果

**iOS** 的进度和完成回调在主队列送达。成功时 `receipt.phase` 为 `ready`。失败从 `NSError.userInfo["reason"]` 读取。

**Android** 的 `prepareWithProgress` 在主线程交付进度和最终结果。原 `subscribe` 订阅在工作线程送达。Future 正常结束后，仍要读取 `books[bookId].state`。其中 `failed` 可带 `error`，取消后可以观察到 `missing`。点「打开 AR」前确认 `ready`。

| 字段 | 计算口径 |
| --- | --- |
| `completedBytes / totalBytes` | 当前阶段涉及的文件字节。用它表示当前任务进度。 |
| `downloadedBytes / downloadTotalBytes` | 本次网络传输。复用已验证缓存时，下载字节可以为 0。 |
| `updateError` | `ready` 可伴随非空 `updateError`。本次更新失败但回退AR内容包可用，以回执返回的 `revision` 为准。 |

[iOS 准备方法](./sdk-reference-ios.md#prepare) · [Android 准备方法](./sdk-reference-android.md#prepare) · [错误码与恢复](./sdk-error-codes.md)
