---
title: Android SDK API
description: 0.1.0-rc.2 Java 方法签名、Future、JSON 结构、线程与 Unity 适配。
---

**制品** `ar-distribution-sdk-0.1.0-rc.2.aar` · **包名** `com.bookboo.packages` · **平台** Android API 26+ arm64-v8a 真机

| 类型 | 用途 |
| --- | --- |
| [`BookPackageConfiguration`、`AndroidBookPackages`](#book-client-init) | 配置分发范围并创建一册书的客户端。 |
| [`BookPackageClient`](#bookpackageclient) | 准备AR内容包，订阅进度，管理客户端。 |
| [`ARSDKReadingController`](#arsdkreadingcontroller) | 管理一次 AR 阅读请求及生命周期。 |

## 从已有书架接入

若包内附 `sdk/ark.license`，请将其放入Android 主应用的 `src/main/assets/`，只保留一份。开发有测试水印，正式应用请换成单独交付的授权，按同包 README 核对实际应用标识。EasyAR 许可与读者书权分别配置。旧包按随包说明接入。

先对照实际依赖。若同包示例提供 `AndroidBookPackages.deviceIssue(context, profile)`，请在整书准备前按实际镜头规格检查设备，发现不匹配就留在书架。预检不会申请权限，也无法解决低版本宿主的构建冲突。

配套 AAR 提供 `com.bookboo.packages.ARSDKReader` 和[简化阅读示例](./sdk-reader.md)。也可保留下方分步接口。配置时把 `captureProfile` 固定为 `tablet-mirror`（前摄镜架，包括装镜架的手机）或 `phone-rear`（手机后摄）。旧构造方法省略此参数，无法提前核对宿主选定的镜头。

```java
public String prepareWithProgress(Consumer<JSONObject> progress, Consumer<JSONObject> completion);
```

- 新版 `BookPackageClient.prepareWithProgress` 返回任务 ID，进度和一次性完成通知在主线程。相同客户端的并发调用共用任务，`cancel(taskId)` 影响全部加入者。按 `taskId`、`terminal` 和 `status` 判断 `ready`、`cancelled`、`failed`。原 `subscribe` 在工作线程调用。旧包没有新方法时继续使用 `prepareTask()`。
- 各账号使用独立的匿名 `namespace`。`cacheUsage()`、`setCacheLimitBytes(long)`、`trimCache()`、`clearBookCache()` 和 `clearSoundProfile()` 返回 `CompletableFuture<JSONObject>`。AR内容包和声音模板分别清理。不要在主线程同步等待。
- 遇到 `captureMismatch`，核对渠道、镜架或手机后摄与AR内容包规格，修正后重新准备。不要修改内部缓存文件。

<a id="book-client-init"></a>

## 创建AR内容包客户端

```java
public BookPackageConfiguration(URI endpoint, String partner, String project,
    String environment, String channel, String namespace, String captureProfile, List<URI> objectOrigins,
    BookPackageConfiguration.TokenProvider tokenProvider,
    BookPackageConfiguration.AccessPolicy access);

public static BookPackageClient AndroidBookPackages.open(
    Context context, BookPackageConfiguration config, String runtime, String book)
    throws IOException;
```

| 参数 | 要求 |
| --- | --- |
| `endpoint`、`objectOrigins` | HTTPS 入口和至少一个获准对象源。非法配置会在构造时抛异常。 |
| `partner`、`project`、`environment`、`channel` | 对应分发范围与发布渠道。 |
| `namespace` | 按宿主账号或项目隔离缓存。相同缓存已被占用时，`open` 可能抛 `IOException`。 |
| `tokenProvider` | 可为空。`token(boolean refresh)` 返回读者令牌或尝试刷新，可抛 `IOException`。 |
| `access` | 必填。`allows(String bookId, boolean offline)` 判断书籍是否可读。 |

两个授权回调在工作线程调用。创建客户端时传 App Context 或以可取得 App Context 的宿主 Context。客户端使用 App 私有缓存。 [配置字段](https://ark-developers.ark-interact-8171.chatgpt.site/docs/sdk-setup/#配置字段)

## BookPackageClient

<a id="prepare"></a>

### prepareTask() 与 prepare()

```java
public BookPackageClient.Preparation prepareTask();
public CompletableFuture<String> prepare();
```

`Preparation.taskId` 用于关联和取消。`completion()` 返回 `CompletableFuture<String>`。进行中重复调用加入同一个任务。`prepare()` 直接返回该 Future。

| Future 的结果 | 宿主动作 |
| --- | --- |
| 返回 JSON，`books[bookId].state=ready` | 取 `revision`，允许发起打开。非空 `updateError` 表示使用可用的回退AR内容包。 |
| 返回 JSON，`state=failed` 或 `missing` | 读取 `error`，取消时可收到 `missing`。保留在AR内容包准备界面。 |
| 异常完成 | 处理异常，例如AR内容包客户端已关闭或当前仍持有阅读会话。 |

一次正常返回的示例：

```json
{
  "schema": 1,
  "source": "remote",
  "epoch": "example-client-instance",
  "sequence": 7,
  "books": {
    "example-book": {
      "state": "ready",
      "phase": "ready",
      "progress": 1,
      "revision": "example-revision",
      "downloadedBytes": 0,
      "updateError": "",
      "previouslyOpenedRevision": "",
      "taskId": "example-task"
    }
  }
}
```

Future 的回调可能落在工作线程。需要更新界面时显式切到主线程。

<a id="cancel"></a>

### cancel(taskId)

```java
public CompletableFuture<String> cancel(String taskId);
```

匹配时取消正在执行的准备任务并返回相同 Future。没有匹配任务时立即返回当前快照。等原任务收尾后再重试。

<a id="snapshot"></a>

### snapshot() 与 subscribe(listener)

```java
public String snapshot();
public AutoCloseable subscribe(Consumer<String> listener);
```

`snapshot()` 读取最新 JSON。`subscribe` 监听后续快照，回调在客户端工作线程，订阅本身不补发当前快照。关闭返回的句柄可退订。 [AR内容包回执与字节字段](./sdk-events.md#prepare-results)

<a id="close-client"></a>

### evict() 与 close()

```java
public CompletableFuture<Void> evict();
public void close();
```

`evict` 异步清缓存，仍持有会话时拒绝。`close()` 终止客户端并释放缓存锁。先等阅读终态，然后退订和关闭客户端。关闭后重新使用要新建客户端。

## ARSDKReadingController

<a id="reader-init"></a>

### 初始化控制器

```java
public ARSDKReadingController(String runtime, String license, PlayerDriver player,
    BooleanSupplier cameraAllowed, Consumer<JSONObject> report);
```

每个嵌入式 Player 使用一个控制器。`cameraAllowed` 查询当前系统相机权限。`report` 在主线程交付[阅读事件](./sdk-events.md#reading-events)。

<a id="open-book"></a>

### openBook(book, captureProfile)

```java
public String openBook(BookPackageClient book, String captureProfile);
```

在主线程由用户操作触发。传入准备成功的AR内容包客户端和实际采集规格。接受时返回请求 ID，立即拒绝时返回 `null` 和 `openRejected` 回执。`acquiring` 可能在方法返回前同步发出。

<a id="close-book"></a>

### close(requestId)

```java
public void close(String requestId);
```

在主线程传原打开请求 ID，未知 ID 无操作。收到匹配请求的 `terminal: true` 后再释放宿主引用。 [终态与回退](./sdk-events.md#terminal)

<a id="host-lifecycle"></a>

### 前后台和事件转发

```java
public void setHostForeground(boolean foreground);
public void receiveUnityEvent(String json);
```

用实际宿主前台状态驱动生命周期。宿主和独立 GameActivity 之间跳转时，按两者整体状态判断是否退到后台。把 Unity 原始 JSON 交给控制器处理，释放过程中继续转发。

<a id="unity-bridge"></a>

## Unity 适配

先用随项目发放的 GameActivity Player 跑通接入示例。接入已有 App 时，保留项目的 Unity 回调和 R8 规则，由阅读控制器处理 Unity 回执。 [Android 接线步骤](./sdk-unity-adapter.md#android)

有自己的 Player Activity 时，可以实现 [自定义 Player 接口](./sdk-unity-adapter.md#android-custom-driver)。

[宿主代码示例](./sdk-host-integration.md) · [错误码与恢复](./sdk-error-codes.md)
