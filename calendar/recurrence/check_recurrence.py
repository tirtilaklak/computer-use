"""Check timed UTC schedules with extracted Simple Calendar Pro 6.22.2 methods.

Python 3.9+, curl, tar. Run with --private DIR --out FILE. Pass --offline to
require previously downloaded, verified files in DIR/cache. No Android SDK or
system Java needed. Run in a fresh private directory. Keep that directory out
of distributions. It contains dependencies, GPL source and build artifacts.

Only the expansion code runs. The editor and database do not run here. Values
are controlled inputs, including the hypothetical residual daily mask. Times
in the CSV are Unix seconds and open_ended records the stored limit setting.
"""

import argparse
import csv
import hashlib
import io
import os
import platform
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import tempfile


# Official Eclipse Temurin JREs. Digests from Adoptium's v3/assets/version
# endpoint for the 17.0.21.1+2 HotSpot release. Only the host archive is used.
JRE_BASE = ("https://github.com/adoptium/temurin17-binaries/releases/download/"
            "jdk-17.0.21.1%2B2/")
JRE = {
    "aarch64_mac": "398046289ca1acef2d3800d74c55a31f08b2fee32a17ee7c1c4e4ad7489f8311",
    "x64_mac": "5b92ba9954ca63470e896cb50acd17c94dc95d03208803617d04dc53ea2c845b",
    "x64_linux": "5a092a0bc21de4c3d855480edd7945be9cfe157b38cdb84dac280511893bb009",
    "aarch64_linux": "ed968eb2cde06ba38c3d957956cab7faced9181aaeebed4904f89e2e6efa8d11",
}

# SHA-256 pins computed after checking the publisher's Maven Central checksums.
MAVEN = "https://repo.maven.apache.org/maven2/"
JARS = {
    "org.jetbrains.kotlin:kotlin-compiler-embeddable:1.7.10":
        "470ba8941794f818a34b0a8f387ee27e44268e95a108322d18d9749ae345e22b",
    "org.jetbrains.kotlin:kotlin-stdlib:1.7.10":
        "e771fe74250a943e8f6346713201ff1d8cb95c3a5d1a91a22b65a9e04f6a8901",
    "org.jetbrains.kotlin:kotlin-script-runtime:1.7.10":
        "84bfc2aa4eec6768113930cdaef8b5b9f59ac4138fbca3b11300fff4d076950c",
    "org.jetbrains.kotlin:kotlin-reflect:1.7.10":
        "187c5e5a588a6ed18c3a41b54df138a5944121bdb396be1c3fa4abee67397955",
    "org.jetbrains.kotlin:kotlin-daemon-embeddable:1.7.10":
        "77c5f3ab1ed653a899e96835937a9daf3a46e496fdfa6915ff6d20b2953619a4",
    "org.jetbrains.kotlin:kotlin-stdlib-common:1.7.10":
        "19f102efe9629f8eabc63853ad15c533e47c47f91fca09285c5bde86e59f91d4",
    "org.jetbrains.intellij.deps:trove4j:1.0.20200330":
        "c5fd725bffab51846bf3c77db1383c60aaaebfe1b7fe2f00d23fe1b7df0a439d",
    "net.java.dev.jna:jna:5.6.0":
        "5557e235a8aa2f9766d5dc609d67948f2a8832c2d796cea9ef1d6cbe0b3b7eaf",
    "org.jetbrains:annotations:13.0":
        "ace2a10dc8e2d5fd34925ecac03e4988b2c0f851650c94b8cef49ba1bd111478",
    "joda-time:joda-time:2.11.0":
        "83b0a2f8b87520969317199f691a8252af672122b3d48944650adb9e3c265610",
}

# Commit IDs and whole-file digests. The first two build files identify the
# Kotlin version, application version and Simple Commons revision. The Commons
# build file identifies the Joda-Time version. No Gradle scripts are executed.
CALENDAR = "f8959bcfd437adee2f89c2abb1272e680ed9c697"
COMMON_REV = "71d66584bdbbf21c45d4fd83a327cc5df6035a07"
APP = "app/src/main/kotlin/com/simplemobiletools/calendar/pro/"
COMMONS = "commons/src/main/kotlin/com/simplemobiletools/commons/"
SOURCES = {
    "smodel": (APP + "models/Event.kt",
                "8f09ccb7a53a97fc0eadaa9dc11da8dcda9a54f377f40172007032460aca0e4b"),
    "sconstants": (APP + "helpers/Constants.kt",
                    "65a39f1b104b9c00efbc5a9437558a8b04453fcee2ca6e3122ad71932c0793aa"),
    "scconst": (COMMONS + "helpers/Constants.kt",
                 "b19ea321029b0762a82bd9d2e4fc390a52357affdebc265fa9cbd3ab1702f2ee"),
    "slong": (APP + "extensions/Long.kt",
               "2ab335cdf3dc05b6ce4bcccfd6f7a2ebbe7372ea50eb5da1ae87005a5c777fad"),
    "sx": (APP + "extensions/Int.kt",
            "fcd7b8fa1871653f8c6f87a66cd67107a12080339758ab910525a4c002bceeb9"),
    "sdate": (APP + "extensions/DateTime.kt",
               "e3dad42654a493910ee65763ebb3ba2389027b68100ccdb7ecb8e2d3eb72f0ed"),
    "sclock": (APP + "helpers/Formatter.kt",
                "4de44b79f7e3b739aa8a0108c1ecf6cb180d2f1b8d482ba42f47e08c895c2ce8"),
    "shelper": (APP + "helpers/EventsHelper.kt",
                 "a64f56f7049304b73fa16b2bb1aa2a3a33a6efab10aca443026228acc29bafc5"),
    "sbroot": ("build.gradle",
                "7a9ba3303fd67694cf3a7550d6e9b26e37c140779e0284ae422e8f66be272119"),
    "sbuild": ("app/build.gradle",
                "686f1b5c1176b7aeb24a3e548fed4628d9cd41f115fc650fa0a3ac36c0b3ee3d"),
    "scbuild": ("commons/build.gradle",
                 "a5d798609fce7231caaaa9e066263ce523b812c0eb393c134fa6405944326ae6"),
}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def inputs(cache, offline, log):
    """Fail closed on a missing offline file, tampering or upstream drift."""
    def fetch(url, digest, key=""):
        name = key + url.rsplit("/", 1)[1]
        target = cache / name
        if not target.exists():
            if offline:
                raise FileNotFoundError(target)
            with tempfile.TemporaryDirectory(dir=cache) as tmp:
                part = Path(tmp) / "download"
                subprocess.run([
                    "curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                    "--fail", "--silent", "--show-error", "--location", "--retry", "2",
                    "--max-time", "180", "--max-filesize", "60000000", "-o", str(part), url,
                ], check=True, stderr=log)
                require(sha256(part) == digest, "Download digest mismatch for " + name)
                part.replace(target)
        require(not target.is_symlink() and sha256(target) == digest,
                "Cache digest mismatch for " + name)
        print(digest, url, file=log, flush=True)
        return target

    system = {"Darwin": "mac", "Linux": "linux"}.get(platform.system())
    arch = {"arm64": "aarch64", "aarch64": "aarch64", "x86_64": "x64"}.get(platform.machine())
    host = f"{arch}_{system}"
    require(host in JRE, "Need macOS or glibc Linux on x86_64 or arm64")
    jre = fetch(JRE_BASE + f"OpenJDK17U-jre_{host}_hotspot_17.0.21.1_2.tar.gz", JRE[host])

    jars = {}
    for coord, digest in JARS.items():
        group, name, version = coord.split(":")
        rel = f"{group.replace('.', '/')}/{name}/{version}/{name}-{version}.jar"
        jars[name] = fetch(MAVEN + rel, digest)

    sources = {}
    for key, (path, digest) in SOURCES.items():
        root = "Simple-Commons/" + COMMON_REV if path.startswith("commons/") else "Simple-Calendar/" + CALENDAR
        url = f"https://raw.githubusercontent.com/SimpleMobileTools/{root}/{path}"
        sources[key] = fetch(url, digest, key + "-").read_bytes().decode("utf-8")
    require("kotlin_version = '1.7.10'" in sources["sbroot"], "Kotlin version mismatch")
    require("versionCode 238" in sources["sbuild"] and COMMON_REV[:10] in sources["sbuild"],
            "Calendar version mismatch")
    require("joda-time:joda-time:2.11.0" in sources["scbuild"], "Joda version mismatch")
    return jre, jars, sources


def assemble(sources, log):
    """Splice unchanged, one-based inclusive source ranges into a JVM harness."""
    def lines(key, *ranges):
        raw = sources[key].splitlines(keepends=True)
        blocks = []
        for a, b in ranges:
            require(1 <= a <= b <= len(raw), (key, a, b))
            block = "".join(raw[a-1:b])
            print("slice", key, a, b, hashlib.sha256(block.encode()).hexdigest(), file=log)
            blocks.append(block)
        return "\n".join(blocks)

    # The real flag update is retained. We supply a deterministic clock for
    # the presentation flag and substitute its bit setter. No date/limit
    # decision depends on this flag. A HashMap replaces AndroidX's key lookup.
    # The shortened data class preserves field types and Kotlin copy behavior
    # for every field that affects these methods. No Room, UI or sync code.
    sections = [
        """import org.joda.time.*
import org.joda.time.format.DateTimeFormat

typealias LongSparseArray<T> = HashMap<Long, T>
fun getNowSeconds(): Long = DateTime.parse("2023-10-15T15:34:00Z").millis / 1000L
fun Int.addBitIf(enabled: Boolean, bit: Int) = if (enabled) this or bit else this and bit.inv()
""",
        lines("sconstants", (69, 72), (146, 153)),
        lines("scconst", (328, 335)),
        lines("sdate", (5, 5)),
        lines("sx", (7, 7)),
        lines("slong", (6, 10)),
        "object Formatter {",
        lines("sclock", (13, 13), (93, 94), (100, 106), (124, 131)),
        "}",
        """data class Event(
    var id: Long?, var startTS: Long, var endTS: Long,
    var repeatInterval: Int, var repeatRule: Int, var repeatLimit: Long,
    var flags: Int = 0, var color: Int = 0,
    var repetitionExceptions: ArrayList<String> = arrayListOf()
) {""",
        lines("smodel", (50, 142), (172, 187), (196, 200)),
        "}",
        # One fresh local master replaces the DB lookup. Keep the original
        # sign dispatch, date and count loops, and excluded-date filter.
        """object Expansion {
    fun expand(master: Event, fromTS: Long, toTS: Long): List<Event> {
        val events = listOf(master.copy())""",
        lines("shelper", (492, 504), (506, 546), (548, 598)),
        """    fun visible(master: Event, fromTS: Long, toTS: Long): List<Event> {
        var events = ArrayList(expand(master, fromTS, toTS))""",
        lines("shelper", (399, 403)),
        """        return events
    }
}""",
        DRIVER,
    ]
    return "\n".join(sections) + "\n"


DRIVER = r"""
fun main() {
    DateTimeZone.setDefault(DateTimeZone.UTC)
    check(DAY == 86400 && WEEK == 604800 && EVERY_DAY_BIT == 127)
    check(MONDAY_BIT == 1 && SUNDAY_BIT == 64)
    generateSequence(::readLine).forEach { line ->
        val x = line.split(' ')
        val master = Event(42L, x[1].toLong(), x[2].toLong(), x[3].toInt(),
                           x[4].toInt(), x[5].toLong())
        val from = x[6].toLong()
        val until = x[7].toLong()
        if (x[8] != "-") master.repetitionExceptions.add(x[8])
        check(!master.getIsAllDay() && master.repeatInterval > 0)
        val snapshot = master.copy()
        val raw = Expansion.expand(master, from, until)
        val shown = Expansion.visible(master, from, until)
        check(master == snapshot)
        if (master.repetitionExceptions.isEmpty()) check(raw == shown)
        check((raw + shown).all { it.id == 42L && !it.isPastEvent })
        fun encode(events: List<Event>) = events.joinToString(" ") { it.startTS.toString() + "/" + it.endTS }
        println(listOf(x[0], encode(raw), encode(shown)).joinToString("\t"))
    }
}
"""


def expand(jre, jars, sources, requests, run, log):
    source = run / "Schedule.kt"
    source.write_bytes(assemble(sources, log).encode())
    print("Generated Kotlin SHA-256", sha256(source), file=log)
    arch = "aarch64" if platform.machine() in ("arm64", "aarch64") else "x64"
    print("Host", platform.system(), arch, "Python", platform.python_version(), file=log)
    # Extract only the digest-verified archive into an empty private directory.
    # A second invocation compiles afresh and rechecks every cached input.
    with tempfile.TemporaryDirectory(dir=run) as tmp:
        subprocess.run(["tar", "-xzf", str(jre), "-C", tmp], check=True, stderr=log)
        home = Path(tmp) / "jdk-17.0.21.1+2-jre"
        if platform.system() == "Darwin":
            home = home / "Contents" / "Home"
        env = dict(HOME=tmp, TMPDIR=tmp, JAVA_HOME=str(home), PATH=os.defpath,
                   TZ="UTC", LANG="en_US.UTF-8")
        java = [
            str(home / "bin/java"), "-XX:-UsePerfData", "-Xmx384m",
            "-Duser.home=" + tmp, "-Djava.io.tmpdir=" + tmp, "-Duser.timezone=UTC",
            "-Dfile.encoding=UTF-8", "-Djava.awt.headless=true",
        ]
        flags = dict(env=env, cwd=run, stderr=log, check=True, timeout=180)
        subprocess.run(java + ["-version"], stdout=log, **flags)
        compiler_cp = os.pathsep.join(str(p) for p in jars.values())
        runtime_cp = os.pathsep.join(str(jars[k]) for k in ("kotlin-stdlib", "joda-time"))
        target = Path(tmp) / "check.jar"
        args = [
            "-cp", compiler_cp, "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", "-version",
            "-no-stdlib", "-no-reflect", "-jvm-target", "1.8", "-classpath", runtime_cp,
            source.name, "-d", str(target),
        ]
        print("Compiler arguments", args, file=log, flush=True)
        subprocess.run(java + args, stdout=log, **flags)
        require(target.is_file(), "No compiled classes produced")
        print("Compiled JVM archive SHA-256", sha256(target), file=log, flush=True)
        payload = "\n".join(requests) + "\n"
        (run / "requests.txt").write_text(payload)
        result = subprocess.run(java + ["-cp", str(target) + os.pathsep + runtime_cp, "ScheduleKt"],
                                input=payload, stdout=subprocess.PIPE, text=True, **flags)
        (run / "observed.tsv").write_text(result.stdout)
        return result.stdout.splitlines()


# Explicit civil dates and day positions supply a separate oracle. No call to
# the checker or to a Python recurrence library. Day zero through day 14.
WINDOWS = {
    "2023-10-16": (
        "10-16 10-17 10-18 10-19 10-20 10-21 10-22 10-23 10-24 10-25 10-26 10-27 10-28 10-29 10-30",
        1, [0, 1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 14], [0, 1, 2, 3, 4, 5, 6, 14],
    ),
    "2023-10-22": (
        "10-22 10-23 10-24 10-25 10-26 10-27 10-28 10-29 10-30 10-31 11-01 11-02 11-03 11-04 11-05",
        64, [1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13], [0, 8, 9, 10, 11, 12, 13, 14],
    ),
}


def timestamp(day, clock):
    return int(datetime.fromisoformat(day + "T" + clock + "+00:00").timestamp())


def fixtures():
    for day, (window, mask, no_sunday, alternate) in WINDOWS.items():
        dates = ["2023-" + token for token in window.split()]
        daily = list(range(15))
        weekly = [0, 7, 14]
        start = timestamp(day, "09:00")
        tomorrow = timestamp(dates[1], "23:59:59")
        late = timestamp("2023-11-06" if mask == 1 else "2023-11-12", "23:59:59")
        require(len(dates) == 15 and dates[0] == day, "Bad control calendar")
        require(late == start + 21*86400 + 53999, "Bad late bound")
        for name, interval, rule, limit, positions in [
            ("daily",             86400,  0,    0,        daily),
            ("count_two",         86400,  0,   -2,        [0, 1]),
            ("until_tomorrow",    86400,  0,    tomorrow, [0, 1]),
            ("until_late",        86400,  0,    late,     daily),
            ("all_days",          604800, 127,  0,        daily),
            ("no_sunday",         604800, 63,   0,        no_sunday),
            ("alternate_weeks",   1209600,127,  0,        alternate),
            ("stale_mask",        86400,  mask, 0,        daily),
            ("wrong_duration",    86400,  0,    0,        daily),
            ("weekly",            604800, mask, 0,        weekly),
            ("weekly_count_two",  604800, mask,-2,        [0, 7]),
            ("weekly_until_late", 604800, mask, late,     weekly),
        ]:
            end_time = "09:45" if name == "wrong_duration" else "09:30"
            fields = (day + "/" + name, start, timestamp(day, end_time), interval, rule, limit)
            expected = [(timestamp(dates[i], "09:00"), timestamp(dates[i], end_time)) for i in positions]
            bounds = (timestamp(day, "00:00"), timestamp(dates[-1], "23:59:59"), "-")
            yield fields, bounds, expected, expected, True

        # Supplemental checks use a separate window or an excluded date. Keep
        # these out of the 24-row table joined to the controlled SQLite rows.
        for name, interval, rule, limit, lo, hi, offsets, exclude in [
            ("at_cutoff",      86400,  0,    start + 86400, 0, 2,  [0, 1], None),
            ("before_cutoff",  86400,  0,    start + 86399, 0, 2,  [0],    None),
            ("past_count",     604800, mask,-2,            8, 14, [],     None),
            ("after_daily",    86400,  0,    late,          21,22, [21],   None),
            ("open_daily",     86400,  0,    0,             21,22, [21,22],None),
            ("after_weekly",   604800, mask, late,          21,28, [21],   None),
            ("open_weekly",    604800, mask, 0,             21,28, [21,28],None),
            ("excluded_day",   604800, 127,  0,             0, 2,  [0,1,2],1),
        ]:
            fields = (day + "/" + name, start, start + 1800, interval, rule, limit)
            exception = "-" if exclude is None else dates[exclude].replace("-", "")
            midnight = timestamp(day, "00:00")
            bounds = (midnight + lo*86400, midnight + (hi+1)*86400 - 1, exception)
            expected = [(start + i*86400, start + i*86400 + 1800) for i in offsets]
            visible = [p for i, p in zip(offsets, expected) if i != exclude]
            yield fields, bounds, expected, visible, False


def check(cases, observations, log):
    def decode(values):
        return [tuple(map(int, pair.split("/"))) for pair in values.split()]

    require(len(observations) == len(cases) == 40, "Missing controls")
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["case_id", "start_ts", "end_ts", "repeat_interval", "repeat_rule", "repeat_limit",
                     "open_ended", "occurrence_count", "starts_utc", "ends_utc"])
    seen = set()
    for (fields, bounds, expected, visible, report), line in zip(cases, observations):
        key, raw, shown = line.split("\t")
        require(key == fields[0] and key not in seen, "Unexpected output key " + key)
        seen.add(key)
        pairs = decode(shown)
        require(decode(raw) == expected and pairs == visible, (key, expected, visible, line))
        print("PASS", key, "raw", len(expected), "visible", len(pairs), file=log)
        if report:
            starts = " ".join(str(a) for a, _ in pairs)
            ends = " ".join(str(b) for _, b in pairs)
            writer.writerow([*fields, int(fields[-1] == 0), len(pairs), starts, ends])
    require(output.getvalue().count("\n") == 25, "Unexpected table size")
    return output.getvalue().encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    root = args.private.resolve()
    cache = root / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    print("Private build record", run, flush=True)
    cases = list(fixtures())
    requests = [" ".join(map(str, (*fields, *bounds))) for fields, bounds, *_ in cases]
    with (run / "compile.log").open("w") as log:
        print("Harness SHA-256", sha256(Path(__file__)), file=log)
        print("UTC start", datetime.now(timezone.utc).isoformat(), file=log)
        jre, jars, sources = inputs(cache, args.offline, log)
        observed = expand(jre, jars, sources, requests, run, log)
        data = check(cases, observed, log)
        if args.out.exists():
            require(args.out.read_bytes() == data, "Output differs from existing " + str(args.out))
        else:
            with args.out.open("xb") as out:
                out.write(data)
        print("Controls SHA-256", sha256(args.out), file=log)
        print("UTC end", datetime.now(timezone.utc).isoformat(), file=log)
    print("Verified 24 timed schedules and 16 additional checks.", sha256(args.out))


if __name__ == "__main__":
    main()
