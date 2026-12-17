---
title: iOS SDK API
description: 0.1.0-rc.2 Objective-C 方法签名、参数、回执、线程要求和异常行为。
---

**制品** `ARDistributionSDK.xcframework` · **平台** iOS 15+ arm64 真机

**公开头文件** `ARSDKReader.h`（新接入包）、`ARSDKBookClient.h`、`ARSDKReadingController.h`、`ARSDKUnityDriver.h`

| 类型 | 用途 |
| --- | --- |
| [`ARSDKBookClient`](#arsdkbookclient) | 为一册书准备文件，管理授权和缓存。 |
| [`ARSDKReadingController`](#arsdkreadingcontroller) | 管理一次完整的 AR 打开、阅读和释放。 |
| [`ARSDKUnityDriver`](#unity-bridge) | 将控制器接到 UIKit 窗口和嵌入式 Unity。 |

## 从已有书架接入

若包内附 `sdk/ark.license`，请将其放入iOS 主应用的 Copy Bundle Resources，只保留一份。开发有测试水印，正式应用请换成单独交付的授权，按同包 README 核对实际应用标识。EasyAR 许可与读者书权分别配置。旧包按随包说明接入。

先对照实际依赖。若同包示例提供 `[ARSDKUnityDriver deviceIssueForCaptureProfile:profile]`，请在整书准备前按实际镜头规格检查设备，发现不匹配就留在书架。预检不会申请权限，也无法解决低版本宿主的构建冲突。

使用随包 `ARSDKReader.h` 和[简化阅读示例](./sdk-reader.md)，或保留下方分步接口。旧包缺少该头文件时请使用同包说明。创建AR内容包客户端时传入固定的 `captureProfile`，前摄镜架用 `tablet-mirror`，手机后摄用 `phone-rear`，与打开时一致。旧初始化方法省略此参数，无法提前核对宿主选定的镜头。

- 新版 `prepareWithProgress:completion:` 返回任务 ID。相同客户端的并发请求共享任务，各调用方在主队列收到后续进度和一次完成通知。按 `taskId`、`terminal`、`status` 判断 `ready`、`cancelled` 或 `failed`，失败和取消看 `error.userInfo`。只对匹配请求生效，取消会影响全部加入者。
- 每个账号使用独立的匿名 `cacheNamespace`。查询用 `cacheUsageWithCompletion:`，预算和整理用 `setCacheLimitBytes:completion:`、`trimCacheWithCompletion:`。`clearBookCacheWithCompletion:` 和 `clearSoundProfileWithCompletion:` 分别删除内容和声音模板。等当前请求释放后再清理。
- 阅读状态以同一请求的 `contentReady` 和 `terminal` 为准。`captureMismatch` 时先核对项目配置和AR内容包规格，再重新准备。

## ARSDKBookClient

<a id="book-client-init"></a>

### 初始化客户端

```objc
- (instancetype)initWithBookID:(NSString *)bookID
                       runtime:(NSString *)runtime
                      endpoint:(NSURL *)endpoint
                 objectOrigins:(NSArray<NSURL *> *)objectOrigins
                       partner:(NSString *)partner
                       project:(NSString *)project
                   environment:(NSString *)environment
                       channel:(NSString *)channel
                captureProfile:(nullable NSString *)captureProfile
                cacheNamespace:(NSString *)cacheNamespace
                cacheDirectory:(NSURL *)cacheDirectory
                 tokenProvider:(nullable ARSDKTokenProvider)tokenProvider
                        access:(ARSDKBookAccess)access;
```

| 参数 | 要求 |
| --- | --- |
| `bookID`、`runtime` | 使用已发布AR内容包的书籍 ID 和配套 Player 的完整运行库标识。 |
| `endpoint`、`objectOrigins` | 分发 HTTPS 入口，以及允许下载的 HTTPS 对象源。 |
| `partner`、`project`、`environment`、`channel` | 分发范围和发布渠道。 |
| `cacheNamespace`、`cacheDirectory` | 按宿主账号或项目隔离的命名空间及 App 私有目录文件 URL。 |
| `tokenProvider` | 可为空。签名读者令牌由此提供，`refresh=YES` 时尝试刷新。SDK 在客户端工作队列串行调用。 |
| `access` | 必填。SDK 在工作队列调用 `access(bookID, offline)`，返回是否授权该书及对应离线策略。 |

初始化配置供后续准备复用，访问拒绝在AR内容包操作的回执中处理。 [配置字段](https://ark-developers.ark-interact-8171.chatgpt.site/docs/sdk-setup/#配置字段)

<a id="prepare"></a>

### prepareWithProgress:completion:

```objc
- (NSString *)prepareWithProgress:(nullable ARSDKBookProgress)progress
                        completion:(ARSDKBookCompletion)completion;
```

返回本次准备任务 ID。进行中重复调用会加入同一任务，每次调用的完成回调都会收到结果。进度回调可为空，完成回调必填。两个回调均在主队列送达。

- **成功**。回执含 `phase=ready`、`revision`、`runtime`、`taskId`、`bookId`、`downloadedBytes`、`elapsedMs` 和 `updateError`。非空 `updateError` 表示本次更新失败但可继续使用回执指定的AR内容包。
- **失败**。从 `NSError.userInfo[@"reason"]` 取业务原因，从 `userInfo[@"phase"]` 取阶段。 [准备字段](./sdk-events.md#prepare-results) · [错误码](./sdk-error-codes.md#download-errors)

<a id="cancel"></a>

### cancelPreparation:

```objc
- (void)cancelPreparation:(NSString *)taskID;
```

取消匹配的活动准备任务。不存在或已结束的 ID 不产生新任务。合并到这一任务的调用会收到相同完成结果。等待完成回调后再重试，SDK 可复用保留下来的已校验文件。

## ARSDKReadingController

<a id="reader-init"></a>

### 初始化控制器

```objc
- (instancetype)initWithRuntime:(NSString *)runtime
                        license:(NSString *)license
                         driver:(id<ARSDKPlayerDriver>)driver
                  cameraAllowed:(BOOL (^)(void))cameraAllowed
                         report:(ARSDKReadingState)report;
```

每个嵌入式 Player 使用一个控制器。`license` 与实际 App 标识绑定。`cameraAllowed` 应反映当前系统权限。`report` 在主队列接收[阅读事件](./sdk-events.md#reading-events)。

<a id="open-book"></a>

### openBook:captureProfile:

```objc
- (nullable NSString *)openBook:(ARSDKBookClient *)book
                 captureProfile:(NSString *)profile;
```

主队列执行。传入已准备的书、回执给定的 `tablet-mirror` 或 `phone-rear`。宿主应在前台、相机已授权，并由用户操作触发。

返回打开请求 ID。立即拒绝时返回 `nil`，并报告 `openRejected`。`acquiring` 也可能在方法返回前发送。匹配请求的 `contentReady` 表示内容已激活。 [回调顺序](./sdk-events.md#reading-events)

<a id="close-book"></a>

### close:

```objc
- (void)close:(NSString *)requestID;
```

在主队列发起关闭。未知 ID 无操作。保持控制器、Player 和AR内容包客户端引用，直到该请求收到 `terminal: true`。已提交会话的关闭未确认时，可用原 ID 重试。 [终态与回退](./sdk-events.md#terminal)

<a id="host-lifecycle"></a>

### 前后台和事件转发

```objc
- (void)setHostForeground:(BOOL)foreground;
- (void)receiveUnityEvent:(NSDictionary<NSString *, id> *)event;
```

主队列同步 App 的真实前后台状态，并为控制器异步转发 Unity 回执。后台会请求关闭活跃会话。使用 UIKit Scene 时，参照随包示例把系统短暂失活与实际退到后台分别处理。

<a id="unity-bridge"></a>

## Unity 适配

UIKit App 可以直接使用随包的 `ARSDKUnityDriver`。将它绑到当前窗口，把 Unity 事件转给阅读控制器，并把返回动作接到当前阅读请求。接好后按示例打开一册书，退出时确认收到关闭终态。 [UIKit 接线步骤](./sdk-unity-adapter.md#ios)

有自己的 Unity 宿主时，可以实现 [自定义 Player 接口](./sdk-unity-adapter.md#ios-custom-driver)。

[宿主代码示例](./sdk-host-integration.md) · [错误码与恢复](./sdk-error-codes.md)
