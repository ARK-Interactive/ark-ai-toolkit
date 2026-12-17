---
title: 宿主代码示例
description: 在现有 App 中接入AR内容包准备、AR 阅读请求、关闭和终态处理。
---

适用 **0.1.0-rc.2**。如果还没有可运行的 App，先从 [App 接入](https://ark-developers.ark-interact-8171.chatgpt.site/docs/app-integration/)构建随包的完整宿主。这里的代码演示如何给已有账号、书架和导航的 App 接线。

已带 `ARSDKReader` 的 SDK 可以直接[从书架发起阅读](./sdk-reader.md)。下方 ReadingHooks 演示分步接入。保留一种方式即可，同一播放器不能同时绑定两个控制器。

| 层 | 从哪里开始 |
| --- | --- |
| iOS | 将 <a href="../examples/ios/ReadingHooks.h" download>ReadingHooks.h</a> 和 <a href="../examples/ios/ReadingHooks.m" download>ReadingHooks.m</a> 放在同一目录，把 .m 加入 UIKit 测试 target。在书架实现文件中写入 `#import "ReadingHooks.h"`。用同批 SDK、Player 和私有配置运行。 |
| Android | 把 <a href="../examples/android/ReadingHooks.java" download>ReadingHooks.java</a> 放到应用模块的 `src/main/java/com/example/arkreader/`，在书架类中写入 `import com.example.arkreader.ReadingHooks;`。用同批 AAR 和 Unity GameActivity 导出构建。 |

如果使用自己的 Java 包名，请同步修改文件首行的 `package`、目录和调用处的 `import`。若旧版离线示例没有 `package` 声明，请补上声明。旧版 iOS 示例只有 .m 时，将文件开头的导入和 `@interface ReadingHooks` 至对应 `@end` 移到 ReadingHooks.h，在 .m 和调用处引用头文件。避免把 .m 同时导入和加入编译列表。

## 接到你的 App

1. 按平台参考创建一册书的客户端，并为同一个嵌入式 Player 创建一个阅读控制器。先把控制器的 `report` 接到 `onReadingEvent`，并把 Unity 回执传给控制器。
2. 将「准备AR内容包」绑定到示例的 `prepare`。保留任务 ID 供用户取消。取消后等同一个任务的完成回执再重试。在准备回调切回主线程后，按 `ready` 更新按钮。当前示例可用 iOS 的 `bookReady` 或 Android 的 `isBookReady()` 查询状态。
3. App 在前台、相机已获授权且用户确认后，调用示例的 `open`。传版本回执中的 `captureProfile`。用同一请求的 `contentReady` 显示内容已就绪。
4. 把用户的返回动作接到 `close`。示例按 `terminal` 清空请求 ID。等待终态期间保留 Player、回调和AR内容包客户端。

### 前后台、权限与线程

- UIKit 宿主按实际 Scene 生命周期调用 `setHostForeground:`。Android 有独立 Player Activity 时，以宿主与 Player 的整体前台状态为准。Activity 间跳转不代表 App 已进入后台。
- 控制器和示例的 UI 入口在主线程。Android 准备回执使用 Future，示例将结果切回主线程。
- Apps 负责申请系统相机权限，`cameraAllowed` 应返回当下状态。EasyAR License 对应实际测试 App 标识。

每个示例实例只配合一册书和一个AR内容包客户端。换书时先等上一次准备结束、阅读关闭，再切换到对应实例。进度 UI、后台调度、权限提示及用户退出登录由宿主实现。完整工程源代码随各平台接入包提供。

[iOS 方法](./sdk-reference-ios.md) · [Android 方法](./sdk-reference-android.md) · [生命周期和事件](./sdk-events.md) · [错误码与恢复](./sdk-error-codes.md)
