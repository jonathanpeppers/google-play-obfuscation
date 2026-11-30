#!/usr/bin/env python3
"""Generate Android libraries with private members that R8 can rename."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

PACKAGE = "net.dot.obfuscationpadding"
METHODS_PER_CLASS = 100
FIELDS_PER_CLASS = 20
SIZES = {"small": 10, "medium": 50, "large": 200}
OUTPUT = Path(__file__).resolve().parent / "build"


def class_source(package, name):
    lines = [f"package {package};", "", f"public final class {name} {{"]
    for index in range(FIELDS_PER_CLASS):
        lines.append(f"\tprivate static int paddingField{index:04};")
    for index in range(METHODS_PER_CLASS):
        lines.append(f"\tprivate static void paddingMethod{index:04} () {{ }}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def build(size, class_count):
    package = f"{PACKAGE}.{size}"
    java_home = os.environ.get("JAVA_HOME")
    javac = Path(java_home) / "bin" / ("javac.exe" if os.name == "nt" else "javac") if java_home else "javac"

    with tempfile.TemporaryDirectory(prefix="obfuscation-padding-") as directory:
        work = Path(directory)
        source_dir = Path("src").joinpath(*package.split("."))
        (work / source_dir).mkdir(parents=True)
        (work / "classes").mkdir()

        sources = []
        for index in range(class_count):
            name = f"Padding{index:04}"
            source = source_dir / f"{name}.java"
            (work / source).write_text(class_source(package, name), encoding="utf-8")
            sources.append(source.as_posix())

        (work / "sources.txt").write_text("\n".join(sources), encoding="utf-8")
        subprocess.run(
            [str(javac), "--release", "8", "-d", "classes", "@sources.txt"],
            cwd=work,
            check=True,
        )

        jar = work / "classes.jar"
        with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted((work / "classes").rglob("*.class")):
                archive.write(path, path.relative_to(work / "classes").as_posix())

        OUTPUT.mkdir(exist_ok=True)
        aar = OUTPUT / f"obfuscation-padding-{size}.aar"
        manifest = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{package}">\n'
            '    <uses-sdk android:minSdkVersion="21" />\n'
            '</manifest>\n'
        )
        with zipfile.ZipFile(aar, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("AndroidManifest.xml", manifest)
            archive.write(jar, "classes.jar")
            archive.writestr("proguard.txt", f"-keep,allowobfuscation class {package}.** {{ *; }}\n")
            archive.writestr("R.txt", "")

    print(f"{aar}: {class_count} classes, {class_count * METHODS_PER_CLASS} methods, "
          f"{class_count * FIELDS_PER_CLASS} fields")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sizes", nargs="*", choices=SIZES, help="sizes to generate (default: all)")
    args = parser.parse_args()
    for size in args.sizes or SIZES:
        build(size, SIZES[size])


if __name__ == "__main__":
    main()
