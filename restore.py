"""Restore the exact R01 technical ZIP locally. Python 3.9+, stdlib; no network."""
import argparse
from pathlib import Path
from hashlib import sha256
import os
import shutil
import sys

NAME = "BB1489_FW6598_R01_Technical.zip"
LENGTH = 6087434658
FULL = "fb28c9fb9a043f6664ca74a3dc9a3cf56edadad6eb3b70d814a5b5f7e1f50952"
PART = 96 * 1024**2
DIGESTS = (
    "99b2d8424838abd875c8c105346380febbd1442d3cca3a3b95df53b008ad3632",
    "4ad46ff29bec78c6a3e1e9126e269297e9cd937d8b217380e7acaa9187c67425",
    "4863b80e8814c55cd50ff98a9e0c828115638e5b316b2d35510907bde00b5ba3",
    "e8a6c4cf63dea73db85a53a26e0bd5839ac5c71fcde439bd6b4e9fcfa0eeedbb",
    "4a8427184390b7c2c21908e13c72ffb0c1042740d2c04dfe1a1293bb20e8bf69",
    "471f7bd468ef5755f99b252059d5a1431663736657bcb8697ede19b68a259100",
    "d36a366205cdcc4d13da64286bd917212cb31c51d5c8b22a51d6698481377fc7",
    "42ea3c2894e6ff3f403266ec93edd7f4e87e6a7a437c34b92ccb58d345542f47",
    "05a5f8130613218b6e8da70f45da36ec05520e155192add1722e92c259330f64",
    "ac7deab190825fea943d1234132b6ac72c7e4f6267a19c553cb6cfe73e0df4e3",
    "237cf67a9c786792d3f469a12bb0c2529fa47d7cc1f01a37be86ce250a7138b8",
    "baa69f49dbe132787115130a4083d299257bcbee4fb56c89d212282dba2487c9",
    "a2bc3ae2af06fb167dc109fd1647a531d87916428a05759dce17f42f052e0cb1",
    "57b972246c5b8166b6b1cade11b3a920a11c8323d6ad8fc81390290a113de38b",
    "dd7bdd46080940f50fc7961f11869b1c46b45483895d7155a032e64981865af4",
    "600523205a06c8fd0c9a534ccd16e966c46ab25be263a61922f06d55adde9476",
    "8648a4915fdd115ea3f765542df96fe6672752d5959ebcfaa356b43ef5b2cf14",
    "6a04e0e1863b0b7501546124224a9c026fc0790536b26e56f8f75479225f4420",
    "0f936bc6fc2ab2c55f8e52596ad154a3656eab9db38cd3f07e642e3c33a2c329",
    "e6d50f42e2c8589bed9fe13c04265648c435e055b4ace06b201a2925d820e658",
    "179a5f8df3efdd30293d996b42170f69172f0bbe5bd1955108e192d50ffb923c",
    "4152b89a17414daf3d5db8e165799d0239942958407c3eb6ea089de8824bbcde",
    "cb9172563619df43d1b6673e885e079e174eb0e4d3e874ec8b76df9b99b90fce",
    "218e9090f08ebc234a633c283005ffc6898eedd95a161ad8ec8e21724a0a244e",
    "e94bf0734544b9d459540b23f497052de2358bf200533c488e93a7bb2a37d7a0",
    "17aa944dbc37a0edc8b0e7b676e35cea25103e49336f6d06aca5b32f04b7fa82",
    "34ac54730a58385229c615a56506984f33a58518d0f66550791efdfd19aa4d9d",
    "b4b114ec0ec1c920adb2627f2c7bc8c211e80170a846067440a70d5bcc8c05bf",
    "d8a0fa956b073be7abfc33934fddf979b35d88386e0dfc9184ac4db191a08012",
    "2b5529a9b459a7ea56466500e84ad7c5c31679ceaf722a0e2771725ba673d8a2",
    "5d88a530ca1e4063d01dc45d4f7a7dfa3fb62182fa95c82725112e5c881acb72",
    "a44f04ee5a216abd9b7f0ffd6524c29b43c6cb5fe22ceb6a1a518b37ea93bab0",
    "216a0c869c8679d18d9805cb93cccfb8f87bdc9125283ebd668343ef2479f248",
    "06d1f33aa40c805fb91c54a805ab000011e3bf7d1e84dfb94495c2812a4aff43",
    "9f9a55646e427fbf4d8c89d1a13a497ac8c72071330dff6b52268b4bb67a5a24",
    "a2d6b5b19f496e37b78914f07303801a5b0ba98c0be762b85568b034a517ab13",
    "2077cd54f3986e6d352ddaa5506b8be294c1b9892a470f3a006fcd2027f9ba6e",
    "5f8264479b99ae0353e999de47f17497c0f1a211c67191495186f4ba5e8cc7ab",
    "97b3b4c61da61d821ddfce55f46920d5da3608339e9d16f2a0da861753f5f11a",
    "49b4d4041f6484ebc43bc3096ca878e0ca1fb034ba0758045a90a3c22d84f241",
    "bd2f5a70dbcebd5741ba5164dd77c893665e5d16045b6db1d1fa93600eac3a87",
    "7d085349de0b65f9b03e22bdf34cffaceba4245e7b6f0a386b930057b869608c",
    "2e9aa7fecfd930bc8f0438d4f0c3356111067161b5c5510a86737827fa528b0d",
    "14429934caa4dbd49d21ddd4c6906aa077985550c4840b8778a8a10d7fcac134",
    "95049c4402433bb37aaf859011179cc0ad47f6d23cd567fb62dc6f60131b21d2",
    "151f6f86f2a1c740d57d7691faa450ecae1117f749e2635766784eea72e02955",
    "1aef967b5a981a9fe8ffffc074f0d83e3d052e03909b31932877290428b91efa",
    "09968c2337a869ed17cd5759226e0617e1ddf36d2be004c601a296cf30dce6cb",
    "d96501c87e17d57dfa0ecb5330166acc0c28e7125d50a960d6050c59569e3c61",
    "87026f77ec2a4c47126b73ed0ed621889b8d0e8abafd727bce7d8b26ac27a1b9",
    "055349567c1bef0360df10867695d41e2cebe901adb0af9d81f1758967c0a6c2",
    "10313f96e31ed67a348d8dde4e49ebee2116fed0083aebd1f459da1bb4d16edd",
    "8b6f551630b1e6866979d2e39c66773f24f6606935c6fff23306a5f94cafe4cb",
    "4ffc8092822c57fd6b23e733ad5cb7ac169d2063ba139af607adc9e2e1fad37b",
    "7fd25670edc7f858839d29b159995d46bdfe2dd2fc671afd9310fbe3797e9750",
    "61eb8c4b6a303416b9d087f3843cf4457f7bc59dde3a1a64220c7da023b83f7c",
    "8f230fd25ff561c7378eb02e3a66d735faee44c4e66ff1d663b82d5cd4200e60",
    "976cdc2f31c730fe27674885c5c19ba42a846b89fef94cdbc2fb9b2b663e3448",
    "07474d608c00f51d1e5d85acb86358a79dfce0aa5f697c1abfe17d7641ec797a",
    "86bf80ed5932315b663f8fff9ca9863f927c8e3cb9a9e06b37edb0610b065616",
    "ecd8ed6a648d07b15c7e918ddf94d75d3ab77c3c4921403d9a863dbc35d824fb",
)

def pieces():
    for i, digest in enumerate(DIGESTS, 1):
        yield f"{NAME}.{i:03d}", min(PART, LENGTH-(i-1)*PART), digest

def copy_checked(source, target=None):
    checksum = sha256()
    count = 0
    for name, need, expected in pieces():
        h = sha256()
        n = 0
        with source(name) as volume:
            while True:
                block = volume.read(2*1024*1024)
                if not block:
                    break
                n += len(block)
                if n > need:
                    raise ValueError(f"Unexpected extra bytes: {name}")
                h.update(block)
                checksum.update(block)
                if target is not None and target.write(block) != len(block):
                    raise IOError("Incomplete write")
        if n != need or h.hexdigest() != expected:
            raise ValueError(f"Download this part again: {name}")
        count += n
    if count != LENGTH or checksum.hexdigest() != FULL:
        raise ValueError("Full archive check failed")
    return checksum.hexdigest()

def restore(folder, check=False):
    folder = Path(folder)
    final = folder / NAME
    partial = folder / (NAME + ".assembling")
    if not check and (final.exists() or partial.exists()):
        raise FileExistsError("Output exists. Move it first, or run with --check only.")
    for name, need, _ in pieces():
        p = folder / name
        if not p.is_file() or p.stat().st_size != need:
            raise ValueError("Missing part or wrong size: " + name)
    def readfile(name):
        return (folder / name).open('rb')
    if check:
        return copy_checked(readfile)
    if shutil.disk_usage(folder).free < LENGTH + 1048576:
        raise OSError("Not enough free space to create the ZIP.")
    new = False
    try:
        with partial.open('xb') as target:
            new = True
            h = copy_checked(readfile, target)
            target.flush()
            os.fsync(target.fileno())
        if partial.stat().st_size != LENGTH:
            raise IOError("Unexpected output length")
        saved = sha256()
        with partial.open("rb") as f:
            for b in iter(lambda: f.read(2*1024*1024), b""):
                saved.update(b)
        if saved.hexdigest() != FULL:
            raise IOError("Output read-back failed")
        if os.name == "nt":
            partial.rename(final)  # Windows fails if the destination exists.
        else:
            os.link(partial, final)  # Does not overwrite an existing file.
            partial.unlink()
        new = False
        return h
    finally:
        if new:
            partial.unlink(missing_ok=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--check", action="store_true", help="verify without writing")
    args = p.parse_args()
    try:
        digest = restore(args.folder, args.check)
    except (ValueError, OSError) as e:
        sys.exit(f"STOP: {e}")
    print("Verified" if args.check else "Restored and verified", NAME, digest)
