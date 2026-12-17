---
title: Unity 适配参考
description: 为 UIKit 或 Android GameActivity 接上随包 Player，或对接自有 Player。
---

本页适用于 **0.1.0-rc.2**。先按 [App 接入](https://ark-developers.ark-interact-8171.chatgpt.site/docs/app-integration/)构建完整示例，再用下方步骤把 Player 接到现有 App。每个嵌入式 Player 使用一个阅读控制器。 [阅读生命周期](./sdk-events.md#reading-events)

<a id="ios"></a>

## iOS · UIKit

从接入包中的 `SDKExampleHost.m` 开始。初始化和事件转发都在主线程完成。

1. 创建 `ARSDKUnityDriver` 时传当前 Scene 的宿主窗口。返回回调调用宿主的关闭逻辑，用当前请求 ID 关闭阅读。
2. 把 Driver 传给阅读控制器，并将 Driver 的 Unity 事件转发给控制器。整个关闭过程继续转发，收到该请求的终态后再释放宿主引用。

| 接线位置 | 对应接口 |
| --- | --- |
| 绑定宿主窗口与返回回调 | `initWithHostWindow:onClose:` |
| 转发 Unity 原始事件 | Driver 的 `onEvent` → 控制器的 `receiveUnityEvent:` |

<a id="ios-optional"></a>

### 可选的窗口与内容接线

| 要实现的功能 | 接口与条件 |
| --- | --- |
| 观察 Unity 窗口第一次呈现内容 | `onFirstPresentation`，收到 `framePresented`。 |
| 接收当前AR内容包的内容事件 | `onContentEvent`，阅读可见且会话匹配时触发。 |
| 读取 Unity 窗口 | `unityWindow`，窗口就绪前可为空。 |
| 使用自己的返回按钮 | 调用 `hideNativeCloseButton`，并让自己的按钮继续关闭当前请求。 |
| 向书内互动发送项目命令 | `sendContentCommand:`，在活跃会话内容就绪且窗口可见时发送。命令须能序列化为 JSON。 |

<a id="ios-custom-driver"></a>

### iOS 自定义 Player

有自有 Unity 窗口时，让适配器实现公开头文件 `ARSDKReadingController.h` 中的 `ARSDKPlayerDriver`。控制器在主队列控制 Player。适配器异步回传 Unity 事件，并在释放AR内容包期间保持 Unity 运行。

```objc
- (BOOL)showOrStart;
- (BOOL)sendMethod:(NSString *)method payload:(NSString *)payload;
- (void)returnToHost;
```

前两个方法分别报告能否呈现 Player、能否交付命令。打开与关闭的最终业务状态由[阅读事件](./sdk-events.md#reading-events)确认。

<details>
<summary>iOS 底层AR内容包会话接口</summary>

阅读控制器通过以下接口管理文件租约。自行接管会话生命周期时，按同一会话和租约核对回执。描述符仅在本机适配层传递。

| 接口 | 用途 |
| --- | --- |
| `acquireWithCaptureProfile:completion:` | 取得已准备AR内容包的描述符与租约。 |
| `submitSession:deliver:completion:` | 用指定会话向 Player 交付描述符。 |
| `discardUnsubmittedSession:completion:` | 在描述符尚未交付时释放会话。 |
| `acceptUnityEvent:completion:` | 匹配 Unity 会话回执并更新本地状态。 |

</details>

<a id="android"></a>

## Android · GameActivity

从项目的 `ExampleHostActivity`、`ExamplePlayerActivity` 和 `ExampleSession` 开始。在启动 Player 前注册一个 Unity 事件接收者。把收到的 JSON 转发给阅读控制器，等到阅读关闭终态后再卸下接收者。启动、关闭和界面更新在主线程完成。

- 用 `UnityPackageEvents.subscribe(Consumer<String>)` 注册，关闭返回的句柄可退订。同一时刻只允许一个接收者。
- 保留 SDK 随包的 R8 规则，使 Unity 能调用 JNI 入口。

<a id="android-custom-driver"></a>

### Android 自定义 Player

自有 Player Activity 实现 `ARSDKReadingController.PlayerDriver`。切换 Activity 时，按宿主与 Player 的整体状态同步 App 前后台。

```java
boolean showOrStart();
boolean sendMethod(String method, String payload);
void returnToHost();
```

前两个方法分别报告能否显示或启动 Player、能否交付命令。关闭流程参照[匹配请求的终态](./sdk-events.md#terminal)。

<details>
<summary>Android 底层事件与AR内容包会话接口</summary>

| 接口 | 用途 |
| --- | --- |
| `UnityPackageEvents.onSceneEvent(String)` | Unity 的 JNI 事件入口。 |
| `UnityPackageEvents.matchesLease(root, book, revision, id)` | 平台桥接核对当前租约。 |
| `BookPackageClient.acquire(captureProfile)` | 取得本机AR内容包描述符与租约。 |
| `BookPackageClient.abandon(session, lease)` | 释放尚未交付的描述符。 |
| `BookPackageClient.onUnityEvent(json)` | 匹配 Unity 会话回执并更新本地状态。 |

描述符仅在本机适配层传递。

</details>

[宿主代码示例](./sdk-host-integration.md) · [验收与排障](https://ark-developers.ark-interact-8171.chatgpt.site/docs/acceptance/)
