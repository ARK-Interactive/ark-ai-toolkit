---
title: 接入时核对权限和隐私声明
---

请以自己准备交付的安装包为准。示例宿主只在尝试打开 AR 时主动申请相机。需要录音的书会在互动时申请麦克风，宿主无需重复申请。不要在登录、书架或AR内容包下载阶段一次申请全部权限。

**首次识别书页前**，请在初始化 EasyAR Sense 前向用户书面说明数据范围、用途和处理方式，按适用要求取得同意。系统相机弹窗和 ARK 阅读数据开关不能替代这一步。请核对第三方 SDK 清单与应用商店申报。平面图像跟踪会访问相机图像。厂商还列出了可能用于统计分析的设备信息、功能调用记录及 iOS 设备供应商标识符（IDFV）。按实际版本、功能及测试结果披露，参阅 [EasyAR 合规指南](https://www.easyar.cn/doc/zh-cn/develop/compliance/guide.html)和[数据访问清单](https://www.easyar.cn/doc/zh-cn/develop/compliance/data-access.html)。

| 用户操作 | 宿主需要处理的事 |
| --- | --- |
| 下载AR内容包 | 使用网络，下载和解包到 App 私有目录。示例无需读取电话状态或访问共享存储 |
| 扫描书页 | 告知相机用途，拒绝后留在宿主，给出返回与设置入口。回前台再核对权限与书权，按用户操作重开 |
| 听讲解、播放音效 | 播放与输入分开验证。Android Player 声明音频设置和蓝牙权限。示例不把蓝牙设备作为开书条件 |
| 录入声音、吹气或拍手 | 某些书在首次进入时就需要录入。无有效声音配置时，拒绝麦克风可能停在重试界面。收到 microphoneDenied 时引导用户在系统设置中授权。返回后可重试，阅读已关闭时重新打开图书。收到 microphoneUnavailable 时提示稍后重试，保留退出入口。逐书验证输入停止、后台、换号与本地声音配置的处理 |

录音期间请始终保留可用的退出操作。带录入事件的播放器会先报告 `enrollmentWaiting`。收到 `microphoneDenied` 时提示允许录音，`microphoneUnavailable` 表示有权限但设备暂不可用，保存失败时核对存储条件。首次系统询问和等待用户录入不表示被拒绝。退出时等待同一请求释放完成，授权后再按用户操作打开。录音页显示可能早于阅读首帧，详见[错误与恢复](./sdk-reader.md#错误与恢复)。

## Android

1. 在 Android Studio 对照 Release 的 Merged Manifest、合并报告和实际 APK 的 `aapt dump permissions` 输出。先记录接入前后的差异。宿主自己的定位、相册等能力另审。
2. 这套示例使用 `INTERNET`、`CAMERA`、`RECORD_AUDIO`、`MODIFY_AUDIO_SETTINGS`、`BLUETOOTH` 和 AndroidX 的应用内签名权限。示例把后摄、前摄、麦克风和蓝牙硬件分别声明为可选。应用按实际镜头模式检查设备。请核对最终 APK 的 `aapt dump badging`，防止相机权限隐含要求后摄、排除只用前摄的设备。仍需按机型检查首次启动、前后台和耳机切换，尤其关注是否提前请求麦克风。
3. 旧依赖合并时可能额外引入 `READ_PHONE_STATE`、`READ_EXTERNAL_STORAGE`、`WRITE_EXTERNAL_STORAGE`。本示例由 launcher 排除这三项，只影响示例。已有 App 应核实各模块实际用途后再决定取舍。不要将移除规则无条件写入共享库。工具提示移除项没有显式来源时，对照合并报告里的 `IMPLIED` 与最终 APK。
4. [Android 清单合并规则](https://developer.android.com/build/manage-manifests)说明了旧依赖、覆盖范围和合并报告的检查方式。

## iOS

1. 在宿主目标提供 `NSCameraUsageDescription` 和 `NSMicrophoneUsageDescription`。按实际书籍、首次声音录入时机和本地配置用途编写可理解的提示。检查每种语言的实际显示。
2. 编译好的 SDK 在主程序中静态链接。示例主目标通过 `ios/example/PrivacyInfo.xcprivacy` 记录 App 容器内AR内容包文件的时间信息、写入前的磁盘空间检查、下载和阅读事件的耗时。已有工程请合并到相应目标的现有清单，保留自身已有声明。结合同一构建的框架清单逐项核对。
3. 从最终归档复核主程序、每个框架、数据收集与传输、追踪、账号切换和删除策略。示例仅说明这部分调用用途，不替代贵方完整的隐私披露。参考 [Apple 清单位置](https://developer.apple.com/documentation/bundleresources/adding-a-privacy-manifest-to-your-app-or-third-party-sdk)和[用途代码](https://developer.apple.com/documentation/bundleresources/app-privacy-configuration/nsprivacyaccessedapitypes/nsprivacyaccessedapitypereasons?language=objc)。

配套启用声音隔离的播放器将声音互动模板保存到当前账号和书籍的私有目录，同一运行库下更新AR内容包可沿用。清书保留声音模板，删除模板后下次进入可能需要重新录入。退出阅读等到释放完成，再清除声音配置或切换账号。旧版应用共用目录的模板缺少账号归属，新播放器不读取、不迁移、不代删。宿主需根据自己的数据策略另行处理旧数据。

验收时记录包摘要、系统版本、书籍、用户操作、首次提示时间、拒绝与恢复结果。支持材料请去除口令、令牌、声音样本、设备标识和个人信息。
