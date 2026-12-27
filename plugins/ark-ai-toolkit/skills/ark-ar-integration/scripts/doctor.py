#!/usr/bin/env python3
"""离线核对 ARK 双端示例的配置和接入包，只输出预定义的诊断信息。"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import time
import zipfile
import zlib
from typing import NamedTuple
from urllib.parse import urlsplit


class Example(NamedTuple):
    platform: str
    update_config: bool
    local_expiry: bool
    license_before_download: bool
    reader: bool = False
    book_trial: bool = False
    book_source: bool = False
    auto_ticket: bool = False
    engine_license: bool = False


# Fingerprint the same fixed, public inputs on both sides of a delivery.
# This is capability detection, not an authenticity or entitlement check.
# Keep each 1.5.0 package paired with its own host, including the files
# checked separately from example_key. Never accept a mix of reviewed builds.
SOURCE_HOSTS = {
    "ios": "e6810f8e4d26b092b88fabe1a9d446ebc0f13d8aaba130e6c8ed830d0843d865",
    "android": "da64eb199575e14b98b1eae27a2d35d64ac3cef6022aef1952c6fb9b49b7f9f7",
}  # 20261228.2
SOURCE_HOSTS_150 = {
    "ios": "1c12ea9ff0de289a699f0965115477637ccdb98072bda7a6e2daf526abc22c2c",
    "android": "cb35964b2c4e59847aa0676556f0b19ff8582f5123cd0e8507413bb2e3814a3f",
}  # 20261228.1
TICKET_BUILDS = {
    "f407d9ecd4b7e07c05f924498ab2ffeb15956098177104a0a243784d0a35120e": ("ios", SOURCE_HOSTS["ios"]),
    "a8d1103b26de301faf04f21b8d6e74b0c5c213dcfdcef0d53bccb74e6d1adbe8": ("android", SOURCE_HOSTS["android"]),
    "a145153a1d29a6212aca793ccea7bc9de3dece8453429b31b8a67946e20a922e": ("ios", SOURCE_HOSTS_150["ios"]),
    "92ca9d361772082be3f5d54b803fb2f4e5ae186a506fa5b0d61c61821ca09c2c": ("android", SOURCE_HOSTS_150["android"]),
}
EXAMPLES = {
    **{key: Example(platform, True, True, False, True, True, True, True, True)
       for key, (platform, _) in TICKET_BUILDS.items()},
    # 1.4.0, shared reader calls across trial and self-hosted distribution.
    "531db30d33d9f87160207b29c45e54de35b4d90ca3959168ef5abc5a2a2b432e": Example("ios", True, True, False, True, True, True),
    "844737b23828dc2819c025008a50159a3d5a120dc0ba003208bdaf959b53d64b": Example("android", True, True, False, True, True, True),
    # 1.3.3, trial analytics session integration.
    "ec0723e8927fadfab9e1891192e0e01965d8bfdce3226da3c02d3274c3b0d759": Example("ios", True, True, False, True, True),
    "a2566838c4588b0a769915bc790bb9a556ebd361b5f8d1b490677a47855ed806": Example("android", True, True, False, True, True),
    # 1.3.2, first-open calibration recovery.
    "b852393094b1ac5e3ed80e3fe597a48c7f80ccf6dfd3d50f7c42de682555dbef": Example("ios", True, True, False, True, True),
    "f53756a85e02313c6ddc985aac12d5e59705799721c5ccb769d04be4c32bef2d": Example("android", True, True, False, True, True),
    # 1.3.1, shared AOT metadata and calibration storage.
    "d09d6db4e5377faabf6af182ff26a47355cd5e0844ff21774a825eaeffa7deef": Example("ios", True, True, False, True, True),
    "effa85851b665621e716cc0dfc5c7c4b82d3cb14fe90695bab809c4787de457e": Example("android", True, True, False, True, True),
    # 1.3.0, paired HybridCLR Player and platform-specific example.
    "e6d4d4717579797b8ad5b728bfb1fceded44ff0a7dfd26eb661be27c115ddc91": Example("ios", True, True, False, True, True),
    "23574c32ee4c5006506aa3373140b780d0e62523eebdadd3b7bad61f1edc2ec2": Example("android", True, True, False, True, True),
    # 1.2.1, native trial transport. Keep the 1.2.0 diagnostics below.
    "b5028d94aea7dea03e001f23f547f1351bedd44fb5a74185d53d45651185f632": Example("ios", True, True, False, True, True),
    "d3a0d69d1abbdbc26bec79441f05ef0123c9bafc86bd0addf4fc7306bbcbe3a3": Example("android", True, True, False, True, True),
    # 1.1.1 (example only) and 1.2.0 (protected books).
    "78b3b05718e029fa48fcad4803d2384efa138064ccf8fb4742c0800af66d26f8": Example("ios", True, True, False, True),
    "a62b31490f0080eeb25c6dfce878e8e926dedd6f2dbb0dec0388b3757dbf0e70": Example("android", True, True, False, True),
    "a8efc48cdb6ba693e6396b1db1bc542d038f3616e98ec5c7fdf5a4060f6e60fc": Example("ios", True, True, False, True, True),
    "07dcc297c9ab55430b6e58c9ce672c93aaa3ae218495f5384a34bb619719f27d": Example("android", True, True, False, True, True),
    # R-03, isolated 1.0.0 candidates, build 20261221.1. Keep historical profiles intact.
    "55479d8c14c8702b704d2b9ee7e188a185553f7db1c13be29a56b75af1165846": Example("ios", True, True, False, reader=True),
    "508b7e974a3aae99b0e70921136dbc29961789ea73705f238f23423d5c055a1e": Example("android", True, True, False, reader=True),
    # Q-05, reviewed universal SDKs. The profile includes the native library, not just the version.
    "e4de7cc9cda596be97fcf4fd11859d06ca5ade4fdb6c436f932e3eb4263e00e1": Example("ios", True, True, False, reader=True),
    "a6dc93717f87dbe58504d3dd81125424592352f2e3e715bad239438b18366c3d": Example("android", True, True, False, reader=True),
    "d8199676c1120a48790e8adc4d727a93c5d40ea0734fe23e696ca7440c519cdf": Example("android", True, True, False, reader=True),
    "67ee8a6de2ea3fb5bed78929caef131081c817ce997be352b5aea93d164f6c9c": Example("ios", True, True, False, reader=True),
    "e0844e1ccf160e393e14ded1495dea3be64f435e3f8a3da5044aeb5f15b31ab2": Example("ios", True, True, False, reader=True),
    "fca2658327eceff63f3ab4dd9d9886c8dcb29c872caf52061c1db50840e9045d": Example("android", True, True, False, reader=True),
    "6c950f4727e20215e65795f761654b425e003583b63425b217fc8fc30a7082d1": Example("ios", True, True, False, reader=True),
    "f6207e3cbc3267645cc5fbff2075391b4aa410ba2d3ba4867139c875ed6ebf95": Example("android", True, True, False, reader=True),
    "5ea097cff9cb25807fa8868cd699e76d2da7ee2bcb772c3738e0595d868e06d2": Example("ios", True, True, False, reader=True),
    "a218bea3cb28403d2071a8b7732ed1eb1bca0c4f570e58b06ee6fd13a34ca96a": Example("android", True, True, False, reader=True),
    "03117de9e90289a22b4840f14880c2e23d9c451264c97fcab00b72690b92e2ea": Example("android", False, False, True),
    "4c3cc32f57118dfbc76c2457bcd8ce5e527dc466620b68f01c7089d31d2dce0a": Example("android", True, True, False, reader=True),
    "dc12ab4ed06749e07abd22957b570582dc7694f08f37cd6cae56102948c01e0c": Example("android", True, True, False),
    "3f32a1023a122669932d770a5f2d64a0266cec82e01fec340ffb69127f156f26": Example("ios", False, True, False),
    "1ae0f7a8875c0fbb2b3c9b9be360ccd4fa73b7ababb25e9924bde83e4be2452b": Example("ios", True, True, False, reader=True),
    "c0ea8026512170279a292ab3a00cf0783b3b237d1596d970374952741374690a": Example("ios", True, True, False),
}
SAMPLE_FILES = {
    "ios": ("ios/example/prepare-binary.py", "ios/example/SDKExampleHost.m"),
    "android": ("android/example/prepare.py", "android/example/src/com/example/arsdkhost/ExampleSession.java"),
}
DEFAULTS = {"captureProfile": "auto", "tabletChannel": "", "phoneChannel": "", "grantExpiresAt": 0}
LABELS = ("partner", "project", "environment", "channel", "tabletChannel", "phoneChannel", "bookId")
FIELDS = {
    **{key: str for key in LABELS},
    "endpoint": str, "objectOrigins": list, "captureProfile": str, "allowOffline": bool,
    "grantExpiresAt": int, "readToken": str, "easyARLicense": str,
}
SCAN_HELP = "只测下载可跳过。要识别书页，请将应用标识发给 ARK 技术支持，收到 AR 识别配置后更新原私有配置，重新构建、签名并安装。"
LIMITS = "仅核对指定的本地文件。未校验完整交付包、联网、书权、许可匹配、编译或 AR 识别。"


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def file_limit(name):
    # Only reviewed native artifacts may exceed the text input bound.
    return (16 if name.endswith((".a", ".aar")) or name == "classes.jar" else 1) * 1024 * 1024


def read_file(path, limit=1024 * 1024):
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError
    return path.read_bytes()


def reject_constant(_):
    raise ValueError


def read_json(path):
    data = json.loads(read_file(path).decode("utf-8"), object_pairs_hook=unique_object,
                      parse_constant=reject_constant)
    if not isinstance(data, dict):
        raise ValueError
    return data


def package_path(package, relative):
    # The package cannot choose paths outside itself, including via a linked directory.
    path = package
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError
    return path


def profile_files(platform, reader, version="0.1.0-rc.2"):
    # Do not open a path supplied by the manifest. These names come from the reviewed SDK.
    names = ["sdk/compatibility.json", "player/handoff.json"]
    names.extend("sdk/ar-sdk/" + name for name in (
        "VERSION", "example-config.json", "example_setup.py", *SAMPLE_FILES[platform]))
    if reader:
        names.extend(["sdk/ar-sdk/READER.md", "sdk/ar-sdk/PERMISSIONS.md"])
    if platform == "ios":
        framework = "sdk/artifacts/ios/ARDistributionSDK.xcframework/"
        names.extend([framework + "Info.plist", framework + "ios-arm64/libARDistributionSDK.a"])
        headers = ["ARSDKBookClient.h", "ARSDKReadingController.h", "ARSDKUnityDriver.h", "module.modulemap"]
        if reader:
            headers.append("ARSDKReader.h")
        names.extend(framework + "ios-arm64/Headers/" + header for header in headers)
    else:
        if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?", version):
            raise ValueError("Invalid SDK version")
        names.append(f"sdk/artifacts/android/ar-distribution-sdk-{version}.aar")
    return sorted(names)


def example_key(folder, platform):
    package = folder.parent.parent
    reader = any(package_path(package, name).exists() for name in (
        "sdk/ar-sdk/READER.md", "sdk/ar-sdk/PERMISSIONS.md",
        "sdk/artifacts/ios/ARDistributionSDK.xcframework/ios-arm64/Headers/ARSDKReader.h"))
    digest = hashlib.sha256()
    version = read_file(package_path(package, "sdk/ar-sdk/VERSION")).decode().strip()
    for name in profile_files(platform, reader, version):
        digest.update(hashlib.sha256(read_file(package_path(package, name), file_limit(name))).digest())
    return digest.hexdigest()


# Stable host contract. A native rebuild additionally needs an independent
# archive pin, even if the example code and version string are unchanged.
TRIAL_HOSTS = {
    "ios": "e3fec8bd3e2a4c0e60bf5c452f217a590874b6d499070f50fb9443b97fd3cb5e",
    "android": "b057612134fe38121e4f40b63431ed0c1735c0fca15caf10a9b9dd404fdef167",
}
TRIAL_HOSTS_BY_VERSION = {
    "1.3.3": {
        "ios": "0b14592a8dd066590fd6d4ca081d2efc07e8ff534bcd74ab178b0c22c2e29259",
        "android": "fc8b2e1e9e9516bca5da950c0416041b9dc4271d4c758259def7f5d02bdb46c8",
    },
    "1.3.2": {
        "ios": "2da8f55934d2d508f2bd2d3588ee714cbc77db2c2eb4ed78c950c8695826555d",
        "android": "d0d5c59e1d51b1bcfe78bb9c62a3a2ff9815aebaa9392d4fc54b18a4292b53e6",
    },
    "1.3.1": {
        "ios": "2da8f55934d2d508f2bd2d3588ee714cbc77db2c2eb4ed78c950c8695826555d",
        "android": "d0d5c59e1d51b1bcfe78bb9c62a3a2ff9815aebaa9392d4fc54b18a4292b53e6",
    },
    "1.3.0": {
        "ios": "e0cdbccd8ab54371ea03e04f378441fa2aaafd1a386861139e5d1348b27454c3",
        "android": "0ef4738f16e4eed052e6f3c897ca00631681a7c6712bc6e65a91659c615d6009",
    },
}
TRIAL_EXTRAS = {
    "ios": ("ios/example/SDKExampleReporter.h", "ios/example/SDKExampleReporter.m"),
    "android": tuple("android/example/src/com/example/arsdkhost/Example" + part + ".java"
                     for part in ("HostActivity", "PlayerActivity", "Reporter")),
}


# Reviewed unified hosts. A fingerprint never substitutes for an independent
# download receipt and the corresponding native interface and reader guide.
SOURCE_HOSTS_X161 = {
    "ios": "2e45fba5d6608e5566f9766c6d53f59d7c5425cea71677177ea0a9f722418361",
    "android": "c5e3277019cb51c338f2b994ae14d2e5bcd5cb66b112d0f4a059b226b51f0c73",
}
SOURCE_HOSTS_X07 = {
    "ios": "07eac2218987ed5d1349f372b59d4ed27dc901111ef1da913b2226c1e98d5345",
    "android": "cf7d78c45e886e10b598da61f254fe14c9155b1449a6fae27d8233d22deac048",
}
SOURCE_HOSTS_X06 = {
    "ios": "1f090e58f03395989c20081c59e6ea6197b2f88ed124ecab3021c355e12e2dc8",
    "android": "263ae6c28a7c55484a138b1c36ba1d02d048f42edd6e3f6077aa03ec55af7663",
}
SOURCE_HOSTS_140 = {
    "ios": "058d45d58440882bbcdc7b7d795bfa47f02c4ee859681a681b90acc176b1b51a",
    "android": "e1408d5329a91d7046e63aef91bd0b420494cbf3649eaccb44bf879de167b73c",
}


def host_digest(folder, platform):
    names = ("example_setup.py", "example-config.json", *SAMPLE_FILES[platform], *TRIAL_EXTRAS[platform])
    digest = hashlib.sha256()
    for name in names:
        digest.update(hashlib.sha256(read_file(package_path(folder, name))).digest())
    return digest.hexdigest()


def trial_host(folder, platform):
    version = read_file(package_path(folder, "VERSION")).decode().strip()
    return host_digest(folder, platform) == TRIAL_HOSTS_BY_VERSION.get(version, TRIAL_HOSTS)[platform]


def member(archive, name):
    info = archive.getinfo(name)
    if info.file_size > file_limit(name) or info.flag_bits & 1 or archive.namelist().count(name) != 1:
        raise ValueError
    return archive.read(info)


def source_matches(package, platform, version, auto_ticket):
    def read(path):
        return read_file(package_path(package, path), file_limit(path))

    guide = read("sdk/ar-sdk/READER.md")
    if not all(token in guide for token in (b"ARSDKBookSource", b"resolveBook", b"bookClient")):
        return False
    if auto_ticket and b"ARSDKSelfHosted" not in guide:
        return False
    marker = ("ARK-SDK/" + platform + "/" + version).encode()
    if platform == "ios":
        base = "sdk/artifacts/ios/ARDistributionSDK.xcframework/ios-arm64/"
        header = read(base + "Headers/ARSDKReader.h")
        binary = read(base + "libARDistributionSDK.a")
        if auto_ticket and (b"ARSDKSelfHosted : NSObject <ARSDKBookSource>" not in header
                            or b"_OBJC_CLASS_$_ARSDKSelfHosted" not in binary):
            return False
        return (all(name in header for name in (b"@protocol ARSDKBookSource", b"ARSDKTrial : NSObject <ARSDKBookSource>",
                                                b"ARSDKDistribution : NSObject <ARSDKBookSource>"))
                and all(name in binary for name in (marker + b"\0", b"_OBJC_CLASS_$_ARSDKDistribution",
                        b"_OBJC_CLASS_$_ARSDKTrial", b"requestReader:runtime:profile:expected:reply:",
                        b"bookClient:runtime:captureProfile:completion:")))
    path = next(n for n in profile_files(platform, True, version) if n.endswith(".aar"))
    with zipfile.ZipFile(io.BytesIO(read(path))) as aar:
        with zipfile.ZipFile(io.BytesIO(member(aar, "classes.jar"))) as jar:
            prefix = "com/bookboo/packages/"
            if auto_ticket and b"bookClient" not in member(jar, prefix + "ARSDKSelfHosted.class"):
                return False
            api = member(jar, prefix + "ARSDKBookSource.class")
            trial = member(jar, prefix + "ARSDKTrial.class")
            identity = member(jar, prefix + "ArkBuild.class")
            return (b"\x01" + len(marker).to_bytes(2, "big") + marker in identity
                    and b"captureProfile" in member(jar, prefix + "ARSDKTrial$ReaderAccess.class")
                    and b"distribution" in api and b"bookClient" in api
                    and b"com/bookboo/packages/ARSDKBookSource" in trial and b"bookClient" in trial)


def checksum_table(path):
    entries = {}
    for line in read_file(path).decode().splitlines():
        digest, sep, relative = line.partition("  ")
        if not sep or relative in entries or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError
        entries[relative] = digest
    return entries


def reader_example(package, platform, version, meta):
    """Local capability check only. Archive provenance still requires an external pin."""
    contract = meta["exampleContract"]
    if (not isinstance(contract, dict) or set(contract) != {"kind", "inputsSha256"}
            or contract["kind"] != "reader-auto-ticket-v1" or meta.get("developmentMode") != "watermark"
            or "-shared-protected-v1-" not in meta["runtime"] or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)):
        raise ValueError
    checks = checksum_table(package_path(package, "SHA256SUMS"))
    rows = sorted(f"{value}  {name}" for name, value in checks.items()
                  if name != "sdk/compatibility.json" and (name.startswith("sdk/") or name == "player/handoff.json"))
    if hashlib.sha256("\n".join(rows).encode()).hexdigest() != contract["inputsSha256"]:
        raise ValueError
    # Open only fixed public paths, even when the manifest contains other entries.
    paths = profile_files(platform, True, version) + ["sdk/ark-keys.json"]
    paths.extend("sdk/ar-sdk/" + name for name in TRIAL_EXTRAS[platform])
    for path in paths:
        content = read_file(package_path(package, path), file_limit(path))
        if hashlib.sha256(content).hexdigest() != checks.get(path):
            raise ValueError
    setup = read_file(package_path(package, "sdk/ar-sdk/example_setup.py"))
    host = read_file(package_path(package, "sdk/ar-sdk/" + SAMPLE_FILES[platform][1]))
    if (not all(field in setup for field in (b"engineLicense", b"selfHosted", b"ticketURL"))
            or not all(field in host for field in (b"listBooks", b"bookClient", b"ARSDKSelfHosted",
                                                   b"ticketURL", b"engineLicense"))
            or not source_matches(package, platform, version, True)):
        raise ValueError
    return Example(platform, True, True, False, True, True, True, True, True)


def sample_profile(folder, platform):
    key = example_key(folder, platform)
    profile = EXAMPLES.get(key)
    if profile and profile.book_source:
        expected = TICKET_BUILDS[key][1] if profile.auto_ticket else SOURCE_HOSTS_140[platform]
        return profile if profile.platform == platform and host_digest(folder, platform) == expected else None
    if profile and profile.book_trial and not trial_host(folder, platform):
        return None
    return profile


def pinned_profile(package, platform, archive, pin, version, profile):
    # Check the original download on the same handle. Never extract files or
    # accept path names from the archive, its manifest, or the host project.
    if archive.is_symlink() or not archive.is_file() or package.is_symlink():
        raise ValueError
    names = profile_files(platform, profile is None or profile.reader, version) + ["SHA256SUMS"]
    if profile is None or profile.book_trial:
        names.append("sdk/ark-keys.json")
        names.extend("sdk/ar-sdk/" + name for name in TRIAL_EXTRAS[platform])
    with archive.open("rb") as stream:
        if stream_digest(stream) != pin:
            raise ValueError
        with zipfile.ZipFile(stream) as original:
            if len(set(original.namelist())) != len(original.infolist()):
                raise ValueError
            for name in names:
                info = original.getinfo(name)
                if info.file_size > file_limit(name) or info.flag_bits & 1:
                    raise ValueError
                with original.open(info) as member:
                    if member.read(file_limit(name) + 1) != read_file(package_path(package, name), file_limit(name)):
                        raise ValueError


def trial_settings(package, profile, meta, source, staged, goal, issue):
    runtime = meta.get("runtime")
    license_path = package / "sdk/ark.license"
    if (not profile or not profile.book_trial or meta.get("developmentMode") != "watermark"
            or not isinstance(runtime, str) or "-shared-protected-v1-" not in runtime
            or license_path.exists() or license_path.is_symlink()):
        issue("trial_unsupported", "package", "请使用支持实书联调的开发版 SDK 和配套 Player。")
    fields = {"mode", "captureProfile", "easyARLicense"}
    if (source.get("mode") != "trial" or set(source) - fields
            or source.get("captureProfile", "auto") not in ("auto", "tablet-mirror", "phone-rear")
            or not isinstance(source.get("easyARLicense", ""), str)):
        issue("trial_config", "config", "联调模式只接受 mode、captureProfile 和同包模板中的 AR 识别配置。")
        return
    expected = dict(mode="trial", runtime=runtime, captureProfile=source.get("captureProfile", "auto"),
                    easyARLicense=source.get("easyARLicense", ""))
    if goal == "scan" and not expected["easyARLicense"].strip():
        issue("license_required", "config", SCAN_HELP, "easyARLicense")
    if staged is not None and staged != expected:
        issue("stale_fields", "generated", "请核对模式和配套 Player，从干净副本重新生成工程。")


def player_paths_match(player):
    """Compare only names in the reference export, without reading large assets."""
    prefix = "Frameworks/UnityFramework.framework/Data/"
    try:
        root = package_path(player.parent, "player/" + prefix)
        paths = set()
        for row in read_file(package_path(player.parent, "player/SHA256SUMS")).decode("utf-8").splitlines():
            checksum, sep, name = row.partition("  ")
            if not sep or not re.fullmatch("[0-9a-f]{64}", checksum):
                return False
            if name.startswith(prefix):
                relative = name[len(prefix):]
                if relative in paths:
                    return False
                paths.add(relative)
        if not paths or not root.is_dir() or root.is_symlink() or root.parent.is_symlink():
            return False
        for entry in root.rglob("*"):
            if entry.is_symlink():
                return False
            if entry.is_file():
                paths.remove(entry.relative_to(root).as_posix())
        return not paths
    except (KeyError, OSError, ValueError):
        return False


def valid_address(value, origin=False):
    if not isinstance(value, str) or re.search(r"[\s\x00-\x1f\\?#]", value):
        return False
    try:
        address = urlsplit(value)
        return (address.scheme == "https" and bool(address.hostname) and address.username is None
                and address.port != 0 and not address.netloc.endswith(":")
                and (not origin or address.path in ("", "/")))
    except ValueError:
        return False


def hosted_settings(package, profile, meta, source, staged, goal, issue):
    runtime = meta.get("runtime")
    license_path = package / "sdk/ark.license"
    if (not profile or not profile.auto_ticket or meta.get("developmentMode") != "watermark"
            or not isinstance(runtime, str) or "-shared-protected-v1-" not in runtime
            or license_path.exists() or license_path.is_symlink()):
        issue("hosted_unsupported", "package", "此包无法运行自动领票示例。请核对开发版 SDK、Player 和示例是否同一构建，升级后在新目录重建。")
        return
    values = dict(channel="stable", captureProfile="auto", easyARLicense="")
    values.update(source)
    required = {"mode", "readerURL", "ticketURL", "readerId", "bookId", "objectOrigins",
                "channel", "captureProfile", "easyARLicense"}
    slug = r"[a-z0-9][a-z0-9_-]{0,62}"
    if (set(values) != required or values["mode"] != "selfHosted"
            or not all(isinstance(v, str) for k, v in values.items() if k != "objectOrigins")
            or not valid_address(values["readerURL"]) or not valid_address(values["ticketURL"])
            or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/v1" + ("/" + slug)*3 + "/?", urlsplit(values["readerURL"]).path)
            or not isinstance(values["objectOrigins"], list) or not values["objectOrigins"]
            or not all(valid_address(o, True) for o in values["objectOrigins"])
            or not re.fullmatch(slug, values["bookId"]) or not re.fullmatch(slug, values["channel"])
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", values["readerId"])
            or re.fullmatch(r"trial-[a-f0-9]{64}", values["readerId"])
            or values["captureProfile"] not in ("auto", "tablet-mirror", "phone-rear")):
        issue("hosted_config", "config", "按同包 READER.md 核对读者和图书。readerURL 使用运维提供的完整阅读地址，保留 /v1/ 后的三段路径，不加 /books。ticketURL 由业务后端提供。测试登录令牌仅在运行时输入。")
        return
    if goal == "scan" and not values["easyARLicense"].strip():
        issue("license_required", "config", SCAN_HELP, "easyARLicense")
    if staged is not None and staged != dict(values, runtime=runtime):
        issue("stale_fields", "generated", "请按当前自部署配置重新生成示例，勿写入登录令牌。")


def check_settings(values, origin, platform, runtime, profile, goal, now, issue):
    staged = origin == "generated"
    defaults = {} if staged else DEFAULTS
    known = set(FIELDS) | {"runtime"}
    if not staged:
        # Distribution metadata can be present in the private input but is not bundled by prepare.
        known.update(("initialBookBytes", "platform"))
        if "platform" in values and values["platform"] != platform:
            issue("wrong_platform", origin, "请使用对应平台的配置。", "platform")
    if values.keys() - known:
        issue("unexpected_fields", origin, "含模板外字段。请核对是否误用其他配置，勿带入发布凭据。")
    if (staged or "runtime" in values) and values.get("runtime") != runtime:
        issue("runtime_mismatch", origin, "核对完整运行库和项目渠道。示例从 Player 写入运行库，改配置无法切换。", "runtime")

    invalid = []
    for key, kind in FIELDS.items():
        if key == "grantExpiresAt" and staged and profile and not profile.local_expiry and key not in values:
            continue
        value = values.get(key, defaults.get(key))
        if type(value) is not kind:
            invalid.append(key)
        elif key in LABELS:
            if key in ("tabletChannel", "phoneChannel") and not value:
                continue
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", value):
                invalid.append(key)
        elif key == "endpoint" and not valid_address(value):
            issue("invalid_endpoint", origin, "需要 HTTPS 服务地址，去掉用户名、查询参数和片段。", key)
        elif key == "objectOrigins" and (not value or not all(valid_address(x, True) for x in value)):
            issue("invalid_origins", origin, "填写非空的 HTTPS 对象源列表，每项只保留协议、主机及可选端口。", key)
        elif key == "grantExpiresAt":
            if not 0 <= value <= 253402300799:
                issue("invalid_expiry", origin, "核对授权方给出的 Unix 秒，勿使用毫秒或自行延长。", key)
            elif value and value <= now:
                issue("expired", origin, "本地期限已到。核对时钟和读者权限，取得有效配置后重新准备。", key)
        elif key == "captureProfile" and value not in ("auto", "tablet-mirror", "phone-rear"):
            invalid.append(key)
        elif key == "readToken" and value and not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", value):
            issue("invalid_token_format", origin, "只填读者令牌，检查空格和 Bearer 前缀。", key)
        elif key == "easyARLicense" and not value.strip():
            if goal == "scan":
                issue("license_required", origin, SCAN_HELP, key)
            elif profile and profile.license_before_download:
                issue("license_before_download", origin, "这份 Android 示例在下载前就要求有效的 AR 识别授权。", key)
    if invalid:
        issue("invalid_fields", origin, "按接入包模板核对缺失字段、类型和格式。", *invalid)


def diagnose(package, platform, config, generated, goal, now, archive=None, pin=None):
    issues = []

    profile = None

    def issue(code, source, action, *fields):
        if profile and profile.engine_license:
            fields = tuple("engineLicense" if key == "easyARLicense" else key for key in fields)
        # Only constants and known field names are safe to return, including on parse errors.
        issues.append({"code": code, "source": source, "fields": list(fields), "action": action})

    folder = package / "sdk/ar-sdk"
    inputs = {"compatibility": package / "sdk/compatibility.json",
              "player": package / "player/handoff.json"}
    if config is not None:
        inputs["config"] = config
    if generated:
        inputs["generated"] = generated
    docs = {}
    for name, path in inputs.items():
        try:
            if name in ("compatibility", "player"):
                path = package_path(package, path.relative_to(package))
            docs[name] = read_json(path)
        except (OSError, ValueError, RecursionError):
            issue("input_invalid", name, "请提供可读的 UTF-8 JSON 对象，无重复键，大小不超过 1 MiB。")
    if len(docs) != len(inputs):
        return issues, None
    if generated and config.samefile(generated):
        issue("same_input", "generated", "请分别指定原始配置和工程生成的配置。")
        return issues, None

    meta, handoff = docs["compatibility"], docs["player"]
    if handoff.get("platform") != platform or not isinstance(meta.get(platform), dict):
        issue("wrong_platform", "package", "核对平台参数及 SDK、Player 所属平台。")
        return issues, None
    if handoff.get("unityPlayerExported") is not True or handoff.get("hostProvidesEasyARLicense") is not True:
        issue("player_invalid", "player", "请使用接入包配套的 Player 回执。")
    if platform == "ios" and not player_paths_match(package / "player"):
        issue("player_resource_paths", "player",
              "资源名与 Player 清单不符或无法核对。请在干净目录核验内层 SHA256SUMS，换用核验通过的包重新生成工程。")
    for key in ("runtime", "unityVersion"):
        if not isinstance(meta.get(key), str) or not meta[key] or handoff.get(key) != meta[key]:
            issue("player_mismatch", "player", "从同一份接入包重新准备 SDK 和 Player。", key)
    try:
        version = read_file(package_path(package, "sdk/ar-sdk/VERSION")).decode().strip()
    except (OSError, ValueError):
        version = None
    if (not version or version != meta.get("sdkVersion")
            or type(meta.get("schema")) is not int or meta["schema"] != 1):
        issue("sdk_mismatch", "compatibility", "核对 SDK 版本文件和兼容清单。")
    if "exampleContract" in meta:
        if issues:
            return issues, None
        try:
            profile = reader_example(package, platform, version, meta)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error):
            issue("book_source_mismatch", "package", "示例能力未知或文件不匹配。请使用同一份原始 ZIP 重新解压，并核对工具版本。")
            return issues, None
    else:
        # Pre-contract SDKs retain exact reviewed fingerprints and the original pinned fallback.
        try:
            profile = sample_profile(folder, platform)
        except (OSError, ValueError):
            profile = None
    if archive is not None:
        try:
            pinned_profile(package, platform, archive, pin, version or "", profile)
            if (not profile and meta.get("developmentMode") == "watermark"
                    and isinstance(meta.get("runtime"), str) and "-shared-protected-v1-" in meta["runtime"]
                    and trial_host(folder, platform)):
                profile = Example(platform, True, True, False, True, True)
        except (OSError, KeyError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error):
            issue("receipt_mismatch", "archive", "请核对原始 ZIP、下载页提供的 SHA-256 和解包目录。")
            return issues, None
    if archive is not None and not profile and not issues and meta.get("developmentMode") == "watermark" and (
            isinstance(meta.get("runtime"), str) and "-shared-protected-v1-" in meta["runtime"]):
        try:
            host = host_digest(folder, platform)
            engine_license = host in (SOURCE_HOSTS[platform], SOURCE_HOSTS_150[platform],
                                      SOURCE_HOSTS_X161[platform], SOURCE_HOSTS_X07[platform])
            auto_ticket = engine_license or host == SOURCE_HOSTS_X06[platform]
            if auto_ticket or host == SOURCE_HOSTS_140[platform]:
                if not source_matches(package, platform, version, auto_ticket):
                    raise ValueError
                profile = Example(platform, True, True, False, True, True, True, auto_ticket, engine_license)
        except (OSError, KeyError, ValueError, RuntimeError, EOFError, zipfile.BadZipFile, zlib.error):
            issue("book_source_mismatch", "package", "示例、阅读指南与原生库不匹配。请将同一构建的完整接入包解压到新目录，重新生成示例并核对实际链接的库。")
            return issues, None
    if not profile or profile.platform != platform:
        profile = None
        issue("unknown_example", "package", "无法识别示例。保留本地改动，用 --archive 和 --sha256 指定原始 ZIP 和下载页校验值再检查。仍无法识别时核对工具版本与同包说明。")
    if config is None:
        return issues, profile

    source, staged = docs["config"], docs.get("generated")
    for name, values in (("config", source), ("generated", staged)):
        if values and ("trialKey" in values or re.search(r"ark_dev_[A-Za-z0-9_-]{43}", json.dumps(values))):
            issue("trial_key_in_file", name, "删除配置中的联调 Key，仅在示例运行时输入。")
            return issues, profile
        # Normalize to the historical comparison schema only for reviewed hosts.
        if values is None:
            continue
        if "engineLicense" in values:
            if not profile or not profile.engine_license:
                issue("scan_field_unsupported", name, "这份接入包未确认支持新版 AR 识别配置字段。请沿用同包模板。")
                return issues, profile
            setting = values.pop("engineLicense")
            if not isinstance(setting, str) or values.setdefault("easyARLicense", setting) != setting:
                issue("scan_config", name, "请只保留一个字符串类型的 AR 识别配置。", "engineLicense")
                return issues, profile
        if name == "config" and profile and profile.engine_license:
            values.setdefault("easyARLicense", "")
    if source.get("mode") == "selfHosted":
        hosted_settings(package, profile, meta, source, staged, goal, issue)
        return issues, profile
    if staged is not None and staged.get("mode") == "selfHosted":
        issue("stale_fields", "generated", "工程仍使用自动领票模式。请按当前配置重新生成示例。", "mode")
        return issues, profile
    if "mode" not in source and staged is not None and staged.get("mode") == "trial":
        issue("stale_fields", "generated", "工程仍使用联调模式。请在新目录用自部署配置重新生成示例。", "mode")
        return issues, profile
    if "mode" in source or (staged is not None and "mode" in staged):
        trial_settings(package, profile, meta, source, staged, goal, issue)
        return issues, profile
    for name in ("config", "generated"):
        if name in docs:
            check_settings(docs[name], name, platform, meta.get("runtime"), profile, goal, now, issue)
    if profile and not profile.local_expiry and any(
        x and (x.get("grantExpiresAt") or x.get("allowOffline")) for x in (source, staged)
    ):
        issue("expiry_unsupported", "package", "此示例不执行本地到期策略。保持离线关闭，需本地到期时换用支持的接入包。", "grantExpiresAt")
    if staged is not None:
        changed = [key for key in FIELDS
                   if not (key == "grantExpiresAt" and profile and not profile.local_expiry)
                   and staged.get(key) != source.get(key, DEFAULTS.get(key))]
        if changed:
            action = ("先核对原始配置。同包、同应用标识且运行库一致时可按 README 用 --update-config 更新并重建。"
                      if profile and profile.update_config else "先核对原始配置。保留原工程，从干净副本重新准备并重建。")
            issue("stale_fields", "generated", action, *changed)
    return issues, profile


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default error can include a credential passed in place of a path.
        super().error("参数不完整或无效，使用 --help 查看。请只传本地文件路径，不传凭据内容。")


def self_test(as_json):
    """Exercise the installed checker in memory, without reading a project or a credential."""
    example = {key: "sample" for key in LABELS}
    example.update(endpoint="https://api.example.invalid", objectOrigins=["https://files.example.invalid"],
                   captureProfile="auto", allowOffline=False, readToken="", easyARLicense="")
    passed = True
    for platform in ("ios", "android"):
        for goal, expected in (("download", []), ("scan", ["license_required"])):
            issues = []
            check_settings(example, "config", platform, "example", Example(platform, True, True, False),
                           goal, 1, lambda code, *_: issues.append(code))
            passed = passed and issues == expected
    message = "ARK 自检通过" if passed else "ARK 自检失败"
    if as_json:
        print(json.dumps({"schema": 1, "scope": "self-test", "ok": passed}))
    else:
        print(message, "· 仅验证诊断程序，未检查项目配置、书权、构建或设备。")
    return 0 if passed else 1


PRODUCTS = {
    "ARK AR SDK": {"ios", "android"},
    "ARK Distribution": {"server", "lab", "cli"},
    "ARK AI Toolkit": {"ai"},
}


def catalog_report(path, archive, as_json):
    # The catalogue is data, never a source of paths, URLs or instructions.
    try:
        catalog = read_json(path)
        if set(catalog) != {"schema", "products"} or catalog["schema"] != 1:
            raise ValueError
        rows = catalog["products"]
        if not isinstance(rows, list) or len(rows) != len(PRODUCTS):
            raise ValueError
        seen, checks = set(), {}
        for row in rows:
            if set(row) != {"product", "version", "build", "files"}:
                raise ValueError
            name, files = row["product"], row["files"]
            if name in seen or name not in PRODUCTS or not isinstance(files, dict) or files.keys() != PRODUCTS[name]:
                raise ValueError
            seen.add(name)
            if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?", row["version"]):
                raise ValueError
            if not re.fullmatch(r"20[0-9]{6}\.[1-9][0-9]*", row["build"]):
                raise ValueError
            for kind, sha in files.items():
                if not re.fullmatch("[0-9a-f]{64}", sha) or sha in checks:
                    raise ValueError
                checks[sha] = (row, kind)
        if archive:
            if not archive.is_file() or archive.is_symlink():
                raise ValueError
            digest = hashlib.sha256()
            with archive.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            match = checks.get(digest.hexdigest())
            rows = [match[0]] if match else []
    except (KeyError, OSError, TypeError, ValueError, RecursionError):
        print(json.dumps({"schema": 1, "scope": "catalog", "error": "input_invalid"}) if as_json
              else "请核对产品清单和归档文件。")
        return 2
    if as_json:
        print(json.dumps({"schema": 1, "scope": "catalog", "products": rows,
                          "matched": match[1] if archive and rows else None,
                          "error": None if rows else "unknown_archive"}))
    elif not rows:
        print("归档与本清单不匹配。请核对交付记录，无法确定构建。")
    else:
        for row in rows:
            print(row["product"], row["version"], "· 构建", row["build"])
        if archive:
            print("摘要匹配", match[1])
    return 0 if rows else 1


def file_digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        return stream_digest(stream)


def stream_digest(stream):
    result = hashlib.sha256()
    for data in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(data)
    return result.hexdigest()


def ticket_support(profile):
    """This describes the reviewed sample, not a customer's linked binary."""
    if not profile or not profile.book_source:
        return "unknown"
    return "supported" if profile.auto_ticket else "unsupported"


def generated_android(root):
    if root.is_symlink():
        return False
    try:
        return package_path(root, "player/android-export/unityLibrary/src/main/assets/SDKExampleConfig.json").is_file()
    except (OSError, ValueError):
        return False


def inventory(root):
    """Check a clean extraction. Never execute package contents or follow links."""
    if root.is_symlink() or not root.is_dir():
        raise ValueError
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path
            if len(files) > 20000:
                raise ValueError

    outer = checksum_table(files["SHA256SUMS"])
    if not outer or set(outer) != set(files) - {"SHA256SUMS"}:
        raise ValueError
    inner = checksum_table(files["player/SHA256SUMS"])
    if not inner or inner != {key[7:]: val for key, val in outer.items()
                              if key.startswith("player/") and key != "player/SHA256SUMS"}:
        raise ValueError
    # Resolve only filenames enumerated by the filesystem, never text from the manifest.
    if any(file_digest(files[key]) != digest for key, digest in outer.items()):
        raise ValueError
    return outer


def linked_matches(package, linked, platform, profile):
    if platform == "android":
        version = read_file(package_path(package, "sdk/ar-sdk/VERSION")).decode().strip()
        binary = next(p for p in profile_files(platform, profile.reader, version) if p.endswith(".aar"))
        return file_digest(package_path(package, binary)) == file_digest(linked)
    if linked.is_symlink() or not linked.is_dir():
        return False
    prefix = "sdk/artifacts/ios/ARDistributionSDK.xcframework/"
    parts = [p for p in profile_files(platform, profile.reader) if p.startswith(prefix)]
    return all(file_digest(package_path(package, p)) == file_digest(package_path(linked, p[len(prefix):]))
               for p in parts)


def host_floor(path, platform, metadata):
    # Literal checks only. Build scripts, includes and substitutions never run.
    if path.is_symlink():
        raise ValueError
    text = read_file(path).decode()
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    if platform == "ios":
        key = r"IPHONEOS_DEPLOYMENT_TARGET"
        literal = r'\s*=\s*"?([0-9]{1,3}(?:\.[0-9]{1,2}){0,2})"?\s*;'
        required = metadata[platform]["minVersion"]
    else:
        key = r"minSdk(?:Version)?"
        literal = r'(?:\s*=\s*|\s+|\s*\(\s*)([0-9]{1,3})\s*\)?\s*;?'
        required = str(metadata[platform]["minApi"])
    lines = [line.split("//")[0].strip() for line in text.splitlines()]
    matches = [re.fullmatch(key + literal, line) for line in lines if re.match(key + r"\b", line)]
    if platform == "android":
        # A single literal is evidence only for that declaration. Never evaluate Gradle.
        code = "\n".join(lines)
        if (len(re.findall(r"\b" + key + r"\b", code)) != 1 or
                re.search(r"\b(productFlavors|flavorDimensions|buildTypes|androidComponents|"
                          r"applicationVariants|apply\s*(?:\(\s*)?from|minSdkPreview)\b", code)):
            return "unresolved"
    if not matches or not all(matches):
        return "unresolved"

    def parts(number):
        return tuple(int(v) for v in (number.split(".")+["0", "0"])[:3])
    return "below" if any(parts(m.group(1)) < parts(required) for m in matches) else "compatible"


def review(args):
    issues, checks = [], {}
    platform = args.platform
    def issue(code, source, action):
        issues.append(dict(code=code, source=source, fields=[], action=action))

    if args.sha256 and not args.audit:
        scope = "receipt"
        limits = "仅比较归档与指定回执，未验证回执来源、安装或授权。"
        try:
            matches = file_digest(args.archive) == args.sha256
        except (OSError, ValueError):
            matches = False
        checks["receipt"] = "match" if matches else "mismatch"
        if not matches:
            issue("receipt_mismatch", "archive", "归档不可读或校验值不一致。保留原件，核对项目交付记录后重新下载。")
    elif args.environment:
        import shutil
        tools = ("xcodebuild", "xcrun") if platform == "ios" else ("java", "javac")
        for tool in tools:
            checks[tool] = "available" if shutil.which(tool) else "missing"
            if checks[tool] == "missing":
                issue("tool_missing", tool, "请先核对本机开发工具与 PATH，未自动安装或调用。")
        scope = "environment"
        limits = "仅检查工具能否定位，未验证版本、许可、编译或真机。"
    else:
        scope = "audit"
        limits = "只读核对。包内一致性不能证明来源、最终链接结果、应用授权或真机兼容。"
        def inspect(root, origin):
            try:
                manifest = inventory(root)
                problems, profile = diagnose(root, platform, None, None, None, 0,
                                             args.archive if origin == "package" else None, args.sha256)
                if problems or not profile:
                    for problem in problems:
                        issues.append({**problem, "source": origin + "." + problem["source"]})
                    return None
                metadata = read_json(package_path(root, "sdk/compatibility.json"))
                return manifest, profile, metadata
            except (KeyError, ValueError, OSError, RecursionError):
                if platform == "android" and generated_android(root):
                    issue("generated_tree", origin, "检测到生成配置，无法验证原始目录。保留定制和私有配置，把原 ZIP 解到新目录重新 --audit。用 --linked 核对实际 AAR，另用 --config 和 --generated 比对配置。")
                    return None
                issue("inventory_invalid", origin, "核对原始 ZIP 回执，换用未生成示例的干净解包目录再测两层清单。")
                return None
        current = inspect(args.package, "package")
        checks["package"] = "verified" if current else "unverified"
        checks["sample_auto_ticket"] = ticket_support(current[1] if current else None)
        if current:
            manifest, profile, meta = current
            checks["interface"] = "reader" if profile.reader else "controller"
            if profile.book_source:
                checks["book_source"] = True
            if args.host:
                try:
                    result = host_floor(args.host, platform, meta)
                except (KeyError, TypeError, ValueError, OSError, AttributeError):
                    result = "unresolved"
                checks["host"] = result
                if result != "compatible":
                    issue("host_" + result, "host", "这里只检查静态声明。请对照兼容清单核对实际 target 或构建变体的最低系统版本，间接配置需检查构建系统解析结果。")
            if args.linked:
                try:
                    same = linked_matches(args.package, args.linked, platform, profile)
                except (ValueError, OSError, KeyError):
                    same = False
                checks["linked"] = "match" if same else "mismatch"
                if not same:
                    issue("linked_mismatch", "linked", "实际依赖与接入包不一致或无法读取，请核对链接位置和同批库。")
            if args.previous:
                previous = inspect(args.previous, "previous")
                checks["upgrade"] = "unknown"
                if previous:
                    old, old_profile, old_meta = previous
                    if old == manifest:
                        checks["upgrade"] = "identical"
                    elif any(meta.get(k) != old_meta.get(k) for k in ("runtime", "unityVersion", "easyARVersion")):
                        checks["upgrade"] = "replace_paired_player"
                    else:
                        checks["upgrade"] = "review_changed_files"
        if issues:
            checks.pop("interface", None)
            if args.previous:
                checks["upgrade"] = "unknown"
    hints = {"identical": "双层清单内容一致，若仅变更发布状态，无需重接。",
             "replace_paired_player": "运行依赖有变，保留原工程，在独立目录按同批 SDK、Player 和AR内容包重新验证。",
             "review_changed_files": "交付文件有变，先核对更新记录和本地定制，保留旧目录供回退。",
             "unknown": "无法确认升级路径，请核对同批交付，不猜测接口。"}
    advice = hints.get(checks.get("upgrade"))
    result = dict(schema=1, scope=scope, platform=platform, checks=checks,
                  issues=issues, advice=advice, limits=limits)
    if args.json:
        print(json.dumps(result))
    else:
        print(scope, platform or "", limits)
        for name, state in checks.items():
            print(name, state)
        if advice:
            print(advice)
        for item in issues:
            print(item["code"], item["source"], item["action"])
    return int(bool(issues))


def main():
    parser = Parser(prog="doctor.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--self-test", action="store_true", help="仅用内置样例验证诊断程序，不读项目文件")
    parser.add_argument("--inspect", action="store_true", help="仅识别接入包和可用接口，无需私有配置")
    parser.add_argument("--package", type=Path, help="已解压的单平台接入包根目录")
    parser.add_argument("--platform", choices=("ios", "android"))
    parser.add_argument("--config", type=Path, help="私有配置文件路径")
    parser.add_argument("--generated", type=Path, help="已生成的 SDKExampleConfig.json 路径")
    parser.add_argument("--goal", choices=("download", "scan"))
    parser.add_argument("--json", action="store_true", help="输出机器可读的诊断")
    parser.add_argument("--catalog", type=Path, help="读取开发者中心提供的产品清单")
    parser.add_argument("--archive", type=Path, help="按清单核对原始下载文件的 SHA-256")
    parser.add_argument("--environment", action="store_true", help="只检查本机开发工具能否定位")
    parser.add_argument("--audit", action="store_true", help="校验干净解包目录和两层清单")
    parser.add_argument("--host", type=Path, help="指定 project.pbxproj 或应用模块的 Gradle 文件")
    parser.add_argument("--linked", type=Path, help="指定工程实际引用的 xcframework 目录或 AAR 文件")
    parser.add_argument("--previous", type=Path, help="与上次交付的干净解包目录比较，预演升级")
    parser.add_argument("--sha256", help="与 --archive 合用，核对我的交付所示的归档回执")
    args = parser.parse_args()
    if args.sha256 is not None:
        if (not re.fullmatch("[a-f0-9]{64}", args.sha256) or not args.archive
                or args.environment or args.catalog or args.self_test):
            parser.error("invalid receipt mode")
        if not args.package:
            if any((args.audit, args.host, args.linked, args.previous, args.platform,
                    args.goal, args.config, args.generated, args.inspect)):
                parser.error("invalid receipt mode")
            return review(args)
    elif args.archive and not args.catalog:
        parser.error("archive needs a receipt")
    if args.audit or args.environment or args.host or args.linked or args.previous:
        if (args.audit == args.environment or not args.platform or args.inspect or args.self_test or
                args.goal or args.config or args.generated or args.catalog or
                (args.environment and any((args.package, args.host, args.linked, args.previous))) or
                (args.audit and not args.package)):
            parser.error("invalid review mode")
        return review(args)
    inputs = (args.package, args.platform, args.config, args.goal)
    if args.catalog:
        if not args.catalog or any(inputs) or args.generated or args.inspect or args.self_test:
            parser.error("catalog is independent")
        return catalog_report(args.catalog, args.archive, args.json)
    if args.self_test:
        if any(inputs) or args.generated or args.inspect:
            parser.error("self-test is independent")
        return self_test(args.json)
    if args.inspect:
        if not args.package or not args.platform or args.config or args.generated or args.goal:
            parser.error("inspect only needs package and platform")
    elif not all(inputs):
        parser.error("specify all inputs")
    try:
        issues, profile = diagnose(args.package, args.platform, args.config, args.generated, args.goal, int(time.time()),
                                   args.archive, args.sha256)
    except (OSError, ValueError, RecursionError):
        issues, profile = [{"code": "input_invalid", "source": "files", "fields": [], "action": "请核对文件状态。"}], None
    scope = "inspect" if args.inspect else ("compare" if args.generated else "preflight")
    if args.json:
        print(json.dumps({"schema": 1, "scope": scope, "platform": args.platform, "goal": args.goal,
                          "capabilities": {"sample_auto_ticket": ticket_support(profile if not issues else None)},
                          "example": {k: v for k, v in profile._asdict().items()
                                      if k not in ("book_trial", "book_source", "auto_ticket", "engine_license") or v} if profile else None, "limits": LIMITS, "issues": issues}))
    else:
        print({"inspect": "接入包核对", "compare": "配置比对", "preflight": "准备前核对"}[scope], "·", LIMITS)
        if not profile:
            print("自部署", "未确认示例能力。请核对原始 ZIP 和同包说明，勿按版本猜测。")
        if profile:
            if profile.book_source:
                print("统一接入", "联调用 ARSDKTrial，选书后通过 ARSDKBookSource 获取客户端。")
            if issues or not profile.book_source:
                print("自部署", "无法确认示例能否自动领票。请先核对原始 ZIP、同包说明与实际链接库。")
            elif profile.auto_ticket:
                print("自部署", '配置 mode 为 selfHosted，运行示例后输入测试账号的临时登录令牌，SDK 按书自动领票。')
            elif profile.book_source:
                print("自部署", "此示例不支持自动领票。沿用同包说明，或升级 SDK、Player 和示例后在新目录重建。")
            if profile.book_trial:
                print("实书联调", '配置 {"mode":"trial"}，运行示例后输入联调 Key 查询书单，无需部署分发服务。')
            print("书架接入", "可使用 ARSDKReader 或保留分步接口" if profile.reader else "使用 ARSDKReadingController 分步接口")
            print("示例能力", "可原位更新" if profile.update_config else "需重新准备",
                  "·", "支持本地到期" if profile.local_expiry else "不支持本地到期",
                  "·", "下载前需要 AR 识别授权" if profile.license_before_download else "仅下载可跳过 AR 识别配置")
        for item in issues:
            print(item["code"], item["source"], ", ".join(item["fields"]), item["action"])
        if not issues:
            print("未发现本次检查范围内的问题。")
    if any(x["code"] == "input_invalid" for x in issues):
        return 2
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
