# Google Play obfuscation

Generate Android libraries with fields that no keep rule keeps. These
libraries are intended to experiment with the obfuscation, optimization, and
shrinking percentages reported by Google Play. They contain no useful
application code and do not improve the security of your application. See
[Results](#results) for the scores that R8 reports. Their effect on the scores
in Google Play has not been verified.

Google reports separate optimization, obfuscation, and shrinking scores. Its
[Android vitals thresholds](https://developer.android.com/google/play/vitals#dex_code_optimization)
are 25% for each score for apps with more than 10 MB of uncompressed DEX code
and games with more than 50 MB. Google notes that low scores may affect store
visibility starting in February 2027.

The [R8 Configuration Analyzer documentation](https://developer.android.com/topic/performance/app-optimization/r8-configuration-analyzer#understand-report)
describes obfuscation for classes, methods, and fields. R8 counts only the
classes, methods, and fields that remain after shrinking. Each item lowers a
score only if a keep rule prevents that action on the item.

Each library has one public class, `Padding`, with two static methods. The
methods write to and read from 100 `static int` fields in each of the other
classes. Because the fields are written and read, R8 cannot remove them or
replace them with constants. Only `Padding.set(int)` and `Padding.get()` are
kept. The keep rules allow R8 to rename, optimize, and remove all other
classes, methods, and fields, so they increase all three scores.

## Generate

Install Python 3 and a JDK that supports `javac --release 8` (JDK 9 or later).
Set `JAVA_HOME` to the JDK directory, or put `javac` on `PATH`.

```shell
python generate.py
```

The command writes these files to `build/`:

| Library | Classes with fields | Fields |
|---|---:|---:|
| `obfuscation-padding-small.aar` | 10 | 1,000 |
| `obfuscation-padding-medium.aar` | 50 | 5,000 |
| `obfuscation-padding-large.aar` | 200 | 20,000 |

Each library also contains the `Padding` class.

To generate only one size, pass `small`, `medium`, or `large`, for example:

```shell
python generate.py medium
```

## Use

Choose one `.aar` and include it in an Android app that uses R8. For example,
copy it into a .NET for Android application project. The Android SDK includes
the file automatically. Add this to the project file to disable C# bindings:

```xml
<ItemGroup>
  <AndroidLibrary Update="obfuscation-padding-medium.aar" Bind="false" />
</ItemGroup>
```

If default Android items are disabled, use `Include` instead of `Update`.
.NET MAUI projects disable default Android items, so they need `Include`.

Each library includes one consumer ProGuard rule:

```proguard
-keep class net.dot.obfuscationpadding.medium.Padding {
    public static void set(int);
    public static int get();
}
```

The rule keeps only the `Padding` class and its two methods. The app does not
need to call them. R8 keeps the fields because the kept methods use them, but
it can rename them. Other rules in the app can still prevent renaming or
optimization. With `AndroidR8ObfuscationMode=private-members` (the default),
class names remain unchanged but the fields are renamed. Check the R8 mapping
file for your build and Google Play's report to see the effect. Google's
[DEX code optimization guide](https://developer.android.com/google/play/vitals/code-optimization)
also recommends running `android analyze yourapp.aab` to obtain the scores
reported by Android vitals. The retained code increases app size.

## Results

These scores come from `BUNDLE-METADATA/com.android.tools/r8.json` in the
`.aab` of Release builds of the `dotnet new android` and `dotnet new maui`
templates. The builds used .NET 11 (Android workload 37.2.31), R8 9.5.26, and
`AndroidLinkTool=r8`. Each score is 100 minus the matching `no...Percentage`
value in the file. The DEX size is the total uncompressed size of the `.dex`
files in the `.aab`. Changes compare with the build that has no padding.
Google Play has not been used to verify these scores.

`dotnet new maui` (5.0 MB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 28.07% | 62.49% | 65.21% | 5,166,328 |
| small | 29.32% (+1.25) | 63.13% (+0.64) | 65.82% (+0.61) | +21,408 |
| medium | 33.99% (+5.92) | 65.53% (+3.04) | 68.11% (+2.90) | +109,716 |
| large | 47.04% (+18.97) | 72.25% (+9.76) | 74.51% (+9.30) | +439,528 |

`dotnet new android` (373 KB of DEX code):

| Padding | Obfuscation | Optimization | Shrinking | DEX size (bytes) |
|---|---:|---:|---:|---:|
| none | 13.96% | 16.59% | 19.09% | 382,228 |
| small | 32.14% (+18.18) | 34.21% (+17.62) | 36.39% (+17.30) | +22,908 |
| medium | 63.25% (+49.29) | 64.35% (+47.76) | 65.97% (+46.88) | +110,160 |
| large | 86.00% (+72.04) | 86.40% (+69.81) | 87.61% (+68.52) | +436,568 |

All three scores increase. The change is smaller in apps with more DEX code.
