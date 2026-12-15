"""Check the bundled styles against the official ICML 2027 author kit.

The kit's digests are recorded in ``ICML2027_STYLE_DIGESTS.json`` so this runs
offline: the record is the evidence, and this script is what keeps the claim
honest rather than asserted. ``--download`` re-fetches the kit and checks the
record itself, which is what to run before any ICML submission.

    python3 reproduce/check_styles.py             # offline, against the record
    python3 reproduce/check_styles.py --download  # re-fetch the kit and verify

Note that the archive's own digest is not the evidence and is expected to move:
the kit has been repacked at least once without any style file changing. The
five file digests are what this compares.
"""
import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "ICML2027_STYLE_DIGESTS.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def from_kit(url):
    """The five style files' digests, read out of a freshly downloaded kit."""
    with urllib.request.urlopen(url, timeout=120) as response:
        raw = response.read()
    found = {}
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        for entry in archive.namelist():
            name = Path(entry).name
            # The kit ships a __MACOSX/ shadow of every file; those are resource
            # forks, not the files themselves.
            if entry.startswith("__MACOSX/") or name.startswith("._"):
                continue
            if name in json.loads(RECORD.read_text())["files"]:
                found[name] = hashlib.sha256(archive.read(entry)).hexdigest()
    return found, {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--download", action="store_true",
                        help="re-fetch the kit and check the record against it")
    args = parser.parse_args()

    record = json.loads(RECORD.read_text())
    wanted = record["files"]

    delivered, mismatched, absent = {}, [], []
    for name, want in sorted(wanted.items()):
        path = ROOT / name
        if not path.is_file():
            absent.append(name)
            continue
        got = digest(path)
        delivered[name] = got
        if got != want:
            mismatched.append({"file": name, "recorded": want, "delivered": got})

    report = {
        "what": "The bundled styles, against the official ICML 2027 kit's digests.",
        "record": RECORD.name,
        "kit_downloaded": record.get("downloaded"),
        "styles_checked": len(wanted),
        "delivered_match_the_kit": not mismatched and not absent,
        "absent": absent,
        "mismatched": mismatched,
    }

    if args.download:
        try:
            fresh, archive = from_kit(record["kit_url"])
        except Exception as problem:            # network, TLS, 404, bad zip
            report["download"] = {"ok": False, "error": f"{type(problem).__name__}: {problem}"}
            report["status"] = "PASS (offline only)" if report["delivered_match_the_kit"] else "FAIL"
            print(json.dumps(report, indent=2))
            # A kit that will not download is not a failure of this package.
            sys.exit(0 if report["delivered_match_the_kit"] else 1)
        missing = sorted(set(wanted) - set(fresh))
        moved = [{"file": n, "recorded": wanted[n], "kit_now": fresh[n]}
                 for n in sorted(set(wanted) & set(fresh)) if fresh[n] != wanted[n]]
        report["download"] = {
            "ok": True,
            "url": record["kit_url"],
            "archive_now": archive,
            "archive_differs_from_record": archive != record.get("archive_as_downloaded"),
            "styles_found_in_kit": len(fresh),
            "not_found_in_kit": missing,
            "record_disagrees_with_kit": moved,
            "note": "A changed archive digest with no changed style file means the "
                    "kit was repacked, not revised.",
        }
        if missing or moved:
            report["status"] = "FAIL"
            print(json.dumps(report, indent=2))
            sys.exit(1)

    report["status"] = "PASS" if report["delivered_match_the_kit"] else "FAIL"
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["delivered_match_the_kit"] else 1)


if __name__ == "__main__":
    main()
