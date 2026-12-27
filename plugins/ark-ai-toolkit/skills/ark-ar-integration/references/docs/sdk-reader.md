---
title: 从已有书架打开一本 AR 书
---

本页适用于同时含 `ARSDKReader` 和本说明的交付包。先按配套的接入指南装好 SDK、Player 和宿主驱动。每个播放器保留一个 Reader 和一个事件订阅。首次阅读会先下载并校验整本书，完成后再打开。已缓存的有效文件可复用。离线阅读还需宿主书权允许。

通用 SDK 默认显示 `ARK TEST` 水印，开发无需授权文件。正式发布前按平台核对应用标识，将正式 `ark.license` 放入 iOS 主应用资源根目录或 Android 的 `src/main/assets/`。正式授权、AR 识别授权、读者书权和数据上报分别管理。已交付的旧版按随包说明使用。

## 开发联调

还没部署分发服务，想在自己的 App 里试读？在 ARK Developer「联调 Key」复制 Key。无需登记应用。同一账号的 iOS 和 Android 测试应用共用一个 Key。已接入自部署服务可跳过本节。

想先运行随包示例？若该包的接入说明支持实书联调，使用 `{"mode":"trial"}` 作为私有配置，启动后输入 Key。手机和平板均使用前摄镜架，按随书说明装好即可。已有 App 可直接按以下步骤接入。

1. **查书单**。用 Key 创建并保留 `ARSDKTrial`。iOS 调用 `[[ARSDKTrial alloc] initWithTrialKey:key]` 和 `listBooks:`，Android 调用 `new ARSDKTrial(key)` 和 `listBooks()`。示例优先显示书名 `title`，同名时附上图书 ID，缺少书名时直接显示 ID。较长的 ID 只显示末 6 位，末 6 位重复时显示完整 ID。选书始终传完整的 `book` 原值。书单版本 `version` 仅用于核对，下载回执中的 `revision` 对应实际下载的内容。
2. **选书**。`ark-orbit` 只用 `prepareExample` 校验示例图案，不启动相机。本账号已发布的图书会自动出现。找不到时，请在「AR 内容包」核对版本，在「联调 Key」核对账号状态。实书需要支持 `bookClient` 的配套 SDK 和 Player。
3. **点阅读**。将 `ARSDKTrial` 作为 `ARSDKBookSource` 传给下方的 `resolveBook`，传入选中项的 `book`。成功后在主线程把返回的客户端传给 `tap`，保存请求 ID。Reader 自动下载并打开。只下载可改用 `prepare`。宿主仍需处理相机权限和 AR 识别授权。

**找不到书时**，先看书单请求是否成功。请求失败先查网络和联调状态。成功但列表为空时，核对当前账号的已发布版本是否适配前摄镜架。

**尚未开通书页识别时**，可先选择「仅下载」。要识别书页，请把实际应用标识（iOS 的 Bundle ID 或 Android 的 applicationId）交给 ARK 技术支持。收到配置后在本地更新，重新构建、签名并安装。不要把配置值发给编程助手。

查书单不计时。首次成功取得阅读凭据后 90 天有效。「仅下载」也可能开始计时。联调每次开书都要联网，已校验的文件可复用。版本变化时，等旧请求结束，刷新书单再创建客户端。遇到 `accessDenied` 时核对账号、Key 和联调状态。Key 仅在开发构建中注入，勿提交或随正式 App 发布。重置后所有测试应用都要更新 Key 并重建实例。

## 从开发联调切换到自部署

以下接口适用于提供 `ARSDKBookSource` 的 SDK。书架按 Book ID 调用 `resolveBook`，再把客户端交给同一个 Reader。下载进度、更新、打开、退出和中断恢复共用原有调用。书架数据由宿主提供，联调时可用 `listBooks` 获取测试目录。自部署时沿用自己的书目和购买记录。

| 配置位置 | 开发联调 | 自部署 |
|---|---|---|
| 两端图书来源 | `ARSDKTrial`，在示例中输入联调 Key | `ARSDKSelfHosted`，使用已有 App 登录会话 |
| 选书 | 读取联调书单 | 直接传入自有书架映射的 Book ID |
| 授权 | 联调时联网 | SDK 按当前账号和书自动领票，本地复开另查离线书权 |

### 首次打开自部署图书

1. 请运维交给你检查通过的完整阅读地址 `readerURL`，例如 `https://api.example.com/ark/v1/sample/library/production`。保留 `/v1/` 后的三段路径，不加 `/books`。如果只收到网关前缀，请运维运行 `./ark check --url https://api.example.com/ark`，用实际网关前缀替换示例值。旧版可按 `./ark guide` 的 SDK 阅读地址替换域名和前缀。
2. 在已有业务后端提供一个 HTTPS 接口。SDK 向 `ticketURL` 发送 POST，正文只有 `{"bookId":"图书ID"}`，使用当前 App 的 Bearer 登录令牌。后端从登录会话取得稳定的匿名读者 ID，核对书权后按分发服务手册向内网领票。渠道要和 App 一致。成功返回 HTTP 200 和原样的 `ticket`、`expiresIn`，响应禁止缓存。业务登录过期返回 401，无书权返回 403。服务端凭据配置异常由后端排查，勿转成用户登录失效。
3. 业务 App 用下方 `selfHosted` 创建一个图书来源。登录回调按传入的匿名读者 ID 取本人的登录令牌，已退出或账号不符时返回空值。书权回调从本地读取当前授权，两者都在后台线程执行。将来源交给与联调相同的 `resolveBook`，成功后调用 `tap`。SDK 只在联网读取时领票。每本书使用自己的客户端，同一账号和书复用已创建的客户端。
4. 首次下载前可点“仅下载”，无需申请相机权限。点“开始阅读”会检查相机权限、下载或复用内容并打开。实物识别须具备对应应用许可。切换测试与生产服务器时使用各自的地址、渠道和匹配的配置，书架上的调用保持一致。

**只运行随包示例时**，使用自己的私有 JSON 代替旧版静态配置。示例只支持测试账号在线阅读。把下面的示例值换成已发布图书和同一账号的真实值。运行后输入业务系统签发的临时测试登录令牌，不带 Bearer 前缀。示例不保存该令牌，退出测试账号后可重新输入。正式 App 复用自己的登录态，读者无需输入任何令牌。

```json
{
  "mode": "selfHosted",
  "readerURL": "https://api.example.com/ark/v1/sample/library/production",
  "ticketURL": "https://api.example.com/books/reading-session",
  "objectOrigins": ["https://books.example.com"],
  "readerId": "reader-a",
  "bookId": "bk-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "channel": "stable"
}
```

**遇到访问失败时**，阅读入口返回 401，SDK 会重新领票并重试一次。业务接口拒绝登录时才提示恢复登录。无权访问会停止读取，不能回退到本地缓存。若更新中途切换了发布版本，SDK 重新查一次版本。通行证最长有效 10 分钟，不会每 10 分钟要求用户登录。退款后业务后端停止签发新通行证，宿主应立即停止旧会话并更新书权。已签下载地址和有效离线授权独立生效。

**换号或退出时**，先调用图书来源的 `invalidate`，撤销宿主书权，再按下文停止活动客户端。缓存命名空间使用后端领票时使用的同一匿名读者 ID。每位读者独立，避免包含手机号、令牌等敏感信息。不要将联调 Key、服务端调用凭据或安装信息填入登录框。已有的 iOS `ARSDKDistribution` 和 Android `ARSDKBookSource.distribution(config)` 保留给旧接入。旧 SDK 没有自动领票接口，升级时同步替换示例和 SDK。

在主线程切换账号或环境。先调用示例中的 `cancelSelection` 停止接收旧选书结果，令旧书权回调拒绝访问，对活动客户端调用 `revokeAccess` 并等待终止回调。释放旧客户端和连接对象，Android 调用 `close()`。用新配置创建来源后再选书。已发出的异步选书请求可能稍后返回，下面用序号丢弃过期结果。切换不需要重新创建播放器。

## 从分步示例迁移

1. 对照交付清单确认 SDK、Player、运行库和AR内容包来自匹配的构建。保留原工程供回退，在新目录运行同包示例。构建和制品完全相同，仅发布状态变化时无需重接。
2. 使用 `bookClient` 返回的客户端。旧版示例的 `standalone-test` 和静态令牌只供单账号测试。新接入按上文使用自动领票。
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

每个账号、书籍和渠道使用各自的AR内容包客户端。自部署时由宿主提供业务登录态并决定是否允许离线。下方示例已设置好前摄镜架，手机和平板使用同一份代码。运行库取同包的 `compatibility.json`。

保留同一个 reader，按整个应用生命周期转发前后台。不要因切到播放器界面而报后台。准备期间进后台会取消，阅读期间会退出。回到前台后由用户重新点阅读。相机、麦克风、音频焦点和应用导航仍由宿主管理，参见[权限说明](./sdk-permissions.md)。

## iOS

仅用联调或 SDK 缺少 `ARSDKSelfHosted` 时，省略下方 `selfHosted:cache:login:access:` 方法。自部署时请替换示例地址、渠道和下载源。

创建 `ARSDKUnityDriver` 时让关闭按钮调用 `back`，将驱动的 `onEvent` 连接到 `receiveUnityEvent:`。宿主长期持有书架对象。回调引用宿主时使用弱引用，避免循环持有。

```objc
#import "ARSDKReader.h"

@interface ShelfActions : NSObject
@property(nonatomic, strong) ARSDKReader *reader;
@property(nonatomic, copy) NSString *runtime;
@property(nonatomic) NSUInteger selection;
@end

@implementation ShelfActions
- (instancetype)initWithRuntime:(NSString *)runtime license:(NSString *)license
                         player:(id<ARSDKPlayerDriver>)player camera:(BOOL (^)(void))camera
                         report:(ARSDKReadingState)report {
    if ((self = [super init])) {
        _runtime = [runtime copy];
        _reader = [[ARSDKReader alloc] initWithRuntime:runtime license:license
            driver:player cameraAllowed:camera report:report];
    }
    return self;
}
- (ARSDKSelfHosted *)selfHosted:(NSString *)readerID cache:(NSURL *)cache
                          login:(NSString *(^)(NSString *))login access:(ARSDKBookAccess)access {
    return [[ARSDKSelfHosted alloc]
        initWithReaderURL:[NSURL URLWithString:@"https://api.example.com/ark/v1/sample/library/production"]
        objectOrigins:@[[NSURL URLWithString:@"https://books.example.com"]]
        channel:@"stable" captureProfile:@"tablet-mirror" readerID:readerID cacheDirectory:cache
        ticketURL:[NSURL URLWithString:@"https://api.example.com/books/reading-session"]
        loginToken:login access:access];
}
- (void)cancelSelection { ++_selection; }
- (void)resolveBook:(NSString *)bookID source:(id<ARSDKBookSource>)source
         completion:(void (^)(ARSDKBookClient *, NSError *))done {
    NSUInteger current = ++_selection;
    [source bookClient:bookID runtime:_runtime captureProfile:@"tablet-mirror" completion:^(ARSDKBookClient *book, NSError *error) {
        if (current == self.selection) done(book, error);
    }];
}
- (void)foreground:(BOOL)active { [_reader setHostForeground:active]; }
- (void)receiveUnityEvent:(NSDictionary *)event { [_reader receiveUnityEvent:event]; }
- (NSString *)tap:(ARSDKBookClient *)book { return [_reader read:book]; }
- (void)back {
    [self cancelSelection];
    NSString *request = _reader.activeRequestID;
    if (request) [_reader stop:request];
}
- (void)revoke:(ARSDKBookClient *)oldBook { [_reader revokeAccess:oldBook]; }
@end
```

## Android

仅用联调或 SDK 缺少 `ARSDKSelfHosted` 时，省略下方 `selfHosted` 方法和它用到的导入。自部署时请替换示例地址、渠道和下载源。

宿主实现 `PlayerDriver`，示例驱动在 `ExampleSession.java`。使用与播放器同生命周期的对象。只有在请求已经终止且确实销毁播放器时才释放订阅。正常关书后继续保留它。

```java
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import com.bookboo.packages.ARSDKBookSource;
import com.bookboo.packages.ARSDKSelfHosted;
import com.bookboo.packages.BookPackageConfiguration;
import java.net.URI;
import java.util.Collections;
import com.bookboo.packages.ARSDKReader;
import com.bookboo.packages.ARSDKReadingController;
import com.bookboo.packages.BookPackageClient;
import com.bookboo.packages.UnityPackageEvents;
import java.util.function.BiConsumer;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import org.json.JSONObject;

final class ShelfActions {
    final ARSDKReader reader;
    private final String runtime;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final AutoCloseable subscription;

    ShelfActions(String runtime, String license, ARSDKReadingController.PlayerDriver player,
                 BooleanSupplier camera, Consumer<JSONObject> report) {
        this.runtime = runtime;
        reader = new ARSDKReader(runtime, license, player, camera, report);
        subscription = UnityPackageEvents.subscribe(reader::receiveUnityEvent);
    }
    private long selection;
    ARSDKSelfHosted selfHosted(String readerId, ARSDKSelfHosted.LoginToken login,
                               BookPackageConfiguration.AccessPolicy access) {
        return new ARSDKSelfHosted(URI.create("https://api.example.com/ark/v1/sample/library/production"),
            Collections.singletonList(URI.create("https://books.example.com")), "stable", "tablet-mirror", readerId,
            URI.create("https://api.example.com/books/reading-session"), login, access);
    }
    void cancelSelection() { ++selection; }
    void resolveBook(Context context, ARSDKBookSource source, String bookId,
                     BiConsumer<BookPackageClient, Throwable> done) {
        long current = ++selection;
        source.bookClient(context.getApplicationContext(), bookId, runtime, "tablet-mirror")
              .whenComplete((client, error) -> main.post(() -> {
                  if (current == selection) done.accept(client, error);
                  else if (client != null) client.close();
              }));
    }
    void foreground(boolean active) { reader.setHostForeground(active); }
    String tap(BookPackageClient book) { return reader.read(book); }
    void back() {
        cancelSelection();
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

首次打开图书时，如果正在等待声音校准或处理麦克风、保存提示，退出后可以重新准备同一版本。已校验的缓存会复用，未保存的校准可能需要重做。收到 `contentReady` 前，请勿把等待校准当作开书成功。实际加载失败仍按 `loadFailed` 处理，请保留缓存和失败记录。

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
| `captureMismatch` | `validation` | 否 | `matchCameraProfile` | 核对所选图书、发布版本和渠道。 |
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
| `easyarLicenseRequired` | `player` | 否 | `checkLicense` | 请将应用标识发给 ARK 技术支持，获取 AR 识别配置。 |
| `easyarLicenseRejected` | `player` | 否 | `checkLicense` | 核对 AR 识别配置与最终应用标识，更新后重新构建。 |
| `easyarDispatchFailed` | `player` | 是 | `checkPlayer` | 检查引擎消息通道后再打开。 |
| `unityStartFailed` | `player` | 是 | `checkPlayer` | 检查播放器初始化和宿主窗口。 |
| `unityStartTimeout` | `player` | 是 | `checkPlayer` | 检查播放器启动与授权回调。 |
| `openDispatchFailed` | `opening` | 是 | `checkPlayer` | 检查打开命令是否送达。 |
| `loadTimeout` | `opening` | 是 | `retryOpen` | 等待读取会话释放，再重新打开。 |
| `restartRequired` | `opening` | 否 | `restartApp` | 新脚本已下载，请完全退出 App 后重新打开。无需清除缓存或立即重试。 |
| `loadFailed` | `opening` | 否 | `checkRelease` | 等待自动回退或释放，核对AR内容包与播放器。 |
| `closeDispatchFailed` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `unityCloseFailed` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `unityCloseTimeout` | `release` | 是 | `retryClose` | 用原请求 ID 再次停止。 |
| `releaseFailed` | `release` | 是 | `retryClose` | 用原请求 ID 重试释放未提交的会话。 |
| `unknown` | `request` | 否 | `contactSupport` | 保留脱敏信息并联系技术支持。 |

## 按授权采集事件

仅适用于包含 `ARSDKAnalytics` 的 SDK。阅读无需该组件。每个实例绑定当前账号的图书客户端、该端AR内容包修订摘要和经过核对的内容目录。识别页可按下文自动匹配。自定义页面和活动使用已核对的映射。无法确定活动时不要把识别结果当成播放或完成。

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

### 怎样确认采集已接通

只想试读时，直接用联调 Key 查询书单即可。要验证阅读数据，请先确认平台已为账号开通相应用途。SDK 1.3.3 随包示例已支持自动领取和续领联调采集凭据。沿用 1.3.2 示例或接入自己的 App 时，请按下文接入凭据回调。

**开发联调**　先在 Developer「我的应用」登记实际 Bundle ID 或包名，用原有联调 Key 查询书单。示例中的「共享运行状态」和「共享阅读互动」可分别选择，均不影响试读。希望核对首次开书时，先选择用途，再准备内容包。更换账号会清空选择。

自己的 App 直接复用已有的两项同意状态。准备好图书后，按当前修订创建观察器，调用 iOS 的 `startWithProvider:health:content:` 或 Android 的 `startWithProvider`。回调按用途调用现有 ARSDKTrial 实例的 `collectionGrant`，传入本机应用标识。示例已包含首次领取、续领和停发逻辑。无需申请或保存采集 Key。用途发生变化时立即关闭旧发送器，按当前选择重新创建。

服务端只接受已登记、同账号同平台且在联调有效期内的应用。平台开关、应用授权和宿主同意均有效才会发送。领取失败时可继续阅读，未获准期间的事件不会补采。正式应用走正式应用授权，不能携带联调 Key 上线。

创建采集实例时，按应用配置填写 `allowHealth` 与 `allowContent`。这两项决定该实例可以采集的范围。某项初始化为关闭后，只补发短期凭据无法打开它。配置改变时先停止原实例，再按新范围创建。宿主应在相应用途获准后提供短期凭据，撤权时立即停发。

首次接入时在同一应用和接收时段核对运行事件与图书打开、关闭事件。运行事件按平台和 SDK 构建核对，内容事件还需核对图书及修订。队列为空也可能是没有生成事件，需以接收端记录为准。

### 自动匹配识别页

仅在接收端已核对双端清单、采用标准页面编号时使用。宿主从可信的接收配置取得本书、本平台的核准修订 `approvedRevision`。准备成功后，在示例的发送器创建处用下面一行替换手工创建 `metrics` 的代码。

- iOS 用 `ARSDKAnalytics *metrics = [ARSDKAnalytics forReviewedPages:client revision:approvedRevision health:allowHealth content:allowContent];`
- Android 用 `ARSDKAnalytics metrics = ARSDKAnalytics.forReviewedPages(client, approvedRevision, allowHealth, allowContent);`

SDK 按实际准备好的版本匹配，包括离线回退。标准页面编号为 `p-` 加识别目标原始 UTF-8 字节的 SHA-256 小写十六进制前 20 位。新版仍需接收端核对目录。不要直接把下载结果中的修订当作核准值。

未准备、修订不符或目标缺失、重复时返回 `nil` 或 `null`。此时跳过内容采集，继续阅读。若已单独获准采集运行事件，可按上表传实际修订、两份空映射并禁用内容用途。此入口不绑定活动，不会开启采集或发送。采集许可和用途凭据仍由宿主单独提供。

### iOS 示例如何确认阅读事件送达

示例默认只显示内容准备结果。下载回执能核对版本和字节数，阅读回执由获准的接收服务返回。只想试读时无需配置采集。

如需自行对接获准的接收服务，在 `SDKExampleHost.m` 的 `reporterForClient:revision:` 中使用当前修订的目录、应用策略和已获同意的用途。下列变量由宿主提供，`collectorOrigin` 是预先核准的 HTTPS 服务源地址，路径由示例固定为 `/v1/events`。

    ARSDKAnalytics *metrics = [[ARSDKAnalytics alloc] initWithClient:client revision:revision
        pages:pages activities:parents health:allowHealth content:allowContent];
    if (!metrics) return nil;
    SDKExampleReporter *sender = [[SDKExampleReporter alloc] initWithReader:_reading
        metrics:metrics origin:collectorOrigin];
    [sender updateHealthGrant:healthGrant contentGrant:contentGrant];
    return sender;

- 运行和内容分别使用后端下发的短期凭据。未同意的用途传 `nil`。不要将联调 Key 作为事件凭据。请勿把凭据写入工程、日志或配置文件。
- 在主线程操作。从回调调用 `flush` 后，示例在下一轮发送，核对接收条数、字节数和新增条数后才出队。接收服务需按事件编号去重。网络错误、超时或服务端故障最多重试三次，遇到拒收、无效回执或重试耗尽时暂停该用途，收到新凭据后再更新两项授权。
- 撤回时立即更新授权，对应请求取消、队列清空。已送达的记录须由接收服务按约定处理。退出账号或切换上下文时先调用 `invalidate`。内存队列会随进程退出而丢失。

### Android 示例如何确认阅读事件送达

仅试读无需配置采集。如需自行对接接收服务，在 `ExampleSession.java` 的 `attachReporting` 中使用当前修订的目录、应用策略和获准的 HTTPS 接收服务源地址。宿主提供以下变量，发送器固定提交到 `/v1/events`。

    ARSDKAnalytics metrics = new ARSDKAnalytics(client, revision, pages, parents, allowHealth, allowContent);
    ExampleReporter sender = new ExampleReporter(metrics, collectorOrigin);
    sender.updateGrants(healthGrant, contentGrant);
    return sender;

- 运行和内容分别使用后端发放的短期凭据，未同意的用途传 `null`。不要将联调 Key 作为事件凭据。不要将凭据写进配置文件或日志。
- 主线程调用 `flush()`，网络请求在后台执行。接收端应按事件编号去重。发送器核对条数、字节数和新增条数，网络故障、超时或服务端错误最多重试三次。拒收、回执异常或重试耗尽后暂停该用途。收到新凭据时用 `updateGrants` 更新两项授权。
- 撤回时立即传入完整授权状态。对应队列清空，取消在途发送，已送达的记录须由接收服务按约定处理。退出账号、换书或换修订时调用 `stopReporting()`。队列只在进程内存中保留。
