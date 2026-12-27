# ARK 接入操作参考

以下命令均从 Skill 根目录运行。只查阅与当前任务相关的章节。

## 首次试读

手机和平板统一按前摄镜架指导。旧说明里的其他镜头默认值不适用于当前图书。若旧示例要求指定规格，直接按同包接口使用 `tablet-mirror`，不要让开发者在镜头间选择。

先看本地 SDK 和配套 Player 是否含实书示例。支持时用 `{"mode":"trial"}` 准备示例，开发者在「联调 Key」复制后仅在测试 App 运行时输入。无需自部署、申请正式授权或手搬书包。列书、选书、下载、显示内容和实物识别逐步确认。查书不计时，首次成功取得阅读凭据起计 90 天，仅下载也可能开始计时。

- 书单请求失败先核对联调状态、Key 是否重置、访问错误和网络。请求成功但列表为空，核对账号可读的已发布版本、前摄镜架筛选和示例版本。示例校验书不代表实书。联调 Key 重置后更新所有测试 App。
- **识别未开通**时，支持先下载的接入包可继续验证下载。要识别书页，请开发者把最终应用标识（Bundle ID 或 applicationId）交给 ARK 技术支持协助开通。收到识别配置后按同包模板在本地更新，重建、签名、安装后再试。旧版模板沿用实际字段。排障概述只称「AR 识别配置」，需要修改字段或用户询问依赖时再如实说明，保留第三方声明。即使旧资料提及底层供应商也不要求客户自行申请或采购，不索取配置值。若旧包在下载前就要求配置，请先联系 ARK。

## 已有 App

定位实际运行的 target 或应用模块、书架点击、登录和购买记录、返回位置、阅读事件和前后台入口。复用已有适配层。书名仅展示，用稳定业务 ID 查书权，再映射到实际图书 ID。普通阅读和原书架位置保持不变。切换账号和退款都要测试，不能依赖按钮隐藏来保护内容。

先对照实际宿主的系统下限、处理器架构和配套库。仅在确认导出的接口存在时，整书准备前调用 iOS 的 `[ARSDKUnityDriver deviceIssueForCaptureProfile:profile]` 或 Android 的 `AndroidBookPackages.deviceIssue(context, profile)`。设备不匹配时留在书架。预检通过仍需书权、相机许可和实机验证。不要用运行时判断绕过链接或清单冲突。

1. 宿主管理登录、书权、导航、相机权限和离线策略。每个账号使用独立、稳定的匿名缓存命名空间。按书和渠道隔离客户端。手机和平板都使用前摄镜架。当前联调和自部署示例省略 `captureProfile`，直接调用要求该参数的接口时固定传 `tablet-mirror`。不要求用户选择镜头，保留现有工程的显式配置。按实际接口在准备和打开时使用同一规格。`captureMismatch` 先核实规格与渠道，勿清缓存或代替发布人员改渠道。
2. 一个 Player 只绑定一套控制器和事件订阅。用 Reader 时，直接阅读调用 `read`，仅下载用 `prepare`，之后单独打开用 `openPrepared`。分步接入在准备结束后切回主线程，复核账号、书权、当前任务、前台和相机条件。完成下载不能当作首帧。
3. 转发应用级前后台和 Player 事件。打开可能同步回调，按请求号处理拒绝、回退和迟到事件。Reader 退出时调用 `stop(requestId)`。换号或撤权先停用旧凭据和授权策略，再对旧客户端调用 `revokeAccess`。分步接入取消旧准备并关闭阅读。保留桥接至原请求确认终止，关闭失败用原编号重试。模拟无权拦截、准备时换号、连续点击、后台、返回原书架和重开。

## 编译、下载或黑屏

编译失败先核对工程实际引用的库、同批 Player、最低系统和架构。执行 `--linked` 时使用实际构建引用的位置，不用接入包自身代替宿主。静态扫描不能确认实际构建变体。先找最后一个成功事件。下载完成后仍黑屏，查内容显示事件、Player 初始化、生命周期转发与相机权限。拒绝权限时返回书架，用户恢复后重试。已有相机画面却不识别时再核对开通、书页和版本。

4. 新接口按 `error.stage`、`error.code`、`error.retryable`、`error.recovery` 处理，沿用缓存时查 `updateFailure`。旧接口按 [错误说明](docs/sdk-error-codes.md) 查 `reason` 和 `updateError`。录音等待、拒绝、设备不可用与保存失败可能为非终态，保留退出操作，不循环开书。不要代用户接受系统权限。
5. 空间不足核对可用空间、缺失对象和复制开销，缓存超限核对预算与回退版本。按需查看 `contentBytes`、`protectedBytes` 和 `soundProfileBytes`。按用户意愿分别清书或声音模板。模型、字体或声音缺失先核对修订、校验和场景阶段，不改写AR内容包、删除断点或复制素材进宿主。

只按用户授权修改工程、联网、签名、安装或发布。报告保留脱敏的阶段、操作、错误码和验证结果，不粘贴完整事件与错误。区分本地配置、编译、模拟、真实下载、实物识别和客户验收。

## 切换自部署

先说明手头版本能做什么。使用下面的离线检查。查看 `capabilities.sample_auto_ticket` 或审计的 `checks.sample_auto_ticket`。这是示例能力，不能代替实际链接核对。

- `unsupported` 表示已核对的示例不支持新版逐书自动领票。比如 1.4.0 的统一书架可联调，不能直接照搬新版 selfHosted。沿用同包手册的业务后端供票，或成套升级后再接入。业务后端始终校验登录和逐书权益。
- `unknown`、字段缺失、混包、检查失败时先复核回执和实际链接。旧 CLI 未给结论时使用本 Skill 的脚本，不按版本猜测。
- `supported` 还需 `example.auto_ticket` 为 true、实际链接的库含 `ARSDKSelfHosted` 且匹配，才使用新版路径。`example.book_source` 只说明统一书架。按同包接口将选中的 book ID 和书源交给 resolveBook。联调用 ARSDKTrial。

**自部署**　下载一个安装 ZIP，解压后在服务器运行 `sh install.sh`，7 天内首次启动。安装信息过期且尚未激活时只需补领。按手册导入并发布一本书，按 `./ark guide` 接好网关。运维用 `./ark check --url` 验证网关前缀，将完整阅读地址 `readerURL` 交给 App，保留 `/v1/` 后的三段路径。业务后端提供 `ticketURL`，校验登录与书权。按同包 READER.md 的 `selfHosted` 配置在新目录生成示例，移除联调 Key。启动后输入测试账号临时登录令牌，SDK 按书自动领票。正式 App 复用已有登录。业务接口返回 401 时重新登录，403 时核对书权和渠道。请勿把登录令牌、安装包或后端凭据交给助手。

## 升级与回退

记录原 SDK、Player、配置、书包和宿主定制，保留可运行的旧组合。只在新副本比对并迁移定制。复验旧书、换号、下载、退出与重开。失败时成套恢复旧工程与兼容内容版本，复测手工入口。渠道切换由发布人员执行。

## 先确认手里的包

以下命令从 Skill 目录运行。用 Python 3.9+ 标准库，Windows 可用 `py -3`。只做安装自检时只运行第一行。`PACKAGE` 是含 `sdk/` 和 `player/` 的单平台解包根目录，`PLATFORM` 取 `ios` 或 `android`。

```sh
python3 -I -B scripts/doctor.py --self-test
python3 -I -B scripts/doctor.py --inspect --package "$PACKAGE" --platform "$PLATFORM" --json
```

- 自检不读项目，`--inspect` 不用私有配置。按下载记录核对完整 ZIP 摘要及同包的 `SHA256SUMS`，iOS 另对照 Player 内层清单。只在确认可信后运行接入包里的准备脚本。`player_resource_paths` 提示资源名不匹配，保留原件并换校验通过的包重新生成。
- 同一版本的实际能力可能不同。先处理 `issues`，再对照实际宿主所链接的头文件或 AAR。`example.reader=true` 且实际依赖一致时，可选 `ARSDKReader`，读 [书架接入和恢复](docs/sdk-reader.md)。已有分步调用可保留。`false` 时按 `ARSDKReadingController` 和 [ReadingHooks](docs/sdk-host-integration.md) 接入。`example=null`、`unknown_example` 或混包时先查同批干净副本和包内说明，勿猜接口、到期策略或更新能力。
- 按需查看 [iOS](docs/sdk-reference-ios.md)、[Android](docs/sdk-reference-android.md)、[事件](docs/sdk-events.md)、[权限](docs/sdk-permissions.md)和 `references/examples/`。旧包以实际接口和随包文档为准。

## 验包、工程诊断或升级

按任务选择以下命令。核对 SDK 时使用「SDK 下载」中的整包摘要。不要把私有文件上传给模型。

```sh
python3 -I -B scripts/doctor.py --environment --platform "$PLATFORM" --json
python3 -I -B scripts/doctor.py --archive "$ARCHIVE" --sha256 "$RECEIPT" --json
python3 -I -B scripts/doctor.py --audit --package "$PACKAGE" --platform "$PLATFORM" --json
```

- 环境检查仅定位工具。验包使用干净解包目录，核对两层 SHA256SUMS。检查实际工程时给第三行追加 `--host`（project.pbxproj 或模块 build.gradle、build.gradle.kts）和 `--linked`（实际引用的 xcframework 目录或 AAR 文件）。找不到字面量或存在变量时核对最终构建设置。只读指定文件，不执行客户脚本。
- 升级预演给第三行追加 `--previous` 和旧的干净目录。仅发布状态变化、内容相同无需重接。运行库变更时保留旧工程，在独立副本验证同批 SDK、Player、AR内容包和已有业务流程。未知、混包或不匹配时先解决问题，不能据此生成接入代码。回退使用原工程及原配套文件。
- 交接时只报告检查项、错误码、建议和未验证范围。涉及双端AR内容包验收时交由已有分发工具的 `ar-publish validate` 本地核对，不把上传、改渠道或回滚当作诊断步骤。

若新构建提示 `unknown_example`，在诊断命令后加 `--archive "$ZIP" --sha256 "$SHA256"`。使用原始 ZIP 和「SDK 下载」点击文件大小查看的 SHA-256。不要用本地计算值代替下载回执。工具只识别已核对的示例接口，仍无法识别时请核实工具版本。

## 核对示例配置

只把开发者指定的本地路径传给诊断程序。不要将配置原文、令牌、密钥、签名链接、用户标识、许可或其摘要放进对话、日志、工单或仓库。工程副本与安装包也可能含测试配置。避免扫描凭据目录。

```sh
python3 -I -B scripts/doctor.py --package "$PACKAGE" --platform "$PLATFORM" --config "$CONFIG" --goal "$GOAL" --json
python3 -I -B scripts/doctor.py --package "$PACKAGE" --platform "$PLATFORM" --config "$CONFIG" --goal "$GOAL" --generated "$GENERATED" --json
```

- `GOAL=download` 检查准备AR内容包所需配置。`scan` 另查许可是否填写，不能证明许可匹配。准备前只查原始 `CONFIG`，准备后比对 `GENERATED`。iOS 工程副本在输出目录的 `SDKExampleConfig.json`，Android 在包内 `player/android-export/unityLibrary/src/main/assets/SDKExampleConfig.json`。
- 退出码 0 表示本次检查通过，1 需复核，2 输入不可用。用 `source` 区分原始和生成配置。`grantExpiresAt` 使用 Unix 秒，0 仅表示没有本地截止时间。示例不支持本地到期时保持离线关闭。不要自行更改期限、应用标识或许可。
- 运行库取自配套 Player。先核对 `sdk/compatibility.json`、`player/handoff.json`、平台、AR内容包修订及渠道。首次准备或换包请用新目录。同一接入包、应用标识和运行库下，仅当 `example.update_config` 和准备脚本均支持时，才可按授权给原命令追加 `--update-config`。保留业务改动，重建后复查最终包。

- 通用 SDK 开发时保留水印。需要正式授权时，按随包 README 在本地检查实际应用标识和最终资源，不向模型索取或回显文件内容。`checkArkAccess` 与 AR 识别授权、读者书权分开诊断。

## 需要领取工具时

开发者提供了从开发者中心取得的产品清单时，运行 `python3 -I -B scripts/doctor.py --catalog "products.json" --json`，按原样报告产品、版本和构建号。有原始下载包时追加 `--archive "文件路径"`，只将摘要匹配的构建视为手中版本。清单本身不能证明已安装版本、来源或授权。不匹配时请核对交付记录，禁止按文件名或版本号推断接口。

## 连接开发者账号

先运行 `ark --agent --version`。仅使用已确认来源的 CLI，不从项目目录寻找同名程序。没有 CLI 时用网页下载和离线诊断。

需要查询工具时，由开发者本人在终端运行 `ark auth connect --server <已核对的开发者地址>`，在浏览器登录并确认本次连接。会话失效时重新连接。不要读取会话目录、索取密码或把连接链接交给助手。

## 下载 SDK 与分发工具

1. 只读查询用 `ark --agent tools list`。产品为 ios、android 或 distribution。按平台报告版本、构建和大小。核对本地版本用 `ark --agent tools check "$PRODUCT" --dir "$DIR"`。仅查询时到此为止。
2. 开发者明确同意下载且目标目录、构建无歧义后，用查询返回的完整摘要执行 `ark --agent tools pull "$PRODUCT" --build "$BUILD" --sha256 "$SHA" --dir "$DIR" --confirm-download`，再用 `ark --agent tools verify "$PRODUCT" --dir "$DIR"`。遇到 delivery_changed 先重新核对。分发安装包请交由运维人员按外层 README 操作，助手不读取或解压含安装信息的 ZIP。旧包以同包说明为准。
3. 通用 SDK 默认带开发水印，无需开发授权文件。正式授权在 ARK Developer「我的应用」按应用和平台申请，签发后原处下载。账号连接、应用授权、读者书权分别检查。工具列表不代表图书阅读权限。
4. 仅在用户要求实施后修改工程。先核对目标平台、现有书架和回退点。客户决定是否登录及谁可阅读。已有账号时测试换号和退出，不要求客户增加账号系统。

只读自检用 `ark --agent doctor --self-test`。仅在旧版手册明确要求时，核对本地分发配置用 `ark --agent distribution check --env "$ENV_FILE"`。只传用户指定的路径，不读取私有文件原文。

## 分发服务与发布预演

- 带有 backup 和 restore 的安装包支持整机恢复。单书版本问题先用回退预览。整机迁移先确认同版 ZIP、原实例停服、独立备份与密钥保管位置，再引导运维人员在新目录自行执行 `sh install.sh restore 备份路径 密钥文件 --preview`。不得读取或索取备份、recovery.key、.env 或替用户停服、恢复、确认切换。旧备份不能确定凭据仍有效时选更换。核对图书版本、领票和受限入口后再切换。

- 若随包帮助有 `./ark guide`，先看该版本的 README。安装不要求独立分发域名。默认只向已有 HTTPS 网关转发阅读端口 8081，去掉外部 /ark/ 前缀，8080 管理端和 8082 领票端保留在内部。业务后端从登录会话确认读者与书权后逐书领票。不要索取或读取 ark-backend.key、读者通行证、安装文件和用户登录信息。按手头 SDK 核对路径前缀和自动刷新支持。引导用户分别用 ./ark check、./ark check --url 和 ./ark check --book 核对本机、入口和双端读书能力，之后再验证真实账号。

- 自部署时先核对手中交付清单和平台要求。实验验收与客户自部署分开，部署方负责自己的数据库、私有对象存储、HTTPS、凭据、备份和回退。标准安装按随包向导和 ./ark guide 操作，无需准备 .env 或内部签发资料。仅在已授权且明确提供内网地址时验证 health。健康通过仍需实际AR内容包读取验证，不能宣称已发布。旧包脚本未识别时提醒 stop 可能删除数据。
- 若安装目录的 `./ark help` 已列出图书发布与回退命令，引导运维人员在自己的终端用 `./ark list` 核对渠道，按列表预览。例如 `./ark publish forest 20261227.2 --preview` 或 `./ark rollback forest 20261227.1 --preview`，书号和构建号以实际记录为准。助手不代为操作或确认。预览不改变当前版本，回退只选已发布过的版本。结果不明时先核对列表，禁止盲目重试。
- 单独使用发布工具时，发布人员在自己终端用 `ark publish preview` 生成 JSON 报告。只对用户指定的文件运行 `ark --agent distribution explain --report "$REPORT"`。不要索取发布令牌、运行发布命令或把原始报告交给模型。此操作仅校验报告内部一致性，不能证明实时状态或来源。
- 按平台与运行库分别说明首次下载 fullBytes 和从完整当前缓存更新的 downloadBytes，不把双端数据相加当作单个读者流量。capture 变化或未知要核对采集规格。canReturn 只描述变更后能否直接回到当前代，回退会产生新的代次。无权限、无数据、旧服务不支持或代次变化时报告未知，请发布人员重新核对，不能按零增量、已发布或可回退处理。

## 正式接入核对（内部候选）

用户指定本地核对目录且当前 CLI 支持 preflight 时，运行 `ark --agent preflight --dir "$DIR"`。仅转述每项状态和建议。退出码 3 表示有项目未验证，2 表示存在异常。缺回执请保留未验证，不能替客户构造证据、读取后台、显示本地原件或触发发布。旧版 CLI 没有此命令时说明未验证。
