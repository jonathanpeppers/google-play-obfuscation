#!/usr/bin/env python3
"""Generate Android libraries with live fields that R8 can rename and optimize."""

import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

PACKAGE = "net.dot.obfuscationpadding"
ENTRY = "Padding"
FIELDS_PER_CLASS = 100
SIZES = {"small": 10, "medium": 50, "large": 200}
OUTPUT = Path(__file__).resolve().parent / "build"


def class_source(package, name):
    # R8 removes fields that are never read and replaces fields that are never
    # written with constants, so set() writes and get() reads every field.
    fields = [f"paddingField{index:04}" for index in range(FIELDS_PER_CLASS)]
    lines = [f"package {package};", "", f"final class {name} {{"]
    lines += [f"\tstatic int {field};" for field in fields]
    lines.append("\tstatic void set (int value) {")
    lines += [f"\t\t{field} = value;" for field in fields]
    lines.append("\t}")
    lines.append("\tstatic int get () {")
    lines.append("\t\treturn " + "\n\t\t\t^ ".join(fields) + ";")
    lines.append("\t}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def entry_source(package, names):
    lines = [f"package {package};", "", f"public final class {ENTRY} {{"]
    lines.append("\tpublic static void set (int value) {")
    lines += [f"\t\t{name}.set (value);" for name in names]
    lines.append("\t}")
    lines.append("\tpublic static int get () {")
    lines.append("\t\treturn " + "\n\t\t\t^ ".join(f"{name}.get ()" for name in names) + ";")
    lines.append("\t}")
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

        names = [f"{ENTRY}{index:04}" for index in range(class_count)]
        files = {name: class_source(package, name) for name in names}
        files[ENTRY] = entry_source(package, names)
        sources = []
        for name, text in files.items():
            source = source_dir / f"{name}.java"
            (work / source).write_text(text, encoding="utf-8")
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
            archive.writestr("proguard.txt", keep_rule(package))
            archive.writestr("R.txt", "")

    print(f"{aar}: {class_count} classes with fields, {class_count * FIELDS_PER_CLASS} fields")


def keep_rule(package):
    return (
        f"-keep class {package}.{ENTRY} {{\n"
        "    public static void set(int);\n"
        "    public static int get();\n"
        "}\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sizes", nargs="*", choices=SIZES, help="sizes to generate (default: all)")
    args = parser.parse_args()
    for size in args.sizes or SIZES:
        build(size, SIZES[size])


if __name__ == "__main__":
    main()
