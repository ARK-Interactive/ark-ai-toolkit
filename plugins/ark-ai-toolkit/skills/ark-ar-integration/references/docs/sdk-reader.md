---
title: 从书架接入 ARSDKReader
---

本页适用于同时含 `ARSDKReader` 和本说明的交付包。先按配套的接入指南装好 SDK、Player 和宿主驱动。每个播放器保留一个 Reader 和一个事件订阅。首次阅读会先下载并校验整本书，完成后再打开。已缓存的有效文件可复用。离线阅读还需宿主书权允许。

若接入包附带 `sdk/ark.license`，示例会自动复制。已有 App 请把它放到 iOS 主应用资源根目录或 Android 的 `src/main/assets/`。开发时显示 `ARK TEST` 与交付短号。正式文件由 ARK 单独提供，先按接入包 README 离线核对最终应用标识，再替换同名文件。只保留一份，禁止手工编辑。正式授权与下载权限、EasyAR 许可、读者书权和数据上报分别管理。旧包按随包说明使用。

## 从分步示例迁移

1. 对照交付清单确认 SDK、Player、运行库和AR内容包来自匹配的构建。保留原工程供回退，在新目录运行同包示例。构建和制品完全相同，仅发布状态变化时无需重接。
2. 登录后用当前账号的稳定匿名命名空间、短期凭据和书权策略创建客户端。传入实际镜头规格。示例里的 `standalone-test` 和静态令牌只供单账号联调。
3. 等待旧操作结束，取消旧订阅。用原驱动、相机检查和回调创建 Reader，仅向它转发 Unity 事件和前后台状态。原 `prepareWithProgress`、`openBook`、取消或关闭分别替换为 `prepare`、`openPrepared`、`stop`。已有业务流程可直接用 `read`。底层控制器由 Reader 管理。
4. 用返回的 `requestId` 过滤回调，再按 `action` 和 `terminal` 更新界面。换号先冻结旧账号访问、撤权并等待原操作结束。新账号重新创建客户端。拒绝相机后留在书架，允许后由用户重试。测试时依次验证退出、换号、旧回调、撤权和重新授权。

## 书架上的操作

| 用户操作 | 宿主调用 | 需要等待的结果 |
| --- | --- | --- |
| 点阅读 | `read(book)` | 获取授权、准备AR内容包，进入 `contentReady` 后再展示可阅读状态 |
| 只下载 | `prepare(book)` | `ready` 且 `terminal=true`，不会启动相机 |
| 点已下载的书 | `openPrepared(book)` | 重新核对书权、采集规格、缓存和相机条件，再打开。没有可用内容时先准备 |
| 取消下载或退出阅读 | `stop(requestId)` | 只影响该请求。`closeFailed` 时保留事件通道，使用原编号重试 |
| 退出登录、换号或失去书权 | 停用旧的凭据与授权策略，再对原客户端调用 `revokeAccess(book)` | 等原请求的 `terminal=true` 再切换。没有活动请求时可直接切换 |

每个账号、书籍和渠道使用各自的AR内容包客户端。令牌和是否允许离线由宿主提供。两端创建客户端时都要指定实际 `captureProfile`。安装镜架用 `tablet-mirror`，手机后摄用 `phone-rear`。运行库取同包的 `compatibility.json`。

保留同一个 reader，按整个应用生命周期转发前后台。不要因切到播放器界面而报后台。准备期间进后台会取消，阅读期间会退出。回到前台后由用户重新点阅读。相机、麦克风、音频焦点和应用导航仍由宿主管理，参见[权限说明](./sdk-permissions.md)。

## iOS

创建 `ARSDKUnityDriver` 时让关闭按钮调用 `back`，将驱动的 `onEvent` 连接到 `receiveUnityEvent:`。宿主长期持有书架对象。回调引用宿主时使用弱引用，避免循环持有。

```objc
#import "ARSDKReader.h"

@interface ShelfActions : NSObject
@property(nonatomic, strong) ARSDKReader *reader;
@end

@implementation ShelfActions
- (instancetype)initWithRuntime:(NSString *)runtime license:(NSString *)license
                         player:(id<ARSDKPlayerDriver>)player camera:(BOOL (^)(void))camera
                         report:(ARSDKReadingState)report {
    if ((self = [super init])) {
        _reader = [[ARSDKReader alloc] initWithRuntime:runtime license:license
            driver:player cameraAllowed:camera report:report];
    }
    return self;
}
- (void)foreground:(BOOL)active { [_reader setHostForeground:active]; }
- (void)receiveUnityEvent:(NSDictionary *)event { [_reader receiveUnityEvent:event]; }
- (NSString *)tap:(ARSDKBookClient *)book { return [_reader read:book]; }
- (void)back {
    NSString *request = _reader.activeRequestID;
    if (request) [_reader stop:request];
}
- (void)revoke:(ARSDKBookClient *)oldBook { [_reader revokeAccess:oldBook]; }
@end
```

## Android

宿主实现 `PlayerDriver`，示例驱动在 `ExampleSession.java`。使用与播放器同生命周期的对象。只有在请求已经终止且确实销毁播放器时才释放订阅。正常关书后继续保留它。

```java
import com.bookboo.packages.ARSDKReader;
import com.bookboo.packages.ARSDKReadingController;
import com.bookboo.packages.BookPackageClient;
import com.bookboo.packages.UnityPackageEvents;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import org.json.JSONObject;

final class ShelfActions {
    final ARSDKReader reader;
    private final AutoCloseable subscription;

    ShelfActions(String runtime, String license, ARSDKReadingController.PlayerDriver player,
                 BooleanSupplier camera, Consumer<JSONObject> report) {
        reader = new ARSDKReader(runtime, license, player, camera, report);
        subscription = UnityPackageEvents.subscribe(reader::receiveUnityEvent);
    }
    void foreground(boolean active) { reader.setHostForeground(active); }
    String tap(BookPackageClient book) { return reader.read(book); }
    void back() {
        String request = reader.activeRequestId();
        if (request != null) reader.stop(request);
    }
    void revoke(BookPackageClient oldBook) { reader.revokeAccess(oldBook); }
    void playerDestroyed() throws Exception {
        if (reader.activeRequestId() != null) throw new IllegalStateException("Wait for terminal");
        subscription.close();
    }
}
```

## 怎样判断一次请求已经结束

1. 在主线程发起请求，保存返回的 `requestId`。第一条事件在发起方法返回后送到主线程。同一本客户端、同一操作的重复点击返回原编号，其他阅读或准备请求在忙时返回 `nil` 或 `null`，不会覆盖当前请求。
2. 按 `requestId` 和 `action` 处理事件。两次登录可能读同一本书，仅按 `bookId` 无法区分。`read` 的 `ready` 只表示AR内容包就绪，`contentReady` 后仍要保留会话。阅读开始前检查宿主授权，自动回退可能更换 `sessionId` 与 `revision`。
3. `reason` 说明原因。只有同一请求的 `terminal=true` 表示这次操作结束。取消和撤权后仍要等终态。不要在 `closing`、`closeFailed` 或非终态的 `failed` 上解锁下一本书。重复的旧停止请求会被忽略。
4. 使用 `cacheUsage` 查询，`trimCache` 保留可用与回退版本。`clearBookCache` 与 `clearSoundProfile` 分别删除AR内容包、声音模板，请按用户选择调用。设置上限用 iOS `setCacheLimitBytes:forBook:` 或 Android `setCacheLimitBytes(book, bytes)`。其他缓存方法均传该书的客户端。每个操作独立返回请求编号，成功时读 `cache.contentBytes` 和 `cache.soundProfileBytes`。修改使用中的书会返回 `inUse`。
5. `revokeAccess` 处理当前请求。后续能否阅读仍依据宿主提供的访问策略。不要让旧客户端从全局变量读取新用户令牌，也不要在用户退出后保留仍有效的离线授权。

## 错误与恢复

以下约定适用于带本说明的 SDK。保留已有的 `phase` 和 `reason`，处理分支请读 `error.code`。例如旧的 `cameraOrForeground` 可以分别得到 `cameraDenied` 或 `background`。iOS 的旧 `unauthorized` 也可能是宿主拒绝阅读，查看新字段可与服务返回的 401 区分。

```json
{"phase":"microphoneDenied","terminal":false,"reason":"microphoneDenied","error":{"stage":"enrollment","code":"microphoneDenied","retryable":true,"recovery":"allowMicrophone"}}
```

- `stage` 表示问题发生在哪一步，`recovery` 是可翻译为本地提示的操作标识。未知代码走通用提示。日志只记录阶段、代码和耗时，避免输出完整事件、书名、音频、目录、授权值、下载链接、账号或内部会话标识。
- 双端示例分别在 `RecoveryHint` 和 `recoveryHint` 中提供默认提示。宿主可以替换文字和展示方式。阅读中收到 `interactionUnavailable` 时，短暂提示后保留原请求，继续扫其他页面。此事件限于当前会话的可选互动命令（`interaction.` 加动作名）返回不支持。整书运行库不匹配、资源损坏或书权失效仍按各自的错误处理。
- `retryable=true` 表示按提示处理后可以重试。不要循环重发。普通请求等终态再发起新请求，关闭失败在原请求上再次 `stop`，录音重试直接在录入页完成。`false` 表示需要先更新配置、内容或授权，或由宿主排查。正常取消不带 `error`。
- 高层接口直接取事件的 `error`。使用底层接口时，准备失败在 iOS 的 `NSError.userInfo`、Android 的 `prepareWithProgress` 完成回执里取同名字段。两端阅读控制器也在回执中提供该字段。准备成功时，若本次更新失败但允许使用已有AR内容包，`ready` 带 `updateError` 和同结构的 `updateFailure`，仍可打开所选版本。旧的快照订阅字段保持原义。
- 首次声音录入可能持续较久。收到 `enrollmentWaiting` 时，保持本次请求并展示录入与退出入口。拒绝录音、麦克风不可用或保存失败都是非终态，不会自动改用旧AR内容包。允许权限后可在录入页重试，也可退出并等到终态后重新打开。录入完成为 `enrollmentFinished`，随后仍要等 `contentReady` 和实际书籍画面。请勿把录音画面算作书籍首帧。系统权限弹窗导致短暂失焦时，按真正进入后台的生命周期通知处理。

| 错误码 | 阶段 | 可重试 | 恢复操作 | 处理建议 |
| --- | --- | --- | --- | --- |
| `interactionUnavailable` | `interaction` | 否 | `continueReading` | 此互动需要更新版本。保持阅读，允许读者继续扫其他页面。 |
| `background` | `lifecycle` | 是 | `resume` | 回到前台，由用户重新打开。 |
| `cameraDenied` | `permission` | 是 | `allowCamera` | 检查系统相机权限，获准后再打开。 |
| `microphoneDenied` | `enrollment` | 是 | `allowMicrophone` | 允许录音后在录入页重试，或先退出。 |
| `microphoneUnavailable` | `enrollment` | 是 | `checkMicrophone` | 检查录音设备是否可用、是否被占用，再试或退出。 |
| `enrollmentSaveFailed` | `enrollment` | 是 | `checkStorage` | 检查存储可用性，在录入页重试或退出。 |
| `unauthorized` | `access` | 否 | `refreshLogin` | 检查登录和访问令牌，恢复授权后重新准备。 |
| `forbidden` | `access` | 否 | `checkAccess` | 检查当前账号、书籍权益和在线授权，不尝试绕过限制。 |
| `transport` | `download` | 是 | `checkNetwork` | 检查网络后重试准备。 |
| `expiredObjectURL` | `download` | 是 | `refreshDownload` | 重新准备以申请新下载地址。 |
| `diskFull` | `storage` | 是 | `freeSpace` | 释放设备空间后重试。 |
| `cacheLimit` | `storage` | 是 | `reviewCacheLimit` | 核对书籍缓存预算和保留版本，调整后重试。 |
| `io` | `storage` | 是 | `checkStorage` | 检查私有目录和读写条件后重试。 |
| `invalidConfiguration` | `configuration` | 否 | `checkConfiguration` | 核对运行时、渠道、缓存与相机配置。 |
| `captureMismatch` | `validation` | 否 | `matchCameraProfile` | 核对镜像夹或后摄规格及分发渠道。 |
| `incompatible` | `validation` | 否 | `matchRuntime` | 核对平台、书籍、运行时及资源版本。 |
| `invalidCatalog` | `validation` | 否 | `checkRelease` | 核对分发元数据、来源和发布清单。 |
| `integrity` | `validation` | 否 | `checkRelease` | 核对AR内容包完整性和可信来源，排查后重新准备。 |
| `unavailable` | `download` | 否 | `checkRelease` | 检查渠道中是否有匹配的发布版本。 |
| `notPrepared` | `opening` | 是 | `prepareBook` | 先准备可用的AR内容包，再打开。 |
| `inUse` | `request` | 是 | `waitForRelease` | 等待上一操作终态。 |
| `staleSession` | `request` | 否 | `checkSession` | 丢弃过期请求，核对当前会话。 |
| `arkAccessMissing` | `player` | 否 | `checkArkAccess` | 检查最终 App 内是否包含 ark.license。 |
| `arkAccessInvalid` | `player` | 否 | `checkArkAccess` | 使用 ARK 提供的文件原件，核对签名和同批 Player。 |
| `arkAccessMismatch` | `player` | 否 | `checkArkAccess` | 核对平台、开发包运行库或正式应用标识。 |
| `easyarLicenseRequired` | `player` | 否 | `checkLicense` | 配置当前 App 的引擎授权。 |
| `easyarLicenseRejected` | `player` | 否 | `checkLicense` | 核对授权和 App 标识。 |
| `easyarDispatchFailed` | `player` | 是 | `checkPlayer` | 检查引擎消息通道后再打开。 |
| `unityStartFailed` | `player` | 是 | `checkPlayer` | 检查播放器初始化和宿主窗口。 |
| `unityStartTimeout` | `player` | 是 | `checkPlayer` | 检查播放器启动与授权回调。 |
| `openDispatchFailed` | `opening` | 是 | `checkPlayer` | 检查打开命令是否送达。 |
| `loadTimeout` | `opening` | 是 | `retryOpen` | 等待读取会话释放，再重新打开。 |
| `loadFailed` | `opening` | 否 | `checkRelease` | 等待自动回退或释放，核对AR内容包与播放器。 |
| `closeDispatchFailed` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `unityCloseFailed` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `unityCloseTimeout` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `releaseFailed` | `release` | 是 | `retryClose` | 用原请求 ID 重试释放未提交的会话。 |
| `unknown` | `request` | 否 | `contactSupport` | 保留脱敏信息并联系技术支持。 |

## 按授权采集事件

仅适用于包含 `ARSDKAnalytics` 的 SDK。阅读无需该组件。每个实例绑定当前账号的图书客户端、该端AR内容包修订摘要和经过核对的内容目录。请使用随AR内容包核对的识别目标到页面、活动到页面两份映射。无法确定活动时不要把识别结果当成播放或完成。

- 项目约定决定技术和内容两个用途能否开启，默认不收集。宿主确认本次授权后分别开启，未确认保持关闭。变更授权应立即传入完整状态。退出账号、换项目、换书或换修订时解除绑定，取消旧在途发送并清理旧副本。下一次打开时使用新实例。撤回时不影响读者书权和永久应用授权。
- 在 Reader 主线程配置和取批。内部候选仅暂存于内存，不主动联网。每用途缓存最多 256 条，满时丢弃新样本并计数。取批时清理已满 24 小时的样本，最多返回 32 条。未确认的事件保留相同编号。仅在接收端确认后按用途及事件编号确认。不要在读书回调内写文件、发送或等待回复。
- 技术事件从准备、加载、首帧、失败和退出等状态产生。可用 `configureMeasurements` 设置实际 SDK 构建号、性能档和系统主版本，启用初始化、首次识别和跟踪恢复计时。帧窗口和内存压力用 `frameWindow` 与 `memoryPressure` 明确提供。内容事件从匹配的 contentReady 开始，退后台按 Reader 实际关闭行为结束。只有内容脚本明确发出的信号才会计入活动。每条事件只使用随机事件编号，不含账号、请求号、会话号、识别图名称、地址或图像。

| 操作 | iOS | Android |
| --- | --- | --- |
| 创建 | `[[ARSDKAnalytics alloc] initWithClient:book revision:revision pages:pages activities:parents health:allowHealth content:allowContent]` | `new ARSDKAnalytics(book, revision, pages, parents, allowHealth, allowContent)` |
| 绑定 | `reader.analytics = metrics` | `reader.setAnalytics(metrics)` |
| 授权变化 | `[metrics setHealthConsent:health content:content]` | `metrics.setConsent(health, content)` |
| 取批 | `[metrics pending:@"content"]` | `metrics.pending("content")` |
| 确认一条 | `[metrics acknowledge:@"content" eventID:eventID]` | `metrics.acknowledge("content", eventID)` |
| 解除绑定 | `reader.analytics = nil` | `reader.setAnalytics(null)` |

目录格式不合法时 iOS 初始化返回 nil，Android 抛出 IllegalArgumentException。技术接入应独立处理配置错误并继续正常阅读。不要让采集初始化失败阻止调用 Reader。
